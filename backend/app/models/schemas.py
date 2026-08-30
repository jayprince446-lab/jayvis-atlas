from typing import List, Optional, Dict, Any, Union
from pydantic import BaseModel, Field
from datetime import datetime

class EvidenceCitation(BaseModel):
    source_name: str
    source_agency: str
    source_url: Optional[str] = None
    retrieval_timestamp: str
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    data_mode: str = Field("LIVE", description="LIVE, DELAYED, MODELED, or INFERRED")
    freshness_seconds: int = 60

class ContractOpportunity(BaseModel):
    id: str
    title: str
    solicitation_number: str
    agency: str
    jurisdiction: str
    category: str
    estimated_value: float
    estimated_value_formatted: str
    set_aside: Optional[str] = "None"
    deadline: str
    status: str
    coordinates: List[float] # [lon, lat]
    address: str
    city: str
    county: str
    description: str
    contact_email: Optional[str] = None
    solicitation_url: Optional[str] = None
    evidence: EvidenceCitation
    distance_miles: Optional[float] = None  # populated by radius-search endpoints

class PropertyPermit(BaseModel):
    permit_number: str
    issue_date: str
    type: str
    status: str
    contractor_name: Optional[str] = None
    job_cost: float
    description: str

class PropertyViolation(BaseModel):
    case_number: str
    date_opened: str
    violation_type: str
    status: str
    fine_amount: Optional[float] = 0.0

class PropertyRecord(BaseModel):
    id: str
    parcel_id: str
    address: str
    city: str
    county: str
    owner_name: str
    owner_mailing_address: Optional[str] = None
    assessed_value: float
    market_value: float
    building_sqft: int
    lot_sqft: int
    year_built: int
    zoning: str
    zoning_description: str
    fema_flood_zone: str
    elevation_ft: float
    permits: List[PropertyPermit] = []
    violations: List[PropertyViolation] = []
    coordinates: List[float] # [lon, lat]
    public_imagery_url: Optional[str] = None
    evidence: EvidenceCitation

class WeatherHazard(BaseModel):
    id: str
    type: str # "hurricane_cone", "storm_track", "flood_warning", "marine_gale", "extreme_heat"
    name: str
    severity: str # "Extreme", "Severe", "Moderate", "Minor"
    wind_speed_mph: Optional[int] = None
    gusts_mph: Optional[int] = None
    pressure_mb: Optional[int] = None
    movement_dir_speed: Optional[str] = None
    advisory_headline: str
    advisory_text: str
    center_coordinates: Optional[List[float]] = None # [lon, lat]
    polygon_coordinates: Optional[List[List[float]]] = None # polygon bounds
    track_points: Optional[List[Dict[str, Any]]] = None # forecast path
    valid_until: str
    evidence: EvidenceCitation

class TrafficCamera(BaseModel):
    id: str
    name: str
    highway: str
    mile_marker: Optional[str] = None
    coordinates: List[float]
    snapshot_url: str
    stream_url: Optional[str] = None
    direction: str

class TrafficIncident(BaseModel):
    id: str
    type: str # "road_closure", "accident", "construction", "high_water", "bridge_maintenance"
    highway: str
    location_description: str
    city: str
    lanes_blocked: str
    severity: str
    start_time: str
    estimated_clear_time: str
    coordinates: List[float] # [lon, lat]
    camera_nearby: Optional[TrafficCamera] = None
    evidence: EvidenceCitation

class JobSite(BaseModel):
    id: str
    project_name: str
    client_name: str
    trade: str
    address: str
    city: str
    coordinates: List[float]
    status: str # "Active Work", "Inspection Scheduled", "Materials In Transit", "Weather Hold", "Complete"
    contract_value: float
    start_date: str
    target_completion: str
    assigned_crew_id: str
    assigned_crew_name: str
    equipment_on_site: List[str]
    weather_risk_level: str
    weather_impact_summary: Optional[str] = None
    project_photos: List[str] = []
    evidence: EvidenceCitation

class FieldCrew(BaseModel):
    id: str
    crew_name: str
    lead_name: str
    phone: str
    trade: str
    headcount: int
    current_location: List[float] # [lon, lat]
    status: str
    assigned_job_id: Optional[str] = None
    vehicle_info: str
    eta_minutes: Optional[int] = None

class WatchZoneTriggerRules(BaseModel):
    min_contract_value: Optional[float] = 50000
    track_solicitations: bool = True
    track_weather_hazards: bool = True
    track_road_closures: bool = True
    track_permits: bool = True
    category_filters: List[str] = []

class WatchZone(BaseModel):
    id: str
    name: str
    description: str
    geometry_type: str # "circle" or "polygon"
    center: Optional[List[float]] = None # [lon, lat]
    radius_miles: Optional[float] = 10.0
    polygon_coordinates: Optional[List[List[float]]] = None
    trigger_rules: WatchZoneTriggerRules
    created_at: str
    active: bool = True
    total_alerts: int = 0

class AlertEvent(BaseModel):
    id: str
    watch_zone_id: str
    watch_zone_name: str
    title: str
    category: str
    severity: str
    timestamp: str
    coordinates: List[float]
    details: str
    entity_id: Optional[str] = None
    entity_type: Optional[str] = None
    dismissed: bool = False

class AnalystQueryRequest(BaseModel):
    query: str
    context_filters: Optional[Dict[str, Any]] = None

class AnalystQueryResult(BaseModel):
    response_markdown: str
    tool_invoked: str
    spatial_focus: Optional[Dict[str, Any]] = None
    highlight_ids: Dict[str, List[str]] = Field(default_factory=dict)
    citations: List[EvidenceCitation] = []
    suggested_actions: List[str] = []

class SiteReportRequest(BaseModel):
    title: str
    target_type: str
    target_id: str
    include_weather_risk: bool = True
    include_traffic_closures: bool = True
    include_permits: bool = True
    include_procurement_history: bool = True
