import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import {
  AlertTriangle,
  ArrowLeft,
  ArrowUpDown,
  Clock,
  Info,
  MapPin,
  Navigation,
  Route as RouteIcon,
  ShieldAlert,
} from 'lucide-react'
import {
  LocationAutocomplete,
  type SelectedLocationValue,
} from '../components/map/LocationAutocomplete'
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
} from '../components/ui'
import type { BadgeVariant } from '../components/ui'
import { ApiClientError } from '../services/apiClient'
import {
  mapDraftToJourneyRequest,
  planJourney,
} from '../services/journeyService'
import type {
  JourneyOption,
  JourneyPlanRequest,
  JourneyPlanResponse,
} from '../services/journeyService'
import type { JourneyDraftState, TravelPreference } from '../types/journeyDraft'
import { useI18n } from '../i18n'

const TRAVEL_PREF_OPTIONS: TravelPreference[] = [
  'balanced',
  'fastest',
  'cheapest',
  'fewest_transfers',
  'most_accessible',
]

function getStatusBadgeVariant(status: string): BadgeVariant {
  const normalized = status.toLowerCase()
  if (normalized === 'verified') return 'success'
  if (normalized === 'estimated') return 'info'
  if (normalized === 'outdated' || normalized === 'unverified') return 'warning'
  return 'default'
}

function formatBooleanState(value: boolean | null | undefined): string {
  if (value === true) return 'Verified yes'
  if (value === false) return 'Verified no'
  return 'Unknown / Unverified'
}

function formatModeLabel(mode: string): string {
  return mode.replace(/_/g, ' ')
}

export function PlannerPage() {
  const { t } = useI18n()
  const location = useLocation()
  const draft = (location.state as JourneyDraftState | null) ?? null
  const initialRequest = mapDraftToJourneyRequest(draft ?? {})

  const initialOriginText =
    typeof initialRequest.origin === 'string'
      ? initialRequest.origin
      : initialRequest.origin.name
  const initialDestText =
    typeof initialRequest.destination === 'string'
      ? initialRequest.destination
      : initialRequest.destination.name

  const [origin, setOrigin] = useState(initialOriginText)
  const [destination, setDestination] = useState(initialDestText)
  const [originLocation, setOriginLocation] =
    useState<SelectedLocationValue | null>(draft?.originLocation ?? null)
  const [destinationLocation, setDestinationLocation] =
    useState<SelectedLocationValue | null>(draft?.destinationLocation ?? null)
  const [travelPreference, setTravelPreference] = useState<TravelPreference>(
    draft?.travelPreference ?? 'balanced',
  )
  const [wheelchair, setWheelchair] = useState(
    initialRequest.accessibility_requirements.wheelchair,
  )
  const [avoidStairs, setAvoidStairs] = useState(
    initialRequest.accessibility_requirements.avoid_stairs,
  )
  const [minimizeWalking, setMinimizeWalking] = useState(
    initialRequest.accessibility_requirements.minimize_walking,
  )

  const [fieldErrors, setFieldErrors] = useState<{
    origin?: string
    destination?: string
  }>({})
  const [isLoading, setIsLoading] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)
  const [errorWarnings, setErrorWarnings] = useState<string[]>([])
  const [planResult, setPlanResult] = useState<JourneyPlanResponse | null>(null)

  const autoSubmittedRef = useRef(false)

  const executePlan = useCallback(async (requestPayload: JourneyPlanRequest) => {
    setIsLoading(true)
    setErrorMessage(null)
    setErrorWarnings([])

    try {
      const response = await planJourney(requestPayload)
      setPlanResult(response)
    } catch (err) {
      setPlanResult(null)
      if (err instanceof ApiClientError) {
        const payload = err.payload as Partial<JourneyPlanResponse> | null
        setErrorMessage(err.detail)
        if (payload && Array.isArray(payload.warnings)) {
          setErrorWarnings(payload.warnings)
        }
      } else {
        setErrorMessage(t('planner.unexpected'))
      }
    } finally {
      setIsLoading(false)
    }
  }, [t])

  useEffect(() => {
    if (
      !autoSubmittedRef.current &&
      initialOriginText.length >= 2 &&
      initialDestText.length >= 2
    ) {
      autoSubmittedRef.current = true
      void executePlan(initialRequest)
    }
  }, [executePlan, initialRequest, initialOriginText, initialDestText])

  const handleSwap = () => {
    setOrigin(destination)
    setDestination(origin)
    setOriginLocation(destinationLocation)
    setDestinationLocation(originLocation)
    setFieldErrors({})
  }

  const handleSubmit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const trimmedOrigin = origin.trim()
    const trimmedDestination = destination.trim()

    const nextErrors: { origin?: string; destination?: string } = {}
    if (trimmedOrigin.length < 2) {
      nextErrors.origin = 'Enter at least 2 characters for the starting location.'
    }
    if (trimmedDestination.length < 2) {
      nextErrors.destination = 'Enter at least 2 characters for the destination.'
    }
    if (Object.keys(nextErrors).length > 0) {
      setFieldErrors(nextErrors)
      return
    }

    setFieldErrors({})
    void executePlan({
      origin: originLocation
        ? {
            name: originLocation.name,
            lat: originLocation.lat,
            lon: originLocation.lon,
          }
        : trimmedOrigin,
      destination: destinationLocation
        ? {
            name: destinationLocation.name,
            lat: destinationLocation.lat,
            lon: destinationLocation.lon,
          }
        : trimmedDestination,
      travel_preference: travelPreference,
      budget_preference: travelPreference === 'cheapest' ? 'low' : 'any',
      accessibility_requirements: {
        wheelchair,
        avoid_stairs: avoidStairs,
        minimize_walking: minimizeWalking,
      },
    })
  }

  const renderJourneyCard = (option: JourneyOption, isRecommended: boolean) => {
    const isRoadEstimate = option.transport_modes.some((m) =>
      m.toLowerCase().includes('road'),
    )
    return (
      <Card
        key={option.journey_id}
        className={
          isRecommended
            ? 'border-[var(--color-accent-hover)] bg-[var(--color-white)]'
            : undefined
        }
      >
        <CardHeader className="pb-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-2">
              {isRecommended && (
                <Badge variant="violet" size="sm">
                  {t('common.verified')}
                </Badge>
              )}
              <Badge
                variant={getStatusBadgeVariant(option.data_verification_status)}
                size="sm"
                dot
              >
                {option.data_verification_status}
              </Badge>
              {isRoadEstimate && (
                <Badge variant="info" size="sm">
                  Road estimate only
                </Badge>
              )}
            </div>
            <span className="text-[var(--text-xs)] text-[var(--color-text-muted)]">
              {t('common.source')}: {option.source}
            </span>
          </div>
          <h2 className="mt-2 text-[var(--text-lg)] font-semibold text-[var(--color-navy)]">
            {option.label}
          </h2>
        </CardHeader>

        <CardContent className="flex flex-col gap-4">
          <div className="grid grid-cols-2 gap-3 rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-surface)] p-3 sm:grid-cols-4">
            <div>
              <p className="text-[var(--text-xs)] text-[var(--color-text-muted)]">
                {t('common.estimated')} duration
              </p>
              <p className="mt-0.5 flex items-center gap-1 font-semibold tabular-nums text-[var(--color-navy)]">
                <Clock className="h-3.5 w-3.5 text-[var(--color-accent-hover)]" aria-hidden="true" />
                <span>{option.estimated_duration_min.toFixed(1)} min</span>
              </p>
            </div>

            <div>
              <p className="text-[var(--text-xs)] text-[var(--color-text-muted)]">
                Distance
              </p>
              <p className="mt-0.5 flex items-center gap-1 font-semibold tabular-nums text-[var(--color-navy)]">
                <RouteIcon className="h-3.5 w-3.5 text-[var(--color-accent-hover)]" aria-hidden="true" />
                <span>{option.distance_km.toFixed(2)} km</span>
              </p>
            </div>

            <div>
              <p className="text-[var(--text-xs)] text-[var(--color-text-muted)]">
                {t('common.estimated')} fare
              </p>
              <p className="mt-0.5 text-[var(--text-xs)] font-medium text-[var(--color-text-secondary)]">
                {option.estimated_cost
                  ? JSON.stringify(option.estimated_cost)
                  : t('common.unavailable')}
              </p>
            </div>

            <div>
              <p className="text-[var(--text-xs)] text-[var(--color-text-muted)]">
                Walking distance
              </p>
              <p className="mt-0.5 text-[var(--text-xs)] font-medium tabular-nums text-[var(--color-text-secondary)]">
                {option.walking_distance_m !== null
                  ? `${Math.round(option.walking_distance_m)} m`
                  : t('common.unavailable')}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-1.5 text-[var(--text-xs)]">
            <span className="font-medium text-[var(--color-text-muted)]">
              Modes:
            </span>
            {option.transport_modes.map((mode) => (
              <Badge key={mode} variant="default" size="sm">
                {formatModeLabel(mode)}
              </Badge>
            ))}
          </div>

          <div className="rounded-[var(--radius-md)] border border-[var(--color-border)] p-3 text-[var(--text-xs)]">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-semibold text-[var(--color-navy)]">
                Accessibility assessment
              </span>
              <Badge
                variant={getStatusBadgeVariant(
                  option.accessibility.verification_status,
                )}
                size="sm"
              >
                {option.accessibility.verification_status}
              </Badge>
            </div>
            <dl className="mt-2 grid grid-cols-1 gap-1.5 sm:grid-cols-2">
              <div>
                <dt className="inline text-[var(--color-text-muted)]">
                  Wheelchair:{' '}
                </dt>
                <dd className="inline font-medium text-[var(--color-navy)]">
                  {formatBooleanState(option.accessibility.wheelchair_accessible)}
                </dd>
              </div>
              <div>
                <dt className="inline text-[var(--color-text-muted)]">
                  Step-free:{' '}
                </dt>
                <dd className="inline font-medium text-[var(--color-navy)]">
                  {formatBooleanState(option.accessibility.step_free_access)}
                </dd>
              </div>
              <div>
                <dt className="inline text-[var(--color-text-muted)]">
                  Seating:{' '}
                </dt>
                <dd className="inline font-medium text-[var(--color-navy)]">
                  {formatBooleanState(option.accessibility.has_seating)}
                </dd>
              </div>
              <div>
                <dt className="inline text-[var(--color-text-muted)]">
                  Tactile paving:{' '}
                </dt>
                <dd className="inline font-medium text-[var(--color-navy)]">
                  {formatBooleanState(option.accessibility.tactile_paving)}
                </dd>
              </div>
            </dl>
            {option.accessibility.notes && (
              <p className="mt-2 text-[var(--color-text-secondary)]">
                {option.accessibility.notes}
              </p>
            )}
          </div>
        </CardContent>
      </Card>
    )
  }

  return (
    <section
      aria-labelledby="planner-heading"
      className="mx-auto flex max-w-4xl flex-col gap-6 py-8"
    >
      <Card>
        <CardHeader>
          <Badge variant="info" dot className="mb-2 w-fit">
            OSRM road estimates &amp; accessibility check
          </Badge>
          <h1
            id="planner-heading"
            className="text-[var(--text-2xl)] font-bold leading-[var(--leading-tight)] text-[var(--color-navy)]"
          >
            {t('planner.title')}
          </h1>
          <CardDescription>
            {t('planner.subtitle')}
          </CardDescription>
        </CardHeader>

        <CardContent className="border-t border-[var(--color-border)] pt-5">
          <form onSubmit={handleSubmit} noValidate className="flex flex-col gap-4">
            <div className="grid grid-cols-1 gap-3 md:grid-cols-[1fr_auto_1fr] md:items-end">
              <LocationAutocomplete
                label={t('planner.origin')}
                placeholder={t('planner.originPlaceholder')}
                value={origin}
                selectedLocation={originLocation}
                onChangeText={(text) => {
                  setOrigin(text)
                  setOriginLocation(null)
                }}
                onSelectLocation={(loc) => {
                  setOrigin(loc.name)
                  setOriginLocation(loc)
                  setFieldErrors((prev) => ({ ...prev, origin: undefined }))
                }}
                onClearSelection={() => {
                  setOrigin('')
                  setOriginLocation(null)
                }}
                error={fieldErrors.origin}
                leftIcon={<MapPin className="h-4 w-4" aria-hidden="true" />}
              />

              <div className="flex justify-center md:pb-0.5">
                <Button
                  type="button"
                  variant="secondary"
                  size="md"
                  onClick={handleSwap}
                  aria-label={t('planner.swap')}
                  leftIcon={<ArrowUpDown className="h-4 w-4" aria-hidden="true" />}
                >
                  <span className="md:sr-only">{t('planner.swap')}</span>
                </Button>
              </div>

              <LocationAutocomplete
                label={t('planner.destination')}
                placeholder={t('planner.destinationPlaceholder')}
                value={destination}
                selectedLocation={destinationLocation}
                onChangeText={(text) => {
                  setDestination(text)
                  setDestinationLocation(null)
                }}
                onSelectLocation={(loc) => {
                  setDestination(loc.name)
                  setDestinationLocation(loc)
                  setFieldErrors((prev) => ({ ...prev, destination: undefined }))
                }}
                onClearSelection={() => {
                  setDestination('')
                  setDestinationLocation(null)
                }}
                error={fieldErrors.destination}
                leftIcon={<Navigation className="h-4 w-4" aria-hidden="true" />}
              />
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label
                  htmlFor="travel-preference"
                  className="mb-1.5 block text-[var(--text-sm)] font-medium text-[var(--color-navy)]"
                >
                  {t('quick.travel')}
                </label>
                <select
                  id="travel-preference"
                  value={travelPreference}
                  onChange={(e) =>
                    setTravelPreference(e.target.value as TravelPreference)
                  }
                  className="h-11 w-full rounded-[var(--radius-md)] border border-[var(--color-border-strong)] bg-[var(--color-white)] px-3 text-[var(--text-sm)] text-[var(--color-text-primary)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-accent-hover)]"
                >
                  {TRAVEL_PREF_OPTIONS.map((pref) => (
                    <option key={pref} value={pref}>
                      {t(`preferences.${pref === 'fewest_transfers' ? 'fewest' : pref === 'most_accessible' ? 'accessible' : pref}`)}
                    </option>
                  ))}
                </select>
              </div>

              <fieldset className="flex flex-col gap-2">
                <legend className="mb-1.5 text-[var(--text-sm)] font-medium text-[var(--color-navy)]">
                  {t('quick.accessibility')}
                </legend>
                <div className="flex flex-wrap gap-4 pt-1 text-[var(--text-sm)] text-[var(--color-text-secondary)]">
                  <label className="inline-flex items-center gap-2">
                    <input
                      type="checkbox"
                      checked={wheelchair}
                      onChange={(e) => setWheelchair(e.target.checked)}
                      className="h-4 w-4 rounded border-[var(--color-border-strong)]"
                    />
                    <span>{t('preferences.wheelchair')}</span>
                  </label>
                  <label className="inline-flex items-center gap-2">
                    <input
                      type="checkbox"
                      checked={avoidStairs}
                      onChange={(e) => setAvoidStairs(e.target.checked)}
                      className="h-4 w-4 rounded border-[var(--color-border-strong)]"
                    />
                    <span>{t('preferences.avoidStairs')}</span>
                  </label>
                  <label className="inline-flex items-center gap-2">
                    <input
                      type="checkbox"
                      checked={minimizeWalking}
                      onChange={(e) => setMinimizeWalking(e.target.checked)}
                      className="h-4 w-4 rounded border-[var(--color-border-strong)]"
                    />
                    <span>{t('preferences.minimizeWalking')}</span>
                  </label>
                </div>
              </fieldset>
            </div>

            {draft?.assistantPrompt && (
              <div className="flex items-start gap-2 rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-surface)] p-3 text-[var(--text-xs)] text-[var(--color-text-secondary)]">
                <Info className="mt-0.5 h-4 w-4 shrink-0 text-[var(--color-navy)]" aria-hidden="true" />
                <span>
                  Draft AI query carried from homepage: &ldquo;{draft.assistantPrompt}&rdquo;
                </span>
              </div>
            )}

            <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
              <Link
                to="/"
                className="inline-flex items-center gap-1.5 text-[var(--text-sm)] font-semibold text-[var(--color-accent-hover)] transition-colors duration-[var(--transition-fast)] hover:text-[var(--color-navy)]"
              >
                <ArrowLeft className="h-4 w-4" aria-hidden="true" />
                <span>{t('planner.back')}</span>
              </Link>

              <Button type="submit" variant="primary" size="md" isLoading={isLoading}>
                {isLoading ? t('planner.planning') : t('planner.plan')}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {errorMessage && (
        <Card
          role="alert"
          className="border-[var(--color-error-border)] bg-[var(--color-error-bg)]"
        >
          <CardContent className="flex flex-col gap-2 pt-5">
            <div className="flex items-start gap-2.5 text-[var(--color-error-text)]">
              <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
              <div>
                <p className="font-semibold">{errorMessage}</p>
                {errorWarnings.length > 0 && (
                  <ul className="mt-1.5 list-disc space-y-1 pl-4 text-[var(--text-xs)]">
                    {errorWarnings.map((warning) => (
                      <li key={warning}>{warning}</li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {planResult && (
        <div className="flex flex-col gap-4" aria-live="polite">
          <div className="flex items-start gap-2.5 rounded-[var(--radius-lg)] border border-[var(--color-warning-border)] bg-[var(--color-warning-bg)] p-4 text-[var(--text-xs)] text-[var(--color-warning-text)]">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
            <div className="flex flex-col gap-1">
              <p className="font-semibold">
                {planResult.message} ({planResult.origin} → {planResult.destination})
              </p>
              {planResult.data_sources.length > 0 && (
                <p>
                  Data sources: {planResult.data_sources.join(' • ')}
                </p>
              )}
              {planResult.warnings.length > 0 && (
                <ul className="mt-1 list-disc space-y-0.5 pl-4">
                  {planResult.warnings.map((warning) => (
                    <li key={warning}>{warning}</li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          {planResult.journeys.length === 0 ? (
            <Card>
              <CardContent className="py-6 text-center text-[var(--text-sm)] text-[var(--color-text-secondary)]">
                No journey alternatives were returned for this request.
              </CardContent>
            </Card>
          ) : (
            <div className="flex flex-col gap-4">
              {planResult.journeys.map((option) =>
                renderJourneyCard(
                  option,
                  planResult.recommended_journey?.journey_id === option.journey_id,
                ),
              )}
            </div>
          )}
        </div>
      )}
    </section>
  )
}
