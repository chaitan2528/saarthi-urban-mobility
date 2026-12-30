import { useEffect, useState } from 'react'
import { useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../../auth/AuthContext'
import { useI18n } from '../../i18n'
import {
  AlertTriangle,
  CheckCircle2,
  Info,
  MessageSquareText,
  Send,
  Sparkles,
} from 'lucide-react'
import { ApiClientError } from '../../services/apiClient'
import {
  fetchAIStatus,
  planJourneyWithAI,
  type AIPlanJourneyResponse,
  type AIStatusResponse,
} from '../../services/aiService'
import { Badge, Button, Card, CardContent } from '../ui'

const EXAMPLE_QUERIES = [
  'Find an affordable journey to the railway station.',
  'Suggest a journey with less walking.',
  'Help me understand my travel options.',
]

function verificationLabel(status: string): string {
  const normalized = status.toLowerCase()
  if (normalized === 'verified') return 'Verified'
  if (normalized === 'estimated') return 'Estimated'
  if (normalized === 'unavailable') return 'Unavailable'
  return status
}

function booleanLabel(value: boolean | null): string {
  if (value === true) return 'Yes'
  if (value === false) return 'No'
  return 'Unknown / unavailable'
}

function AIResponsePanel({ response }: { response: AIPlanJourneyResponse }) {
  const { t } = useI18n()
  const interpretation = response.interpretation
  const plan = response.journey_plan
  const isClarification = response.status === 'needs_clarification'
  const isRoutingError = response.status === 'routing_error'

  return (
    <Card
      role="status"
      className="mt-4 border-[var(--color-brand-violet-border)] bg-[var(--color-brand-violet-bg)] shadow-none"
    >
      <CardContent className="mt-0 flex flex-col gap-3 p-4">
        <div className="flex items-start gap-2">
          {isRoutingError ? (
            <AlertTriangle
              className="mt-0.5 h-4 w-4 shrink-0 text-[var(--color-warning-text)]"
              aria-hidden="true"
            />
          ) : isClarification ? (
            <Info
              className="mt-0.5 h-4 w-4 shrink-0 text-[var(--color-info-text)]"
              aria-hidden="true"
            />
          ) : (
            <CheckCircle2
              className="mt-0.5 h-4 w-4 shrink-0 text-[var(--color-success-text)]"
              aria-hidden="true"
            />
          )}
          <div>
            <p className="text-[var(--text-sm)] font-semibold text-[var(--color-navy)]">
              {response.message}
            </p>
            {isClarification && (
              <p className="mt-1 text-[var(--text-xs)] text-[var(--color-text-secondary)]">
                {interpretation.clarification_question ??
                  'Please provide a starting location and destination.'}
              </p>
            )}
          </div>
        </div>

        {(interpretation.origin || interpretation.destination) && (
          <div className="grid grid-cols-1 gap-2 rounded-[var(--radius-md)] border border-[var(--color-brand-violet-border)] bg-[var(--color-white)] p-3 text-[var(--text-xs)] sm:grid-cols-2">
            <p>
              <span className="font-semibold text-[var(--color-navy)]">From:</span>{' '}
              {interpretation.origin ?? 'Missing'}
            </p>
            <p>
              <span className="font-semibold text-[var(--color-navy)]">To:</span>{' '}
              {interpretation.destination ?? 'Missing'}
            </p>
          </div>
        )}

        {response.explanation && (
          <div className="flex flex-col gap-2 text-[var(--text-xs)] text-[var(--color-text-secondary)]">
            <p>{response.explanation.summary}</p>
            {response.explanation.highlights.length > 0 && (
              <ul className="list-disc space-y-1 pl-4">
                {response.explanation.highlights.map((highlight) => (
                  <li key={highlight}>{highlight}</li>
                ))}
              </ul>
            )}
            {response.explanation.caveats.length > 0 && (
              <div className="rounded-[var(--radius-sm)] border border-[var(--color-warning-border)] bg-[var(--color-warning-bg)] p-2 text-[var(--color-warning-text)]">
                <p className="font-semibold">Data notes</p>
                <ul className="mt-1 list-disc space-y-1 pl-4">
                  {response.explanation.caveats.map((caveat) => (
                    <li key={caveat}>{caveat}</li>
                  ))}
                </ul>
              </div>
            )}
            <p className="text-[11px] text-[var(--color-text-muted)]">
              Explanation source: {response.explanation.explanation_source === 'gemini'
                ? 'Gemini, grounded in backend results'
                : 'Deterministic backend fallback'}
            </p>
          </div>
        )}

        {plan && plan.journeys.length > 0 && (
          <div className="flex flex-col gap-2">
            <p className="text-[var(--text-xs)] font-semibold uppercase tracking-[var(--tracking-label)] text-[var(--color-navy)]">
              {t('ai.backendOptions')}
            </p>
            {plan.journeys.map((journey) => (
              <div
                key={journey.journey_id}
                className="rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-white)] p-3 text-[var(--text-xs)]"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="font-semibold text-[var(--color-navy)]">{journey.label}</p>
                  <span className="rounded-[var(--radius-sm)] bg-[var(--color-neutral-bg)] px-2 py-1 font-medium text-[var(--color-neutral-text)]">
                    {verificationLabel(journey.data_verification_status)}
                  </span>
                </div>
                <p className="mt-1 text-[var(--color-text-secondary)]">
                  {journey.distance_km.toFixed(2)} km · {journey.estimated_duration_min.toFixed(1)} min · Source: {journey.source}
                </p>
                <p className="mt-1 text-[var(--color-text-muted)]">
                  Wheelchair access: {booleanLabel(journey.accessibility.wheelchair_accessible)} · Step-free: {booleanLabel(journey.accessibility.step_free_access)}
                </p>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  )
}

interface SpeechRecognitionEventLike {
  results: ArrayLike<ArrayLike<{ transcript: string }>>
}

interface SpeechRecognitionLike {
  lang: string
  interimResults: boolean
  continuous: boolean
  onresult: ((event: SpeechRecognitionEventLike) => void) | null
  onerror: (() => void) | null
  onend: (() => void) | null
  start: () => void
  stop: () => void
}

function getSpeechRecognition(): (new () => SpeechRecognitionLike) | null {
  if (typeof window === 'undefined') return null
  const browserWindow = window as unknown as {
    SpeechRecognition?: new () => SpeechRecognitionLike
    webkitSpeechRecognition?: new () => SpeechRecognitionLike
  }
  return browserWindow.SpeechRecognition ?? browserWindow.webkitSpeechRecognition ?? null
}

export function AiAssistantSection() {
  const navigate = useNavigate()
  const { user, isLoading } = useAuth()
  const { language, t } = useI18n()
  const [query, setQuery] = useState('')
  const [response, setResponse] = useState<AIPlanJourneyResponse | null>(null)
  const [aiStatus, setAIStatus] = useState<AIStatusResponse | null>(null)
  const [statusError, setStatusError] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)
  const [isListening, setIsListening] = useState(false)
  const [isSpeaking, setIsSpeaking] = useState(false)
  const [speechError, setSpeechError] = useState<string | null>(null)
  const [lastSpoken, setLastSpoken] = useState('')
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null)

  useEffect(() => {
    if (!user) return
    let active = true
    fetchAIStatus()
      .then((status) => {
        if (active) setAIStatus(status)
      })
      .catch((error: unknown) => {
        if (!active) return
        setStatusError(
          error instanceof ApiClientError
            ? error.detail
            : 'AI assistant status is unavailable.',
        )
      })
    return () => {
      active = false
    }
  }, [user])

  async function submitQuery(rawQuery: string) {
    const trimmedQuery = rawQuery.trim()
    if (!trimmedQuery || isSubmitting) return

    setIsSubmitting(true)
    setErrorMessage(null)
    setResponse(null)
    try {
      const result = await planJourneyWithAI({
        query: trimmedQuery,
        include_explanation: true,
        preferred_language: language,
      })
      setResponse(result)
      speak(result.explanation?.summary ?? result.message)
    } catch (error: unknown) {
      setErrorMessage(
        error instanceof ApiClientError
          ? getAIErrorMessage(error)
          : 'The assistant could not process that request. Please try again.',
      )
    } finally {
      setIsSubmitting(false)
    }
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    await submitQuery(query)
  }

  function stopSpeaking() {
    if ('speechSynthesis' in window) window.speechSynthesis.cancel()
    setIsSpeaking(false)
  }

  function speak(text: string) {
    if (!('speechSynthesis' in window) || !text.trim()) {
      setSpeechError('Spoken responses are not supported by this browser.')
      return
    }
    stopSpeaking()
    const utterance = new SpeechSynthesisUtterance(text)
    utterance.lang = language === 'mr' ? 'mr-IN' : language === 'hi' ? 'hi-IN' : 'en-IN'
    utterance.rate = 0.95
    utterance.onstart = () => setIsSpeaking(true)
    utterance.onend = () => setIsSpeaking(false)
    utterance.onerror = () => setIsSpeaking(false)
    setLastSpoken(text)
    window.speechSynthesis.speak(utterance)
  }

  function startListening() {
    const Recognition = getSpeechRecognition()
    if (!Recognition) {
      setSpeechError('Voice input is not supported by this browser. You can type your request instead.')
      return
    }
    recognitionRef.current?.stop()
    const recognition = new Recognition()
    recognition.lang = language === 'mr' ? 'mr-IN' : language === 'hi' ? 'hi-IN' : 'en-IN'
    recognition.interimResults = false
    recognition.continuous = false
    recognition.onresult = (event) => {
      const transcript = event.results[0]?.[0]?.transcript?.trim() ?? ''
      setIsListening(false)
      if (!transcript) {
        setSpeechError('No speech was detected. Please try again or type your request.')
        return
      }
      setQuery(transcript)
      void submitQuery(transcript)
    }
    recognition.onerror = () => {
      setIsListening(false)
      setSpeechError('Microphone access or speech recognition failed. You can type your request instead.')
    }
    recognition.onend = () => setIsListening(false)
    recognitionRef.current = recognition
    setSpeechError(null)
    setIsListening(true)
    try {
      recognition.start()
    } catch {
      setIsListening(false)
      setSpeechError('The microphone could not be started. Please try again.')
    }
  }

  function handleQueryKeyDown(event: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      event.currentTarget.form?.requestSubmit()
    }
  }

  function handleExample(queryExample: string) {
    setQuery(queryExample)
    setResponse(null)
    setErrorMessage(null)
  }

  const statusLabel = aiStatus?.status === 'configured' ? 'READY' : 'BACKEND AI'

  function getAIErrorMessage(error: ApiClientError): string {
    if (error.status === 429) {
      return t('ai.rateLimited')
    }
    if (error.status === 503) {
      return t('ai.unavailable')
    }
    if (error.status === 502) {
      return 'The assistant received an invalid provider response. No route information was used from that response.'
    }
    return error.detail
  }

  if (isLoading || !user) {
    return (
      <section aria-labelledby="ai-assistant-heading" data-reveal className="border-b border-[var(--color-brand-violet-border)] bg-[var(--color-brand-violet-bg)] py-14 sm:py-18 lg:py-20">
        <div className="saarthi-container">
          <Badge variant="violet" icon={<Sparkles className="h-3.5 w-3.5" />}>{t('ai.badge')}</Badge>
          <h2 id="ai-assistant-heading" className="mt-4 font-[var(--font-display)] text-[length:var(--text-section)] font-bold text-[var(--color-navy)]">{t('ai.title')}</h2>
          <p className="mt-3 max-w-2xl text-sm leading-relaxed text-[var(--color-text-secondary)]">{t('ai.signIn')}</p>
          {!isLoading && <Button type="button" variant="primary" size="md" className="mt-5" onClick={() => navigate('/sign-in', { state: { from: '/#ai-assistant-heading' } })}>{t('ai.signInButton')}</Button>}
        </div>
      </section>
    )
  }

  return (
    <section
      aria-labelledby="ai-assistant-heading"
      data-reveal
      className="border-b border-[var(--color-brand-violet-border)] bg-[var(--color-brand-violet-bg)] py-14 sm:py-18 lg:py-20"
    >
      <div className="saarthi-container">
        <div className="grid grid-cols-1 items-center gap-10 lg:grid-cols-12 lg:gap-12">
          <div className="flex flex-col items-start gap-4 lg:col-span-5">
            <Badge
              variant="violet"
              icon={<Sparkles className="h-3.5 w-3.5" />}
            >
              {t('ai.badge')} · {statusLabel}
            </Badge>

            <h2
              id="ai-assistant-heading"
              className="font-[var(--font-display)] text-[length:var(--text-section)] font-bold text-[var(--color-navy)]"
            >
              {t('ai.title')}
            </h2>

            <p className="text-[length:var(--text-sm)] leading-[var(--leading-relaxed)] text-[var(--color-text-secondary)] sm:text-[length:var(--text-base)]">
              {t('ai.description')}
            </p>

            <p className="text-[length:var(--text-xs)] text-[var(--color-text-muted)]">
              {statusError ??
                aiStatus?.message ??
                'Your request is sent to the backend only when you submit it.'}
            </p>
          </div>

          <div className="rounded-[var(--radius-panel)] border border-[var(--color-brand-violet-border)] bg-[var(--color-white)] p-5 shadow-[var(--shadow-sm)] sm:p-6 lg:col-span-7">
            <div className="flex items-center justify-between border-b border-[var(--color-border)] pb-3.5">
              <div className="flex items-center gap-2 text-[length:var(--text-xs)] font-semibold uppercase tracking-[var(--tracking-label)] text-[var(--color-brand-violet)]">
                <MessageSquareText className="h-4 w-4" aria-hidden="true" />
                <span>Ask the commuter assistant</span>
              </div>
              <span className="text-[length:var(--text-xs)] text-[var(--color-text-muted)]">
                {t('ai.hint')}
              </span>
            </div>

            <form onSubmit={handleSubmit} className="mt-4 flex flex-col gap-3">
              <label htmlFor="ai-journey-query" className="sr-only">
                {t('ai.askLabel')}
              </label>
              <textarea
                id="ai-journey-query"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                onKeyDown={handleQueryKeyDown}
                rows={3}
                maxLength={1000}
                placeholder={t('ai.placeholder')}
                disabled={isSubmitting}
                className="min-h-24 w-full resize-y rounded-[var(--radius-md)] border border-[var(--color-border-strong)] bg-[var(--color-white)] px-3.5 py-3 text-[var(--text-sm)] text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)] focus-visible:outline-2 focus-visible:outline-offset-0 focus-visible:outline-[var(--color-brand-violet)] disabled:cursor-not-allowed disabled:bg-[var(--color-surface-subtle)]"
              />
              <div className="flex flex-wrap items-center gap-2" aria-label="Voice controls">
                <Button type="button" variant="secondary" size="sm" onClick={isListening ? () => recognitionRef.current?.stop() : startListening} disabled={isSubmitting}>
                  {isListening ? 'Stop listening' : 'Speak your request'}
                </Button>
                <Button type="button" variant="ghost" size="sm" onClick={isSpeaking ? stopSpeaking : () => speak(lastSpoken)} disabled={!lastSpoken}>
                  {isSpeaking ? 'Stop speaking' : 'Repeat response'}
                </Button>
                {isListening && <span role="status" className="text-xs text-[var(--color-brand-violet)]">Listening…</span>}
                {isSpeaking && <span role="status" className="text-xs text-[var(--color-brand-violet)]">Speaking…</span>}
              </div>
              {speechError && <p role="alert" className="text-xs text-[var(--color-warning-text)]">{speechError}</p>}
              <div className="flex flex-wrap items-center justify-between gap-3">
                <span className="text-[var(--text-xs)] text-[var(--color-text-muted)]">
                  {query.length}/1000 characters · {t('ai.counter')}
                </span>
                <Button
                  type="submit"
                  variant="primary"
                  size="md"
                  isLoading={isSubmitting}
                  disabled={!query.trim()}
                  leftIcon={<Send className="h-4 w-4" aria-hidden="true" />}
                >
                  {isSubmitting ? t('ai.thinking') : t('ai.ask')}
                </Button>
              </div>
            </form>

            {errorMessage && (
              <div role="alert" className="mt-4 flex items-start gap-2 rounded-[var(--radius-md)] border border-[var(--color-error-border)] bg-[var(--color-error-bg)] p-3 text-[var(--text-xs)] text-[var(--color-error-text)]">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                <span>{errorMessage}</span>
              </div>
            )}

            {response && <AIResponsePanel response={response} />}

            <div className="mt-4 border-t border-[var(--color-border)] pt-3.5">
              <p className="text-[var(--text-xs)] font-semibold uppercase tracking-[var(--tracking-label)] text-[var(--color-text-muted)]">
                {t('ai.examples')}
              </p>
            </div>

            <ul className="mt-1 divide-y divide-[var(--color-border)]">
              {EXAMPLE_QUERIES.map((query, idx) => (
                <li key={query}>
                  <button
                    type="button"
                    onClick={() => handleExample(query)}
                    disabled={isSubmitting}
                    className="group flex w-full cursor-pointer items-center justify-between gap-4 py-4 text-left transition-colors duration-[var(--transition-fast)] hover:bg-[var(--color-surface)] sm:px-2"
                  >
                    <span className="flex items-baseline gap-3">
                      <span className="saarthi-nums text-[length:var(--text-xs)] font-semibold text-[var(--color-brand-violet)]">
                        0{idx + 1}
                      </span>
                      <span className="text-[length:var(--text-sm)] font-medium text-[var(--color-navy)] sm:text-[length:var(--text-base)]">
                        &ldquo;{query}&rdquo;
                      </span>
                    </span>
                    <span className="text-[var(--text-xs)] font-semibold text-[var(--color-brand-violet)]">
                      {t('ai.use')}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </section>
  )
}
