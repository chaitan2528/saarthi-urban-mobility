import { apiRequest } from './apiClient'

export type TransitDataStatus =
  | 'verified'
  | 'unverified'
  | 'estimated'
  | 'outdated'
  | 'unavailable'

export type WheelchairBoardingStatus = 'accessible' | 'inaccessible' | 'unknown'

export interface TransportDataSource {
  id: string
  source_name: string
  source_url: string | null
  source_type: string
  retrieved_at: string
  published_at: string | null
  verification_status: TransitDataStatus
  notes: string | null
}

export interface TransitDataQualityInfo {
  data_status: TransitDataStatus
  is_verified: boolean
  is_estimated: boolean
  is_outdated: boolean
  is_unavailable: boolean
  last_verified_at: string | null
  source: TransportDataSource
}

export interface TransportAgency {
  id: string
  name: string
  agency_type: string
  contact_information: string | null
  website: string | null
  created_at: string
}

export interface TransportAgenciesListResponse {
  total: number
  limit: number
  offset: number
  agencies: TransportAgency[]
}

export interface TransitStop {
  id: string
  external_id: string | null
  name: string
  latitude: number | null
  longitude: number | null
  has_coordinates: boolean
  locality: string | null
  landmark: string | null
  wheelchair_boarding_status: WheelchairBoardingStatus
  data_quality: TransitDataQualityInfo
  created_at: string
}

export interface TransitStopsListResponse {
  total: number
  limit: number
  offset: number
  stops: TransitStop[]
}

export interface NearbyTransitStopItem {
  stop: TransitStop
  distance_km: number
}

export interface NearbyTransitStopsResponse {
  query_latitude: number
  query_longitude: number
  radius_km: number
  total_matches: number
  excluded_missing_coordinates_count: number
  stops: NearbyTransitStopItem[]
}

export interface TransitRouteSummary {
  id: string
  external_id: string | null
  agency_id: string
  agency_name: string
  route_number: string | null
  route_name: string
  transport_mode: string
  direction: string | null
  origin_stop_id: string | null
  origin_stop_name: string | null
  destination_stop_id: string | null
  destination_stop_name: string | null
  data_quality: TransitDataQualityInfo
  created_at: string
}

export interface TransitRoutesListResponse {
  total: number
  limit: number
  offset: number
  routes: TransitRouteSummary[]
}

export interface TransitRouteStopItem {
  id: string
  route_id: string
  stop_sequence: number
  estimated_distance_from_previous: number | null
  stop: TransitStop
}

export interface TransitRouteStopsResponse {
  route_id: string
  route_number: string | null
  route_name: string
  total_stops: number
  stops: TransitRouteStopItem[]
}

function toQueryString(params: Record<string, string | number | boolean | undefined>): string {
  const sp = new URLSearchParams()
  for (const [key, val] of Object.entries(params)) {
    if (val !== undefined && val !== '') {
      sp.set(key, String(val))
    }
  }
  const qs = sp.toString()
  return qs ? `?${qs}` : ''
}

export function fetchTransportAgencies(params: {
  search?: string
  agency_type?: string
  limit?: number
  offset?: number
} = {}): Promise<TransportAgenciesListResponse> {
  return apiRequest<TransportAgenciesListResponse>(
    `/api/v1/transport/agencies${toQueryString(params)}`,
  )
}

export function fetchTransportRoutes(params: {
  route_number?: string
  route_name?: string
  agency?: string
  transport_mode?: string
  data_status?: TransitDataStatus
  limit?: number
  offset?: number
} = {}): Promise<TransitRoutesListResponse> {
  return apiRequest<TransitRoutesListResponse>(
    `/api/v1/transport/routes${toQueryString(params)}`,
  )
}

export function fetchRouteStops(routeId: string): Promise<TransitRouteStopsResponse> {
  return apiRequest<TransitRouteStopsResponse>(
    `/api/v1/transport/routes/${encodeURIComponent(routeId)}/stops`,
  )
}

export function fetchTransportStops(params: {
  name?: string
  locality?: string
  data_status?: TransitDataStatus
  has_coordinates?: boolean
  limit?: number
  offset?: number
} = {}): Promise<TransitStopsListResponse> {
  return apiRequest<TransitStopsListResponse>(
    `/api/v1/transport/stops${toQueryString(params)}`,
  )
}

export function fetchNearbyStops(params: {
  latitude: number
  longitude: number
  radius_km?: number
  limit?: number
}): Promise<NearbyTransitStopsResponse> {
  return apiRequest<NearbyTransitStopsResponse>(
    `/api/v1/transport/stops/nearby${toQueryString(params)}`,
  )
}
