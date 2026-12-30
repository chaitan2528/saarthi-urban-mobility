import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import {
  AlertTriangle,
  ArrowUpDown,
  Compass,
  Crosshair,
  Layers,
  LocateFixed,
  MapPin,
  Navigation,
  Radio,
  RefreshCw,
  Route as RouteIcon,
  ShieldAlert,
  Square,
  X,
} from 'lucide-react'
import {
  LocationAutocomplete,
  type SelectedLocationValue,
} from '../components/map/LocationAutocomplete'
import {
  MobilityMap,
  type DestinationPinState,
  type GpsLocationState,
  type RoutePolylineData,
} from '../components/map/MobilityMap'
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  type BadgeVariant,
} from '../components/ui'
import { ApiClientError } from '../services/apiClient'
import {
  planJourney,
  type JourneyOption,
  type JourneyPlanRequest,
  type JourneyPlanResponse,
} from '../services/journeyService'
import {
  fetchPublicReports,
  type PublicReport,
} from '../services/reportService'
import {
  fetchNearbyStops,
  fetchRouteStops,
  fetchTransportAgencies,
  fetchTransportRoutes,
  fetchTransportStops,
  type NearbyTransitStopItem,
  type TransitRouteSummary,
  type TransitStop,
  type TransportAgency,
} from '../services/transportService'
import {
  approxDistanceMeters,
  mapGeolocationErrorCode,
  shouldTriggerLiveReroute,
} from '../utils/mapUtils'

function statusVariant(status: string): BadgeVariant {
  const s = status.toLowerCase()
  if (s === 'verified') return 'success'
  if (s === 'estimated') return 'info'
  if (s === 'outdated' || s === 'unverified') return 'warning'
  return 'default'
}

function extractDestinationCoord(
  option: JourneyOption | null,
): [number, number] | null {
  const geom = option?.geometry
  if (!geom || geom.type !== 'LineString' || !Array.isArray(geom.coordinates)) {
    return null
  }
  const coords = geom.coordinates
  if (coords.length < 2) return null
  const last = coords[coords.length - 1]
  if (!Array.isArray(last) || last.length < 2) return null
  const lon = Number(last[0])
  const lat = Number(last[1])
  if (!Number.isFinite(lat) || !Number.isFinite(lon)) return null
  return [lat, lon]
}

export function ExplorePage() {
  const [agencies, setAgencies] = useState<TransportAgency[]>([])
  const [routes, setRoutes] = useState<TransitRouteSummary[]>([])
  const [stops, setStops] = useState<TransitStop[]>([])
  const [reports, setReports] = useState<PublicReport[]>([])
  const [routePolylines, setRoutePolylines] = useState<RoutePolylineData[]>([])

  const [isInitialLoading, setIsInitialLoading] = useState(true)
  const [dataErrors, setDataErrors] = useState<string[]>([])

  // Layer toggles
  const [showStops, setShowStops] = useState(true)
  const [showRoutes, setShowRoutes] = useState(true)
  const [showReports, setShowReports] = useState(true)

  // GPS & Live Tracking state
  const [userLocation, setUserLocation] = useState<GpsLocationState | null>(
    null,
  )
  const [isLocating, setIsLocating] = useState(false)
  const [isTracking, setIsTracking] = useState(false)
  const [followUserLocation, setFollowUserLocation] = useState(true)
  const [recenterSignal, setRecenterSignal] = useState(0)
  const [locationError, setLocationError] = useState<string | null>(null)
  const [nearbyStops, setNearbyStops] = useState<NearbyTransitStopItem[]>([])
  const [nearbyExcludedCount, setNearbyExcludedCount] = useState<number | null>(
    null,
  )

  const watchIdRef = useRef<number | null>(null)
  const lastGpsUpdateRef = useRef<GpsLocationState | null>(null)
  const lastRerouteRef = useRef<{ lat: number; lon: number; at: number } | null>(
    null,
  )
  const trackingContextRef = useRef<{
    originMode: 'manual' | 'gps'
    destinationPin: DestinationPinState | null
  }>({ originMode: 'manual', destinationPin: null })

  // Search, Origin Mode, Destination & Journey state
  const [originMode, setOriginMode] = useState<'manual' | 'gps'>('manual')
  const [origin, setOrigin] = useState('')
  const [destination, setDestination] = useState('')
  const [originPin, setOriginPin] = useState<SelectedLocationValue | null>(null)
  const [destinationPin, setDestinationPin] =
    useState<DestinationPinState | null>(null)
  const [isPlanning, setIsPlanning] = useState(false)
  const [journeyError, setJourneyError] = useState<string | null>(null)
  const [journeyResult, setJourneyResult] =
    useState<JourneyPlanResponse | null>(null)
  const [selectedJourneyId, setSelectedJourneyId] = useState<string | null>(
    null,
  )

  // Selected feature details
  const [selectedStop, setSelectedStop] = useState<TransitStop | null>(null)
  const [selectedReport, setSelectedReport] = useState<PublicReport | null>(
    null,
  )

  useEffect(() => {
    trackingContextRef.current = { originMode, destinationPin }
  }, [originMode, destinationPin])

  const stopTracking = useCallback(() => {
    if (watchIdRef.current !== null && 'geolocation' in navigator) {
      navigator.geolocation.clearWatch(watchIdRef.current)
      watchIdRef.current = null
    }
    setIsTracking(false)
  }, [])

  useEffect(() => {
    return () => {
      if (watchIdRef.current !== null && 'geolocation' in navigator) {
        navigator.geolocation.clearWatch(watchIdRef.current)
        watchIdRef.current = null
      }
    }
  }, [])

  const loadMapData = useCallback(async (showSpinner = true) => {
    if (showSpinner) {
      setIsInitialLoading(true)
    }
    const errs: string[] = []

    const [agRes, rtRes, stRes, rpRes] = await Promise.allSettled([
      fetchTransportAgencies({ limit: 50 }),
      fetchTransportRoutes({ limit: 50 }),
      fetchTransportStops({ limit: 100 }),
      fetchPublicReports({ limit: 100 }),
    ])

    if (agRes.status === 'fulfilled') {
      setAgencies(agRes.value.agencies)
    } else {
      errs.push(
        agRes.reason instanceof ApiClientError
          ? `Agencies: ${agRes.reason.detail}`
          : 'Failed to load transport agencies.',
      )
    }

    if (rtRes.status === 'fulfilled') {
      const loadedRoutes = rtRes.value.routes
      setRoutes(loadedRoutes)

      if (loadedRoutes.length > 0) {
        const stopChains = await Promise.allSettled(
          loadedRoutes.slice(0, 15).map((r) => fetchRouteStops(r.id)),
        )
        const polylines: RoutePolylineData[] = []
        stopChains.forEach((res, idx) => {
          if (res.status === 'fulfilled') {
            const routeMeta = loadedRoutes[idx]
            const positions: [number, number][] = res.value.stops
              .filter(
                (item) =>
                  item.stop.has_coordinates &&
                  typeof item.stop.latitude === 'number' &&
                  typeof item.stop.longitude === 'number',
              )
              .map((item) => [
                item.stop.latitude as number,
                item.stop.longitude as number,
              ])
            if (positions.length >= 2) {
              polylines.push({
                routeId: routeMeta.id,
                label: routeMeta.route_number
                  ? `${routeMeta.route_number} — ${routeMeta.route_name}`
                  : routeMeta.route_name,
                dataStatus: routeMeta.data_quality.data_status,
                positions,
                // This endpoint returns ordered stop coordinates, not a verified route LineString.
                visualizationKind: 'schematic_transit',
              })
            }
          }
        })
        setRoutePolylines(polylines)
      } else {
        setRoutePolylines([])
      }
    } else {
      errs.push(
        rtRes.reason instanceof ApiClientError
          ? `Routes: ${rtRes.reason.detail}`
          : 'Failed to load transport routes.',
      )
    }

    if (stRes.status === 'fulfilled') {
      setStops(stRes.value.stops)
    } else {
      errs.push(
        stRes.reason instanceof ApiClientError
          ? `Stops: ${stRes.reason.detail}`
          : 'Failed to load transit stops.',
      )
    }

    if (rpRes.status === 'fulfilled') {
      setReports(rpRes.value.items)
    } else {
      errs.push(
        rpRes.reason instanceof ApiClientError
          ? `Reports: ${rpRes.reason.detail}`
          : 'Failed to load community reports.',
      )
    }

    setDataErrors(errs)
    setIsInitialLoading(false)
  }, [])

  useEffect(() => {
    let active = true
    Promise.resolve()
      .then(() => {
        if (active) {
          return loadMapData(false)
        }
        return undefined
      })
      .catch(() => undefined)
    return () => {
      active = false
    }
  }, [loadMapData])

  const mappableStopsCount = useMemo(
    () =>
      stops.filter(
        (s) =>
          s.has_coordinates &&
          typeof s.latitude === 'number' &&
          typeof s.longitude === 'number',
      ).length,
    [stops],
  )

  const unmappedStopsCount = stops.length - mappableStopsCount

  const mappableReportsCount = useMemo(
    () =>
      reports.filter(
        (r) => typeof r.latitude === 'number' && typeof r.longitude === 'number',
      ).length,
    [reports],
  )

  const handleLocateMe = () => {
    setLocationError(null)
    if (!('geolocation' in navigator)) {
      setLocationError('Geolocation is not supported by this browser.')
      return
    }

    setIsLocating(true)
    navigator.geolocation.getCurrentPosition(
      async (position) => {
        const nextLoc: GpsLocationState = {
          lat: position.coords.latitude,
          lon: position.coords.longitude,
          accuracyMeters: Number.isFinite(position.coords.accuracy)
            ? position.coords.accuracy
            : null,
          headingDeg:
            position.coords.heading !== null &&
            Number.isFinite(position.coords.heading)
              ? position.coords.heading
              : null,
          updatedAt: Date.now(),
        }
        lastGpsUpdateRef.current = nextLoc
        setUserLocation(nextLoc)
        setOriginMode('gps')
        setRecenterSignal((n) => n + 1)
        setIsLocating(false)

        try {
          const nearby = await fetchNearbyStops({
            latitude: nextLoc.lat,
            longitude: nextLoc.lon,
            radius_km: 3.0,
            limit: 10,
          })
          setNearbyStops(nearby.stops)
          setNearbyExcludedCount(nearby.excluded_missing_coordinates_count)
        } catch (err) {
          setLocationError(
            err instanceof ApiClientError
              ? `Nearby stops lookup failed: ${err.detail}`
              : 'Could not query nearby stops.',
          )
        }
      },
      (err) => {
        setIsLocating(false)
        setLocationError(mapGeolocationErrorCode(err.code))
      },
      {
        enableHighAccuracy: true,
        timeout: 10000,
        maximumAge: 30000,
      },
    )
  }

  const executeJourneyRequest = useCallback(
    async (payload: JourneyPlanRequest) => {
      setIsPlanning(true)
      setJourneyError(null)
      try {
        const response = await planJourney(payload)
        setJourneyResult(response)
        const chosen =
          response.recommended_journey ?? response.journeys[0] ?? null
        setSelectedJourneyId(chosen?.journey_id ?? null)

        const destCoord = extractDestinationCoord(chosen)
        if (destCoord) {
          setDestinationPin({
            name: response.destination,
            lat: destCoord[0],
            lon: destCoord[1],
          })
        }
      } catch (err) {
        setJourneyResult(null)
        setSelectedJourneyId(null)
        setJourneyError(
          err instanceof ApiClientError
            ? err.detail
            : 'Unable to calculate journey route.',
        )
      } finally {
        setIsPlanning(false)
      }
    },
    [setDestinationPin],
  )

  const handleStartTracking = () => {
    setLocationError(null)
    if (!('geolocation' in navigator)) {
      setLocationError('Geolocation is not supported by this browser.')
      return
    }
    if (watchIdRef.current !== null) return

    setOriginMode('gps')
    setIsTracking(true)
    watchIdRef.current = navigator.geolocation.watchPosition(
      (position) => {
        const now = Date.now()
        const prev = lastGpsUpdateRef.current
        const lat = position.coords.latitude
        const lon = position.coords.longitude

        if (prev) {
          const movedMeters = approxDistanceMeters(prev.lat, prev.lon, lat, lon)
          if (movedMeters < 5 && now - prev.updatedAt < 2500) {
            return
          }
        }

        const nextLoc: GpsLocationState = {
          lat,
          lon,
          accuracyMeters: Number.isFinite(position.coords.accuracy)
            ? position.coords.accuracy
            : null,
          headingDeg:
            position.coords.heading !== null &&
            Number.isFinite(position.coords.heading)
              ? position.coords.heading
              : null,
          updatedAt: now,
        }
        lastGpsUpdateRef.current = nextLoc
        setUserLocation(nextLoc)

        // Automatic rerouting ONLY when user explicitly selected GPS as journey origin
        const trackingContext = trackingContextRef.current
        const currentDestination = trackingContext.destinationPin
        if (
          currentDestination &&
          shouldTriggerLiveReroute({
            originMode: trackingContext.originMode,
            hasDestinationPin: true,
            currentLat: lat,
            currentLon: lon,
            lastReroute: lastRerouteRef.current,
            nowMs: now,
          })
        ) {
          lastRerouteRef.current = { lat, lon, at: now }
          void executeJourneyRequest({
            origin: { name: 'Current GPS Location', lat, lon },
            destination: {
              name: currentDestination.name,
              lat: currentDestination.lat,
              lon: currentDestination.lon,
            },
            travel_preference: 'balanced',
            budget_preference: 'any',
            accessibility_requirements: {
              wheelchair: false,
              avoid_stairs: false,
              minimize_walking: false,
            },
          })
        }
      },
      (err) => {
        setLocationError(mapGeolocationErrorCode(err.code))
        if (err.code === err.PERMISSION_DENIED) {
          stopTracking()
        }
      },
      {
        enableHighAccuracy: true,
        timeout: 12000,
        maximumAge: 5000,
      },
    )
  }

  const handleRoutePreview = (event?: React.FormEvent<HTMLFormElement>) => {
    event?.preventDefault()
    const trimmedOrigin = origin.trim()
    const trimmedDest = destination.trim()

    const originInput: JourneyPlanRequest['origin'] | null =
      originMode === 'gps' && userLocation
        ? {
            name: 'Current GPS Location',
            lat: userLocation.lat,
            lon: userLocation.lon,
          }
        : originPin
          ? { name: originPin.name, lat: originPin.lat, lon: originPin.lon }
          : trimmedOrigin.length >= 2
            ? trimmedOrigin
            : null

    const destInput: JourneyPlanRequest['destination'] | null = destinationPin
      ? {
          name: destinationPin.name,
          lat: destinationPin.lat,
          lon: destinationPin.lon,
        }
      : trimmedDest.length >= 2
        ? trimmedDest
        : null

    if (!originInput) {
      setJourneyError(
        'Enter an origin (at least 2 characters) or click Locate Me to use your GPS location.',
      )
      return
    }
    if (!destInput) {
      setJourneyError(
        'Enter a destination (at least 2 characters) or select a stop on the map.',
      )
      return
    }

    if (userLocation) {
      lastRerouteRef.current = {
        lat: userLocation.lat,
        lon: userLocation.lon,
        at: Date.now(),
      }
    }

    void executeJourneyRequest({
      origin: originInput,
      destination: destInput,
      travel_preference: 'balanced',
      budget_preference: 'any',
      accessibility_requirements: {
        wheelchair: false,
        avoid_stairs: false,
        minimize_walking: false,
      },
    })
  }

  const handleClearDestination = () => {
    setDestination('')
    setDestinationPin(null)
    setJourneyResult(null)
    setSelectedJourneyId(null)
    setJourneyError(null)
    lastRerouteRef.current = null
  }

  const handleSelectStop = (stop: TransitStop) => {
    setSelectedReport(null)
    setSelectedStop(stop)
  }

  const handleSelectReport = (report: PublicReport) => {
    setSelectedStop(null)
    setSelectedReport(report)
  }

  const activeJourney = useMemo(
    () =>
      journeyResult?.journeys.find((j) => j.journey_id === selectedJourneyId) ??
      journeyResult?.journeys[0] ??
      null,
    [journeyResult, selectedJourneyId],
  )

  const hasPoorAccuracy =
    userLocation?.accuracyMeters !== null &&
    userLocation?.accuracyMeters !== undefined &&
    userLocation.accuracyMeters > 200

  return (
    <section
      aria-labelledby="explore-map-heading"
      className="flex flex-col gap-5 py-4"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h1
              id="explore-map-heading"
              className="text-[var(--text-2xl)] font-bold leading-[var(--leading-tight)] text-[var(--color-navy)]"
            >
              Interactive Mobility Map
            </h1>
            <Badge variant={isTracking ? 'success' : 'info'} size="sm" dot>
              {isTracking ? 'LIVE TRACKING' : 'PREVIEW MODE'}
            </Badge>
          </div>
          <p className="mt-1 text-[var(--text-sm)] text-[var(--color-text-secondary)]">
            Explore recorded stops, community reports, GPS navigation preview,
            and OSRM road-driving estimates in Chhatrapati Sambhajinagar.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button
            type="button"
            variant="secondary"
            size="sm"
            onClick={handleLocateMe}
            isLoading={isLocating}
            leftIcon={<Crosshair className="h-4 w-4" aria-hidden="true" />}
          >
            {isLocating ? 'Locating...' : 'Locate Me'}
          </Button>

          {!isTracking ? (
            <Button
              type="button"
              variant="accent"
              size="sm"
              onClick={handleStartTracking}
              leftIcon={<Radio className="h-4 w-4" aria-hidden="true" />}
            >
              Start Tracking
            </Button>
          ) : (
            <Button
              type="button"
              variant="danger"
              size="sm"
              onClick={stopTracking}
              leftIcon={<Square className="h-3.5 w-3.5" aria-hidden="true" />}
            >
              Stop Tracking
            </Button>
          )}

          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => setRecenterSignal((n) => n + 1)}
            leftIcon={<LocateFixed className="h-4 w-4" aria-hidden="true" />}
          >
            Recenter Map
          </Button>

          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={() => void loadMapData(true)}
            isLoading={isInitialLoading}
            leftIcon={<RefreshCw className="h-4 w-4" aria-hidden="true" />}
          >
            Refresh
          </Button>
        </div>
      </div>

      {isTracking && (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-[var(--radius-md)] border border-[var(--color-info-border)] bg-[var(--color-info-bg)] px-3.5 py-2 text-[var(--text-xs)] text-[var(--color-info-text)]">
          <span className="flex items-center gap-2 font-medium">
            <Compass className="h-4 w-4" aria-hidden="true" />
            Live GPS tracking is active. Coordinates stay in your browser unless you run Route Preview or Nearby Stops.
          </span>
          <label className="inline-flex items-center gap-1.5 font-medium">
            <input
              type="checkbox"
              checked={followUserLocation}
              onChange={(e) => setFollowUserLocation(e.target.checked)}
              className="h-3.5 w-3.5 rounded"
            />
            <span>Follow my location</span>
          </label>
        </div>
      )}

      {hasPoorAccuracy && userLocation?.accuracyMeters && (
        <div
          role="status"
          className="flex items-center gap-2 rounded-[var(--radius-md)] border border-[var(--color-warning-border)] bg-[var(--color-warning-bg)] px-3 py-2 text-[var(--text-xs)] text-[var(--color-warning-text)]"
        >
          <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>
            Low GPS accuracy (±{Math.round(userLocation.accuracyMeters)} m). Move outdoors or wait for a clearer signal.
          </span>
        </div>
      )}

      {dataErrors.length > 0 && (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-[var(--radius-md)] border border-[var(--color-warning-border)] bg-[var(--color-warning-bg)] p-3 text-[var(--text-xs)] text-[var(--color-warning-text)]"
        >
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <div>
            <p className="font-semibold">Some backend datasets could not be loaded:</p>
            <ul className="mt-1 list-disc pl-4">
              {dataErrors.map((err) => (
                <li key={err}>{err}</li>
              ))}
            </ul>
          </div>
        </div>
      )}

      {locationError && (
        <div
          role="alert"
          className="flex items-center gap-2 rounded-[var(--radius-md)] border border-[var(--color-error-border)] bg-[var(--color-error-bg)] px-3 py-2 text-[var(--text-xs)] text-[var(--color-error-text)]"
        >
          <ShieldAlert className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{locationError}</span>
        </div>
      )}

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[360px_1fr]">
        {/* Left Sidebar */}
        <div className="order-2 flex flex-col gap-4 lg:order-1">
          <Card>
            <CardHeader className="pb-3">
              <h2 className="text-[var(--text-base)] font-semibold text-[var(--color-navy)]">
                Navigation &amp; Route Preview
              </h2>
              <CardDescription>
                Uses your GPS location (if enabled) or typed locations with backend OSRM estimates.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form
                onSubmit={handleRoutePreview}
                noValidate
                className="flex flex-col gap-3"
              >
                <div className="flex items-center gap-2 rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-surface)] p-1 text-[var(--text-xs)]">
                  <button
                    type="button"
                    onClick={() => setOriginMode('manual')}
                    className={`flex-1 rounded-[var(--radius-sm)] px-2.5 py-1.5 font-medium transition-colors ${
                      originMode === 'manual'
                        ? 'bg-[var(--color-white)] text-[var(--color-navy)] shadow-xs'
                        : 'text-[var(--color-text-secondary)] hover:text-[var(--color-navy)]'
                    }`}
                  >
                    Manual Origin
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setOriginMode('gps')
                      if (!userLocation) {
                        handleLocateMe()
                      }
                    }}
                    className={`flex-1 rounded-[var(--radius-sm)] px-2.5 py-1.5 font-medium transition-colors ${
                      originMode === 'gps'
                        ? 'bg-[var(--color-white)] text-[var(--color-navy)] shadow-xs'
                        : 'text-[var(--color-text-secondary)] hover:text-[var(--color-navy)]'
                    }`}
                  >
                    Current GPS
                  </button>
                </div>

                {originMode === 'manual' ? (
                  <LocationAutocomplete
                    label="Origin"
                    placeholder="Search starting place (e.g. MIT, CIDCO)"
                    value={origin}
                    selectedLocation={originPin}
                    onChangeText={(text) => {
                      setOrigin(text)
                      setOriginPin(null)
                      setJourneyResult(null)
                    }}
                    onSelectLocation={(loc) => {
                      setOrigin(loc.name)
                      setOriginPin(loc)
                      setJourneyError(null)
                    }}
                    onClearSelection={() => {
                      setOrigin('')
                      setOriginPin(null)
                      setJourneyResult(null)
                    }}
                    leftIcon={<MapPin className="h-4 w-4" aria-hidden="true" />}
                  />
                ) : (
                  <div className="rounded-[var(--radius-md)] border border-[var(--color-info-border)] bg-[var(--color-info-bg)] px-3 py-2 text-[var(--text-xs)] text-[var(--color-info-text)]">
                    {userLocation
                      ? `Using GPS (${userLocation.lat.toFixed(4)}, ${userLocation.lon.toFixed(4)})${
                          userLocation.accuracyMeters !== null
                            ? ` ±${Math.round(userLocation.accuracyMeters)} m`
                            : ''
                        }`
                      : 'Waiting for GPS fix — click Locate Me above.'}
                  </div>
                )}
                <div className="flex justify-end">
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={() => {
                      setOrigin(destination)
                      setDestination(origin)
                      setOriginPin(destinationPin)
                      setDestinationPin(originPin)
                    }}
                    leftIcon={
                      <ArrowUpDown className="h-3.5 w-3.5" aria-hidden="true" />
                    }
                  >
                    Swap
                  </Button>
                </div>
                <LocationAutocomplete
                  label="Destination"
                  placeholder="Search destination (e.g. Railway Station)"
                  value={destination}
                  selectedLocation={destinationPin}
                  onChangeText={(text) => {
                    setDestination(text)
                    setDestinationPin(null)
                    setJourneyResult(null)
                  }}
                  onSelectLocation={(loc) => {
                    setDestination(loc.name)
                    setDestinationPin(loc)
                    setJourneyError(null)
                  }}
                  onClearSelection={handleClearDestination}
                  leftIcon={
                    <Navigation className="h-4 w-4" aria-hidden="true" />
                  }
                />

                <div className="flex flex-wrap gap-2">
                  <Button
                    type="submit"
                    variant="primary"
                    size="md"
                    className="flex-1"
                    isLoading={isPlanning}
                    leftIcon={<RouteIcon className="h-4 w-4" aria-hidden="true" />}
                  >
                    {isPlanning ? 'Routing...' : 'Route Preview'}
                  </Button>

                  {(destination || destinationPin || journeyResult) && (
                    <Button
                      type="button"
                      variant="secondary"
                      size="md"
                      onClick={handleClearDestination}
                      aria-label="Clear Destination"
                      leftIcon={<X className="h-4 w-4" aria-hidden="true" />}
                    >
                      Clear
                    </Button>
                  )}
                </div>
              </form>

              {journeyError && (
                <p
                  role="alert"
                  className="mt-3 rounded-[var(--radius-md)] border border-[var(--color-error-border)] bg-[var(--color-error-bg)] p-2.5 text-[var(--text-xs)] text-[var(--color-error-text)]"
                >
                  {journeyError}
                </p>
              )}

              {(journeyResult || (userLocation && destinationPin)) && (
                <div className="mt-3 flex flex-col gap-2 border-t border-[var(--color-border)] pt-3 text-[var(--text-xs)]">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-[var(--color-navy)]">
                      Journey Information
                    </span>
                    <Badge
                      variant={activeJourney?.geometry ? 'info' : 'default'}
                      size="sm"
                    >
                      {activeJourney?.geometry
                        ? 'OSRM road estimate'
                        : 'Schematic preview'}
                    </Badge>
                  </div>

                  <dl className="grid grid-cols-1 gap-1 text-[var(--color-text-secondary)]">
                    <div>
                      <dt className="inline font-medium text-[var(--color-navy)]">
                        Origin:{' '}
                      </dt>
                      <dd className="inline">
                        {journeyResult?.origin ??
                          (origin.trim() || 'Current GPS Location')}
                      </dd>
                    </div>
                    <div>
                      <dt className="inline font-medium text-[var(--color-navy)]">
                        Destination:{' '}
                      </dt>
                      <dd className="inline">
                        {journeyResult?.destination ??
                          destinationPin?.name ??
                          destination}
                      </dd>
                    </div>
                    <div>
                      <dt className="inline font-medium text-[var(--color-navy)]">
                        Distance:{' '}
                      </dt>
                      <dd className="inline tabular-nums">
                        {activeJourney
                          ? `${activeJourney.distance_km.toFixed(2)} km`
                          : 'Unavailable (schematic preview)'}
                      </dd>
                    </div>
                    <div>
                      <dt className="inline font-medium text-[var(--color-navy)]">
                        Est. Duration:{' '}
                      </dt>
                      <dd className="inline tabular-nums">
                        {activeJourney
                          ? `${activeJourney.estimated_duration_min.toFixed(1)} min`
                          : 'Unavailable'}
                      </dd>
                    </div>
                  </dl>

                  {journeyResult?.journeys.map((opt) => {
                    const active = opt.journey_id === selectedJourneyId
                    return (
                      <button
                        key={opt.journey_id}
                        type="button"
                        onClick={() => setSelectedJourneyId(opt.journey_id)}
                        className={`rounded-[var(--radius-md)] border p-2 text-left transition-colors ${
                          active
                            ? 'border-[var(--color-accent-hover)] bg-[var(--color-info-bg)]'
                            : 'border-[var(--color-border)] bg-[var(--color-surface)] hover:border-[var(--color-border-strong)]'
                        }`}
                      >
                        <p className="font-semibold text-[var(--color-navy)]">
                          {opt.label}
                        </p>
                        <p className="mt-0.5 tabular-nums text-[var(--color-text-secondary)]">
                          {opt.estimated_duration_min.toFixed(1)} min •{' '}
                          {opt.distance_km.toFixed(2)} km • Fare:{' '}
                          {opt.estimated_cost ? 'Available' : 'Unavailable'}
                        </p>
                      </button>
                    )
                  })}

                  {journeyResult && journeyResult.warnings.length > 0 && (
                    <ul className="list-disc space-y-0.5 pl-4 text-[var(--color-warning-text)]">
                      {journeyResult.warnings.map((w) => (
                        <li key={w}>{w}</li>
                      ))}
                    </ul>
                  )}
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-3">
              <div className="flex items-center gap-2">
                <Layers className="h-4 w-4 text-[var(--color-navy)]" aria-hidden="true" />
                <h2 className="text-[var(--text-base)] font-semibold text-[var(--color-navy)]">
                  Map Layers
                </h2>
              </div>
            </CardHeader>
            <CardContent className="flex flex-col gap-2.5 text-[var(--text-sm)]">
              <label className="flex items-center justify-between gap-2">
                <span className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    checked={showStops}
                    onChange={(e) => setShowStops(e.target.checked)}
                    className="h-4 w-4 rounded border-[var(--color-border-strong)]"
                  />
                  <span>Public transport stops</span>
                </span>
                <Badge variant="default" size="sm">
                  {mappableStopsCount}
                </Badge>
              </label>
              {unmappedStopsCount > 0 && (
                <p className="pl-6 text-[var(--text-xs)] text-[var(--color-text-muted)]">
                  {unmappedStopsCount} stop(s) omitted due to missing coordinates.
                </p>
              )}

              <label className="flex items-center justify-between gap-2">
                <span className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    checked={showRoutes}
                    onChange={(e) => setShowRoutes(e.target.checked)}
                    disabled={routePolylines.length === 0}
                    className="h-4 w-4 rounded border-[var(--color-border-strong)]"
                  />
                  <span>Public transport routes</span>
                </span>
                <Badge variant="default" size="sm">
                  {routePolylines.length}
                </Badge>
              </label>
              {routePolylines.length === 0 && (
                <p className="pl-6 text-[var(--text-xs)] text-[var(--color-text-muted)]">
                  {routes.length} route(s) in database; 0 with mappable stop coordinates.
                </p>
              )}

              <label className="flex items-center justify-between gap-2">
                <span className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    checked={showReports}
                    onChange={(e) => setShowReports(e.target.checked)}
                    className="h-4 w-4 rounded border-[var(--color-border-strong)]"
                  />
                  <span>Community road reports</span>
                </span>
                <Badge variant="default" size="sm">
                  {mappableReportsCount}
                </Badge>
              </label>

              <div className="flex items-center justify-between gap-2 opacity-75">
                <span className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    checked={false}
                    disabled
                    aria-label="Traffic conditions unavailable"
                    className="h-4 w-4 rounded border-[var(--color-border-strong)]"
                  />
                  <span>Traffic conditions</span>
                </span>
                <Badge variant="default" size="sm">
                  Unavailable
                </Badge>
              </div>
              <p className="pl-6 text-[var(--text-xs)] text-[var(--color-text-muted)]">
                Live traffic feed is not integrated.
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-2">
              <h2 className="text-[var(--text-sm)] font-semibold text-[var(--color-navy)]">
                Map Legend &amp; Provenance
              </h2>
            </CardHeader>
            <CardContent className="grid grid-cols-2 gap-2 text-[var(--text-xs)] text-[var(--color-text-secondary)]">
              <div className="flex items-center gap-2">
                <span className="h-3 w-3 rounded-full border-2 border-white bg-[#2563EB] shadow-xs" />
                <span>Your GPS dot</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="h-3 w-3 rounded-full bg-[#6D28D9]" />
                <span>Destination pin</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="h-3 w-3 rounded-full bg-[#16A34A]" />
                <span>Verified stop</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="h-3 w-3 rounded-full bg-[#06B6D4]" />
                <span>Estimated stop</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="h-3 w-3 rounded-full bg-[#F59E0B]" />
                <span>Unverified / Outdated</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="h-3 w-3 rounded-full bg-[#DC2626]" />
                <span>Road issue report</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="h-0.5 w-4 border-t-2 border-dashed border-[#0891B2]" />
                <span>OSRM road estimate</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="h-0.5 w-4 border-t-2 border-[#102A43]" />
                <span>Verified transit geometry (when supplied)</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="h-0.5 w-4 border-t-2 border-dotted border-[#D97706]" />
                <span>Schematic stop chain (current feed)</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="h-0.5 w-4 border-t-2 border-dashed border-[#64748B]" />
                <span>Straight-line preview</span>
              </div>
            </CardContent>
          </Card>

          {(selectedStop || selectedReport || nearbyStops.length > 0) && (
            <Card>
              <CardHeader className="pb-2">
                <h2 className="text-[var(--text-sm)] font-semibold text-[var(--color-navy)]">
                  {selectedStop
                    ? 'Selected Stop Details'
                    : selectedReport
                      ? 'Selected Report Details'
                      : 'Nearby Stops'}
                </h2>
              </CardHeader>
              <CardContent className="text-[var(--text-xs)] text-[var(--color-text-secondary)]">
                {selectedStop && (
                  <div className="flex flex-col gap-2">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-[var(--color-navy)]">
                        {selectedStop.name}
                      </span>
                      <Badge
                        variant={statusVariant(
                          selectedStop.data_quality.data_status,
                        )}
                        size="sm"
                      >
                        {selectedStop.data_quality.data_status}
                      </Badge>
                    </div>
                    {selectedStop.locality && (
                      <p>Locality: {selectedStop.locality}</p>
                    )}
                    <p>
                      Wheelchair boarding:{' '}
                      {selectedStop.wheelchair_boarding_status}
                    </p>
                    <p>Source: {selectedStop.data_quality.source.source_name}</p>
                    {selectedStop.has_coordinates &&
                      selectedStop.latitude !== null &&
                      selectedStop.longitude !== null && (
                        <Button
                          type="button"
                          variant="secondary"
                          size="sm"
                          onClick={() => {
                            setDestination(selectedStop.name)
                            setDestinationPin({
                              name: selectedStop.name,
                              lat: selectedStop.latitude as number,
                              lon: selectedStop.longitude as number,
                            })
                          }}
                        >
                          Set as Destination
                        </Button>
                      )}
                  </div>
                )}

                {selectedReport && (
                  <div className="flex flex-col gap-1.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-[var(--color-navy)]">
                        {selectedReport.title}
                      </span>
                      <Badge
                        variant={statusVariant(selectedReport.data_status)}
                        size="sm"
                      >
                        {selectedReport.status_name}
                      </Badge>
                    </div>
                    <p>{selectedReport.category_name}</p>
                    <p>{selectedReport.description}</p>
                    {selectedReport.location_name && (
                      <p className="text-[var(--color-text-muted)]">
                        Location: {selectedReport.location_name}
                      </p>
                    )}
                  </div>
                )}

                {!selectedStop && !selectedReport && nearbyStops.length > 0 && (
                  <div className="flex flex-col gap-1.5">
                    {nearbyStops.map((item) => (
                      <button
                        key={item.stop.id}
                        type="button"
                        onClick={() => handleSelectStop(item.stop)}
                        className="flex items-center justify-between rounded border border-[var(--color-border)] px-2.5 py-1.5 text-left hover:bg-[var(--color-surface)]"
                      >
                        <span className="font-medium text-[var(--color-navy)]">
                          {item.stop.name}
                        </span>
                        <span className="tabular-nums text-[var(--color-text-muted)]">
                          {item.distance_km.toFixed(2)} km
                        </span>
                      </button>
                    ))}
                    {nearbyExcludedCount !== null && nearbyExcludedCount > 0 && (
                      <p className="text-[var(--color-text-muted)]">
                        {nearbyExcludedCount} stop(s) without coordinates were excluded.
                      </p>
                    )}
                  </div>
                )}
              </CardContent>
            </Card>
          )}
        </div>

        {/* Main Map Area */}
        <div className="order-1 flex flex-col gap-3 lg:order-2">
          <MobilityMap
            stops={stops}
            reports={reports}
            routePolylines={routePolylines}
            journeyOptions={journeyResult?.journeys ?? []}
            selectedJourneyId={selectedJourneyId}
            userLocation={userLocation}
            originPin={originPin}
            destinationPin={destinationPin}
            followUserLocation={followUserLocation}
            recenterSignal={recenterSignal}
            showStops={showStops}
            showRoutes={showRoutes}
            showReports={showReports}
            onSelectStop={handleSelectStop}
            onSelectReport={handleSelectReport}
          />

          <div className="flex flex-wrap items-center justify-between gap-2 text-[var(--text-xs)] text-[var(--color-text-muted)]">
            <span>
              Agencies loaded: {agencies.length} • Routes: {routes.length} •
              Stops: {stops.length} • Reports: {reports.length}
            </span>
            <span>Map data © OpenStreetMap contributors</span>
          </div>
        </div>
      </div>
    </section>
  )
}
