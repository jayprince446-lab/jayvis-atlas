"""Atlas v1.2-alpha acceptance tests — one per spec acceptance criterion."""
import json
import os
import time
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.data_service import data_service, DATA_DIR
from app.services.event_store import event_store, EventStore
from app.models.events import uuid7, AtlasEvent
from app.services.job_queue import InProcessJobQueue
from app.services.evidence_service import derive_confidence, corroborate_confidence
from app.services.scoring_service import score_opportunity, WEIGHTS
from app.services.geospatial_service import polygons_intersect, h3_index_of, h3_cells_for_zone

client = TestClient(app)

# ── M1: health / readiness ──

def test_health_liveness():
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "alive"

def test_ready_all_deps_ok():
    r = client.get("/ready")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ready"
    assert all(c["status"] == "ok" for c in body["checks"])

def test_ready_fails_on_corrupt_dataset(monkeypatch, tmp_path):
    import app.services.health_service as hs
    broken = tmp_path / "contracts.json"
    broken.write_text("{not valid json")
    monkeypatch.setattr(hs, "DATA_DIR", str(tmp_path))
    report = hs.check_dependencies()
    assert report["status"] == "not_ready"
    assert any(c["status"] == "fail" and "contracts" in c["name"] for c in report["checks"])
    # liveness must be unaffected
    assert client.get("/health").status_code == 200

# ── M2: job queue ──

def test_queue_priority_order():
    q = InProcessJobQueue()
    order = []
    q.submit(lambda: order.append("low"), priority=50)
    q.submit(lambda: order.append("high"), priority=1)
    q.run_until_idle()
    assert order == ["high", "low"]

def test_queue_retry_with_backoff():
    q = InProcessJobQueue()
    calls = {"n": 0}
    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise RuntimeError("transient")
    q.submit(flaky, max_retries=3)
    q.run_until_idle()
    assert calls["n"] == 3

def test_queue_deadline_to_dlq():
    q = InProcessJobQueue()
    q.submit(lambda: "never", deadline_seconds=-1)
    q.run_until_idle()
    assert q.dead_letters()[0]["reason"] == "deadline exceeded"

def test_queue_idempotency_dedupes():
    q = InProcessJobQueue()
    a = q.submit(lambda: 1, idempotency_key="k1")
    b = q.submit(lambda: 1, idempotency_key="k1")
    assert a == b

def test_queue_retries_exhausted_to_dlq():
    q = InProcessJobQueue()
    q.submit(lambda: 1 / 0, max_retries=2)
    q.run_until_idle()
    assert "retries exhausted" in q.dead_letters()[0]["reason"]

def test_jobs_api():
    assert client.get("/api/system/jobs").status_code == 200

# ── M4: event fabric ──

def test_uuid7_monotonic():
    ids = [uuid7() for _ in range(10)]
    assert ids == sorted(ids)

def test_event_schema_requires_bitemporal():
    with pytest.raises(Exception):
        AtlasEvent(event_type="x", occurred_at="2026-08-31T00:00:00Z")  # missing ingested_at

def test_event_chain_integrity_and_tamper(tmp_path):
    store = EventStore(path=str(tmp_path / "events.jsonl"))
    a = store.emit("t.a", {"v": 1})
    b = store.emit("t.b", {"v": 2}, edges=[{"edge_type": "caused_by", "target_event_id": a["event_id"]}])
    ok, _ = store.verify()
    assert ok
    # reverse traversal
    inbound = store.edges_to(a["event_id"])
    assert inbound and inbound[0]["event_id"] == b["event_id"]
    # tamper detected at exact record
    store._events[0]["payload"]["v"] = 999
    ok, detail = store.verify()
    assert not ok and "record 0" in detail

def test_watchzone_lifecycle_emits_events():
    zone_id = "wz-v12-test"
    data_service.watchzones = [w for w in data_service.watchzones if w.get("id") != zone_id]
    data_service.alerts = [a for a in data_service.alerts if a.get("watch_zone_id") != zone_id]
    before = len(event_store)
    payload = {
        "id": zone_id, "name": "V12 Test Zone", "description": "t",
        "geometry_type": "circle", "center": [-80.19, 25.77], "radius_miles": 10.0,
        "polygon_coordinates": None,
        "trigger_rules": {"min_contract_value": 100000, "track_solicitations": True,
                          "track_weather_hazards": True, "track_road_closures": True,
                          "track_permits": True, "category_filters": []},
        "created_at": "2026-08-31T00:00:00Z", "active": True, "total_alerts": 0,
    }
    try:
        r = client.post("/api/watchzones", json=payload)
        assert r.status_code == 201
        wz_events = event_store.query(event_type="watchzone.created")
        assert any(e["payload"]["name"] == "V12 Test Zone" for e in wz_events)
        alert_events = [e for e in event_store.query(event_type="alert.generated")
                        if e["event_id"] and before is not None]
        # alerts generated for this zone carry caused_by edge to the zone event
        zone_ev = [e for e in wz_events if e["payload"]["name"] == "V12 Test Zone"][-1]
        linked = [e for e in event_store.query(event_type="alert.generated")
                  if any(ed["target_event_id"] == zone_ev["event_id"] for ed in e.get("edges", []))]
        assert len(linked) >= 1
    finally:
        data_service.watchzones = [w for w in data_service.watchzones if w.get("id") != zone_id]
        data_service.alerts = [a for a in data_service.alerts if a.get("watch_zone_id") != zone_id]
        data_service._save_watchzones()

def test_events_verify_endpoint():
    r = client.get("/api/events/verify")
    assert r.status_code == 200 and r.json()["intact"] is True

# ── M5: provenance & confidence propagation ──

def test_confidence_derivation_never_exceeds_weakest_input():
    inputs = [{"confidence_score": 0.95}, {"confidence_score": 0.60}, {"confidence_score": 0.99}]
    assert derive_confidence(inputs) == 0.60

def test_confidence_corroboration_noisy_or():
    one = corroborate_confidence([{"confidence_score": 0.7}])
    two = corroborate_confidence([{"confidence_score": 0.7}, {"confidence_score": 0.7}])
    assert two > one and two == pytest.approx(0.91, abs=1e-3)

# ── M6: decision intelligence ──

def test_score_contributions_exact_sum():
    for c in data_service.get_contracts():
        s = score_opportunity(c)
        assert abs(sum(s["feature_contributions"].values()) - s["score"]) < 1e-6

def test_score_modeled_label():
    s = score_opportunity(data_service.get_contracts()[0])
    assert s["data_mode"] == "MODELED" and s["calibrated"] is False

def test_expired_deadline_zero_urgency():
    s = score_opportunity({"id": "x", "deadline": "2020-01-01T00:00:00Z",
                           "estimated_value": 100000, "coordinates": [-80.3, 26.0], "category": "Roofing"})
    assert s["components"]["urgency"] == 0.0

def test_scoring_endpoint_ranked():
    r = client.get("/api/scoring/opportunities")
    assert r.status_code == 200
    ranked = r.json()["ranked"]
    scores = [x["score"] for x in ranked]
    assert scores == sorted(scores, reverse=True)
    assert [x["rank"] for x in ranked] == list(range(1, len(ranked) + 1))

# ── M7: spatial intelligence ──

CONE = [[-80.80,24.30],[-80.40,24.90],[-79.90,25.50],[-79.70,26.20],[-79.60,26.90],
        [-80.10,27.20],[-80.50,26.80],[-80.70,26.10],[-80.90,25.30],[-81.10,24.60],[-80.80,24.30]]

def test_true_polygon_intersection():
    hit = polygons_intersect({"geometry_type": "circle", "center": [-80.2, 26.0], "radius_miles": 15}, CONE)
    assert hit["intersects"] is True and hit["overlap_pct"] > 0
    miss = polygons_intersect({"geometry_type": "circle", "center": [-81.78, 24.55], "radius_miles": 5}, CONE)
    assert miss["intersects"] is False and miss["overlap_pct"] == 0.0

def test_h3_index_and_cover():
    cell = h3_index_of([-80.3015, 26.0078])
    assert isinstance(cell, str) and len(cell) == 15
    cells = h3_cells_for_zone({"geometry_type": "circle", "center": [-80.2, 26.0], "radius_miles": 5})
    assert len(cells) > 100  # res-9 cover of a 5-mile circle

def test_spatial_endpoints():
    r = client.get("/api/spatial/watchzones/wz-001/hazard-overlap")
    assert r.status_code == 200
    r2 = client.get("/api/spatial/watchzones/wz-001/h3-cover")
    assert r2.status_code == 200 and r2.json()["cell_count"] > 0

# ── M8: Jayvis Prime interface ──

def test_prime_catalog_has_permissions_and_schemas():
    tools = client.get("/api/prime/tools").json()
    assert len(tools) >= 4
    for t in tools:
        assert t["permissions"] and t["input_schema"] and t["timeout_ms"]

def test_prime_execute_read_tool():
    r = client.post("/api/prime/execute", json={
        "tool": "atlas.procurement_search",
        "input": {"lat": 26.0078, "lon": -80.3015, "radius_miles": 40}})
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok" and body["output"]["count"] >= 3
    assert 0.0 < body["confidence"] <= 1.0

def test_prime_input_validation_rejects_bad_input():
    r = client.post("/api/prime/execute", json={"tool": "atlas.procurement_search", "input": {"lat": 26.0}})
    assert r.status_code == 400 and "validate" in str(r.json()["detail"])

def test_prime_actuate_requires_approval():
    r = client.post("/api/prime/execute", json={
        "tool": "atlas.emit_alert",
        "input": {"title": "T", "severity": "High", "details": "d"}})
    assert r.status_code == 403
    approval_id = r.json()["detail"]["approval_id"]
    # grant, then execute with token
    grant = client.post(f"/api/prime/approvals/{approval_id}/grant").json()
    assert "token" in grant
    r2 = client.post("/api/prime/execute", json={
        "tool": "atlas.emit_alert",
        "input": {"title": "T", "severity": "High", "details": "d"},
        "approval_token": grant["token"]})
    assert r2.status_code == 200 and r2.json()["output"]["alert_id"].startswith("alt-prime-")
    # approval lifecycle recorded as events
    assert any(e["payload"].get("approval_id") == approval_id
               for e in event_store.query(event_type="approval.requested"))
    assert any(e["payload"].get("approval_id") == approval_id
               for e in event_store.query(event_type="approval.granted"))

def test_prime_unknown_tool():
    r = client.post("/api/prime/execute", json={"tool": "atlas.nonexistent", "input": {}})
    assert r.status_code == 400

# ── M3: API contracts ──

def test_openapi_31():
    spec = app.openapi()
    assert spec["openapi"].startswith("3.1")
    # no untyped Dict bodies on mutation endpoints
    watchzone_post = spec["paths"]["/api/watchzones"]["post"]
    schema = watchzone_post["requestBody"]["content"]["application/json"]["schema"]
    assert "$ref" in schema  # references WatchZone model, not free-form dict
