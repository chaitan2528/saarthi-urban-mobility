export type RouteVisualizationKind =
  | 'osrm_driving'
  | 'verified_transit'
  | 'schematic_transit'
  | 'schematic_straight_line'

export function geoJsonToLatLngs(
  geometry: Record<string, unknown> | null | undefined,
): [number, number][] {
  if (
    !geometry ||
    geometry.type !== 'LineString' ||
    !Array.isArray(geometry.coordinates)
  ) {
    return []
  }
  const coords: [number, number][] = []
  for (const pt of geometry.coordinates) {
    if (Array.isArray(pt) && pt.length >= 2) {
      const lon = Number(pt[0])
      const lat = Number(pt[1])
      if (
        Number.isFinite(lat) &&
        Number.isFinite(lon) &&
        lat >= -90 &&
        lat <= 90 &&
        lon >= -180 &&
        lon <= 180
      ) {
        coords.push([lat, lon])
      }
    }
  }
  return coords
}

export function classifyTransitRouteKind(
  dataStatus: string,
): 'verified_transit' | 'schematic_transit' {
  return dataStatus.toLowerCase() === 'verified'
    ? 'verified_transit'
    : 'schematic_transit'
}

export function approxDistanceMeters(
  lat1: number,
  lon1: number,
  lat2: number,
  lon2: number,
): number {
  const earthRadiusMeters = 6371000
  const dLat = ((lat2 - lat1) * Math.PI) / 180
  const dLon = ((lon2 - lon1) * Math.PI) / 180
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos((lat1 * Math.PI) / 180) *
      Math.cos((lat2 * Math.PI) / 180) *
      Math.sin(dLon / 2) ** 2
  return 2 * earthRadiusMeters * Math.asin(Math.sqrt(a))
}

export function mapGeolocationErrorCode(code: number): string {
  if (code === 1) {
    return 'Location permission denied. You can still select an origin manually.'
  }
  if (code === 2) {
    return 'Current GPS location is unavailable from your device.'
  }
  if (code === 3) {
    return 'Location request timed out. Please try again.'
  }
  return 'Unable to determine your current location.'
}

export function shouldTriggerLiveReroute(params: {
  originMode: 'manual' | 'gps'
  hasDestinationPin: boolean
  currentLat: number
  currentLon: number
  lastReroute: { lat: number; lon: number; at: number } | null
  nowMs: number
  minMoveMeters?: number
  minCooldownMs?: number
}): boolean {
  const {
    originMode,
    hasDestinationPin,
    currentLat,
    currentLon,
    lastReroute,
    nowMs,
    minMoveMeters = 150,
    minCooldownMs = 15000,
  } = params
  if (originMode !== 'gps' || !hasDestinationPin) {
    return false
  }
  if (!lastReroute) {
    return true
  }
  const moved = approxDistanceMeters(
    lastReroute.lat,
    lastReroute.lon,
    currentLat,
    currentLon,
  )
  return moved > minMoveMeters && nowMs - lastReroute.at > minCooldownMs
}
