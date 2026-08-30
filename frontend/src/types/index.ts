export interface EvidenceCitation {
  source_name: string;
  source_agency: string;
  source_url?: string;
  retrieval_timestamp: string;
  confidence_score: number;
  data_mode: "LIVE" | "DELAYED" | "MODELED" | "INFERRED" | string;
  freshness_seconds: number;
}

export interface ContractOpportunity {
  id: string;
  title: string;
  solicitation_number: string;
  agency: string;
  jurisdiction: string;
  category: string;
  estimated_value: number;
  estimated_value_formatted: string;
  set_aside?: string;
  deadline: string;
  status: string;
  coordinates: [number, number];
  address: string;
  city: string;
  county: string;
  description: string;
  contact_email?: string;
  solicitation_url?: string;
  evidence: EvidenceCitation;
  distance_miles?: number;
}

export interface PropertyPermit {
  permit_number: string;
  issue_date: string;
  type: string;
  status: string;
  contractor_name?: string;
  job_cost: number;
  description: string;
}

export interface PropertyViolation {
  case_number: string;
  date_opened: string;
  violation_type: string;
  status: string;
  fine_amount?: number;
}

export interface PropertyRecord {
  id: string;
  parcel_id: string;
  address: string;
  city: string;
  county: string;
  owner_name: string;
  owner_mailing_address?: string;
  assessed_value: number;
  market_value: number;
  building_sqft: number;
  lot_sqft: number;
  year_built: number;
  zoning: string;
  zoning_description: string;
  fema_flood_zone: string;
  elevation_ft: number;
  permits: PropertyPermit[];
  violations: PropertyViolation[];
  coordinates: [number, number];
  public_imagery_url?: string;
  evidence: EvidenceCitation;
}

export interface WeatherHazard {
  id: string;
  type: "hurricane_cone" | "flood_warning" | "marine_gale" | string;
  name: string;
  severity: "Extreme" | "Severe" | "Moderate" | "Minor" | string;
  wind_speed_mph?: number;
  gusts_mph?: number;
  pressure_mb?: number;
  movement_dir_speed?: string;
  advisory_headline: string;
  advisory_text: string;
  center_coordinates?: [number, number];
  polygon_coordinates?: [number, number][];
  track_points?: {
    time: string;
    lon: number;
    lat: number;
    cat: string;
    wind_mph: number;
  }[];
  valid_until: string;
  evidence: EvidenceCitation;
}

export interface TrafficCamera {
  id: string;
  name: string;
  highway: string;
  mile_marker?: string;
  coordinates: [number, number];
  snapshot_url: string;
  stream_url?: string;
  direction: string;
}

export interface TrafficIncident {
  id: string;
  type: string;
  highway: string;
  location_description: string;
  city: string;
  lanes_blocked: string;
  severity: string;
  start_time: string;
  estimated_clear_time: string;
  coordinates: [number, number];
  camera_nearby?: TrafficCamera;
  evidence: EvidenceCitation;
}

export interface JobSite {
  id: string;
  project_name: string;
  client_name: string;
  trade: string;
  address: string;
  city: string;
  coordinates: [number, number];
  status: string;
  contract_value: number;
  start_date: string;
  target_completion: string;
  assigned_crew_id: string;
  assigned_crew_name: string;
  equipment_on_site: string[];
  weather_risk_level: "Low" | "Moderate" | "High" | "Critical" | string;
  weather_impact_summary?: string;
  project_photos: string[];
  evidence: EvidenceCitation;
}

export interface FieldCrew {
  id: string;
  crew_name: string;
  lead_name: string;
  phone: string;
  trade: string;
  headcount: number;
  current_location: [number, number];
  status: string;
  assigned_job_id?: string;
  vehicle_info: string;
  eta_minutes?: number;
}

export interface WatchZone {
  id: string;
  name: string;
  description: string;
  geometry_type: "circle" | "polygon" | string;
  center?: [number, number];
  radius_miles?: number;
  polygon_coordinates?: [number, number][];
  trigger_rules: {
    min_contract_value?: number;
    track_solicitations: boolean;
    track_weather_hazards: boolean;
    track_road_closures: boolean;
    track_permits: boolean;
    category_filters?: string[];
  };
  created_at: string;
  active: boolean;
  total_alerts: number;
}

export interface AlertEvent {
  id: string;
  watch_zone_id: string;
  watch_zone_name: string;
  title: string;
  category: "Procurement" | "Weather" | "Traffic" | "Permits" | "Operations" | string;
  severity: "High" | "Medium" | "Info" | string;
  timestamp: string;
  coordinates: [number, number];
  details: string;
  entity_id?: string;
  entity_type?: string;
  dismissed: boolean;
}

export interface AnalystQueryResult {
  response_markdown: string;
  tool_invoked: string;
  spatial_focus?: {
    center: [number, number];
    zoom: number;
  };
  highlight_ids: {
    contracts?: string[];
    jobs?: string[];
    properties?: string[];
    weather?: string[];
    traffic?: string[];
  };
  citations: EvidenceCitation[];
  suggested_actions: string[];
}
