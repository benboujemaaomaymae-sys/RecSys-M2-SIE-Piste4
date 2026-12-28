"""Agrégation expérimentale de mises à jour locales, sans historiques bruts."""
from __future__ import annotations
import json
import math
import random
import threading
from pathlib import Path

class FederatedService:
    def __init__(self, directory: Path):
        self.base = directory / "federated_activity.json"
        self.saved = directory / "federated_live.json"
        self.lock = threading.Lock()
        self.pending = {}
        self.slots = 3
        self.max_rounds = 5
        self.clip = 1.0
        self.sigma = 2.0
        self.rng = random.SystemRandom()

    def _model(self):
        if self.saved.exists():
            return json.loads(self.saved.read_text(encoding="utf-8"))
        base = json.loads(self.base.read_text(encoding="utf-8"))
        return {"types": base["types"], "weights": base["private_weights"], "round": 0}

    def epsilon_bound(self, rounds):
        # RDP gaussienne, sensibilité C et bruit sigma*C sur la somme.
        delta=1e-5
        return min(rounds*a/(2*self.sigma**2)+math.log(1/delta)/(a-1) for a in range(2,257))

    def status(self):
        with self.lock:
            m = self._model()
            return {"round":m["round"], "max_rounds":self.max_rounds, "participants_pending":len(self.pending),
                    "slots":self.slots, "sigma":self.sigma, "clip":self.clip, "delta":1e-5,
                    "epsilon_conditional":round(self.epsilon_bound(m["round"]),3) if m["round"] else 0,
                    "privacy_scope":"borne théorique des paramètres publiés, sous hypothèses de slots fixes et ajout/retrait ; participation et serveur non protégés"}

    def model(self):
        with self.lock:
            return self._model()

    def submit(self, client: str, round_id: int, update: list[list[float]]):
        with self.lock:
            m = self._model()
            if m["round"] >= self.max_rounds:
                raise ValueError("Budget de tours de démonstration atteint.")
            if round_id != m["round"]:
                raise ValueError("Tour terminé. Rechargez le modèle et réessayez.")
            if client in self.pending:
                raise ValueError("Ce navigateur a déjà participé à ce tour.")
            rows, cols = len(m["weights"]), len(m["weights"][0])
            if len(update) != rows or any(len(row) != cols for row in update):
                raise ValueError("Dimensions de mise à jour incorrectes.")
            flat = [float(v) for row in update for v in row]
            if not all(math.isfinite(v) for v in flat):
                raise ValueError("Valeurs non finies.")
            norm = math.hypot(*flat)
            factor = min(1.0, self.clip / max(norm, 1e-12))
            self.pending[client] = [v*factor for v in flat]
            if len(self.pending) < self.slots:
                return {"completed":False, "round":m["round"], "participants_pending":len(self.pending)}
            # Somme bornée par client puis bruit sur la somme, avant division.
            updates = list(self.pending.values())
            mean = [(sum(u[i] for u in updates) + self.rng.gauss(0,self.sigma*self.clip))/self.slots
                    for i in range(rows*cols)]
            weights = [[m["weights"][i][j]+mean[i*cols+j] for j in range(cols)] for i in range(rows)]
            result = {"types":m["types"], "weights":weights, "round":m["round"]+1}
            self.saved.parent.mkdir(parents=True,exist_ok=True)
            self.saved.write_text(json.dumps(result),encoding="utf-8")
            self.pending.clear()
            return {"completed":True,"round":result["round"],"participants_pending":0}
