import { useState } from 'react'
import type { FormEvent, RefObject } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../../auth/AuthContext'
import {
  ArrowLeftRight,
  ArrowRight,
  MapPin,
  Navigation,
  SlidersHorizontal,
} from 'lucide-react'
import { Button } from '../ui'
import {
  LocationAutocomplete,
  type SelectedLocationValue,
} from '../map/LocationAutocomplete'
import {
  ACCESSIBILITY_PREFERENCE_LABELS,
  TRAVEL_PREFERENCE_LABELS,
} from '../../types/journeyDraft'
import type {
  AccessibilityPreference,
  JourneyDraftState,
  TravelPreference,
} from '../../types/journeyDraft'

interface QuickPlannerSectionProps {
  originInputRef?: RefObject<HTMLInputElement | null>
}

const TRAVEL_PREFERENCES: TravelPreference[] = [
  'balanced',
  'fastest',
  'cheapest',
  'fewest_transfers',
  'most_accessible',
]

const ACCESSIBILITY_OPTIONS: AccessibilityPreference[] = [
  'step_free_preferred',
  'reduced_walking',
  'fewer_transfers',
  'seating_priority_needed',
]

export function QuickPlannerSection({
  originInputRef,
}: QuickPlannerSectionProps) {
  const navigate = useNavigate()
  const { user, isLoading } = useAuth()
  const [origin, setOrigin] = useState('')
  const [destination, setDestination] = useState('')
  const [originLocation, setOriginLocation] =
    useState<SelectedLocationValue | null>(null)
  const [destinationLocation, setDestinationLocation] =
    useState<SelectedLocationValue | null>(null)
  const [swapRotation, setSwapRotation] = useState(0)
  const [travelPreference, setTravelPreference] =
    useState<TravelPreference>('balanced')
  const [accessibilityPreferences, setAccessibilityPreferences] = useState<
    AccessibilityPreference[]
  >([])
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

  function handleSwap() {
    setOrigin(destination)
    setDestination(origin)
    setOriginLocation(destinationLocation)
    setDestinationLocation(originLocation)
    setSwapRotation((deg) => deg + 180)
    if (errorMessage) setErrorMessage(null)
  }

  function toggleAccessibility(option: AccessibilityPreference) {
    setAccessibilityPreferences((current) =>
      current.includes(option)
        ? current.filter((item) => item !== option)
        : [...current, option],
    )
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    const trimmedOrigin = origin.trim()
    const trimmedDestination = destination.trim()

    if (!trimmedOrigin || !trimmedDestination) {
      setErrorMessage(
        'Enter both a starting location and destination to plan your journey.',
      )
      return
    }

    setErrorMessage(null)

    const draft: JourneyDraftState = {
      origin: trimmedOrigin || undefined,
      destination: trimmedDestination || undefined,
      originLocation: originLocation ?? undefined,
      destinationLocation: destinationLocation ?? undefined,
      travelPreference,
      accessibilityPreferences,
    }

    navigate('/plan', { state: draft })
  }

  if (isLoading || !user) {
    return (
      <section id="quick-planner" aria-labelledby="quick-planner-heading" className="relative z-10 -mt-10 scroll-mt-20 pb-10 sm:-mt-12 sm:pb-14">
        <div className="saarthi-container">
          <div className="rounded-[var(--radius-panel)] border border-[var(--color-border-strong)] bg-[var(--color-white)] p-5 shadow-[var(--shadow-lg)] sm:p-7">
            <h2 id="quick-planner-heading" className="font-[var(--font-display)] text-[length:var(--text-lg)] font-semibold text-[var(--color-navy)]">Journey Planner</h2>
            <p className="mt-2 text-sm text-[var(--color-text-secondary)]">Sign in to search locations and plan a journey with verified backend data.</p>
            {!isLoading && <Button type="button" variant="primary" size="md" className="mt-4" onClick={() => navigate('/sign-in', { state: { from: '/#quick-planner' } })}>Sign in to plan</Button>}
          </div>
        </div>
      </section>
    )
  }

  return (
    <section
      id="quick-planner"
      aria-labelledby="quick-planner-heading"
      className="relative z-10 -mt-10 scroll-mt-20 pb-10 sm:-mt-12 sm:pb-14"
    >
      <div className="saarthi-container">
        <div className="rounded-[var(--radius-panel)] border border-[var(--color-border-strong)] bg-[var(--color-white)] p-5 shadow-[var(--shadow-lg)] sm:p-7">
          {/* Dispatch Bar Header */}
          <div className="flex flex-col justify-between gap-2 border-b border-[var(--color-border)] pb-4 sm:flex-row sm:items-center">
            <div className="flex items-center gap-2.5">
              <span
                className="inline-flex h-7 w-7 items-center justify-center rounded-[var(--radius-sm)] bg-[var(--color-navy)] text-[var(--color-cyan)]"
                aria-hidden="true"
              >
                <SlidersHorizontal className="h-3.5 w-3.5" />
              </span>
              <h2
                id="quick-planner-heading"
                className="font-[var(--font-display)] text-[length:var(--text-lg)] font-semibold text-[var(--color-navy)]"
              >
                Journey Planner
              </h2>
            </div>

            <span className="text-[length:var(--text-xs)] font-medium text-[var(--color-text-muted)]">
              Location pins saved · Route results open in the planner
            </span>
          </div>

          <form onSubmit={handleSubmit} noValidate className="mt-5 flex flex-col gap-5">
            {/* Origin / Animated Swap / Destination */}
            <div className="grid grid-cols-1 items-end gap-3 lg:grid-cols-[1fr_auto_1fr]">
              <LocationAutocomplete
                inputRef={originInputRef}
                label="Starting location"
                placeholder="Search starting point or landmark (e.g. MIT, CIDCO)"
                value={origin}
                selectedLocation={originLocation}
                onChangeText={(text) => {
                  setOrigin(text)
                  setOriginLocation(null)
                  if (errorMessage) setErrorMessage(null)
                }}
                onSelectLocation={(loc) => {
                  setOrigin(loc.name)
                  setOriginLocation(loc)
                  if (errorMessage) setErrorMessage(null)
                }}
                onClearSelection={() => {
                  setOrigin('')
                  setOriginLocation(null)
                }}
                leftIcon={<MapPin className="h-4 w-4 text-[var(--color-navy)]" />}
              />

              <div className="flex justify-center lg:pb-0.5">
                <Button
                  type="button"
                  variant="secondary"
                  size="md"
                  onClick={handleSwap}
                  aria-label="Swap starting location and destination"
                  title="Swap starting location and destination"
                  className="px-3"
                >
                  <ArrowLeftRight
                    className="h-4 w-4 transition-transform duration-[var(--transition-base)]"
                    style={{ transform: `rotate(${swapRotation}deg)` }}
                    aria-hidden="true"
                  />
                  <span className="lg:sr-only">Swap locations</span>
                </Button>
              </div>

              <LocationAutocomplete
                label="Destination"
                placeholder="Search where you want to go (e.g. Railway Station)"
                value={destination}
                selectedLocation={destinationLocation}
                onChangeText={(text) => {
                  setDestination(text)
                  setDestinationLocation(null)
                  if (errorMessage) setErrorMessage(null)
                }}
                onSelectLocation={(loc) => {
                  setDestination(loc.name)
                  setDestinationLocation(loc)
                  if (errorMessage) setErrorMessage(null)
                }}
                onClearSelection={() => {
                  setDestination('')
                  setDestinationLocation(null)
                }}
                leftIcon={
                  <Navigation className="h-4 w-4 text-[var(--color-brand-violet)]" />
                }
              />
            </div>

            {errorMessage && (
              <p
                role="alert"
                className="rounded-[var(--radius-sm)] border border-[var(--color-warning-border)] bg-[var(--color-warning-bg)] px-3.5 py-2 text-[length:var(--text-sm)] font-medium text-[var(--color-warning-text)]"
              >
                {errorMessage}
              </p>
            )}

            {/* Preferences & Submit Bar */}
            <div className="grid grid-cols-1 items-end gap-5 border-t border-[var(--color-border)] pt-5 lg:grid-cols-12">
              {/* Travel Preference */}
              <div className="flex flex-col gap-1.5 lg:col-span-3">
                <label
                  htmlFor="travel-preference-select"
                  className="text-[length:var(--text-xs)] font-semibold uppercase tracking-[var(--tracking-label)] text-[var(--color-text-muted)]"
                >
                  Travel preference
                </label>
                <select
                  id="travel-preference-select"
                  value={travelPreference}
                  onChange={(event) =>
                    setTravelPreference(event.target.value as TravelPreference)
                  }
                  className="h-10.5 w-full cursor-pointer rounded-[var(--radius-md)] border border-[var(--color-border-strong)] bg-[var(--color-white)] px-3 text-[length:var(--text-sm)] font-medium text-[var(--color-text-primary)] transition-[border-color] duration-[var(--transition-fast)] hover:border-[var(--color-navy)]"
                >
                  {TRAVEL_PREFERENCES.map((pref) => (
                    <option key={pref} value={pref}>
                      {TRAVEL_PREFERENCE_LABELS[pref]}
                    </option>
                  ))}
                </select>
              </div>

              {/* Accessibility Preferences */}
              <fieldset className="flex flex-col gap-1.5 lg:col-span-6">
                <legend className="text-[length:var(--text-xs)] font-semibold uppercase tracking-[var(--tracking-label)] text-[var(--color-text-muted)]">
                  Accessibility preference
                </legend>
                <div className="flex flex-wrap gap-2 pt-0.5">
                  {ACCESSIBILITY_OPTIONS.map((option) => {
                    const selected = accessibilityPreferences.includes(option)
                    return (
                      <button
                        key={option}
                        type="button"
                        onClick={() => toggleAccessibility(option)}
                        aria-pressed={selected}
                        className={[
                          'inline-flex h-9 cursor-pointer items-center rounded-[var(--radius-sm)] border px-3 text-[length:var(--text-xs)] font-medium transition-[background-color,border-color,color] duration-[var(--transition-fast)]',
                          selected
                            ? 'border-[var(--color-navy)] bg-[var(--color-navy)] text-[var(--color-text-inverse)]'
                            : 'border-[var(--color-border-strong)] bg-[var(--color-surface)] text-[var(--color-text-secondary)] hover:border-[var(--color-navy)] hover:bg-[var(--color-white)] hover:text-[var(--color-navy)]',
                        ].join(' ')}
                      >
                        {ACCESSIBILITY_PREFERENCE_LABELS[option]}
                      </button>
                    )
                  })}
                </div>
              </fieldset>

              {/* Submit */}
              <div className="flex lg:col-span-3 lg:justify-end">
                <Button
                  type="submit"
                  variant="primary"
                  size="lg"
                  rightIcon={<ArrowRight className="h-4 w-4" />}
                  className="w-full lg:w-auto"
                >
                  Plan Journey
                </Button>
              </div>
            </div>
          </form>
        </div>
      </div>
    </section>
  )
}
