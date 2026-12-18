/**
 * ShadeRoute API contract types.
 * These mirror the backend contract exactly so the mock can be swapped for a
 * real API without touching any UI code.
 */

export type FilterKey = "shade" | "clean_air" | "speed" | "cooling" | "water" | "shaded_transit";

export type DetourTolerance = "none" | "some" | "lots";

export type TrafficLevel = "low" | "medium" | "high";

export type ThermalLabel = "Low" | "Moderate" | "High" | "Extreme";

export interface Place {
  name: string;
  lat: number;
  lng: number;
}

export interface OdPair {
  id: string;
  label: string;
  origin: Place;
  destination: Place;
}

export interface Conditions {
  temp_f: number;
  humidity_pct: number;
  cloud_cover_pct: number;
  aqi_baseline: number;
  wildfire_smoke_day: boolean;
}

export interface RouteRequest {
  od_pair_id: string;
  /** Optional inline origin and destination when the user edits the trip. */
  od_pair?: OdPair;
  departure_time: string;
  profile: {
    filters: FilterKey[];
    detour_tolerance: DetourTolerance;
    pace_mps: number;
  };
  conditions: Conditions;
}

export interface Segment {
  id: string;
  name: string;
  points: [number, number][];
  length_m: number;
  walk_time_min: number;
  shade_fraction: number;
  sun_exposure_min: number;
  pollution_index: number;
  traffic_level: TrafficLevel;
  trees: number;
  water_fountain: boolean;
  cooling_center: boolean;
  bus_stop_shelter: boolean;
  shelter_has_shade: boolean;
}

export type RefugeType = "water_fountain" | "cooling_center" | "shaded_transit" | "tree_canopy";

export interface RefugePoint {
  segment_id: string;
  name: string;
  type: RefugeType;
}

export interface Candidate {
  id: string;
  label: string;
  description: string;
  total_time_min: number;
  total_length_m: number;
  minutes_in_sun: number;
  longest_sun_stretch_min: number;
  pollution_dose: number;
  trees_total: number;
  refuge_points: RefugePoint[];
  thermal_stress: { estimated_feels_like_f: number; label: ThermalLabel };
  segments: Segment[];
}

export interface Recommendation {
  recommended_path_id: string;
  summary: string;
  tradeoffs: string[];
  per_path_notes: Record<string, string>;
  source: string;
}

export interface RouteResponse {
  od_pair: OdPair;
  sun: { azimuth_deg: number; altitude_deg: number };
  conditions: Conditions;
  fastest_time_min: number;
  time_budget_min: number;
  candidates: Candidate[];
  recommendation: Recommendation;
}
