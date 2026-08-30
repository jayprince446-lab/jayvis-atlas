import re
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
from app.services.data_service import data_service
from app.services.geospatial_service import (
    resolve_location_to_coords, haversine_distance_miles, calculate_storm_intersection, KNOWN_LOCATIONS
)

# Domain keyword tables. Generic modifiers like "impact"/"affect" are deliberately
# excluded — they describe INTENT, not DOMAIN, and caused domain misroutes.
DOMAIN_KEYWORDS = {
    "property": ["property", "permit", "parcel", "folio", "brickell", "clematis",
                 "las olas", "violation", "flood zone", "zoning", "owner", "assessed",
                 "appraiser", "square footage", "sqft", "elevation"],
    "traffic": ["traffic", "closure", "road", "i-95", "biscayne", "cctv", "camera",
                "bridge", "commute", "reroute", "re-route", "highway", "lanes",
                "congestion", "detour", "high water"],
    "contracts": ["opportunit", "repair", "bid", "contract", "solicitation",
                  "procurement", "tender", "rfp", "itb", "within", "miles",
                  "set-aside", "set aside", "pipeline"],
    "weather": ["storm", "hurricane", "weather", "rain", "wind", "surge",
                "king tide", "cyclone", "tropical", "tomorrow", "forecast",
                "advisory", "cone", "gale", "flood warning"],
}

# Tie-break order when scores are equal: most specific domain first
TIE_BREAK_ORDER = ["property", "traffic", "contracts", "weather"]

class AIAnalystEngine:
    def route_query(self, query: str) -> str:
        """Score-based domain routing. Returns one of: property, traffic, contracts, weather, overview."""
        q = query.lower().strip()
        scores = {domain: 0 for domain in DOMAIN_KEYWORDS}
        for domain, keywords in DOMAIN_KEYWORDS.items():
            for kw in keywords:
                if kw in q:
                    # longer (more specific) keywords earn more weight
                    scores[domain] += 1 + len(kw) / 20.0
        best = max(TIE_BREAK_ORDER, key=lambda d: (scores[d], -TIE_BREAK_ORDER.index(d)))
        return best if scores[best] > 0 else "overview"

    def process_query(self, query: str, context_filters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        domain = self.route_query(query)
        if domain == "weather":
            return self._tool_analyze_weather_impact(query)
        elif domain == "contracts":
            return self._tool_search_opportunities(query)
        elif domain == "property":
            return self._tool_inspect_property(query)
        elif domain == "traffic":
            return self._tool_traffic_intelligence(query)
        else:
            return self._tool_operations_overview(query)

    def _tool_analyze_weather_impact(self, query: str) -> Dict[str, Any]:
        weather_hazards = data_service.get_weather_hazards()
        jobs = data_service.get_jobs()

        impacted_jobs = calculate_storm_intersection(jobs, weather_hazards)
        citations = [w["evidence"] for w in weather_hazards]

        lines = []
        lines.append("### 🌪️ Weather & Operational Risk Assessment")
        lines.append("")
        lines.append(f"**Target Analysis:** Evaluated **{len(jobs)} active contractor project sites** against {len(weather_hazards)} active NOAA/NWS hazards.")
        lines.append("")

        highlight_ids = {"jobs": [], "weather": [w["id"] for w in weather_hazards]}
        recommended_actions = []

        if impacted_jobs:
            lines.append("#### ⚠️ High-Risk Job Sites Identified:")
            for item in impacted_jobs:
                job_id = item["feature_id"]
                job = data_service.get_job_by_id(job_id)
                if not job:
                    continue
                highlight_ids["jobs"].append(job_id)
                lines.append(f"- **{job['project_name']}** (`{job['city']}`)")
                lines.append(f"  - **Assigned Crew:** {job['assigned_crew_name']}")
                lines.append(f"  - **Risk Rating:** `{job['weather_risk_level'].upper()}` — {job.get('weather_impact_summary')}")
                lines.append(f"  - **Equipment on Deck:** {', '.join(job.get('equipment_on_site', []))}")
                lines.append(f"  - **Storm Proximity:** `{item['distance_miles']} mi` from hazard center | In cone: `{'YES' if item['is_in_polygon'] else 'NO'}`")

            # Recommended actions derived from the ACTUAL impacted jobs (not hardcoded)
            lines.append("")
            lines.append("#### 📋 Recommended Immediate Actions:")
            for i, item in enumerate(impacted_jobs, start=1):
                job = data_service.get_job_by_id(item["feature_id"])
                if not job:
                    continue
                if job.get("weather_risk_level", "").lower() in ("critical", "high"):
                    lines.append(f"{i}. **{job['assigned_crew_name']}** ({job['project_name']}): execute severe-weather protocol — {job.get('weather_impact_summary', 'secure site')}")
                else:
                    lines.append(f"{i}. **{job['assigned_crew_name']}** ({job['project_name']}): monitor conditions and pre-stage access contingencies.")
            recommended_actions = [
                f"Issue Weather Hold Alert to {data_service.get_job_by_id(impacted_jobs[0]['feature_id'])['assigned_crew_name']}",
                "Generate Storm Exposure Brief PDF",
                "View Traffic Closures along Evacuation Corridors"
            ]
        else:
            lines.append("No active job sites are currently inside direct severe impact zones.")
            recommended_actions = [
                "Generate Storm Exposure Brief PDF",
                "View Traffic Closures along Evacuation Corridors"
            ]

        focus = {"center": [-80.25, 25.85], "zoom": 10}

        return {
            "response_markdown": "\n".join(lines),
            "tool_invoked": "weather_operational_impact_analyzer",
            "spatial_focus": focus,
            "highlight_ids": highlight_ids,
            "citations": citations,
            "suggested_actions": recommended_actions
        }

    def _tool_search_opportunities(self, query: str) -> Dict[str, Any]:
        # Detect radius — handles "40 miles", "40mi", "40-mile radius", "40 mile"
        radius_match = re.search(r"(\d+)\s*[- ]?\s*(?:miles?|mi)\b", query.lower())
        radius = float(radius_match.group(1)) if radius_match else 40.0

        center = [-80.3015, 26.0078]  # Default Pembroke Pines
        center_name = "Pembroke Pines"
        for loc_name, coords in KNOWN_LOCATIONS.items():
            if loc_name in query.lower():
                center = coords
                center_name = loc_name.title()
                break

        # Trade filter — only terms that actually appear in category strings
        trade = None
        for t in ["roofing", "hvac", "civil", "electrical", "water", "mechanical"]:
            if t in query.lower():
                trade = t
                break

        matches = data_service.search_contracts_nearby(center, radius, category=trade)
        citations = [m["evidence"] for m in matches[:4] if "evidence" in m]

        lines = []
        lines.append("### 📋 Government Contracting Intelligence")
        lines.append(f"Found **{len(matches)} public solicitations** within **{int(radius)} miles** of **{center_name}**.")
        lines.append("")

        if not matches:
            lines.append("> ⚠️ **No solicitations matched this search.** Try widening the radius, removing the trade filter, or choosing another reference city.")
            lines.append("")
            return {
                "response_markdown": "\n".join(lines),
                "tool_invoked": "procurement_geospatial_search",
                "spatial_focus": {"center": center, "zoom": 10.5},
                "highlight_ids": {"contracts": []},
                "citations": [],
                "suggested_actions": [
                    f"Retry with {int(radius * 2)}-Mile Radius",
                    "Scan All Trade Categories",
                    "Create Auto Watch Zone for Future Matches"
                ]
            }

        total_pipeline_val = sum(m.get("estimated_value", 0) for m in matches)
        lines.append(f"> **Total Pipeline Value:** ${total_pipeline_val:,.0f} | **Active Agencies:** {len(set(m['agency'] for m in matches))}")
        lines.append("")

        highlight_ids = {"contracts": [m["id"] for m in matches]}

        for c in matches:
            lines.append(f"#### 🏷️ [{c['solicitation_number']}] {c['title']}")
            lines.append(f"- **Agency / Jurisdiction:** {c['agency']} ({c['jurisdiction']})")
            lines.append(f"- **Est. Value:** `{c['estimated_value_formatted']}` | **Trade:** `{c['category']}` | **Set-Aside:** `{c['set_aside']}`")
            lines.append(f"- **Distance:** `{c['distance_miles']} miles` from {center_name}")
            lines.append(f"- **Submission Deadline:** `{c['deadline'][:10]}`")
            lines.append(f"- **Scope Summary:** {c['description']}")
            lines.append("")

        # Strategic insights generated ONLY from contracts actually in the result set
        insights = []
        for c in matches:
            if c.get("set_aside") and c["set_aside"] not in ("None", None):
                insights.append(f"- **{c['title']}** ({c['solicitation_number']}) carries a `{c['set_aside']}` set-aside — teaming or certification alignment improves scoring.")
        high_val = [c for c in matches if c.get("estimated_value", 0) >= 1000000]
        if high_val:
            insights.append(f"- **{len(high_val)} seven-figure opportunity(ies)** in result set — expect higher pre-qualification and bonding requirements.")
        if insights:
            lines.append("#### 💡 Strategic Bidding Insights:")
            lines.extend(insights[:4])
            lines.append("")

        return {
            "response_markdown": "\n".join(lines),
            "tool_invoked": "procurement_geospatial_search",
            "spatial_focus": {"center": center, "zoom": 10.5},
            "highlight_ids": highlight_ids,
            "citations": citations,
            "suggested_actions": [
                "Download Bid Packet for Top Match",
                f"Create {int(radius)}-Mile Auto Watch Zone",
                "Generate Competitor & Scope Brief"
            ]
        }

    def _tool_inspect_property(self, query: str) -> Dict[str, Any]:
        properties = data_service.get_properties()

        # Match on meaningful address tokens (stripped of punctuation); ignore street suffixes
        STOP_TOKENS = {"ave", "avenue", "st", "street", "blvd", "dr", "drive", "fl", "rd", "road", "e", "w", "n", "s"}
        target = None
        best_score = 0
        for p in properties:
            tokens = [t.strip(",.") for t in p["address"].lower().split()]
            tokens = [t for t in tokens if t and t not in STOP_TOKENS]
            score = sum(1 for t in tokens if t in query.lower())
            # parcel id and city are also strong identifiers
            if p.get("parcel_id", "").lower() in query.lower():
                score += 3
            if score > best_score:
                best_score = score
                target = p

        if target is None or best_score == 0:
            # Honest fallback: no confident match — do NOT silently default to a random property
            lines = []
            lines.append("### 🏢 Property & Parcel Intelligence")
            lines.append("")
            lines.append("> ⚠️ **No property in the current dataset confidently matches your query.**")
            lines.append("")
            lines.append("Parcels currently indexed:")
            for p in properties:
                lines.append(f"- **{p['address']}** — Folio `{p['parcel_id']}` ({p['city']}, {p['county']})")
            return {
                "response_markdown": "\n".join(lines),
                "tool_invoked": "property_parcel_permit_inspector",
                "spatial_focus": {"center": [-80.20, 26.00], "zoom": 10},
                "highlight_ids": {"properties": []},
                "citations": [],
                "suggested_actions": [
                    "Search by Full Street Address",
                    "Search by Parcel Folio Number",
                    "Browse All Indexed Parcels"
                ]
            }

        citations = [target["evidence"]]

        lines = []
        lines.append(f"### 🏢 Property & Parcel Intelligence: {target['address']}")
        lines.append("")
        lines.append(f"- **Parcel ID (Folio):** `{target['parcel_id']}`")
        lines.append(f"- **Owner of Record:** **{target['owner_name']}**")
        lines.append(f"- **Assessed Market Value:** ${target['market_value']:,.0f} (Building: {target['building_sqft']:,} sqft | Lot: {target['lot_sqft']:,} sqft)")
        lines.append(f"- **Zoning:** `{target['zoning']}` — {target['zoning_description']}")
        lines.append(f"- **FEMA Flood Zone:** `{target['fema_flood_zone']}` (Ground Elev: {target['elevation_ft']} ft NAVD88)")
        lines.append("")

        lines.append("#### 📜 Historical Permits & Contractor Activity:")
        if target.get("permits"):
            for pmt in target["permits"]:
                lines.append(f"- **Permit #{pmt['permit_number']}** ({pmt['issue_date']}): `{pmt['type']}` — ${pmt['job_cost']:,.0f} [{pmt['status']}]")
                lines.append(f"  *Contractor:* {pmt['contractor_name'] or 'N/A'} — *Scope:* {pmt['description']}")
        else:
            lines.append("No recent municipal building permits recorded.")
        lines.append("")

        if target.get("violations"):
            lines.append("#### ⚠️ Code Violations:")
            for v in target["violations"]:
                lines.append(f"- Case `{v['case_number']}` ({v['date_opened']}): {v['violation_type']} [{v['status']}]")
        else:
            lines.append("✅ **Clean Title / No Open Code Violations**")

        return {
            "response_markdown": "\n".join(lines),
            "tool_invoked": "property_parcel_permit_inspector",
            "spatial_focus": {"center": target["coordinates"], "zoom": 15},
            "highlight_ids": {"properties": [target["id"]]},
            "citations": citations,
            "suggested_actions": [
                "Export Full Property Site Dossier",
                "Check Active Flood Surge at Property",
                "Find Nearby Public Solicitations"
            ]
        }

    def _tool_traffic_intelligence(self, query: str) -> Dict[str, Any]:
        traffic = data_service.get_traffic_incidents()
        citations = [t["evidence"] for t in traffic]

        lines = []
        lines.append("### 🚦 Real-Time Traffic & Logistics Feeds (FDOT / FL511)")
        lines.append(f"Monitoring **{len(traffic)} major disruptions** across South Florida transport arteries:")
        lines.append("")

        for tr in traffic:
            lines.append(f"#### ⚠️ {tr['highway']} — {tr['location_description']}")
            lines.append(f"- **Severity:** `{tr['severity']}` | **Status:** {tr['lanes_blocked']}")
            lines.append(f"- **Estimated Clearance:** `{tr['estimated_clear_time'][11:16]} UTC`")
            if tr.get("camera_nearby"):
                lines.append(f"- **Live Camera Feed:** Connected (`{tr['camera_nearby']['name']}`)")
            lines.append("")

        # Dispatch impact derived from actual incidents, not hardcoded
        lines.append("#### 🚚 Dispatch Impact:")
        for tr in traffic:
            if tr.get("severity") in ("Critical", "Major"):
                lines.append(f"- **{tr['highway']}**: {tr['lanes_blocked']} — plan alternate routing until {tr['estimated_clear_time'][11:16]} UTC.")

        return {
            "response_markdown": "\n".join(lines),
            "tool_invoked": "traffic_fl511_incident_feed",
            "spatial_focus": {"center": [-80.20, 25.95], "zoom": 11},
            "highlight_ids": {"traffic": [t["id"] for t in traffic]},
            "citations": citations,
            "suggested_actions": [
                "Notify Field Drivers of Closures",
                "View Live Traffic CCTV Feeds",
                "Recalculate Crew ETAs"
            ]
        }

    def _tool_operations_overview(self, query: str) -> Dict[str, Any]:
        contracts = data_service.get_contracts()
        jobs = data_service.get_jobs()
        weather = data_service.get_weather_hazards()
        alerts = data_service.get_alerts()

        lines = []
        lines.append("### 🌐 Jayvis Atlas Operations Command Center")
        lines.append(f"**Live Status:** Tracking **{len(contracts)} public opportunities**, **{len(jobs)} active jobsites**, **{len(weather)} severe weather hazards**, and **{len(alerts)} real-time watch zone alerts**.")
        lines.append("")
        lines.append("#### ⚡ Quick Commands You Can Run:")
        lines.append("- *\"What government repair opportunities are within 40 miles of Pembroke Pines?\"*")
        lines.append("- *\"Which active jobs may be affected by tomorrow's storms?\"*")
        lines.append("- *\"Inspect parcel records for 1200 Brickell Ave\"*")
        lines.append("- *\"Show current road closures and traffic camera feeds on I-95\"*")

        return {
            "response_markdown": "\n".join(lines),
            "tool_invoked": "operations_general_overview",
            "spatial_focus": {"center": [-80.20, 26.00], "zoom": 10},
            "highlight_ids": {},
            "citations": [contracts[0]["evidence"], weather[0]["evidence"]] if contracts and weather else [],
            "suggested_actions": [
                "Scan 40-Mile Procurement Opportunities",
                "Check Weather Exposure for Active Crews",
                "Manage Geofenced Watch Zones"
            ]
        }

ai_analyst = AIAnalystEngine()
