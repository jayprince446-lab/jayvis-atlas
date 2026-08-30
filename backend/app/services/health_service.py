"""Health & readiness subsystem.

/health — liveness: process is up. No dependency checks. Must never fail while running.
/ready  — readiness: every dependency needed to serve correct responses.
          503 with per-dependency detail when degraded.
"""
import json
import os
from typing import Dict, Any, List
from app.models.schemas import (
    ContractOpportunity, PropertyRecord, WeatherHazard,
    TrafficIncident, JobSite, FieldCrew, WatchZone, AlertEvent
)

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")

DATASET_VALIDATORS = {
    "contracts.json": ("contracts", ContractOpportunity),
    "properties.json": ("properties", PropertyRecord),
    "weather.json": ("weather", WeatherHazard),
    "traffic.json": ("traffic", TrafficIncident),
    "jobs.json": ("jobs", JobSite),
    "watchzones.json": ("watchzones", WatchZone),
}

SECONDARY_VALIDATORS = {
    "jobs.json": [("crews", FieldCrew)],
    "watchzones.json": [("alerts", AlertEvent)],
}

def check_dependencies() -> Dict[str, Any]:
    """Returns {status, checks: [...]}. Never raises."""
    checks: List[Dict[str, Any]] = []
    all_ok = True

    for filename, (key, model) in DATASET_VALIDATORS.items():
        path = os.path.join(DATA_DIR, filename)
        name = f"dataset:{filename}"
        try:
            if not os.path.exists(path):
                raise FileNotFoundError(f"{filename} not found")
            with open(path, "r") as f:
                raw = json.load(f)
            records = raw.get(key, raw) if isinstance(raw, dict) else raw
            if not isinstance(records, list):
                raise ValueError(f"top-level '{key}' is not a list")
            for rec in records:
                model.model_validate(rec)
            checks.append({"name": name, "status": "ok", "detail": f"{len(records)} records valid"})
        except Exception as e:
            all_ok = False
            checks.append({"name": name, "status": "fail", "detail": str(e)[:300]})

    for filename, nested in SECONDARY_VALIDATORS.items():
        path = os.path.join(DATA_DIR, filename)
        try:
            with open(path, "r") as f:
                raw = json.load(f)
            for key, model in nested:
                records = raw.get(key, [])
                for rec in records:
                    model.model_validate(rec)
                checks.append({"name": f"dataset:{filename}:{key}", "status": "ok", "detail": f"{len(records)} records valid"})
        except Exception as e:
            all_ok = False
            checks.append({"name": f"dataset:{filename}", "status": "fail", "detail": str(e)[:300]})

    try:
        from app.services.data_service import data_service
        loaded = len(data_service.contracts) > 0 and len(data_service.properties) > 0
        checks.append({
            "name": "service:data_service",
            "status": "ok" if loaded else "fail",
            "detail": f"contracts={len(data_service.contracts)} properties={len(data_service.properties)}"
        })
        all_ok = all_ok and loaded
    except Exception as e:
        all_ok = False
        checks.append({"name": "service:data_service", "status": "fail", "detail": str(e)[:300]})

    try:
        from app.services.event_store import event_store
        ok, detail = event_store.verify()
        checks.append({"name": "service:event_store_integrity", "status": "ok" if ok else "fail", "detail": detail})
        all_ok = all_ok and ok
    except Exception as e:
        all_ok = False
        checks.append({"name": "service:event_store_integrity", "status": "fail", "detail": str(e)[:300]})

    return {"status": "ready" if all_ok else "not_ready", "checks": checks}
