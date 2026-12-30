export type TravelPreference =
  | 'balanced'
  | 'fastest'
  | 'cheapest'
  | 'fewest_transfers'
  | 'most_accessible'

export type AccessibilityPreference =
  | 'step_free_preferred'
  | 'reduced_walking'
  | 'fewer_transfers'
  | 'seating_priority_needed'

export interface DraftSelectedLocation {
  name: string
  lat: number
  lon: number
}

export interface JourneyDraftState {
  origin?: string
  destination?: string
  originLocation?: DraftSelectedLocation | null
  destinationLocation?: DraftSelectedLocation | null
  travelPreference?: TravelPreference
  accessibilityPreferences?: AccessibilityPreference[]
  assistantPrompt?: string
}

export const TRAVEL_PREFERENCE_LABELS: Record<TravelPreference, string> = {
  balanced: 'Balanced',
  fastest: 'Fastest',
  cheapest: 'Lowest cost',
  fewest_transfers: 'Fewest transfers',
  most_accessible: 'Most accessible',
}

export const ACCESSIBILITY_PREFERENCE_LABELS: Record<
  AccessibilityPreference,
  string
> = {
  step_free_preferred: 'Step-free preferred',
  reduced_walking: 'Reduced walking',
  fewer_transfers: 'Fewer transfers',
  seating_priority_needed: 'Seating priority',
}
