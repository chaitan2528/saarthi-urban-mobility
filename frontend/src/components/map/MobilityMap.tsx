import { useEffect, useMemo, useState } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import {
  Circle,
  CircleMarker,
  MapContainer,
  Marker,
  Polyline,
  Popup,
  TileLayer,
  ZoomControl,
  useMap,
} from 'react-leaflet'
import type { JourneyOption } from '../../services/journeyService'
import type { PublicReport } from '../../services/reportService'
import type { TransitStop } from '../../services/transportService'
import { geoJsonToLatLngs } from '../../utils/mapUtils'
import { useI18n } from '../../i18n'

const SAMBHAJINAGAR_CENTER: [number, number] = [19.8762, 75.3433]

export interface RoutePolylineData {
  routeId: string
  label: string
  dataStatus: string
  positions: [number, number][]
  /** The source geometry is a stop chain unless a backend geometry is supplied explicitly. */
  visualizationKind?: 'verified_transit' | 'schematic_transit'
}

export interface GpsLocationState {
  lat: number
  lon: number
  accuracyMeters: number | null
  headingDeg: number | null
  updatedAt: number
}

export interface DestinationPinState {
  name: string
  lat: number
  lon: number
}

export interface MobilityMapProps {
  stops: TransitStop[]
  reports: PublicReport[]
  routePolylines: RoutePolylineData[]
  journeyOptions: JourneyOption[]
  selectedJourneyId: string | null
  userLocation: GpsLocationState | null
  originPin: DestinationPinState | null
  destinationPin: DestinationPinState | null
  followUserLocation: boolean
  recenterSignal: number
  showStops: boolean
  showRoutes: boolean
  showReports: boolean
  onSelectStop?: (stop: TransitStop) => void
  onSelectReport?: (report: PublicReport) => void
  className?: string
}

function createPinIcon(label: string, bgHex: string): L.DivIcon {
  return L.divIcon({
    className: 'saarthi-map-pin',
    html: `<div style="display:flex;align-items:center;justify-content:center;width:30px;height:30px;border-radius:9999px;background:${bgHex};color:#ffffff;font-weight:700;font-size:12px;border:2.5px solid #ffffff;box-shadow:0 3px 8px rgba(16,42,67,0.38);">${label}</div>`,
    iconSize: [30, 30],
    iconAnchor: [15, 15],
    popupAnchor: [0, -15],
  })
}

function createGpsDotIcon(headingDeg: number | null): L.DivIcon {
  const arrowHtml =
    headingDeg !== null && Number.isFinite(headingDeg)
      ? `<div style="position:absolute;top:-7px;left:50%;transform:translateX(-50%) rotate(${headingDeg}deg);transform-origin:50% 17px;width:0;height:0;border-left:5px solid transparent;border-right:5px solid transparent;border-bottom:8px solid #2563EB;"></div>`
      : ''
  return L.divIcon({
    className: 'saarthi-gps-dot',
    html: `<div style="position:relative;width:20px;height:20px;display:flex;align-items:center;justify-content:center;">${arrowHtml}<div style="width:16px;height:16px;border-radius:9999px;background:#2563EB;border:3px solid #ffffff;box-shadow:0 2px 6px rgba(37,99,235,0.5);"></div></div>`,
    iconSize: [20, 20],
    iconAnchor: [10, 10],
    popupAnchor: [0, -12],
  })
}

const ORIGIN_ICON = createPinIcon('A', '#102A43')
const DESTINATION_ICON = createPinIcon('B', '#6D28D9')

function getStopColor(status: string): string {
  switch (status) {
    case 'verified':
      return '#16A34A'
    case 'estimated':
      return '#06B6D4'
    case 'outdated':
    case 'unverified':
      return '#F59E0B'
    default:
      return '#64748B'
  }
}

function getReportColor(category: string): string {
  if (
    category.includes('wheelchair') ||
    category.includes('tactile') ||
    category.includes('bus_stop')
  ) {
    return '#6D28D9'
  }
  return '#DC2626'
}

interface MapViewportControllerProps {
  journeyLatLngs: [number, number][]
  userLocation: GpsLocationState | null
  followUserLocation: boolean
  recenterSignal: number
  originPin: DestinationPinState | null
  destinationPin: DestinationPinState | null
}

function MapViewportController({
  journeyLatLngs,
  userLocation,
  followUserLocation,
  recenterSignal,
  originPin,
  destinationPin,
}: MapViewportControllerProps) {
  const map = useMap()

  useEffect(() => {
    const timer = window.setTimeout(() => {
      map.invalidateSize()
    }, 100)
    return () => window.clearTimeout(timer)
  }, [map])

  useEffect(() => {
    if (journeyLatLngs.length >= 2) {
      const bounds = L.latLngBounds(journeyLatLngs)
      map.fitBounds(bounds, { padding: [48, 48], maxZoom: 15 })
    }
  }, [map, journeyLatLngs])

  useEffect(() => {
    if (originPin && journeyLatLngs.length < 2) {
      map.flyTo([originPin.lat, originPin.lon], 14, { duration: 0.5 })
    }
  }, [map, originPin, journeyLatLngs.length])

  useEffect(() => {
    if (destinationPin && journeyLatLngs.length < 2) {
      map.flyTo([destinationPin.lat, destinationPin.lon], 14, { duration: 0.5 })
    }
  }, [map, destinationPin, journeyLatLngs.length])

  useEffect(() => {
    if (followUserLocation && userLocation) {
      map.panTo([userLocation.lat, userLocation.lon], { animate: true })
    }
  }, [map, followUserLocation, userLocation])

  useEffect(() => {
    if (recenterSignal === 0) return
    if (userLocation) {
      map.flyTo([userLocation.lat, userLocation.lon], 15, { duration: 0.5 })
    } else if (journeyLatLngs.length >= 2) {
      map.fitBounds(L.latLngBounds(journeyLatLngs), { padding: [48, 48], maxZoom: 15 })
    } else if (destinationPin) {
      map.flyTo([destinationPin.lat, destinationPin.lon], 14, { duration: 0.5 })
    } else if (originPin) {
      map.flyTo([originPin.lat, originPin.lon], 14, { duration: 0.5 })
    } else {
      map.flyTo(SAMBHAJINAGAR_CENTER, 13, { duration: 0.5 })
    }
  }, [recenterSignal, map, userLocation, journeyLatLngs, originPin, destinationPin])

  return null
}

export function MobilityMap({
  stops,
  reports,
  routePolylines,
  journeyOptions,
  selectedJourneyId,
  userLocation,
  originPin,
  destinationPin,
  followUserLocation,
  recenterSignal,
  showStops,
  showRoutes,
  showReports,
  onSelectStop,
  onSelectReport,
  className = '',
}: MobilityMapProps) {
  const { t } = useI18n()
  const [tileError, setTileError] = useState(false)

  const mappableStops = useMemo(
    () =>
      stops.filter(
        (s): s is TransitStop & { latitude: number; longitude: number } =>
          s.has_coordinates &&
          typeof s.latitude === 'number' &&
          typeof s.longitude === 'number',
      ),
    [stops],
  )

  const mappableReports = useMemo(
    () =>
      reports.filter(
        (r): r is PublicReport & { latitude: number; longitude: number } =>
          typeof r.latitude === 'number' && typeof r.longitude === 'number',
      ),
    [reports],
  )

  const activeJourney = useMemo(
    () =>
      journeyOptions.find((j) => j.journey_id === selectedJourneyId) ??
      journeyOptions[0] ??
      null,
    [journeyOptions, selectedJourneyId],
  )

  const activeJourneyCoords = useMemo(
    () => geoJsonToLatLngs(activeJourney?.geometry ?? null),
    [activeJourney],
  )

  // Priority 1: Backend GeoJSON geometry; Priority 3: Schematic straight dashed line when only coords exist
  const hasBackendRoadGeometry = activeJourneyCoords.length >= 2
  const effectiveOriginCoord = useMemo<[number, number] | null>(() => {
    if (originPin) return [originPin.lat, originPin.lon]
    if (userLocation) return [userLocation.lat, userLocation.lon]
    return null
  }, [originPin, userLocation])

  const schematicCoords = useMemo<[number, number][]>(() => {
    if (!hasBackendRoadGeometry && effectiveOriginCoord && destinationPin) {
      return [effectiveOriginCoord, [destinationPin.lat, destinationPin.lon]]
    }
    return []
  }, [hasBackendRoadGeometry, effectiveOriginCoord, destinationPin])

  const originCoord: [number, number] | null = hasBackendRoadGeometry
    ? activeJourneyCoords[0]
    : originPin
      ? [originPin.lat, originPin.lon]
      : null
  const destinationCoord: [number, number] | null = hasBackendRoadGeometry
    ? activeJourneyCoords[activeJourneyCoords.length - 1]
    : destinationPin
      ? [destinationPin.lat, destinationPin.lon]
      : null

  const gpsIcon = useMemo(
    () => createGpsDotIcon(userLocation?.headingDeg ?? null),
    [userLocation?.headingDeg],
  )

  return (
    <div
      className={`relative h-[440px] w-full overflow-hidden rounded-[var(--radius-lg)] border border-[var(--color-border)] bg-[var(--color-surface)] sm:h-[540px] lg:h-[640px] ${className}`}
    >
      {tileError && (
        <div
          role="status"
          className="absolute top-3 left-3 z-[500] max-w-xs rounded-[var(--radius-md)] border border-[var(--color-warning-border)] bg-[var(--color-warning-bg)] px-3 py-2 text-[var(--text-xs)] text-[var(--color-warning-text)] shadow-sm"
        >
          OpenStreetMap tiles could not be loaded. Check your network connection; map markers and controls remain active.
        </div>
      )}

      <MapContainer
        center={SAMBHAJINAGAR_CENTER}
        zoom={13}
        zoomControl={false}
        scrollWheelZoom
        className="h-full w-full z-0"
      >
        <ZoomControl position="bottomright" />
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          eventHandlers={{
            tileerror: () => setTileError(true),
            tileload: () => setTileError(false),
          }}
        />

        <MapViewportController
          journeyLatLngs={
            hasBackendRoadGeometry ? activeJourneyCoords : schematicCoords
          }
          userLocation={userLocation}
          followUserLocation={followUserLocation}
          recenterSignal={recenterSignal}
          originPin={originPin}
          destinationPin={destinationPin}
        />

        {showRoutes &&
          routePolylines.map((route) => {
            if (route.positions.length < 2) return null
            const kind = route.visualizationKind ?? 'schematic_transit'
            const isVerifiedTransit = kind === 'verified_transit'
            return (
              <Polyline
                key={route.routeId}
                positions={route.positions}
                pathOptions={{
                  color: isVerifiedTransit ? '#102A43' : '#D97706',
                  weight: isVerifiedTransit ? 4 : 3,
                  opacity: isVerifiedTransit ? 0.85 : 0.75,
                  dashArray: isVerifiedTransit ? undefined : '4 8',
                  lineCap: 'round',
                }}
              >
                <Popup>
                  <div className="text-xs">
                    <p className="font-semibold text-[#102A43]">{route.label}</p>
                    <p className="mt-0.5 text-[#475569]">
                      {isVerifiedTransit
                        ? `${t('common.verified')} stop-sequence connection`
                        : `Schematic stop-sequence connection — stop coordinates are connected for orientation only; this is not verified road or bus geometry.`}
                    </p>
                    <p className="text-[#64748B]">{t('common.source')}: {route.dataStatus}</p>
                  </div>
                </Popup>
              </Polyline>
            )
          })}

        {hasBackendRoadGeometry && (
          <Polyline
            positions={activeJourneyCoords}
            pathOptions={{
              color: '#0891B2',
              weight: 5,
              opacity: 0.92,
              dashArray: '10 8',
              lineCap: 'round',
              lineJoin: 'round',
              className: 'saarthi-route-animated',
            }}
          >
            <Popup>
              <div className="text-xs">
                <p className="font-semibold text-[#102A43]">
                  {activeJourney?.label ?? t('explore.osrm')}
                </p>
                <p className="mt-0.5 text-[#475569]">
                  OSRM road-driving estimate ({activeJourney?.distance_km.toFixed(2)} km,{' '}
                  {activeJourney?.estimated_duration_min.toFixed(1)} min). Not a public transit timetable.
                </p>
              </div>
            </Popup>
          </Polyline>
        )}

        {schematicCoords.length === 2 && (
          <Polyline
            positions={schematicCoords}
            pathOptions={{
              color: '#64748B',
              weight: 3.5,
              opacity: 0.85,
              dashArray: '6 8',
              lineCap: 'round',
            }}
          >
            <Popup>
              <div className="text-xs">
                <p className="font-semibold text-[#102A43]">
                  {t('explore.straight')}
                </p>
                <p className="mt-0.5 text-[#475569]">
                  Not a navigable road route. Click Route Preview to request backend OSRM road routing.
                </p>
              </div>
            </Popup>
          </Polyline>
        )}

        {originCoord && (
          <Marker position={originCoord} icon={ORIGIN_ICON}>
            <Popup>
              <div className="text-xs">
                <p className="font-semibold text-[#102A43]">
                  {originPin?.name || t('planner.origin')}
                </p>
                <p className="mt-0.5 text-[#475569]">
                  {originCoord[0].toFixed(5)}, {originCoord[1].toFixed(5)}
                </p>
                <p className="mt-0.5 text-[#64748B]">{t('planner.origin')}</p>
              </div>
            </Popup>
          </Marker>
        )}

        {destinationCoord && (
          <Marker position={destinationCoord} icon={DESTINATION_ICON}>
            <Popup>
              <div className="text-xs">
                <p className="font-semibold text-[#102A43]">
                  {destinationPin?.name || t('planner.destination')}
                </p>
                <p className="mt-0.5 text-[#475569]">
                  {destinationCoord[0].toFixed(5)}, {destinationCoord[1].toFixed(5)}
                </p>
                <p className="mt-0.5 text-[#64748B]">{t('explore.destinationPin')}</p>
              </div>
            </Popup>
          </Marker>
        )}

        {userLocation && (
          <>
            {userLocation.accuracyMeters !== null && userLocation.accuracyMeters > 0 && (
              <Circle
                center={[userLocation.lat, userLocation.lon]}
                radius={Math.min(userLocation.accuracyMeters, 1500)}
                pathOptions={{
                  color: '#2563EB',
                  weight: 1,
                  opacity: 0.45,
                  fillColor: '#3B82F6',
                  fillOpacity: 0.14,
                  className: 'saarthi-gps-pulse-ring',
                }}
              />
            )}
            <Marker position={[userLocation.lat, userLocation.lon]} icon={gpsIcon}>
              <Popup>
                <div className="text-xs">
                  <p className="font-semibold text-[#102A43]">{t('explore.gps')}</p>
                  <p className="text-[#475569]">
                    {userLocation.lat.toFixed(5)}, {userLocation.lon.toFixed(5)}
                  </p>
                  {userLocation.accuracyMeters !== null && (
                    <p className="text-[#64748B]">
                      Accuracy: ±{Math.round(userLocation.accuracyMeters)} m
                    </p>
                  )}
                  {userLocation.headingDeg !== null && (
                    <p className="text-[#64748B]">
                      Heading: {Math.round(userLocation.headingDeg)}°
                    </p>
                  )}
                </div>
              </Popup>
            </Marker>
          </>
        )}

        {showStops &&
          mappableStops.map((stop) => (
            <CircleMarker
              key={stop.id}
              center={[stop.latitude, stop.longitude]}
              radius={7}
              pathOptions={{
                color: '#FFFFFF',
                weight: 2,
                fillColor: getStopColor(stop.data_quality.data_status),
                fillOpacity: 0.95,
              }}
              eventHandlers={{
                click: () => onSelectStop?.(stop),
              }}
            >
              <Popup>
                <div className="min-w-[180px] text-xs">
                  <p className="font-semibold text-[#102A43]">{stop.name}</p>
                  {stop.locality && (
                    <p className="text-[#475569]">{stop.locality}</p>
                  )}
                  <p className="mt-1">
                    <span className="font-medium">Status:</span>{' '}
                    {stop.data_quality.data_status}
                  </p>
                  <p>
                    <span className="font-medium">Wheelchair:</span>{' '}
                    {stop.wheelchair_boarding_status}
                  </p>
                  <p className="text-[#64748B]">
                    Source: {stop.data_quality.source.source_name}
                  </p>
                </div>
              </Popup>
            </CircleMarker>
          ))}

        {showReports &&
          mappableReports.map((report) => (
            <CircleMarker
              key={report.id}
              center={[report.latitude, report.longitude]}
              radius={7}
              pathOptions={{
                color: '#FFFFFF',
                weight: 2,
                fillColor: getReportColor(report.category),
                fillOpacity: 0.92,
              }}
              eventHandlers={{
                click: () => onSelectReport?.(report),
              }}
            >
              <Popup>
                <div className="min-w-[190px] text-xs">
                  <p className="font-semibold text-[#102A43]">{report.title}</p>
                  <p className="text-[#475569]">{report.category_name}</p>
                  <p className="mt-1">
                    <span className="font-medium">Report status:</span>{' '}
                    {report.status_name} ({report.data_status})
                  </p>
                  {report.location_name && (
                    <p className="text-[#64748B]">{report.location_name}</p>
                  )}
                </div>
              </Popup>
            </CircleMarker>
          ))}
      </MapContainer>
    </div>
  )
}
