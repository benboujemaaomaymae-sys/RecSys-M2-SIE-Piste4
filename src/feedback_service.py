"""Préférences pseudonymisées facultatives en mémoire et comptages agrégés."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
from contextlib import closing
import threading
import math

class FeedbackService:
    def __init__(self, database: Path, signals: Path):
        self.database=database
        self.signals=signals
        self.sessions={}
        self.lock=threading.Lock()
        with closing(sqlite3.connect(database)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS feedback_daily(day TEXT, module TEXT, count INTEGER, total REAL, PRIMARY KEY(day,module))")

    def _prune(self):
        limit=datetime.now(timezone.utc)-timedelta(hours=1)
        self.sessions={k:v for k,v in self.sessions.items() if v["time"]>=limit}

    def record(self, uid, module, rating):
        now=datetime.now(timezone.utc)
        with self.lock:
            self._prune()
            session=self.sessions.setdefault(str(uid),{"time":now,"ratings":{}})
            session["time"]=now
            session["ratings"][module]=rating
            with closing(sqlite3.connect(self.database)) as db, db:
                db.execute("DELETE FROM feedback_daily WHERE day < ?",((now.date()-timedelta(days=30)).isoformat(),))
                db.execute("INSERT INTO feedback_daily VALUES (?,?,1,?) ON CONFLICT(day,module) DO UPDATE SET count=count+1,total=total+excluded.total",
                           (now.date().isoformat(),module,rating))

    def forget(self, uid):
        with self.lock:
            self.sessions.pop(str(uid),None)

    def recommend(self, uid, signals):
        with self.lock:
            self._prune()
            ratings=dict(self.sessions.get(str(uid),{}).get("ratings",{}))
        pop=signals["popularity"]
        sim=signals["module_similarity"]
        def score(m):
            if not ratings: return pop[m]
            affinity=[(v-3)/2 for v in ratings.values()]
            collab=sum(sim.get(k,{}).get(m,0)*(v-3)/2 for k,v in ratings.items())/max(1,len(affinity))
            return .5*pop[m]+.5*collab
        return {"mode":"personalise_ephemere" if ratings else "popularite",
                "modules":[{"module":m,"score":round(score(m),6)} for m in sorted(pop,key=score,reverse=True) if m not in ratings],
                "retention":"préférences en mémoire pendant une heure d’inactivité"}

    def monitor(self, baseline):
        since=(datetime.now(timezone.utc).date()-timedelta(days=6)).isoformat()
        with closing(sqlite3.connect(self.database)) as db, db:
            rows=db.execute("SELECT module,SUM(count) FROM feedback_daily WHERE day>=? GROUP BY module",(since,)).fetchall()
        counts=dict(rows); n=sum(counts.values())
        if n<20: return {"events":n,"status":"au moins 20 retours consentis nécessaires","js_bits":None}
        modules=sorted(baseline)
        p=[counts.get(m,0)/n for m in modules]
        total=sum(baseline.values()) or 1
        q=[baseline[m]/total for m in modules]
        def kl(a,b): return sum(x*math.log2(x/y) for x,y in zip(a,b) if x and y)
        mid=[(a+b)/2 for a,b in zip(p,q)]
        return {"events":n,"status":"comparaison descriptive sur 7 jours",
                "js_bits":round((kl(p,mid)+kl(q,mid))/2,6),"reference":"popularité historique OULAD par module",
                "limitation":"biais de sélection possible, ne mesure pas la dérive de concept"}
