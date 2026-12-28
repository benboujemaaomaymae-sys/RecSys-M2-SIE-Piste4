from __future__ import annotations

import json
import time
import asyncio
import os
from contextlib import suppress
from collections import deque
from pathlib import Path
from typing import Literal
from uuid import UUID

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from src.feature_store import FeatureStore
from src.federated_service import FederatedService
from src.feedback_service import FeedbackService
from src.field_study import FieldStudy


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "processed"
STATIC = ROOT / "static"
CATALOG_FILE = DATA / "ondevice_catalog.json"
NEIGHBOR_FILE = DATA / "item_neighbors.json"
EVALUATION_FILE = ROOT / "reports" / "generated" / "evaluation.json"

app = FastAPI(title="EduRec — recommandation éducative privée", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:8000", "http://localhost:8000"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
API_TIMINGS = deque(maxlen=1000)

@app.middleware("http")
async def measure_api_time(request, call_next):
    started = time.perf_counter()
    response = await call_next(request)
    if request.url.path.startswith("/api/") and not request.url.path.startswith("/api/admin/"):
        API_TIMINGS.append(((time.perf_counter()-started)*1000, response.status_code))
    return response

def operational_metrics():
    values = sorted(t for t, _ in API_TIMINGS)
    def percentile(q):
        return round(values[min(len(values)-1, int(q*(len(values)-1)))], 3) if values else None
    return {"samples": len(values), "p50_ms": percentile(.5), "p95_ms": percentile(.95),
            "errors_5xx": sum(code >= 500 for _, code in API_TIMINGS),
            "scope": "temps serveur, dernières 1000 requêtes API hors admin, depuis le démarrage"}

app.mount("/static" , StaticFiles(directory=STATIC), name="static")
STORE = FeatureStore(DATA / "feature_store.sqlite3", CATALOG_FILE)
FEDERATED = FederatedService(DATA)
FEEDBACK = FeedbackService(DATA / "feature_store.sqlite3", DATA / "course_signals.json")
STUDY = FieldStudy(DATA / "field_study.sqlite3")
STUDY_ENABLED = os.environ.get("EDUREC_STUDY_ENABLED", "0") == "1"


async def study_etl_loop():
    while True:
        try:
            await asyncio.to_thread(STUDY.run_etl)
        except Exception:
            import logging
            logging.getLogger(__name__).exception("Échec ETL terrain")
        await asyncio.sleep(60)


@app.on_event("startup")
async def start_study_etl():
    app.state.study_task = asyncio.create_task(study_etl_loop())


@app.on_event("shutdown")
async def stop_study_etl():
    app.state.study_task.cancel()
    with suppress(asyncio.CancelledError):
        await app.state.study_task


class StudyEnrollment(BaseModel):
    cohort: Literal["TN", "TA"]
    consent: Literal[True]


class StudyEvent(BaseModel):
    id: UUID
    kind: Literal["exposure", "open", "complete", "quiz", "satisfaction"]
    module: Literal["AAA", "BBB", "CCC", "DDD", "EEE", "FFF", "GGG"]
    score: float | None = Field(default=None, ge=0, le=1)


@app.get("/api/study/availability")
def study_availability():
    return {"enabled": STUDY_ENABLED}


@app.post("/api/study/enroll")
def study_enroll(payload: StudyEnrollment):
    if not STUDY_ENABLED:
        raise HTTPException(status_code=503, detail="Étude terrain indisponible sur cette instance.")
    return STUDY.enroll(payload.cohort)


@app.post("/api/study/event")
def study_event(payload: StudyEvent):
    try:
        return STUDY.event(str(payload.id), payload.kind, payload.module, payload.score)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Participation absente") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.delete("/api/study/{participant_id}")
def study_withdraw(participant_id: UUID):
    return STUDY.withdraw(str(participant_id))


@app.get("/api/study/model")
def study_model():
    return {"model": STUDY.model()}


@app.get("/api/admin/study")
def study_summary():
    return STUDY.summary()


@app.post("/api/admin/study/etl")
def study_run_etl():
    return STUDY.run_etl()


class AggregateEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_type: Literal["recommendation_view", "feedback_useful", "feedback_not_useful", "consent_accepted", "consent_withdrawn", "profile_reset"]
    latency_ms: float | None = Field(default=None, ge=0, le=120_000)


@app.get("/", include_in_schema=False)
def student_app():
    return FileResponse(STATIC / "index.html")


@app.get("/cours", include_in_schema=False)
def courses_app():
    return FileResponse(STATIC / "courses.html")


@app.get("/admin", include_in_schema=False)
def admin_app():
    return FileResponse(STATIC / "admin.html")


@app.get("/api/health")
def health():
    return {"status": "ok", "mode": "local_demo", "model": "on-device"}


@app.get("/api/catalog")
def catalog():
    if not CATALOG_FILE.exists():
        raise HTTPException(status_code=503, detail="Exécuter scripts/build_ondevice_model.py")
    return json.loads(CATALOG_FILE.read_text(encoding="utf-8"))


@app.get("/api/model")
def model():
    if not NEIGHBOR_FILE.exists():
        raise HTTPException(status_code=503, detail="Exécuter scripts/build_ondevice_model.py")
    return FileResponse(NEIGHBOR_FILE, media_type="application/json")


@app.post("/api/telemetry", status_code=202)
def telemetry(event: AggregateEvent):
    # No user, item, cohort, or free-text fields are accepted or written here.
    STORE.record_aggregate(event.event_type, event.latency_ms)
    return {"accepted": True, "stored_fields": ["event_type", "latency_ms", "day"]}


@app.get("/api/admin/metrics")
def admin_metrics():
    study = STUDY.summary()
    offline = json.loads(EVALUATION_FILE.read_text(encoding="utf-8")) if EVALUATION_FILE.exists() else None
    flat_source = (ROOT / "data" / "studentVle.csv").exists() and (ROOT / "data" / "vle.csv").exists()
    nested_source = (ROOT / "data" / "Oulad" / "studentVle.csv").exists() and (ROOT / "data" / "Oulad" / "vle.csv").exists()
    archive_source = (ROOT / "data" / "raw" / "anonymisedData.zip").exists()
    source_ready = flat_source or nested_source or archive_source
    model_ready = CATALOG_FILE.exists() and NEIGHBOR_FILE.exists()
    return {
        "operations": operational_metrics(),
        "model_version": json.loads(CATALOG_FILE.read_text(encoding="utf-8"))["version"] if CATALOG_FILE.exists() else "absent",
        "offline_benchmark": offline,
        "pipeline": {
            "source_ready": source_ready,
            "source": "CSV OULAD" if flat_source or nested_source else ("archive OULAD" if archive_source else "absente"),
            "processed_ready": model_ready,
            "etl_status": "prêt" if source_ready and model_ready else "à exécuter",
            "drift_status": FEEDBACK.monitor(course_signals_data()["popularity"])["status"] if (DATA / "course_signals.json").exists() else "référence absente",
            "ab_status": "étude active" if study["participants"] else "en attente de participation",
        },
        "aggregate_telemetry": STORE.telemetry_summary(),
        "terrain": {"status": str(study["participants"]) + " participations consenties",
                    "real_interactions": study["events"], "message": "Comptages de l’étude facultative."},
        "privacy": {"profile_location": "navigateur", "raw_history_sent": False,
                    "telemetry_identifiers": False, "study_pseudonyms": "facultatifs"},
    }


# Réglage partagé du moteur de démonstration. Aucun profil étudiant n'est stocké ici.
SETTINGS_FILE = DATA / "recommendation_settings.json"

class RankingSettings(BaseModel):
    lambda_mmr: float = Field(default=0.72, ge=0, le=1)
    use_private_model: bool = True

@app.get("/api/ranking/settings")
def ranking_settings():
    if not SETTINGS_FILE.exists():
        return RankingSettings().model_dump()
    return RankingSettings.model_validate_json(SETTINGS_FILE.read_text(encoding="utf-8")).model_dump()

@app.post("/api/ranking/settings")
def update_ranking_settings(settings: RankingSettings):
    SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS_FILE.write_text(settings.model_dump_json(), encoding="utf-8")
    return settings.model_dump()

@app.get("/api/admin/experiments")
def experiments():
    def read_report(name):
        path = ROOT / "reports" / "generated" / name
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    return {"federated": read_report("fedavg_round.json"),
            "drift_reference": read_report("drift_reference.json"),
            "extended": read_report("extended_experiments.json"),
            "calendar": read_report("calendar_evaluation.json")}

class FederatedUpdate(BaseModel):
    client: str = Field(min_length=8, max_length=80)
    round: int = Field(ge=0)
    update: list[list[float]]

@app.get("/api/federated/live/status")
def federated_status():
    return FEDERATED.status()

@app.get("/api/federated/live/model")
def federated_live_model():
    return FEDERATED.model()

@app.post("/api/federated/live/update")
def federated_update(payload: FederatedUpdate):
    try:
        return FEDERATED.submit(payload.client, payload.round, payload.update)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

@app.get("/api/federated/activity")
def federated_activity():
    path = DATA / "federated_activity.json"
    if not path.exists():
        raise HTTPException(status_code=503, detail="Simulation FedAvg non exportée")
    return FileResponse(path, media_type="application/json")


def course_signals_data():
    path=DATA / "course_signals.json"
    if not path.exists():
        raise HTTPException(status_code=503,detail="Signaux à générer")
    return json.loads(path.read_text(encoding="utf-8"))

@app.get("/api/course-signals")
def course_signals():
    return course_signals_data()

class OptionalFeedback(BaseModel):
    user_id: UUID
    module: Literal["AAA","BBB","CCC","DDD","EEE","FFF","GGG"]
    rating: int = Field(ge=1,le=5)
    consent: Literal[True]

@app.post("/feedback")
def feedback(payload: OptionalFeedback):
    FEEDBACK.record(payload.user_id,payload.module,payload.rating)
    return {"accepted":True,"individual_storage":"mémoire temporaire"}

@app.get("/recommend/{user_id}")
def recommend(user_id: UUID):
    return FEEDBACK.recommend(user_id,course_signals_data())

@app.delete("/feedback/{user_id}")
def forget_feedback(user_id: UUID):
    FEEDBACK.forget(user_id)
    return {"deleted":True,"aggregates_retained":True}

@app.get("/api/admin/feedback-monitor")
def feedback_monitor():
    return FEEDBACK.monitor(course_signals_data()["popularity"])

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="127.0.0.1", port=8001, access_log=False)

