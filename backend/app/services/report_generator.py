from typing import Dict, Any
from datetime import datetime, timezone
from app.services.data_service import data_service

def generate_contract_site_brief(contract_id: str) -> Dict[str, Any]:
    c = data_service.get_contract_by_id(contract_id)
    if not c:
        return {"error": "Contract not found"}

    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    report_md = f"""# JAYVIS ATLAS — EXECUTIVE PROCUREMENT BRIEF
**Generated:** {now_str} | **Classification:** Commercial Contractor Intelligence

---

## 1. SOLICITATION SUMMARY
- **Project Title:** {c['title']}
- **Solicitation ID:** `{c['solicitation_number']}`
- **Issuing Agency:** {c['agency']} ({c['jurisdiction']})
- **Trade Category:** {c['category']}
- **Estimated Budget:** {c['estimated_value_formatted']}
- **Small Business Set-Aside:** {c['set_aside']}
- **Submission Deadline:** {c['deadline']}
- **Project Location:** {c['address']}

---

## 2. SCOPE OF WORK & TECHNICAL SPECIFICATIONS
{c['description']}

---

## 3. GEOSPATIAL & SITE RISK FACTORS
- **Site Coordinates:** `{c['coordinates'][1]:.4f}° N, {c['coordinates'][0]:.4f}° W`
- **Regional Logistics (general guidance):** South Florida sites are typically served by major arterial corridors (I-95 / FL-826 / US-1); verify site-specific haul routes before bidding.
- **Environmental Hazard Exposure (regional context):** South Florida coastal construction generally falls within hurricane wind-borne debris zones requiring 170+ mph envelope standards; confirm the site's exact Risk Category and wind-speed requirement per Florida Building Code.

---

## 4. STRATEGIC BID RECOMMENDATION
1. **Pre-Bid Meeting:** Verify mandatory attendance requirements.
2. **Subcontractor Teaming:** Leverage SBE/CDBE certified partners to maximize scoring.
3. **Materials Lead Time:** Secure distributor pricing commitments for roofing membranes and long-lead chillers early.

---

## 5. SOURCE & AUDIT VERIFICATION
- **Source Name:** {c['evidence']['source_name']}
- **Source URL:** {c['evidence']['source_url'] or c.get('solicitation_url', 'N/A')}
- **Data Integrity:** Mode: `{c['evidence']['data_mode']}` | Confidence: `{c['evidence']['confidence_score'] * 100:.0f}%`
- **Retrieval Timestamp:** {c['evidence']['retrieval_timestamp']}
"""
    return {
        "title": f"Procurement Brief: {c['solicitation_number']}",
        "generated_at": now_str,
        "content_markdown": report_md,
        "contract": c
    }

def generate_property_dossier(prop_id: str) -> Dict[str, Any]:
    p = data_service.get_property_by_id(prop_id)
    if not p:
        return {"error": "Property not found"}

    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    permits_summary = ""
    if p.get("permits"):
        for pmt in p["permits"]:
            permits_summary += f"- **{pmt['issue_date']} [{pmt['type']}]:** ${pmt['job_cost']:,.0f} by `{pmt.get('contractor_name', 'N/A')}` — *Status:* {pmt['status']}\n"
    else:
        permits_summary = "No recent municipal building permits recorded on file.\n"

    report_md = f"""# JAYVIS ATLAS — PROPERTY & PERMIT INTELLIGENCE DOSSIER
**Generated:** {now_str} | **County:** {p['county']}

---

## 1. PARCEL & OWNERSHIP PROFILE
- **Physical Address:** {p['address']}
- **Parcel Identification Number (Folio):** `{p['parcel_id']}`
- **Owner of Record:** {p['owner_name']}
- **Mailing Address:** {p.get('owner_mailing_address', 'N/A')}
- **Assessed Market Value:** ${p['market_value']:,.0f}
- **Gross Building Area:** {p['building_sqft']:,} sqft | **Lot Size:** {p['lot_sqft']:,} sqft
- **Year Built:** {p['year_built']}

---

## 2. ZONING & FLOOD HAZARD METRICS
- **Zoning Classification:** `{p['zoning']}` ({p['zoning_description']})
- **FEMA Flood Hazard Zone:** `{p['fema_flood_zone']}`
- **Ground Elevation:** `{p['elevation_ft']} ft NAVD88`

---

## 3. MUNICIPAL PERMIT HISTORY
{permits_summary}

---

## 4. VERIFICATION CITATION
- **Data Source:** {p['evidence']['source_name']}
- **Official Appraiser Portal:** {p['evidence']['source_url']}
- **Confidence Rating:** `{p['evidence']['confidence_score'] * 100:.0f}%` ({p['evidence']['data_mode']})
"""
    return {
        "title": f"Property Dossier: {p['parcel_id']}",
        "generated_at": now_str,
        "content_markdown": report_md,
        "property": p
    }
