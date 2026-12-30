import type { JourneyDraftState } from '../types/journeyDraft'
import { apiRequest } from './apiClient'

export type BackendTravelPreference =
  | 'balanced'
  | 'fastest'
  | 'cheapest'
  | 'most_accessible'
  | 'accessibility'
  | 'fewest_transfers'

export type BudgetPreference = 'low' | 'medium' | 'any'

export interface AccessibilityRequirements {
  wheelchair: boolean
  avoid_stairs: boolean
  minimize_walking: boolean
}

export interface LocationCoordInput {
  name: string
  lat?: number
  lon?: number
}

export interface JourneyPlanRequest {
  origin: string | LocationCoordInput
  destination: string | LocationCoordInput
  travel_preference: BackendTravelPreference
  budget_preference: BudgetPreference
  accessibility_requirements: AccessibilityRequirements
}

export interface JourneyAccessibilityDetails {
  verification_status: string
  assessment_result: string | null
  wheelchair_accessible: boolean | NoneOrBoolean
  step_free_access: boolean | NoneOrBoolean
  has_seating: boolean | NoneOrBoolean
  tactile_paving: boolean | NoneOrBoolean
  notes: string
}

type NoneOrBoolean = boolean | null

export interface JourneyOption {
  journey_id: string
  label: string
  transport_modes: string[]
  estimated_duration_min: number
  distance_km: number
  estimated_cost: Record<string, unknown> | null
  walking_distance_m: number | null
  accessibility: JourneyAccessibilityDetails
  data_verification_status: string
  source: string
  geometry: Record<string, unknown> | null
}

export interface JourneyPlanResponse {
  success: boolean
  origin: string
  destination: string
  journeys: JourneyOption[]
  recommended_journey: JourneyOption | null
  data_sources: string[]
  warnings: string[]
  message: string
}

export function mapDraftToJourneyRequest(
  draft: JourneyDraftState,
): JourneyPlanRequest {
  const prefs = draft.accessibilityPreferences ?? []
  const travelPref: BackendTravelPreference = draft.travelPreference ?? 'balanced'

  const originValue: JourneyPlanRequest['origin'] = draft.originLocation
    ? {
        name: draft.originLocation.name,
        lat: draft.originLocation.lat,
        lon: draft.originLocation.lon,
      }
    : (draft.origin ?? '').trim()

  const destinationValue: JourneyPlanRequest['destination'] =
    draft.destinationLocation
      ? {
          name: draft.destinationLocation.name,
          lat: draft.destinationLocation.lat,
          lon: draft.destinationLocation.lon,
        }
      : (draft.destination ?? '').trim()

  return {
    origin: originValue,
    destination: destinationValue,
    travel_preference: travelPref,
    budget_preference: travelPref === 'cheapest' ? 'low' : 'any',
    accessibility_requirements: {
      wheelchair: prefs.includes('step_free_preferred'),
      avoid_stairs: prefs.includes('step_free_preferred'),
      minimize_walking: prefs.includes('reduced_walking'),
    },
  }
}

export function planJourney(
  request: JourneyPlanRequest,
): Promise<JourneyPlanResponse> {
  return apiRequest<JourneyPlanResponse>('/api/v1/journeys/plan', {
    method: 'POST',
    body: request,
    timeoutMs: 15000,
  })
}
