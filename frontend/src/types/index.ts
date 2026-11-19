export type AqiStandardId = "us_epa_2024" | "eea" | "punjab_peqs" | "india_cpcb";

export interface City {
  id: string;
  name: string;
  slug: string;
  country_code: string;
  region?: string | null;
  latitude: number;
  longitude: number;
  is_featured?: boolean;
  description?: string | null;
}

export interface AqiIndex {
  standard: string;
  value: number | null;
  category: string | null;
  color: string | null;
  dominant_pollutant?: string | null;
  sub_indices?: Record<string, number>;
  limitations?: string[];
  metadata?: Record<string, unknown>;
}

export interface AirQualityCurrent {
  city: City;
  location?: {
    id: string;
    name: string;
    kind: string;
    is_demo: boolean;
    latitude: number;
    longitude: number;
  } | null;
  is_demo?: boolean;
  measured_at?: string | null;
  source?: string;
  pollutants: Record<string, { value: number; unit: string; averaging_period?: string | null }>;
  indices: Record<string, AqiIndex>;
  dominant_pollutant?: string | null;
  data_quality?: string;
}

export interface Hazard {
  id: string;
  source: string;
  external_id: string;
  hazard_type: string;
  severity: string;
  title: string;
  description?: string | null;
  latitude?: number | null;
  longitude?: number | null;
  event_time?: string | null;
  status: string;
  magnitude?: number | null;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: string;
  preferred_aqi_standard: string;
  is_active: boolean;
}

export interface Watchpoint {
  id: string;
  name: string;
  latitude: number;
  longitude: number;
  alert_radius_m: number;
  aqi_threshold: number;
  preferred_aqi_standard: string;
  is_enabled: boolean;
}

export interface NotificationItem {
  id: string;
  title: string;
  body: string;
  category: string;
  is_read: boolean;
  created_at?: string | null;
}

export interface ReportItem {
  id: string;
  category: string;
  title: string;
  description: string;
  latitude: number;
  longitude: number;
  status: string;
  created_at?: string | null;
  image_path?: string | null;
}
