"""SQLite store for public item features and aggregate, identifier-free telemetry."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


class FeatureStore:
    def __init__(self, database: Path, catalog_file: Path):
        self.database = database
        self.catalog_file = catalog_file
        self.database.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self):
        return sqlite3.connect(self.database)

    def initialize(self) -> None:
        with self.connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS item_features (item_id TEXT PRIMARY KEY, module TEXT, presentation TEXT, activity_type TEXT, week INTEGER, popularity REAL, model_version TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS aggregate_telemetry (day TEXT, event_type TEXT, latency_ms REAL, created_at TEXT)")
            n = db.execute("SELECT count(*) FROM item_features").fetchone()[0]
            if n == 0 and self.catalog_file.exists():
                payload = json.loads(self.catalog_file.read_text(encoding="utf-8"))
                values = [(x["id"], x["module"], x["presentation"], x["category"], x["week"], x["popularity"], payload["version"]) for x in payload["items"]]
                db.executemany("INSERT OR REPLACE INTO item_features VALUES (?,?,?,?,?,?,?)", values)
                db.commit()

    def record_aggregate(self, event_type: str, latency_ms: float | None = None) -> None:
        now = datetime.now(timezone.utc)
        with self.connect() as db:
            db.execute("INSERT INTO aggregate_telemetry(day,event_type,latency_ms,created_at) VALUES (?,?,?,?)",
                       (now.date().isoformat(), event_type, latency_ms, now.isoformat()))

    def telemetry_summary(self) -> dict:
        with self.connect() as db:
            counts = db.execute("SELECT event_type, count(*) FROM aggregate_telemetry GROUP BY event_type").fetchall()
            latencies = [row[0] for row in db.execute("SELECT latency_ms FROM aggregate_telemetry WHERE latency_ms IS NOT NULL ORDER BY latency_ms")]
            item_count = db.execute("SELECT count(*) FROM item_features").fetchone()[0]
        p95 = latencies[min(len(latencies) - 1, int(.95 * (len(latencies) - 1)))] if latencies else None
        return {"events": dict(counts), "latency_samples": len(latencies), "latency_p95_ms": round(p95, 3) if p95 is not None else None, "feature_items": item_count}
