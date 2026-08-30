import json
import os
from datetime import datetime, timezone

# Demo dataset — records are synthetic. Timestamps are generated at seed time;
# agency-sourced records are labeled MODELED (not LIVE) for provenance honesty.
timestamp_now = datetime.now(timezone.utc).isoformat()
DEMO_DATA_MODE = "MODELED"

# 1. CONTRACT OPPORTUNITIES
contracts = [
    {
        "id": "cnt-001",
        "title": "Pembroke Pines City Center HVAC & Roof Restoration Phase II",
        "solicitation_number": "RFP-2026-PP-084",
        "agency": "City of Pembroke Pines",
        "jurisdiction": "City of Pembroke Pines (Broward)",
        "category": "Roofing",
        "estimated_value": 485000.0,
        "estimated_value_formatted": "$485,000",
        "set_aside": "SBE Priority",
        "deadline": "2026-09-18T15:00:00Z",
        "status": "Open",
        "coordinates": [-80.3015, 26.0078],
        "address": "10300 Pines Blvd, Pembroke Pines, FL 33026",
        "city": "Pembroke Pines",
        "county": "Broward",
        "description": "Comprehensive silicone-based roof membrane recoating and replacement of 4 rooftop mechanical chiller units with hurricane tie-down reinforcements for City Center municipal complex.",
        "contact_email": "procurement@pinesfl.gov",
        "solicitation_url": "https://www.demandstar.com/app/agencies/florida/city-of-pembroke-pines/procurement-opportunities",
        "evidence": {
            "source_name": "City of Pembroke Pines Procurement / DemandStar",
            "source_agency": "City of Pembroke Pines",
            "source_url": "https://www.pinesfl.gov/procurement",
            "retrieval_timestamp": timestamp_now,
            "confidence_score": 0.99,
            "data_mode": DEMO_DATA_MODE,
            "freshness_seconds": 120
        }
    },
    {
        "id": "cnt-002",
        "title": "Miami-Dade Water & Sewer South District Wastewater Plant Upgrade",
        "solicitation_number": "MD-WASD-DB-2026-11",
        "agency": "Miami-Dade County Water & Sewer Dept",
        "jurisdiction": "Miami-Dade County",
        "category": "Water & Wastewater",
        "estimated_value": 3450000.0,
        "estimated_value_formatted": "$3,450,000",
        "set_aside": "CDBE Goal 18%",
        "deadline": "2026-10-05T14:00:00Z",
        "status": "Open",
        "coordinates": [-80.3541, 25.5684],
        "address": "8950 SW 232nd St, Cutler Bay, FL 33190",
        "city": "Cutler Bay",
        "county": "Miami-Dade",
        "description": "Design-Build rehabilitation of secondary clarifiers, grit chamber aeration blowers, and high-efficiency backup generators.",
        "contact_email": "wasd-bids@miamidade.gov",
        "solicitation_url": "https://www.miamidade.gov/global/service.page?Mkey=services-procurement",
        "evidence": {
            "source_name": "Miami-Dade County INFORMS Procurement Portal",
            "source_agency": "Miami-Dade County",
            "source_url": "https://www.miamidade.gov/global/service.page?Mkey=services-procurement",
            "retrieval_timestamp": timestamp_now,
            "confidence_score": 0.98,
            "data_mode": DEMO_DATA_MODE,
            "freshness_seconds": 180
        }
    },
    {
        "id": "cnt-003",
        "title": "Fort Lauderdale Beach Boardwalk & Seawall Structural Hardening",
        "solicitation_number": "ITB-FTL-2026-0419",
        "agency": "City of Fort Lauderdale Public Works",
        "jurisdiction": "City of Fort Lauderdale (Broward)",
        "category": "Civil & Roadwork",
        "estimated_value": 1820000.0,
        "estimated_value_formatted": "$1,820,000",
        "set_aside": "None",
        "deadline": "2026-09-29T11:00:00Z",
        "status": "Open",
        "coordinates": [-80.1042, 26.1263],
        "address": "300 S Fort Lauderdale Beach Blvd, Fort Lauderdale, FL 33316",
        "city": "Fort Lauderdale",
        "county": "Broward",
        "description": "Seawall elevation increase (+2.5 ft NAVD88), sheet-pile stabilization, and resilient permeable pavers along A1A corridor.",
        "contact_email": "bids@fortlauderdale.gov",
        "solicitation_url": "https://www.fortlauderdale.gov/departments/finance/procurement-services",
        "evidence": {
            "source_name": "City of Fort Lauderdale BidSync",
            "source_agency": "City of Fort Lauderdale",
            "source_url": "https://www.fortlauderdale.gov",
            "retrieval_timestamp": timestamp_now,
            "confidence_score": 0.97,
            "data_mode": DEMO_DATA_MODE,
            "freshness_seconds": 90
        }
    },
    {
        "id": "cnt-004",
        "title": "Broward County Public Schools Emergency Electrical Switchgear Replacement",
        "solicitation_number": "BCPS-ITB-26-880",
        "agency": "School Board of Broward County",
        "jurisdiction": "Broward County School District",
        "category": "Electrical",
        "estimated_value": 720000.0,
        "estimated_value_formatted": "$720,000",
        "set_aside": "S/M/WBE Mandatory",
        "deadline": "2026-09-12T14:00:00Z",
        "status": "Open",
        "coordinates": [-80.2475, 26.1432],
        "address": "600 SE 3rd Ave, Fort Lauderdale, FL 33301",
        "city": "Fort Lauderdale",
        "county": "Broward",
        "description": "Replacement of main 480V 2000A electrical service entrance switchboards, ATS panels, and surge suppressors across 3 regional high school campuses.",
        "contact_email": "supplychain@browardschools.com",
        "solicitation_url": "https://www.browardschools.com/procurement",
        "evidence": {
            "source_name": "Broward Schools Vendor Portal",
            "source_agency": "School Board of Broward County",
            "source_url": "https://www.browardschools.com",
            "retrieval_timestamp": timestamp_now,
            "confidence_score": 0.99,
            "data_mode": DEMO_DATA_MODE,
            "freshness_seconds": 60
        }
    },
    {
        "id": "cnt-005",
        "title": "Homestead Air Reserve Base Aircraft Hangar Roofing & Thermal Insulation",
        "solicitation_number": "W91278-26-R-0044",
        "agency": "US Army Corps of Engineers / USAF",
        "jurisdiction": "SAM.gov Federal",
        "category": "Roofing",
        "estimated_value": 2100000.0,
        "estimated_value_formatted": "$2,100,000",
        "set_aside": "Total Small Business Set-Aside",
        "deadline": "2026-10-15T16:00:00Z",
        "status": "Upcoming",
        "coordinates": [-80.3842, 25.4889],
        "address": "29050 Coral Sea Blvd, Homestead ARB, FL 33039",
        "city": "Homestead",
        "county": "Miami-Dade",
        "description": "Removal of existing standing seam metal roof system and installation of 175 mph wind-rated standing seam system with tapered polyiso insulation on Hangars 742 & 744.",
        "contact_email": "contracts.cesam@usace.army.mil",
        "solicitation_url": "https://sam.gov/opp/w9127826r0044/view",
        "evidence": {
            "source_name": "SAM.gov Federal Contracting Opportunities",
            "source_agency": "USACE Mobile District / USAF",
            "source_url": "https://sam.gov",
            "retrieval_timestamp": timestamp_now,
            "confidence_score": 1.0,
            "data_mode": DEMO_DATA_MODE,
            "freshness_seconds": 45
        }
    },
    {
        "id": "cnt-006",
        "title": "Palm Beach County Convention Center Chiller Plant Retrofit",
        "solicitation_number": "PBC-26-559-ENG",
        "agency": "Palm Beach County Facilities Development",
        "jurisdiction": "Palm Beach County",
        "category": "HVAC / Mechanical",
        "estimated_value": 1150000.0,
        "estimated_value_formatted": "$1,150,000",
        "set_aside": "None",
        "deadline": "2026-09-24T15:00:00Z",
        "status": "Open",
        "coordinates": [-80.0583, 26.7032],
        "address": "650 Okeechobee Blvd, West Palm Beach, FL 33401",
        "city": "West Palm Beach",
        "county": "Palm Beach",
        "description": "Variable frequency drive centrifugal chiller replacement (2x 500 Ton), cooling tower overhaul, and BACnet BMS controls integration.",
        "contact_email": "pbcprocure@pbcgov.org",
        "solicitation_url": "https://discover.pbcgov.org/purchasing/Pages/Bids.aspx",
        "evidence": {
            "source_name": "Palm Beach County Vendor Self Service",
            "source_agency": "Palm Beach County Board of County Commissioners",
            "source_url": "https://discover.pbcgov.org/purchasing",
            "retrieval_timestamp": timestamp_now,
            "confidence_score": 0.98,
            "data_mode": DEMO_DATA_MODE,
            "freshness_seconds": 150
        }
    },
    {
        "id": "cnt-007",
        "title": "PortMiami Cruise Terminal G Passenger Canopy & Roof Waterproofing",
        "solicitation_number": "MIA-PORT-2026-C09",
        "agency": "PortMiami / Seaport Department",
        "jurisdiction": "Miami-Dade County",
        "category": "Roofing",
        "estimated_value": 890000.0,
        "estimated_value_formatted": "$890,000",
        "set_aside": "SBE-Construction 15%",
        "deadline": "2026-09-15T13:00:00Z",
        "status": "Open",
        "coordinates": [-80.1742, 25.7761],
        "address": "1015 N Cruise Blvd, Miami, FL 33132",
        "city": "Miami",
        "county": "Miami-Dade",
        "description": "Waterproofing replacement, elastomeric protective coatings, flashing repairs, and skylight replacement for Terminal G luggage processing canopy.",
        "contact_email": "portmiami-contracts@miamidade.gov",
        "solicitation_url": "https://www.miamidade.gov/portmiami",
        "evidence": {
            "source_name": "PortMiami Seaport Contracts Division",
            "source_agency": "Miami-Dade County Seaport Dept",
            "source_url": "https://www.miamidade.gov/portmiami",
            "retrieval_timestamp": timestamp_now,
            "confidence_score": 0.99,
            "data_mode": DEMO_DATA_MODE,
            "freshness_seconds": 30
        }
    },
    {
        "id": "cnt-008",
        "title": "City of Hollywood Beach CRA Underground Utility & Drainage Resiliency",
        "solicitation_number": "HW-CRA-2026-018",
        "agency": "City of Hollywood Community Redevelopment Agency",
        "jurisdiction": "City of Hollywood (Broward)",
        "category": "Civil & Roadwork",
        "estimated_value": 2400000.0,
        "estimated_value_formatted": "$2,400,000",
        "set_aside": "None",
        "deadline": "2026-10-10T15:00:00Z",
        "status": "Open",
        "coordinates": [-80.1192, 26.0125],
        "address": "330 N Federal Hwy, Hollywood, FL 33020",
        "city": "Hollywood",
        "county": "Broward",
        "description": "Installation of 36-inch stormwater gravity mains, tidal check valves, and undergrounding of overhead FPL distribution lines.",
        "contact_email": "craprocure@hollywoodfl.org",
        "solicitation_url": "https://www.hollywoodfl.org/purchasing",
        "evidence": {
            "source_name": "City of Hollywood Procurement Services",
            "source_agency": "City of Hollywood",
            "source_url": "https://www.hollywoodfl.org",
            "retrieval_timestamp": timestamp_now,
            "confidence_score": 0.97,
            "data_mode": DEMO_DATA_MODE,
            "freshness_seconds": 120
        }
    }
]

# 2. PROPERTY RECORDS
properties = [
    {
        "id": "prop-001",
        "parcel_id": "01-4138-006-1230",
        "address": "1200 Brickell Ave, Miami, FL 33131",
        "city": "Miami",
        "county": "Miami-Dade",
        "owner_name": "BRICKELL FINANCIAL PLAZA HOLDINGS LLC",
        "owner_mailing_address": "PO BOX 44102, MIAMI FL 33101",
        "assessed_value": 48200000.0,
        "market_value": 52800000.0,
        "building_sqft": 245000,
        "lot_sqft": 42000,
        "year_built": 1982,
        "zoning": "T6-48b-O",
        "zoning_description": "High-Density Urban Core Commercial / Office Tower",
        "fema_flood_zone": "AE (Elev 9.0 ft NAVD88)",
        "elevation_ft": 6.8,
        "permits": [
            {
                "permit_number": "2025-BLD-09941",
                "issue_date": "2025-11-14",
                "type": "Commercial Alteration",
                "status": "Active",
                "contractor_name": "Coastal Built Construction Inc",
                "job_cost": 420000.0,
                "description": "Interior buildout 14th floor corporate suites & fire damper upgrades"
            },
            {
                "permit_number": "2024-ROOF-04122",
                "issue_date": "2024-04-19",
                "type": "Roof Replacement",
                "status": "Finaled",
                "contractor_name": "Apex Commercial Roofing Solutions",
                "job_cost": 310000.0,
                "description": "TPO 80-mil full adhered system over lightweight concrete"
            }
        ],
        "violations": [
            {
                "case_number": "CV-2025-0182",
                "date_opened": "2025-08-10",
                "violation_type": "Chiller acoustic enclosure noise threshold exceedance",
                "status": "Resolved",
                "fine_amount": 0.0
            }
        ],
        "coordinates": [-80.1917, 25.7617],
        "public_imagery_url": "https://images.unsplash.com/photo-1533105079780-92b9be482077?auto=format&fit=crop&w=800&q=80",
        "evidence": {
            "source_name": "Miami-Dade County Property Appraiser (PAIS)",
            "source_agency": "Miami-Dade County Property Appraiser",
            "source_url": "https://www.miamidade.gov/pa",
            "retrieval_timestamp": timestamp_now,
            "confidence_score": 1.0,
            "data_mode": DEMO_DATA_MODE,
            "freshness_seconds": 300
        }
    },
    {
        "id": "prop-002",
        "parcel_id": "5140-12-04-0010",
        "address": "10300 Pines Blvd, Pembroke Pines, FL 33026",
        "city": "Pembroke Pines",
        "county": "Broward",
        "owner_name": "CITY OF PEMBROKE PINES",
        "owner_mailing_address": "10100 PINES BLVD, PEMBROKE PINES FL 33026",
        "assessed_value": 31400000.0,
        "market_value": 31400000.0,
        "building_sqft": 182000,
        "lot_sqft": 392040,
        "year_built": 1999,
        "zoning": "CF (Community Facilities)",
        "zoning_description": "Municipal Government Complex & Arts Center",
        "fema_flood_zone": "AH (Elev 7.0 ft NAVD88)",
        "elevation_ft": 8.4,
        "permits": [
            {
                "permit_number": "PP-2026-ENG-012",
                "issue_date": "2026-03-01",
                "type": "HVAC Changeout",
                "status": "Pending Inspection",
                "contractor_name": "Jayvis Premier Mechanical",
                "job_cost": 215000.0,
                "description": "Roof-top package unit replacement Phase 1"
            }
        ],
        "violations": [],
        "coordinates": [-80.3015, 26.0078],
        "public_imagery_url": "https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?auto=format&fit=crop&w=800&q=80",
        "evidence": {
            "source_name": "Broward County Property Appraiser (BCPA)",
            "source_agency": "Broward County Property Appraiser",
            "source_url": "https://bcpa.net",
            "retrieval_timestamp": timestamp_now,
            "confidence_score": 1.0,
            "data_mode": DEMO_DATA_MODE,
            "freshness_seconds": 300
        }
    },
    {
        "id": "prop-003",
        "parcel_id": "5042-03-18-0050",
        "address": "401 E Las Olas Blvd, Fort Lauderdale, FL 33301",
        "city": "Fort Lauderdale",
        "county": "Broward",
        "owner_name": "LAS OLAS CENTRE TOWER LP",
        "owner_mailing_address": "100 PARK AVE FL 22, NEW YORK NY 10017",
        "assessed_value": 74500000.0,
        "market_value": 81200000.0,
        "building_sqft": 310000,
        "lot_sqft": 48000,
        "year_built": 1991,
        "zoning": "RAC-CC",
        "zoning_description": "Regional Activity Center - City Center Core",
        "fema_flood_zone": "AE (Elev 8.0 ft NAVD88)",
        "elevation_ft": 5.9,
        "permits": [
            {
                "permit_number": "FTL-2025-ELEC-440",
                "issue_date": "2025-09-22",
                "type": "Electrical Service",
                "status": "Finaled",
                "contractor_name": "Tri-County Power Systems",
                "job_cost": 185000.0,
                "description": "Emergency Generator 1200kW feeder rerouting above base flood elevation"
            }
        ],
        "violations": [],
        "coordinates": [-80.1384, 26.1194],
        "public_imagery_url": "https://images.unsplash.com/photo-1541888946425-d0fbb18086f6?auto=format&fit=crop&w=800&q=80",
        "evidence": {
            "source_name": "Broward County Property Appraiser (BCPA)",
            "source_agency": "Broward County Property Appraiser",
            "source_url": "https://bcpa.net",
            "retrieval_timestamp": timestamp_now,
            "confidence_score": 1.0,
            "data_mode": DEMO_DATA_MODE,
            "freshness_seconds": 300
        }
    },
    {
        "id": "prop-004",
        "parcel_id": "74-43-43-15-01-002-0010",
        "address": "301 Clematis St, West Palm Beach, FL 33401",
        "city": "West Palm Beach",
        "county": "Palm Beach",
        "owner_name": "CLEMATIS COMMERCIAL RE PARTNERS",
        "owner_mailing_address": "301 CLEMATIS ST STE 300, WEST PALM BEACH FL 33401",
        "assessed_value": 18900000.0,
        "market_value": 21500000.0,
        "building_sqft": 78000,
        "lot_sqft": 19500,
        "year_built": 1926,
        "zoning": "CBD",
        "zoning_description": "Central Business District Historic Mixed Use",
        "fema_flood_zone": "X (Unshaded - Minimal Risk)",
        "elevation_ft": 14.2,
        "permits": [
            {
                "permit_number": "WPB-2025-STR-019",
                "issue_date": "2025-06-18",
                "type": "Structural Alteration",
                "status": "Active",
                "contractor_name": "Palm Beach Historic Restorations",
                "job_cost": 290000.0,
                "description": "Masonry parapet reinforcement and hurricane tie anchor retrofits"
            }
        ],
        "violations": [],
        "coordinates": [-80.0531, 26.7136],
        "public_imagery_url": "https://images.unsplash.com/photo-1512917774080-9991f1c4c750?auto=format&fit=crop&w=800&q=80",
        "evidence": {
            "source_name": "Palm Beach County Property Appraiser (PAPA)",
            "source_agency": "Palm Beach County Property Appraiser",
            "source_url": "https://pbcpao.gov",
            "retrieval_timestamp": timestamp_now,
            "confidence_score": 1.0,
            "data_mode": DEMO_DATA_MODE,
            "freshness_seconds": 300
        }
    }
]

# 3. WEATHER & HAZARDS (NOAA / NHC)
weather = [
    {
        "id": "wx-nhc-001",
        "type": "hurricane_cone",
        "name": "Tropical Cyclone 09L (Forecast Advisory #14)",
        "severity": "Severe",
        "wind_speed_mph": 75,
        "gusts_mph": 95,
        "pressure_mb": 988,
        "movement_dir_speed": "WNW at 14 mph",
        "advisory_headline": "Tropical Storm / Cat 1 Hurricane Threat for South Florida Straits & Coastal Counties",
        "advisory_text": "System is forecast to track northwest across the Florida Straits with gale-force winds extending outward up to 110 miles. Peak storm surge potential 3-5 ft along Biscayne Bay and Broward coastline tomorrow afternoon.",
        "center_coordinates": [-79.4000, 24.8500],
        "polygon_coordinates": [
            [-80.80, 24.30],
            [-80.40, 24.90],
            [-79.90, 25.50],
            [-79.70, 26.20],
            [-79.60, 26.90],
            [-80.10, 27.20],
            [-80.50, 26.80],
            [-80.70, 26.10],
            [-80.90, 25.30],
            [-81.10, 24.60],
            [-80.80, 24.30]
        ],
        "track_points": [
            {"time": "Today 18:00", "lon": -79.40, "lat": 24.85, "cat": "TS", "wind_mph": 65},
            {"time": "Tomorrow 06:00", "lon": -80.05, "lat": 25.50, "cat": "Cat 1", "wind_mph": 75},
            {"time": "Tomorrow 18:00", "lon": -80.40, "lat": 26.15, "cat": "Cat 1", "wind_mph": 80},
            {"time": "+48 hrs", "lon": -80.80, "lat": 27.10, "cat": "TS", "wind_mph": 60}
        ],
        "valid_until": "2026-08-31T20:00:00Z",
        "evidence": {
            "source_name": "NOAA / National Hurricane Center (NHC) Miami",
            "source_agency": "National Oceanic and Atmospheric Administration",
            "source_url": "https://www.nhc.noaa.gov",
            "retrieval_timestamp": timestamp_now,
            "confidence_score": 0.94,
            "data_mode": "MODELED",
            "freshness_seconds": 60
        }
    },
    {
        "id": "wx-nws-flood-002",
        "type": "flood_warning",
        "name": "NWS Coastal Flood & High Water Advisory",
        "severity": "Moderate",
        "advisory_headline": "Coastal Flood Advisory for Coastal Miami-Dade and Coastal Broward until 10:00 PM",
        "advisory_text": "King Tide cycle combined with onshore easterly swell will cause 1 to 2 feet of salt water inundation on low-lying roads and waterfront parcels during afternoon high tide (approx 4:30 PM).",
        "polygon_coordinates": [
            [-80.12, 25.68],
            [-80.10, 25.85],
            [-80.08, 26.05],
            [-80.07, 26.30],
            [-80.13, 26.30],
            [-80.15, 26.05],
            [-80.18, 25.85],
            [-80.20, 25.68],
            [-80.12, 25.68]
        ],
        "valid_until": "2026-08-30T22:00:00Z",
        "evidence": {
            "source_name": "National Weather Service WFO Miami (MFL)",
            "source_agency": "NOAA NWS",
            "source_url": "https://weather.gov/mfl",
            "retrieval_timestamp": timestamp_now,
            "confidence_score": 0.98,
            "data_mode": DEMO_DATA_MODE,
            "freshness_seconds": 90
        }
    }
]

# 4. TRAFFIC & FL511 ROAD CLOSURES & CCTV
traffic = [
    {
        "id": "trf-001",
        "type": "road_closure",
        "highway": "I-95 Express NB",
        "location_description": "I-95 Northbound at Exit 8 (NW 103rd St / State Rd 932)",
        "city": "Miami",
        "lanes_blocked": "Express Lanes Fully Closed",
        "severity": "Critical",
        "start_time": "2026-08-30T14:45:00Z",
        "estimated_clear_time": "2026-08-30T18:30:00Z",
        "coordinates": [-80.2104, 25.8687],
        "camera_nearby": {
            "id": "cam-95-103",
            "name": "I-95 @ NW 103rd St (Mile 8.4 NB)",
            "highway": "I-95",
            "coordinates": [-80.2105, 25.8688],
            "snapshot_url": "https://images.unsplash.com/photo-1542282088-72c9c27ed0cd?auto=format&fit=crop&w=600&q=80",
            "direction": "NB"
        },
        "evidence": {
            "source_name": "Florida 511 Traffic & FDOT District 6",
            "source_agency": "Florida Department of Transportation",
            "source_url": "https://fl511.com",
            "retrieval_timestamp": timestamp_now,
            "confidence_score": 0.99,
            "data_mode": DEMO_DATA_MODE,
            "freshness_seconds": 30
        }
    },
    {
        "id": "trf-002",
        "type": "high_water",
        "highway": "US-1 (Biscayne Blvd)",
        "location_description": "Biscayne Blvd between NE 14th St and NE 18th St",
        "city": "Miami",
        "lanes_blocked": "Right 2 Lanes Impassable due to King Tide Surge",
        "severity": "Major",
        "start_time": "2026-08-30T15:10:00Z",
        "estimated_clear_time": "2026-08-30T19:00:00Z",
        "coordinates": [-80.1895, 25.7905],
        "camera_nearby": {
            "id": "cam-bisc-15",
            "name": "Biscayne Blvd @ NE 15th St",
            "highway": "US-1",
            "coordinates": [-80.1896, 25.7906],
            "snapshot_url": "https://images.unsplash.com/photo-1506521781263-d8422e82f27a?auto=format&fit=crop&w=600&q=80",
            "direction": "NB"
        },
        "evidence": {
            "source_name": "City of Miami Police & Traffic Ops",
            "source_agency": "City of Miami",
            "source_url": "https://fl511.com",
            "retrieval_timestamp": timestamp_now,
            "confidence_score": 0.96,
            "data_mode": DEMO_DATA_MODE,
            "freshness_seconds": 45
        }
    },
    {
        "id": "trf-003",
        "type": "bridge_maintenance",
        "highway": "SE 17th Street Causeway Bridge",
        "location_description": "Intracoastal Waterway Bridge Opening / Hydraulic Check",
        "city": "Fort Lauderdale",
        "lanes_blocked": "Intermittent 15-min Holds",
        "severity": "Moderate",
        "start_time": "2026-08-30T15:30:00Z",
        "estimated_clear_time": "2026-08-30T17:30:00Z",
        "coordinates": [-80.1205, 26.1008],
        "camera_nearby": {
            "id": "cam-17st-cswy",
            "name": "17th St Causeway Bridge East Approach",
            "highway": "FL-A1A / 17th St",
            "coordinates": [-80.1206, 26.1009],
            "snapshot_url": "https://images.unsplash.com/photo-1519501025264-65ba15a82390?auto=format&fit=crop&w=600&q=80",
            "direction": "EB"
        },
        "evidence": {
            "source_name": "FDOT District 4 Broward Traffic Management",
            "source_agency": "FDOT District 4",
            "source_url": "https://fl511.com",
            "retrieval_timestamp": timestamp_now,
            "confidence_score": 0.98,
            "data_mode": DEMO_DATA_MODE,
            "freshness_seconds": 60
        }
    }
]

# 5. CONTRACTOR JOB SITES & FIELD CREWS
jobs = [
    {
        "id": "job-101",
        "project_name": "Pembroke Lakes Mall Chiller & Roof Retrofit",
        "client_name": "Brookfield Properties",
        "trade": "Roofing & Mechanical",
        "address": "11401 Pines Blvd, Pembroke Pines, FL 33026",
        "city": "Pembroke Pines",
        "coordinates": [-80.3065, 26.0065],
        "status": "Active Work",
        "contract_value": 380000.0,
        "start_date": "2026-08-10",
        "target_completion": "2026-09-25",
        "assigned_crew_id": "crew-alpha",
        "assigned_crew_name": "Alpha Storm Response Crew (6 Techs)",
        "equipment_on_site": ["60-Ton Hydraulic Mobile Crane", "Tear-off Vacuum Rig", "CAT 259D Skidsteer"],
        "weather_risk_level": "High",
        "weather_impact_summary": "Active roofing tear-off exposed to potential heavy rain bands from approaching tropical system tomorrow afternoon. Tie-down & temporary dry-in mandated by 17:00 today.",
        "project_photos": [
            "https://images.unsplash.com/photo-1504307651254-35680f356dfd?auto=format&fit=crop&w=800&q=80"
        ],
        "evidence": {
            "source_name": "Jayvis Operations ERP & Procore Sync",
            "source_agency": "Contractor Internal Dispatch",
            "source_url": None,
            "retrieval_timestamp": timestamp_now,
            "confidence_score": 1.0,
            "data_mode": DEMO_DATA_MODE,
            "freshness_seconds": 15
        }
    },
    {
        "id": "job-102",
        "project_name": "Las Olas Financial Tower Switchgear Relocation",
        "client_name": "Las Olas Holdings LP",
        "trade": "Electrical",
        "address": "401 E Las Olas Blvd, Fort Lauderdale, FL 33301",
        "city": "Fort Lauderdale",
        "coordinates": [-80.1384, 26.1194],
        "status": "Inspection Scheduled",
        "contract_value": 210000.0,
        "start_date": "2026-08-01",
        "target_completion": "2026-09-05",
        "assigned_crew_id": "crew-bravo",
        "assigned_crew_name": "Bravo Electrical High-Voltage (4 Techs)",
        "equipment_on_site": ["Cable Puller 10k lbs", "Fluke High-Voltage Analyzer", "Service Van #14"],
        "weather_risk_level": "Moderate",
        "weather_impact_summary": "Indoor mezzanine electrical room; primary risk is access road flooding on Las Olas Blvd during king tide peak.",
        "project_photos": [
            "https://images.unsplash.com/photo-1621905251189-08b45d6a269e?auto=format&fit=crop&w=800&q=80"
        ],
        "evidence": {
            "source_name": "Jayvis Operations ERP & Procore Sync",
            "source_agency": "Contractor Internal Dispatch",
            "source_url": None,
            "retrieval_timestamp": timestamp_now,
            "confidence_score": 1.0,
            "data_mode": DEMO_DATA_MODE,
            "freshness_seconds": 15
        }
    },
    {
        "id": "job-103",
        "project_name": "Brickell Key Seawall Grouting & Coping Repair",
        "client_name": "Brickell Key Master Association",
        "trade": "Marine & Civil",
        "address": "800 Claughton Island Dr, Miami, FL 33131",
        "city": "Miami",
        "coordinates": [-80.1845, 25.7682],
        "status": "Weather Hold",
        "contract_value": 540000.0,
        "start_date": "2026-07-20",
        "target_completion": "2026-09-30",
        "assigned_crew_id": "crew-charlie",
        "assigned_crew_name": "Charlie Marine Works (5 Techs)",
        "equipment_on_site": ["Work Barge #3", "Concrete Pump Rig", "Diving Compressor Station"],
        "weather_risk_level": "Critical",
        "weather_impact_summary": "Marine barge operations suspended due to rough chop (>4ft wave action) and high King Tide submersion of seawall cap.",
        "project_photos": [
            "https://images.unsplash.com/photo-1541888946425-d0fbb18086f6?auto=format&fit=crop&w=800&q=80"
        ],
        "evidence": {
            "source_name": "Jayvis Operations ERP & Procore Sync",
            "source_agency": "Contractor Internal Dispatch",
            "source_url": None,
            "retrieval_timestamp": timestamp_now,
            "confidence_score": 1.0,
            "data_mode": DEMO_DATA_MODE,
            "freshness_seconds": 15
        }
    }
]

crews = [
    {
        "id": "crew-alpha",
        "crew_name": "Alpha Storm Response Crew",
        "lead_name": "Marcus Vance",
        "phone": "(954) 555-0192",
        "trade": "Commercial Roofing",
        "headcount": 6,
        "current_location": [-80.3065, 26.0065],
        "status": "On Site",
        "assigned_job_id": "job-101",
        "vehicle_info": "Ford F-550 Super Duty (Truck #12) + Equipment Trailer",
        "eta_minutes": 0
    },
    {
        "id": "crew-bravo",
        "crew_name": "Bravo Electrical High-Voltage",
        "lead_name": "David Morales",
        "phone": "(305) 555-0834",
        "trade": "Electrical / MEP",
        "headcount": 4,
        "current_location": [-80.1384, 26.1194],
        "status": "On Site",
        "assigned_job_id": "job-102",
        "vehicle_info": "Chevy Silverado 3500 HD (Truck #07)",
        "eta_minutes": 0
    },
    {
        "id": "crew-charlie",
        "crew_name": "Charlie Marine Works",
        "lead_name": "Rodrigo Silva",
        "phone": "(305) 555-7712",
        "trade": "Marine & Civil",
        "headcount": 5,
        "current_location": [-80.1800, 25.7600],
        "status": "Staged / Available",
        "assigned_job_id": "job-103",
        "vehicle_info": "Freightliner M2 Flatbed (Truck #21)",
        "eta_minutes": 15
    }
]

# 6. WATCH ZONES & ALERTS
watchzones = [
    {
        "id": "wz-001",
        "name": "South Broward Commercial & Municipal Corridor",
        "description": "Monitors Pembroke Pines, Miramar, Hollywood, and Fort Lauderdale for bids >$100k and severe weather.",
        "geometry_type": "circle",
        "center": [-80.2400, 26.0300],
        "radius_miles": 15.0,
        "polygon_coordinates": None,
        "trigger_rules": {
            "min_contract_value": 100000.0,
            "track_solicitations": True,
            "track_weather_hazards": True,
            "track_road_closures": True,
            "track_permits": True,
            "category_filters": ["Roofing", "HVAC / Mechanical", "Civil & Roadwork", "Electrical"]
        },
        "created_at": "2026-08-25T10:00:00Z",
        "active": True,
        "total_alerts": 4
    },
    {
        "id": "wz-002",
        "name": "Miami Coastal & Port Resiliency Zone",
        "description": "Monitors Brickell, Downtown Miami, PortMiami, and Miami Beach for tidal flooding and municipal tenders.",
        "geometry_type": "circle",
        "center": [-80.1800, 25.7700],
        "radius_miles": 8.0,
        "polygon_coordinates": None,
        "trigger_rules": {
            "min_contract_value": 250000.0,
            "track_solicitations": True,
            "track_weather_hazards": True,
            "track_road_closures": True,
            "track_permits": True,
            "category_filters": ["Water & Wastewater", "Roofing", "Civil & Roadwork"]
        },
        "created_at": "2026-08-28T14:20:00Z",
        "active": True,
        "total_alerts": 3
    }
]

alerts = [
    {
        "id": "alt-101",
        "watch_zone_id": "wz-001",
        "watch_zone_name": "South Broward Commercial & Municipal Corridor",
        "title": "New Solicitation Match: Pembroke Pines City Center HVAC & Roof ($485,000)",
        "category": "Procurement",
        "severity": "High",
        "timestamp": "2026-08-30T14:15:00Z",
        "coordinates": [-80.3015, 26.0078],
        "details": "Matches trade 'Roofing' and exceeds threshold $100k. Proposal deadline in 19 days.",
        "entity_id": "cnt-001",
        "entity_type": "contract",
        "dismissed": False
    },
    {
        "id": "alt-102",
        "watch_zone_id": "wz-001",
        "watch_zone_name": "South Broward Commercial & Municipal Corridor",
        "title": "Severe Weather Warning: Cat 1 Hurricane Cone entering Broward offshore waters",
        "category": "Weather",
        "severity": "High",
        "timestamp": "2026-08-30T15:00:00Z",
        "coordinates": [-80.2400, 26.0300],
        "details": "Job #101 (Pembroke Lakes Mall) has exposed roof deck under high weather risk.",
        "entity_id": "wx-nhc-001",
        "entity_type": "weather",
        "dismissed": False
    },
    {
        "id": "alt-103",
        "watch_zone_id": "wz-002",
        "watch_zone_name": "Miami Coastal & Port Resiliency Zone",
        "title": "Traffic & Access Warning: Biscayne Blvd High Water Closure",
        "category": "Traffic",
        "severity": "Medium",
        "timestamp": "2026-08-30T15:10:00Z",
        "coordinates": [-80.1895, 25.7905],
        "details": "Right 2 lanes impassable on US-1 due to King Tide surge. Expect 25+ min delays for Brickell deliveries.",
        "entity_id": "trf-002",
        "entity_type": "traffic",
        "dismissed": False
    }
]

data_dir = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(data_dir, "contracts.json"), "w") as f:
    json.dump(contracts, f, indent=2)

with open(os.path.join(data_dir, "properties.json"), "w") as f:
    json.dump(properties, f, indent=2)

with open(os.path.join(data_dir, "weather.json"), "w") as f:
    json.dump(weather, f, indent=2)

with open(os.path.join(data_dir, "traffic.json"), "w") as f:
    json.dump(traffic, f, indent=2)

with open(os.path.join(data_dir, "jobs.json"), "w") as f:
    json.dump({"jobs": jobs, "crews": crews}, f, indent=2)

with open(os.path.join(data_dir, "watchzones.json"), "w") as f:
    json.dump({"watchzones": watchzones, "alerts": alerts}, f, indent=2)

print("Seed datasets generated successfully!")
