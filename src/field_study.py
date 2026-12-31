"""Étude terrain facultative. Les données sont séparées du catalogue OULAD."""
from contextlib import closing, contextmanager
from datetime import datetime, timezone
import json
import math
import secrets
import sqlite3
import threading
from uuid import uuid4

MODULES = ("AAA", "BBB", "CCC", "DDD", "EEE", "FFF", "GGG")
KINDS = ("exposure", "open", "complete", "quiz", "satisfaction")


def now():
    return datetime.now(timezone.utc).isoformat()


class FieldStudy:
    def __init__(self, path):
        self.path = path
        self.lock = threading.RLock()

    @contextmanager
    def db(self):
        with self.lock:
            with self._db() as db:
                yield db

    @contextmanager
    def _db(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path, timeout=15)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            db.executescript("""
            CREATE TABLE IF NOT EXISTS participants (
              id TEXT PRIMARY KEY, cohort TEXT NOT NULL, arm TEXT NOT NULL,
              consent_version TEXT NOT NULL, created TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS events (
              participant TEXT NOT NULL REFERENCES participants(id) ON DELETE CASCADE,
              kind TEXT NOT NULL, module TEXT NOT NULL, score REAL, created TEXT NOT NULL,
              PRIMARY KEY(participant,kind,module));
            CREATE TABLE IF NOT EXISTS state (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            """)
            with db:
                yield db

    @staticmethod
    def put(db, key, value):
        db.execute("INSERT OR REPLACE INTO state VALUES (?,?)", (key, json.dumps(value)))

    @staticmethod
    def get(db, key, default=None):
        row = db.execute("SELECT value FROM state WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def enroll(self, cohort):
        uid, arm = str(uuid4()), ("A" if secrets.randbelow(2) == 0 else "B")
        with self.db() as db:
            db.execute("INSERT INTO participants VALUES (?,?,?,?,?)", (uid, cohort, arm, "1", now()))
        return {"id": uid, "arm": arm}

    def event(self, uid, kind, module, score):
        if kind not in KINDS or module not in MODULES:
            raise ValueError("Événement inconnu")
        if (kind in ("quiz", "satisfaction") and score is None) or (kind not in ("quiz", "satisfaction") and score is not None):
            raise ValueError("Score incompatible avec l’événement")
        if score is not None and not 0 <= score <= 1:
            raise ValueError("Score hors limites")
        with self.db() as db:
            if not db.execute("SELECT 1 FROM participants WHERE id=?", (uid,)).fetchone():
                raise KeyError("Participation absente")
            db.execute("""INSERT INTO events VALUES (?,?,?,?,?)
              ON CONFLICT(participant,kind,module) DO UPDATE SET
              score=excluded.score,created=excluded.created WHERE excluded.score IS NOT events.score""",
                       (uid, kind, module, score, now()))
        return {"accepted": True}

    def withdraw(self, uid):
        with self.db() as db:
            db.execute("DELETE FROM participants WHERE id=?", (uid,))
            self.put(db, "model", None)
            self.put(db, "etl", {"status": "À recalculer après retrait", "date": now()})
        return {"deleted": True}

    def model(self):
        with self.db() as db:
            return self.get(db, "model")

    def run_etl(self):
        with self.db() as db:
            rows = db.execute("""SELECT participant,module,score,created FROM events
              WHERE kind IN ('quiz','satisfaction') AND score IS NOT NULL ORDER BY created""").fetchall()
            people = db.execute("SELECT COUNT(*) FROM participants").fetchone()[0]
            total = db.execute("SELECT COUNT(*) FROM events").fetchone()[0]
            if people < 20 or total < 150 or len(rows) < 10:
                self.put(db, "model", None)
                result = {"status": "En attente de données consenties", "date": now(), "labels": len(rows)}
                self.put(db, "etl", result)
                return result
            import hashlib
            fingerprint = hashlib.sha256(json.dumps(
                [tuple(r) for r in rows], ensure_ascii=True).encode()).hexdigest()
            if self.get(db, "fingerprint") == fingerprint and self.get(db, "model"):
                return self.get(db, "etl")
            def fit(data):
                if not data:
                    return {}
                prior = sum(r["score"] for r in data) / len(data)
                out = {}
                for module in MODULES:
                    subset = [r for r in data if r["module"] == module]
                    if len({r["participant"] for r in subset}) >= 5:
                        out[module] = (sum(r["score"] for r in subset) + 5*prior) / (len(subset)+5)
                return out
            cut = max(1, int(len(rows)*.8))
            validation_model = fit(rows[:cut])
            errors = [abs(validation_model[r["module"]]-r["score"]) for r in rows[cut:] if r["module"] in validation_model]
            signals = fit(rows)
            result = {"status": "Modèle agrégé prêt" if signals else "Effectifs par module insuffisants",
                      "date": now(), "labels": len(rows), "validation_n": len(errors),
                      "validation_mae": sum(errors)/len(errors) if errors else None}
            self.put(db, "model", {"version": now(), "signals": signals} if signals else None)
            self.put(db, "etl", result)
            self.put(db, "fingerprint", fingerprint)
            return result

    def summary(self):
        with self.db() as db:
            counts = [dict(r) for r in db.execute("""SELECT cohort,arm,COUNT(*) AS participants
              FROM participants GROUP BY cohort,arm""")]
            total = db.execute("SELECT COUNT(*) FROM events").fetchone()[0]
            people = db.execute("SELECT COUNT(*) FROM participants").fetchone()[0]
            by_kind = {r["kind"]: r["n"] for r in db.execute("SELECT kind,COUNT(*) n FROM events GROUP BY kind")}
            arms = {}
            samples = {}
            for arm in ("A", "B"):
                ids = [r[0] for r in db.execute("SELECT id FROM participants WHERE arm=?", (arm,))]
                metrics = {"completion": [], "quiz": [], "satisfaction": []}
                for uid in ids:
                    ev = db.execute("SELECT kind,score FROM events WHERE participant=?", (uid,)).fetchall()
                    opened = sum(r["kind"] == "open" for r in ev)
                    completed = sum(r["kind"] == "complete" for r in ev)
                    if opened:
                        metrics["completion"].append(min(completed/opened, 1))
                    for key in ("quiz", "satisfaction"):
                        scores = [r["score"] for r in ev if r["kind"] == key]
                        if scores:
                            metrics[key].append(sum(scores)/len(scores))
                arms[arm] = {"participants": len(ids), "metrics": {
                    k: {"n": len(v), "mean": sum(v)/len(v) if len(v) >= 5 else None}
                    for k,v in metrics.items()}}
                samples[arm] = metrics
            comparisons = {}
            for metric in ("completion", "quiz", "satisfaction"):
                a, b = samples["A"][metric], samples["B"][metric]
                if min(len(a),len(b)) < 5:
                    comparisons[metric] = None
                    continue
                try:
                    from scipy.stats import ttest_ind
                    # Report the contrast in the same direction as the UI: B - A.
                    result = ttest_ind(b, a, equal_var=False)
                    p = float(result.pvalue)
                    mean_a, mean_b = sum(a)/len(a), sum(b)/len(b)
                    var_a = sum((x-mean_a)**2 for x in a)/(len(a)-1)
                    var_b = sum((x-mean_b)**2 for x in b)/(len(b)-1)
                    pooled_sd = math.sqrt(((len(a)-1)*var_a+(len(b)-1)*var_b)/(len(a)+len(b)-2))
                    cohen_d = (mean_b-mean_a)/pooled_sd if pooled_sd > 0 else None
                    comparisons[metric] = {
                        "n_a": len(a), "n_b": len(b), "mean_a": mean_a, "mean_b": mean_b,
                        "difference_B_minus_A": mean_b-mean_a,
                        "welch_t_B_minus_A": float(result.statistic) if math.isfinite(float(result.statistic)) else None,
                        "welch_p": p if math.isfinite(p) else None,
                        "cohen_d_B_minus_A": cohen_d if cohen_d is None or math.isfinite(cohen_d) else None,
                    }
                except ImportError:
                    comparisons[metric] = None
            from datetime import timedelta
            end = datetime.now(timezone.utc)
            middle, start = (end-timedelta(days=7)).isoformat(), (end-timedelta(days=14)).isoformat()
            windows = []
            for lo, hi in ((start,middle),(middle,end.isoformat())):
                counts_by_module = {m: 0 for m in MODULES}
                for r in db.execute("SELECT module,COUNT(*) n FROM events WHERE created>=? AND created<? GROUP BY module",(lo,hi)):
                    counts_by_module[r["module"]] = r["n"]
                windows.append(list(counts_by_module.values()))
            drift = None
            if min(map(sum,windows)) >= 10:
                p,q = [[x/sum(w) for x in w] for w in windows]
                drift = 0.0
                for x,y in zip(p,q):
                    m=(x+y)/2
                    if x: drift += .5*x*math.log2(x/m)
                    if y: drift += .5*y*math.log2(y/m)
            return {"participants": people, "events": total, "cohorts": counts, "by_kind": by_kind,
                    "arms": arms, "comparisons": comparisons, "drift_js": drift,
                    "drift_window_counts": list(map(sum,windows)),
                    "etl": self.get(db, "etl", {"status": "Jamais exécuté"}),
                    "model": self.get(db, "model") is not None}
