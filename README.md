# Jayvis Atlas — South Florida Operations Intelligence Platform

**Jayvis Atlas** is an actionable geospatial intelligence, public procurement matching, parcel/permit analysis, and contractor command center for South Florida (Miami-Dade, Broward, Palm Beach, and Monroe counties).

---

## ⚡ Key Capabilities

1. **3D / 2.5D Tactical Operations Globe**
   - High-performance MapLibre GL 3D vector map with 3D buildings, dynamic perspective tilt, and dark tactical HUD cartography.
   - Comprehensive layer controls: Weather Storm Cones & Radar, Procurement Bids, Parcels & Municipal Permits, FL511 Road Closures & CCTV, Contractor Jobsites & Field Crews, Geofenced Watch Zones.

2. **Public Procurement Intelligence**
   - Live & modeled tenders from Miami-Dade County, Broward County, City of Pembroke Pines, City of Fort Lauderdale, Palm Beach County, School Boards, Housing Authorities, and SAM.gov.
   - Radius search (e.g. 40 miles from Pembroke Pines), trade breakdown (Roofing, HVAC, Civil, Electrical, Water), set-aside filters, and automated proposal briefs.

3. **Property & Permit Intelligence**
   - Real-time parcel folio lookup (Miami-Dade PAIS, Broward BCPA, Palm Beach PAPA).
   - Building square footage, lot size, market assessment, owner of record, zoning classifications, FEMA flood hazard zones (AE, VE, X), elevation (ft NAVD88), municipal permit histories, and code violations.

4. **Contractor Operations & Dispatch**
   - Real-time jobsite telemetry, assigned field crews, heavy equipment tracking, and storm risk rating (Critical, High, Moderate, Low).
   - Instant weather impact analysis and mandatory dry-in / barge mooring alerts.

5. **Agentic AI Spatial Analyst**
   - Autonomous natural-language query engine with controlled tool execution (`weather_operational_impact_analyzer`, `procurement_geospatial_search`, `property_parcel_permit_inspector`, `traffic_fl511_incident_feed`).
   - Verifiable evidence citations with source agency, timestamp, confidence scores, and LIVE/MODELED data modes.
   - Automatic camera fly-to and feature highlighting on the 3D map.

6. **Geofenced Watch Zones & Real-Time Alerts**
   - Create custom radial or polygon geofences with trigger sensitivity (minimum bid thresholds, storm categories, road closures).
   - Real-time incident feed with one-click map focus and acknowledgment.

7. **Automated Site Brief & Dossier Generator**
   - Instant synthesis of printable Executive Procurement Briefs, Property Dossiers, and Risk Assessments with Markdown copy and PDF export.

---

## 🚀 Quickstart

### 1. Launch All Services (One Command)
```bash
cd jayvis-atlas
./start.sh
```

### 2. Manual Startup

**Backend (FastAPI)**
```bash
cd jayvis-atlas/backend
source .venv/bin/activate
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
API Documentation available at: `http://127.0.0.1:8000/docs`

**Frontend (React 19 + Vite)**
```bash
cd jayvis-atlas/frontend
npm run dev
```
Web Interface available at: `http://localhost:5173`

---

## 🧪 Running Automated Tests

```bash
cd jayvis-atlas/backend
source .venv/bin/activate
PYTHONPATH=. pytest tests/test_api.py
```
