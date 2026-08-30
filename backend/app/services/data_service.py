import json
import os
import uuid
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from app.services.event_store import event_store
from app.models.schemas import (
    ContractOpportunity, PropertyRecord, WeatherHazard,
    TrafficIncident, JobSite, FieldCrew, WatchZone, AlertEvent
)
from app.services.geospatial_service import (
    haversine_distance_miles, is_point_in_radius, is_point_in_polygon
)

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")

class DataService:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DataService, cls).__new__(cls)
            cls._instance.load_all()
        return cls._instance

    def load_all(self):
        with open(os.path.join(DATA_DIR, "contracts.json"), "r") as f:
            self.contracts: List[Dict[str, Any]] = json.load(f)
        with open(os.path.join(DATA_DIR, "properties.json"), "r") as f:
            self.properties: List[Dict[str, Any]] = json.load(f)
        with open(os.path.join(DATA_DIR, "weather.json"), "r") as f:
            self.weather: List[Dict[str, Any]] = json.load(f)
        with open(os.path.join(DATA_DIR, "traffic.json"), "r") as f:
            self.traffic: List[Dict[str, Any]] = json.load(f)

        with open(os.path.join(DATA_DIR, "jobs.json"), "r") as f:
            jobs_data = json.load(f)
            self.jobs: List[Dict[str, Any]] = jobs_data.get("jobs", [])
            self.crews: List[Dict[str, Any]] = jobs_data.get("crews", [])

        with open(os.path.join(DATA_DIR, "watchzones.json"), "r") as f:
            wz_data = json.load(f)
            self.watchzones: List[Dict[str, Any]] = wz_data.get("watchzones", [])
            self.alerts: List[Dict[str, Any]] = wz_data.get("alerts", [])

    # PERSISTENCE
    def _save_watchzones(self):
        """Persist watch zones and alerts back to disk so mutations survive restarts.
        Transient runtime fields (prefixed _) are stripped before writing."""
        clean_zones = [{k: v for k, v in w.items() if not k.startswith("_")} for w in self.watchzones]
        with open(os.path.join(DATA_DIR, "watchzones.json"), "w") as f:
            json.dump({"watchzones": clean_zones, "alerts": self.alerts}, f, indent=2)

    # CONTRACTS
    def get_contracts(self, category: Optional[str] = None, min_val: Optional[float] = None, jurisdiction: Optional[str] = None) -> List[Dict[str, Any]]:
        results = self.contracts
        if category and category.lower() != "all":
            results = [c for c in results if category.lower() in c.get("category", "").lower()]
        if min_val is not None:
            results = [c for c in results if c.get("estimated_value", 0) >= min_val]
        if jurisdiction and jurisdiction.lower() != "all":
            results = [c for c in results if jurisdiction.lower() in c.get("jurisdiction", "").lower() or jurisdiction.lower() in c.get("county", "").lower()]
        return results

    def get_contract_by_id(self, contract_id: str) -> Optional[Dict[str, Any]]:
        for c in self.contracts:
            if c.get("id") == contract_id:
                return c
        return None

    def search_contracts_nearby(self, center_coord: List[float], radius_miles: float, category: Optional[str] = None) -> List[Dict[str, Any]]:
        matched = []
        for c in self.contracts:
            coord = c.get("coordinates")
            if not coord:
                continue
            dist = haversine_distance_miles(coord, center_coord)
            if dist <= radius_miles:
                if category and category.lower() != "all" and category.lower() not in c.get("category", "").lower():
                    continue
                item = dict(c)
                item["distance_miles"] = round(dist, 1)
                matched.append(item)
        matched.sort(key=lambda x: x["distance_miles"])
        return matched

    # PROPERTIES
    def get_properties(self) -> List[Dict[str, Any]]:
        return self.properties

    def search_property(self, query: str) -> List[Dict[str, Any]]:
        q = query.lower().strip()
        matches = []
        for p in self.properties:
            if (q in p.get("address", "").lower() or
                q in p.get("parcel_id", "").lower() or
                q in p.get("owner_name", "").lower() or
                q in p.get("city", "").lower()):
                matches.append(p)
        return matches

    def get_property_by_id(self, prop_id: str) -> Optional[Dict[str, Any]]:
        for p in self.properties:
            if p.get("id") == prop_id or p.get("parcel_id") == prop_id:
                return p
        return None

    # WEATHER & HAZARDS
    def get_weather_hazards(self) -> List[Dict[str, Any]]:
        return self.weather

    # TRAFFIC & CAMERAS
    def get_traffic_incidents(self) -> List[Dict[str, Any]]:
        return self.traffic

    # JOBS & CREWS
    def get_jobs(self) -> List[Dict[str, Any]]:
        return self.jobs

    def get_crews(self) -> List[Dict[str, Any]]:
        return self.crews

    def get_job_by_id(self, job_id: str) -> Optional[Dict[str, Any]]:
        for j in self.jobs:
            if j.get("id") == job_id:
                return j
        return None

    # WATCH ZONES & ALERTS
    def get_watchzones(self) -> List[Dict[str, Any]]:
        return self.watchzones

    def get_alerts(self, active_only: bool = True) -> List[Dict[str, Any]]:
        if active_only:
            return [a for a in self.alerts if not a.get("dismissed", False)]
        return self.alerts

    def add_watchzone(self, wz_dict: Dict[str, Any]) -> Dict[str, Any]:
        self.watchzones.append(wz_dict)
        wz_event = event_store.emit(
            "watchzone.created",
            payload={"name": wz_dict.get("name"), "geometry_type": wz_dict.get("geometry_type"),
                     "radius_miles": wz_dict.get("radius_miles")},
            entity_refs=[{"entity_type": "watchzone", "entity_id": wz_dict.get("id", "")}],
            actor="user",
        )
        wz_dict["_created_event_id"] = wz_event["event_id"]
        self.evaluate_watchzone(wz_dict)
        self._save_watchzones()
        return wz_dict

    def dismiss_alert(self, alert_id: str) -> bool:
        for a in self.alerts:
            if a.get("id") == alert_id:
                a["dismissed"] = True
                event_store.emit(
                    "alert.dismissed",
                    payload={"alert_id": alert_id, "title": a.get("title")},
                    entity_refs=[{"entity_type": "alert", "entity_id": alert_id}],
                    actor="user",
                )
                self._save_watchzones()
                return True
        return False

    # WATCH ZONE EVALUATION ENGINE
    def _point_in_zone(self, coord: Optional[List[float]], wz: Dict[str, Any]) -> bool:
        """True if [lon, lat] falls inside the watch zone (circle or polygon geometry)."""
        if not coord:
            return False
        if wz.get("geometry_type") == "polygon" and wz.get("polygon_coordinates"):
            return is_point_in_polygon(coord, wz["polygon_coordinates"])
        center = wz.get("center")
        if center:
            return is_point_in_radius(coord, center, wz.get("radius_miles", 10))
        return False

    def _alert_exists(self, wz_id: str, entity_id: Optional[str]) -> bool:
        return any(
            a.get("entity_id") == entity_id and a.get("watch_zone_id") == wz_id
            for a in self.alerts
        )

    def _emit_alert(self, wz: Dict[str, Any], title: str, category: str, severity: str,
                    coordinates: List[float], details: str,
                    entity_id: Optional[str], entity_type: Optional[str]):
        if self._alert_exists(wz.get("id"), entity_id):
            return
        alert_id = f"alt-auto-{uuid.uuid4().hex[:8]}"
        self.alerts.insert(0, {
            "id": alert_id,
            "watch_zone_id": wz.get("id"),
            "watch_zone_name": wz.get("name"),
            "title": title,
            "category": category,
            "severity": severity,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "coordinates": coordinates,
            "details": details,
            "entity_id": entity_id,
            "entity_type": entity_type,
            "dismissed": False
        })
        wz["total_alerts"] = wz.get("total_alerts", 0) + 1
        edges = []
        if wz.get("_created_event_id"):
            edges.append({"edge_type": "caused_by", "target_event_id": wz["_created_event_id"]})
        event_store.emit(
            "alert.generated",
            payload={"alert_id": alert_id, "category": category, "severity": severity, "title": title},
            entity_refs=[{"entity_type": entity_type or "unknown", "entity_id": entity_id or ""}],
            edges=edges,
            actor="atlas",
        )

    def evaluate_watchzone(self, wz: Dict[str, Any]):
        """Evaluate a watch zone against contracts, weather, traffic, and permits; generate alerts."""
        rules = wz.get("trigger_rules", {})
        min_val = rules.get("min_contract_value", 0)
        category_filters = [cf.lower() for cf in rules.get("category_filters", [])]

        # 1. PROCUREMENT: contracts inside zone meeting value threshold and category filters
        if rules.get("track_solicitations"):
            for c in self.contracts:
                if not self._point_in_zone(c.get("coordinates"), wz):
                    continue
                if c.get("estimated_value", 0) < min_val:
                    continue
                if category_filters and not any(cf in c.get("category", "").lower() for cf in category_filters):
                    continue
                self._emit_alert(
                    wz,
                    title=f"WatchZone Match: {c.get('title')} ({c.get('estimated_value_formatted')})",
                    category="Procurement",
                    severity="High" if c.get("estimated_value", 0) >= 500000 else "Medium",
                    coordinates=c.get("coordinates"),
                    details=f"Located in {c.get('city')}. Trade: {c.get('category')}. Deadline: {str(c.get('deadline'))[:10]}.",
                    entity_id=c.get("id"),
                    entity_type="contract"
                )

        # 2. WEATHER: hazard polygons that intersect the zone (zone center in cone, or zone overlaps polygon)
        if rules.get("track_weather_hazards"):
            for w in self.weather:
                hit = False
                poly = w.get("polygon_coordinates")
                center = wz.get("center")
                if poly:
                    # zone center inside hazard polygon, or any polygon vertex inside zone
                    if center and is_point_in_polygon(center, poly):
                        hit = True
                    elif any(self._point_in_zone(v, wz) for v in poly):
                        hit = True
                elif w.get("center_coordinates"):
                    hit = self._point_in_zone(w["center_coordinates"], wz)
                if hit:
                    self._emit_alert(
                        wz,
                        title=f"Severe Weather in Zone: {w.get('name')}",
                        category="Weather",
                        severity="High" if w.get("severity") in ("Extreme", "Severe") else "Medium",
                        coordinates=w.get("center_coordinates") or (poly[0] if poly else center),
                        details=str(w.get("advisory_headline", ""))[:200],
                        entity_id=w.get("id"),
                        entity_type="weather"
                    )

        # 3. TRAFFIC: road closures / high-water incidents inside zone
        if rules.get("track_road_closures"):
            for t in self.traffic:
                if self._point_in_zone(t.get("coordinates"), wz):
                    self._emit_alert(
                        wz,
                        title=f"Traffic Disruption: {t.get('highway')} — {t.get('location_description')}",
                        category="Traffic",
                        severity="High" if t.get("severity") == "Critical" else "Medium",
                        coordinates=t.get("coordinates"),
                        details=f"{t.get('lanes_blocked')}. Est. clear: {str(t.get('estimated_clear_time'))[11:16]} UTC.",
                        entity_id=t.get("id"),
                        entity_type="traffic"
                    )

        # 4. PERMITS: properties with recent permits inside zone
        if rules.get("track_permits"):
            for p in self.properties:
                if not self._point_in_zone(p.get("coordinates"), wz):
                    continue
                for pmt in p.get("permits", []):
                    self._emit_alert(
                        wz,
                        title=f"Permit Activity: {pmt.get('type')} at {p.get('address')}",
                        category="Permits",
                        severity="Info",
                        coordinates=p.get("coordinates"),
                        details=f"Permit #{pmt.get('permit_number')} ({pmt.get('status')}) — ${pmt.get('job_cost', 0):,.0f} by {pmt.get('contractor_name') or 'N/A'}.",
                        entity_id=pmt.get("permit_number"),
                        entity_type="permit"
                    )

data_service = DataService()
