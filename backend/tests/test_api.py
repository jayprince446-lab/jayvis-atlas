import json
import os
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.data_service import data_service, DATA_DIR
from app.services.geospatial_service import (
    haversine_distance_miles, is_point_in_polygon, is_point_in_radius,
    distance_to_track_miles
)

client = TestClient(app)

# ---------- Existing smoke coverage ----------

def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["system"] == "Jayvis Atlas Operations Intelligence Platform"

def test_contracts_list():
    response = client.get("/api/contracts")
    assert response.status_code == 200
    contracts = response.json()
    assert len(contracts) >= 5
    assert any("Pembroke Pines" in c["title"] for c in contracts)

def test_contracts_nearby():
    response = client.get("/api/contracts/nearby?lat=26.0078&lon=-80.3015&radius_miles=40")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 3
    # distance_miles must be populated and sorted ascending
    dists = [c["distance_miles"] for c in data]
    assert all(d is not None for d in dists)
    assert dists == sorted(dists)

def test_property_search():
    response = client.get("/api/properties?query=Brickell")
    assert response.status_code == 200
    props = response.json()
    assert len(props) >= 1
    assert "Brickell" in props[0]["address"]

def test_weather_and_traffic():
    res_w = client.get("/api/weather")
    assert res_w.status_code == 200
    assert len(res_w.json()) >= 1
    res_t = client.get("/api/traffic")
    assert res_t.status_code == 200
    assert len(res_t.json()) >= 1

def test_report_generation():
    response = client.get("/api/reports/contract/cnt-001")
    assert response.status_code == 200
    assert "EXECUTIVE PROCUREMENT BRIEF" in response.json()["content_markdown"]

# ---------- Geospatial math unit tests ----------

def test_haversine_known_distance():
    # Miami -> Fort Lauderdale is ~25 miles
    d = haversine_distance_miles([-80.1918, 25.7617], [-80.1384, 26.1194])
    assert 23.0 <= d <= 27.0

def test_haversine_zero_distance():
    assert haversine_distance_miles([-80.2, 26.0], [-80.2, 26.0]) == pytest.approx(0.0, abs=1e-6)

def test_point_in_polygon():
    square = [[-81.0, 25.0], [-80.0, 25.0], [-80.0, 27.0], [-81.0, 27.0], [-81.0, 25.0]]
    assert is_point_in_polygon([-80.5, 26.0], square) is True
    assert is_point_in_polygon([-79.0, 26.0], square) is False

def test_point_in_radius():
    assert is_point_in_radius([-80.20, 26.00], [-80.20, 26.00], 1.0) is True
    assert is_point_in_radius([-81.78, 24.55], [-80.20, 26.00], 10.0) is False  # Key West vs SFL

def test_track_distance_uses_forecast_points():
    track = [{"time": "T+0", "lon": -80.40, "lat": 26.15, "cat": "Cat 1", "wind_mph": 80}]
    d = distance_to_track_miles([-80.3065, 26.0065], track)
    assert d < 12.0  # job-101 is ~8 mi from that track point

# ---------- AI Analyst: strong assertions ----------

def test_ai_analyst_query():
    payload = {"query": "What government repair opportunities are within 40 miles of Pembroke Pines?"}
    res_data = client.post("/api/analyst/query", json=payload).json()
    assert res_data["tool_invoked"] == "procurement_geospatial_search"
    assert "Government Contracting Intelligence" in res_data["response_markdown"]
    # Must actually return matches, not just a header (regression: 'repair' trade-filter bug)
    assert len(res_data["highlight_ids"]["contracts"]) >= 3
    assert "RFP-" in res_data["response_markdown"] or "ITB-" in res_data["response_markdown"]
    assert len(res_data["citations"]) > 0

def test_ai_analyst_weather_risk():
    payload = {"query": "Which active jobs may be affected by tomorrow's storms?"}
    res_data = client.post("/api/analyst/query", json=payload).json()
    assert res_data["tool_invoked"] == "weather_operational_impact_analyzer"
    assert "Weather & Operational Risk Assessment" in res_data["response_markdown"]
    assert len(res_data["highlight_ids"]["jobs"]) >= 1

# Routing regression table — queries that previously misrouted to WEATHER
@pytest.mark.parametrize("query,expected_tool", [
    ("What is the traffic impact of the I-95 closure?", "traffic_fl511_incident_feed"),
    ("Tell me about the assessed value impact of the AE flood zone", "property_parcel_permit_inspector"),
    ("Show current road closures and traffic camera feeds on I-95", "traffic_fl511_incident_feed"),
    ("Inspect parcel records for 1200 Brickell Ave", "property_parcel_permit_inspector"),
    ("Show me roofing bids near Miami", "procurement_geospatial_search"),
    ("How will rain affect my crews?", "weather_operational_impact_analyzer"),
])
def test_analyst_routing(query, expected_tool):
    res_data = client.post("/api/analyst/query", json={"query": query}).json()
    assert res_data["tool_invoked"] == expected_tool

def test_analyst_radius_regex_hyphenated():
    # "25-mile radius" must parse 25, not silently fall back to the 40-mile default
    res_data = client.post("/api/analyst/query", json={"query": "contracts within a 25-mile radius of Miami"}).json()
    assert "**25 miles**" in res_data["response_markdown"]

def test_analyst_property_no_match_is_honest():
    res_data = client.post("/api/analyst/query", json={"query": "Inspect parcel records for 999 Nonexistent Plaza"}).json()
    assert res_data["tool_invoked"] == "property_parcel_permit_inspector"
    assert "No property in the current dataset confidently matches" in res_data["response_markdown"]
    assert res_data["highlight_ids"]["properties"] == []

# ---------- Watch zones: validation, evaluation, persistence ----------

def _cleanup_zone(zone_id):
    """Remove a test-created zone and its alerts from memory and disk."""
    data_service.watchzones = [w for w in data_service.watchzones if w.get("id") != zone_id]
    data_service.alerts = [a for a in data_service.alerts if a.get("watch_zone_id") != zone_id]
    data_service._save_watchzones()

def test_create_watchzone_full_evaluation_and_persistence():
    zone_id = "wz-pytest-001"
    _cleanup_zone(zone_id)  # idempotency across repeated runs
    payload = {
        "id": zone_id,
        "name": "Pytest Miami Zone",
        "description": "Test zone around Miami",
        "geometry_type": "circle",
        "center": [-80.19, 25.77],
        "radius_miles": 10.0,
        "polygon_coordinates": None,
        "trigger_rules": {
            "min_contract_value": 100000,
            "track_solicitations": True,
            "track_weather_hazards": True,
            "track_road_closures": True,
            "track_permits": True,
            "category_filters": []
        },
        "created_at": "2026-08-31T00:00:00Z",
        "active": True,
        "total_alerts": 0
    }
    try:
        res = client.post("/api/watchzones", json=payload)
        assert res.status_code == 201
        zone_alerts = [a for a in data_service.alerts if a["watch_zone_id"] == zone_id]
        categories = {a["category"] for a in zone_alerts}
        # All four trigger branches must fire for this zone (PortMiami contract,
        # flood/hurricane hazards, Biscayne high-water, Brickell permits)
        assert "Procurement" in categories
        assert "Weather" in categories
        assert "Traffic" in categories
        assert "Permits" in categories
        # Persistence: watchzones.json on disk must contain the zone
        with open(os.path.join(DATA_DIR, "watchzones.json")) as f:
            saved = json.load(f)
        assert any(w["id"] == zone_id for w in saved["watchzones"])
        # Idempotent re-evaluation: no duplicate alerts
        count_before = len(data_service.alerts)
        data_service.evaluate_watchzone(payload)
        assert len(data_service.alerts) == count_before
    finally:
        _cleanup_zone(zone_id)

def test_create_watchzone_invalid_payload_rejected():
    res = client.post("/api/watchzones", json={"name": "missing required fields"})
    assert res.status_code == 422

def test_dismiss_alert_persists():
    alerts = client.get("/api/alerts").json()
    assert len(alerts) >= 1
    target = alerts[0]
    res = client.post(f"/api/alerts/{target['id']}/dismiss")
    assert res.status_code == 200
    assert target["id"] not in [a["id"] for a in client.get("/api/alerts").json()]
    # restore state for other tests
    for a in data_service.alerts:
        if a["id"] == target["id"]:
            a["dismissed"] = False
    data_service._save_watchzones()

# ---------- Error paths ----------

def test_contract_404():
    assert client.get("/api/contracts/cnt-does-not-exist").status_code == 404

def test_property_404():
    assert client.get("/api/properties/prop-nope").status_code == 404

def test_report_404():
    assert client.get("/api/reports/contract/cnt-nope").status_code == 404

def test_dismiss_missing_alert_404():
    assert client.post("/api/alerts/alt-nope/dismiss").status_code == 404

def test_nearby_radius_validation():
    assert client.get("/api/contracts/nearby?lat=26.0&lon=-80.3&radius_miles=-5").status_code == 422
