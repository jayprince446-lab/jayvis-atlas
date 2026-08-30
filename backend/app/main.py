import os

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone

from app.models.schemas import (
    ContractOpportunity, PropertyRecord, WeatherHazard,
    TrafficIncident, JobSite, FieldCrew, WatchZone, AlertEvent,
    AnalystQueryRequest, AnalystQueryResult, SiteReportRequest
)
from app.services.data_service import data_service
from app.services.ai_analyst import ai_analyst
from app.services.report_generator import generate_contract_site_brief, generate_property_dossier
from app.services.geospatial_service import haversine_distance_miles, polygons_intersect, h3_index_of, h3_cells_for_zone
from app.services.health_service import check_dependencies
from app.services.job_queue import job_queue as _inprocess_job_queue
from app.services.job_queue import InProcessJobQueue
from app.services.event_store import event_store
from app.services.scoring_service import score_opportunity, rank_opportunities, SCORING_CONFIG_VERSION
from app.services.prime_adapter import prime_adapter
from app.services import package_signer

# ── v1.3: queue backend selection ──
# ATLAS_QUEUE_BACKEND=inprocess (default) | worker. Both implement the same
# JobQueue protocol, so no route/caller changes are required. The worker
# backend runs every job in a sandboxed child process (spawn context,
# RLIMIT_CPU/RLIMIT_AS, hard kill on timeout).
_QUEUE_BACKEND = os.environ.get("ATLAS_QUEUE_BACKEND", "inprocess").strip().lower()
if _QUEUE_BACKEND == "worker":
    from app.services.worker_queue import WorkerJobQueue
    job_queue = WorkerJobQueue()
elif _QUEUE_BACKEND == "inprocess":
    job_queue = _inprocess_job_queue
else:
    raise RuntimeError(
        f"ATLAS_QUEUE_BACKEND must be 'inprocess' or 'worker', got {_QUEUE_BACKEND!r}")

app = FastAPI(
    title="Jayvis Atlas — South Florida Operations Intelligence API",
    version="1.2.0-alpha",
    description="Geospatial intelligence, public procurement matching, parcel/permit lookup, contractor operations, and AI analyst for South Florida."
)

# CORS: explicit dev origins. Wildcard + credentials is an invalid combo per the CORS spec.
# In dev, the Vite proxy (/api -> 127.0.0.1:8000) makes cross-origin calls unnecessary anyway.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)

@app.get("/")
def read_root():
    return {
        "system": "Jayvis Atlas Operations Intelligence Platform",
        "status": "ONLINE",
        "region": "South Florida (Miami-Dade, Broward, Palm Beach, Monroe)",
        "version": "1.2.0-alpha",
        "capabilities": [
            "3D Geospatial Tactical Globe",
            "NOAA Storm Tracking & Coastal Surge",
            "FL511 Real-Time Road Closures & CCTV",
            "Public Procurement Opportunities (SAM.gov, Florida VBS, Counties)",
            "Parcel & Municipal Permit Intelligence",
            "Contractor Field Operations & Dispatch",
            "Agentic AI Spatial Analyst",
            "Geofenced Watch Zones & Live Alerts",
            "Automated Project Brief & Dossier Generation"
        ]
    }

# CONTRACTS
@app.get("/api/contracts", response_model=List[ContractOpportunity])
def list_contracts(
    category: Optional[str] = None,
    min_value: Optional[float] = None,
    jurisdiction: Optional[str] = None
):
    return data_service.get_contracts(category=category, min_val=min_value, jurisdiction=jurisdiction)

@app.get("/api/contracts/nearby", response_model=List[ContractOpportunity])
def get_nearby_contracts(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude"),
    radius_miles: float = Query(25.0, description="Radius in miles", gt=0, le=500),
    category: Optional[str] = None
):
    return data_service.search_contracts_nearby([lon, lat], radius_miles, category=category)

@app.get("/api/contracts/{contract_id}", response_model=ContractOpportunity)
def get_contract_detail(contract_id: str):
    contract = data_service.get_contract_by_id(contract_id)
    if not contract:
        raise HTTPException(status_code=404, detail="Contract opportunity not found")
    return contract

# PROPERTIES
@app.get("/api/properties", response_model=List[PropertyRecord])
def list_properties(query: Optional[str] = None):
    if query:
        return data_service.search_property(query)
    return data_service.get_properties()

@app.get("/api/properties/{prop_id}", response_model=PropertyRecord)
def get_property_detail(prop_id: str):
    prop = data_service.get_property_by_id(prop_id)
    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")
    return prop

# WEATHER & HAZARDS
@app.get("/api/weather", response_model=List[WeatherHazard])
def get_weather():
    return data_service.get_weather_hazards()

# TRAFFIC & CLOSURES
@app.get("/api/traffic", response_model=List[TrafficIncident])
def get_traffic():
    return data_service.get_traffic_incidents()

# OPERATIONS & JOBS
@app.get("/api/operations/jobs", response_model=List[JobSite])
def get_jobs():
    return data_service.get_jobs()

@app.get("/api/operations/crews", response_model=List[FieldCrew])
def get_crews():
    return data_service.get_crews()

# WATCH ZONES & ALERTS
@app.get("/api/watchzones", response_model=List[WatchZone])
def get_watchzones():
    return data_service.get_watchzones()

@app.post("/api/watchzones", response_model=WatchZone, status_code=201)
def create_watchzone(wz: WatchZone):
    """Create a watch zone. Body is validated against the WatchZone schema —
    malformed payloads are rejected with 422 before they can pollute the store."""
    return data_service.add_watchzone(wz.model_dump())

@app.get("/api/alerts", response_model=List[AlertEvent])
def get_alerts(active_only: bool = True):
    return data_service.get_alerts(active_only=active_only)

@app.post("/api/alerts/{alert_id}/dismiss")
def dismiss_alert(alert_id: str):
    ok = data_service.dismiss_alert(alert_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Alert not found")
    return {"status": "dismissed", "alert_id": alert_id}

# AI ANALYST
@app.post("/api/analyst/query", response_model=AnalystQueryResult)
def run_analyst_query(req: AnalystQueryRequest):
    return ai_analyst.process_query(req.query, req.context_filters)

# REPORTS
@app.get("/api/reports/contract/{contract_id}")
def get_contract_report(contract_id: str):
    brief = generate_contract_site_brief(contract_id)
    if "error" in brief:
        raise HTTPException(status_code=404, detail=brief["error"])
    return brief

@app.get("/api/reports/property/{prop_id}")
def get_property_report(prop_id: str):
    dossier = generate_property_dossier(prop_id)
    if "error" in dossier:
        raise HTTPException(status_code=404, detail=dossier["error"])
    return dossier

# ── v1.2: INFRASTRUCTURE ──

@app.get("/health")
def health():
    """Liveness: process is up. No dependency checks."""
    return {"status": "alive", "version": "1.2.0-alpha",
            "timestamp": datetime.now(timezone.utc).isoformat()}

@app.get("/ready")
def ready():
    """Readiness: all datasets parse + validate, event chain intact."""
    report = check_dependencies()
    if report["status"] != "ready":
        raise HTTPException(status_code=503, detail=report)
    return report

@app.get("/api/system/jobs")
def jobs_status():
    return job_queue.stats()

@app.get("/api/system/jobs/dead-letters")
def jobs_dead_letters():
    return job_queue.dead_letters()

# ── v1.2: EVENT FABRIC ──

@app.get("/api/events")
def list_events(event_type: Optional[str] = None, entity_id: Optional[str] = None,
                since: Optional[str] = None, until: Optional[str] = None,
                limit: int = Query(100, le=1000)):
    return event_store.query(event_type=event_type, entity_id=entity_id,
                             since=since, until=until)[-limit:]

@app.get("/api/events/verify")
def verify_event_chain():
    ok, detail = event_store.verify()
    return {"intact": ok, "detail": detail, "records": len(event_store)}

@app.get("/api/events/{event_id}/correlations")
def event_correlations(event_id: str):
    return {"event_id": event_id,
            "outbound": event_store.edges_from(event_id),
            "inbound": event_store.edges_to(event_id)}

# ── v1.2: DECISION INTELLIGENCE ──

@app.get("/api/scoring/opportunities")
def scored_opportunities():
    return {"config_version": SCORING_CONFIG_VERSION, "data_mode": "MODELED",
            "ranked": rank_opportunities()}

@app.get("/api/scoring/opportunities/{contract_id}")
def score_single(contract_id: str):
    c = data_service.get_contract_by_id(contract_id)
    if not c:
        raise HTTPException(status_code=404, detail="Contract not found")
    return score_opportunity(c)

# ── v1.2: SPATIAL INTELLIGENCE ──

@app.get("/api/spatial/watchzones/{zone_id}/hazard-overlap")
def zone_hazard_overlap(zone_id: str):
    wz = next((w for w in data_service.get_watchzones() if w.get("id") == zone_id), None)
    if not wz:
        raise HTTPException(status_code=404, detail="Watch zone not found")
    results = []
    for h in data_service.get_weather_hazards():
        if h.get("polygon_coordinates"):
            inter = polygons_intersect(wz, h["polygon_coordinates"])
            if inter["intersects"]:
                results.append({"hazard_id": h["id"], "hazard_name": h["name"], **inter})
    return {"zone_id": zone_id, "overlaps": results}

@app.get("/api/spatial/watchzones/{zone_id}/h3-cover")
def zone_h3_cover(zone_id: str):
    wz = next((w for w in data_service.get_watchzones() if w.get("id") == zone_id), None)
    if not wz:
        raise HTTPException(status_code=404, detail="Watch zone not found")
    cells = h3_cells_for_zone(wz)
    return {"zone_id": zone_id, "resolution": 9, "cell_count": len(cells), "cells": cells[:500]}

# ── v1.2: JAYVIS PRIME TOOL INTERFACE ──

@app.get("/api/prime/tools")
def prime_discover():
    """Discovery: the tool manifest catalog Prime can call."""
    # v1.3: verified installed packages are merged in additively; signer trust
    # is re-checked on every listing, so packages whose key was revoked (or
    # removed from the trust store) are withheld. (Comment, not docstring, to
    # keep the frozen OpenAPI description byte-identical.)
    return prime_adapter.catalog() + package_signer.installed_catalog()

# include_in_schema=False: keeps the frozen OpenAPI/typed-client contract
# byte-identical (see check_contract_drift.sh) until the frontend types are
# regenerated as a separate frontend task. The endpoint is fully functional.
@app.post("/api/prime/packages", status_code=201, include_in_schema=False)
def prime_install_package(req: Dict[str, Any]):
    """Install a signed .atp tool package (v1.3 Ed25519 trust gate).

    Body: {"blob": "<base64 tar.gz>", "key_id": "<optional signer key id>"}.
    ANY rejection -> 400 + tool.package.rejected fabric event;
    accept -> 201 + tool.package.installed fabric event and the manifest
    appears in GET /api/prime/tools. Hot execution of package code is out of
    scope for v1.3-alpha (Phase 3/WASM)."""
    result = package_signer.install_package_b64(req.get("blob"), key_id=req.get("key_id"))
    if not result["ok"]:
        raise HTTPException(status_code=400, detail={
            "reason": result["reason"],
            "package_hash": result.get("package_hash"),
            "signer_key_id": result.get("signer_key_id"),
        })
    return {
        "status": "installed",
        "package_hash": result["package_hash"],
        "signer_key_id": result["signer_key_id"],
        "tool_name": result["tool_name"],
        "version": result["version"],
        "manifest": result["manifest"],
    }

@app.post("/api/prime/execute")
def prime_execute(req: Dict[str, Any]):
    tool = req.get("tool", "")
    inp = req.get("input", {})
    token = req.get("approval_token")
    result = prime_adapter.execute(tool, inp, approval_token=token)
    if result.get("error") == "approval_required":
        raise HTTPException(status_code=403, detail=result)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result)
    return result

@app.post("/api/prime/approvals/{approval_id}/grant")
def prime_grant(approval_id: str):
    res = prime_adapter.grant_approval(approval_id)
    if "error" in res:
        raise HTTPException(status_code=404, detail=res["error"])
    return res

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
