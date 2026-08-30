// Zod validation boundary — every API payload is validated at the fetch edge.
// Malformed payloads throw ZodError here instead of silently corrupting UI state.
import { z } from "zod";

export const EvidenceCitationSchema = z.object({
  source_name: z.string(),
  source_agency: z.string(),
  source_url: z.string().nullable().optional(),
  retrieval_timestamp: z.string(),
  confidence_score: z.number().min(0).max(1),
  data_mode: z.string(),
  freshness_seconds: z.number(),
});

const Coord = z.tuple([z.number(), z.number()]);

export const ContractOpportunitySchema = z.object({
  id: z.string(), title: z.string(), solicitation_number: z.string(),
  agency: z.string(), jurisdiction: z.string(), category: z.string(),
  estimated_value: z.number(), estimated_value_formatted: z.string(),
  set_aside: z.string().nullable().optional(), deadline: z.string(), status: z.string(),
  coordinates: Coord, address: z.string(), city: z.string(), county: z.string(),
  description: z.string(), contact_email: z.string().nullable().optional(),
  solicitation_url: z.string().nullable().optional(), evidence: EvidenceCitationSchema,
  distance_miles: z.number().nullable().optional(),
});

export const PropertyRecordSchema = z.object({
  id: z.string(), parcel_id: z.string(), address: z.string(), city: z.string(),
  county: z.string(), owner_name: z.string(),
  owner_mailing_address: z.string().nullable().optional(),
  assessed_value: z.number(), market_value: z.number(),
  building_sqft: z.number(), lot_sqft: z.number(), year_built: z.number(),
  zoning: z.string(), zoning_description: z.string(), fema_flood_zone: z.string(),
  elevation_ft: z.number(),
  permits: z.array(z.object({
    permit_number: z.string(), issue_date: z.string(), type: z.string(),
    status: z.string(), contractor_name: z.string().nullable().optional(),
    job_cost: z.number(), description: z.string(),
  })),
  violations: z.array(z.object({
    case_number: z.string(), date_opened: z.string(), violation_type: z.string(),
    status: z.string(), fine_amount: z.number().nullable().optional(),
  })),
  coordinates: Coord, public_imagery_url: z.string().nullable().optional(),
  evidence: EvidenceCitationSchema,
});

export const WeatherHazardSchema = z.object({
  id: z.string(), type: z.string(), name: z.string(), severity: z.string(),
  wind_speed_mph: z.number().nullable().optional(),
  gusts_mph: z.number().nullable().optional(),
  pressure_mb: z.number().nullable().optional(),
  movement_dir_speed: z.string().nullable().optional(),
  advisory_headline: z.string(), advisory_text: z.string(),
  center_coordinates: Coord.nullable().optional(),
  polygon_coordinates: z.array(Coord).nullable().optional(),
  track_points: z.array(z.record(z.string(), z.any())).nullable().optional(),
  valid_until: z.string(), evidence: EvidenceCitationSchema,
});

export const TrafficIncidentSchema = z.object({
  id: z.string(), type: z.string(), highway: z.string(),
  location_description: z.string(), city: z.string(), lanes_blocked: z.string(),
  severity: z.string(), start_time: z.string(), estimated_clear_time: z.string(),
  coordinates: Coord, camera_nearby: z.any().nullable().optional(),
  evidence: EvidenceCitationSchema,
});

export const JobSiteSchema = z.object({
  id: z.string(), project_name: z.string(), client_name: z.string(), trade: z.string(),
  address: z.string(), city: z.string(), coordinates: Coord, status: z.string(),
  contract_value: z.number(), start_date: z.string(), target_completion: z.string(),
  assigned_crew_id: z.string(), assigned_crew_name: z.string(),
  equipment_on_site: z.array(z.string()), weather_risk_level: z.string(),
  weather_impact_summary: z.string().nullable().optional(),
  project_photos: z.array(z.string()), evidence: EvidenceCitationSchema,
});

export const FieldCrewSchema = z.object({
  id: z.string(), crew_name: z.string(), lead_name: z.string(), phone: z.string(),
  trade: z.string(), headcount: z.number(), current_location: Coord,
  status: z.string(), assigned_job_id: z.string().nullable().optional(),
  vehicle_info: z.string(), eta_minutes: z.number().nullable().optional(),
});

export const WatchZoneSchema = z.object({
  id: z.string(), name: z.string(), description: z.string(), geometry_type: z.string(),
  center: Coord.nullable().optional(), radius_miles: z.number().nullable().optional(),
  polygon_coordinates: z.array(Coord).nullable().optional(),
  trigger_rules: z.object({
    min_contract_value: z.number().nullable().optional(),
    track_solicitations: z.boolean(), track_weather_hazards: z.boolean(),
    track_road_closures: z.boolean(), track_permits: z.boolean(),
    category_filters: z.array(z.string()).optional(),
  }),
  created_at: z.string(), active: z.boolean(), total_alerts: z.number(),
});

export const AlertEventSchema = z.object({
  id: z.string(), watch_zone_id: z.string(), watch_zone_name: z.string(),
  title: z.string(), category: z.string(), severity: z.string(), timestamp: z.string(),
  coordinates: Coord, details: z.string(),
  entity_id: z.string().nullable().optional(), entity_type: z.string().nullable().optional(),
  dismissed: z.boolean(),
});

export const AnalystQueryResultSchema = z.object({
  response_markdown: z.string(), tool_invoked: z.string(),
  spatial_focus: z.object({ center: Coord, zoom: z.number() }).nullable().optional(),
  highlight_ids: z.record(z.string(), z.array(z.string())),
  citations: z.array(EvidenceCitationSchema), suggested_actions: z.array(z.string()),
});

/** Validated fetch: throws ZodError on malformed payloads (UI shows error state). */
export async function fetchValidated<T>(url: string, schema: z.ZodType<T>, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) throw new Error(`HTTP ${res.status} from ${url}`);
  return schema.parse(await res.json());
}
