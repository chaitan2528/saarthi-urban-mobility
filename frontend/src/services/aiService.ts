import { apiRequest } from './apiClient'
import type { JourneyPlanResponse } from './journeyService'

export type AILanguage = 'en' | 'hi' | 'mr'
export type AIPreferredLanguage = 'auto' | AILanguage
export type AIStatus = 'configured' | 'unconfigured'

export interface AIStatusResponse {
  module: string
  status: AIStatus
  provider: string
  model: string
  supported_languages: AILanguage[]
  rate_limit_per_minute: number
  max_input_length: number
  message: string
}

export interface AIJourneyInterpretRequest {
  query: string
  preferred_language?: AIPreferredLanguage
}

export interface AIJourneyInterpretationResponse {
  origin: string | null
  destination: string | null
  preferred_transport: string | null
  optimization_preference: string | null
  wheelchair_required: boolean
  step_free_required: boolean
  avoid_stairs_required: boolean
  minimize_walking: boolean
  max_walking_distance_m: number | null
  detected_language: 'en' | 'hi' | 'mr' | 'unknown'
  response_language: AILanguage
  missing_information: string[]
  needs_clarification: boolean
  clarification_question: string | null
}

export interface AIPlanJourneyRequest {
  query: string
  preferred_language?: AIPreferredLanguage
  include_explanation?: boolean
}

export interface AIJourneyExplanation {
  language: AILanguage
  summary: string
  highlights: string[]
  caveats: string[]
  explanation_source: 'gemini' | 'deterministic_fallback'
}

export interface AIPlanJourneyResponse {
  status: 'ok' | 'needs_clarification' | 'routing_error'
  interpretation: AIJourneyInterpretationResponse
  journey_plan: JourneyPlanResponse | null
  explanation: AIJourneyExplanation | null
  message: string
}

export interface AIClassifyReportRequest {
  title: string
  description: string
  location_description?: string
  preferred_language?: AILanguage
}

export interface AIClassifyReportResponse {
  suggested_category: string
  summary: string
  accessibility_relevant: boolean
  affected_user_groups: string[]
  suggested_priority: 'low' | 'medium' | 'high'
  confidence_score: number
  explanation: string
  advisory_only: boolean
  requires_human_review: boolean
}

export function fetchAIStatus(): Promise<AIStatusResponse> {
  return apiRequest<AIStatusResponse>('/api/v1/ai/status', {
    method: 'GET',
    timeoutMs: 8000,
  })
}

export function interpretJourneyWithAI(
  request: AIJourneyInterpretRequest,
): Promise<AIJourneyInterpretationResponse> {
  return apiRequest<AIJourneyInterpretationResponse>(
    '/api/v1/ai/interpret-journey',
    { method: 'POST', body: request, timeoutMs: 15000 },
  )
}

export function planJourneyWithAI(
  request: AIPlanJourneyRequest,
): Promise<AIPlanJourneyResponse> {
  return apiRequest<AIPlanJourneyResponse>('/api/v1/ai/plan-journey', {
    method: 'POST',
    body: request,
    timeoutMs: 30000,
  })
}

export function classifyReportWithAI(
  request: AIClassifyReportRequest,
): Promise<AIClassifyReportResponse> {
  return apiRequest<AIClassifyReportResponse>('/api/v1/ai/classify-report', {
    method: 'POST',
    body: request,
    timeoutMs: 15000,
  })
}
