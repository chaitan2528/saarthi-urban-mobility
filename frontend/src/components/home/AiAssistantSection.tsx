import { useNavigate } from 'react-router-dom'
import { ArrowUpRight, MessageSquareText, Sparkles } from 'lucide-react'
import { Badge } from '../ui'
import type { JourneyDraftState } from '../../types/journeyDraft'

const EXAMPLE_QUERIES = [
  'Find an affordable journey to the railway station.',
  'Suggest a journey with less walking.',
  'Help me understand my travel options.',
]

export function AiAssistantSection() {
  const navigate = useNavigate()

  function handleSelectQuery(query: string) {
    const draft: JourneyDraftState = { assistantPrompt: query }
    navigate('/plan', { state: draft })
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
              Gemini-Powered Assistance · Planned
            </Badge>

            <h2
              id="ai-assistant-heading"
              className="font-[var(--font-display)] text-[length:var(--text-section)] font-bold text-[var(--color-navy)]"
            >
              Not sure how to get there? Just ask.
            </h2>

            <p className="text-[length:var(--text-sm)] leading-[var(--leading-relaxed)] text-[var(--color-text-secondary)] sm:text-[length:var(--text-base)]">
              Once connected, Google Gemini on the backend will translate
              natural-language questions into structured planner filters and
              explain calculated journeys—never inventing routes, fares, or
              schedules.
            </p>

            <p className="text-[length:var(--text-xs)] text-[var(--color-text-muted)]">
              Clicking an example opens the planner placeholder with your draft
              question. No AI API calls are active yet.
            </p>
          </div>

          <div className="rounded-[var(--radius-panel)] border border-[var(--color-brand-violet-border)] bg-[var(--color-white)] p-5 shadow-[var(--shadow-sm)] sm:p-6 lg:col-span-7">
            <div className="flex items-center justify-between border-b border-[var(--color-border)] pb-3.5">
              <div className="flex items-center gap-2 text-[length:var(--text-xs)] font-semibold uppercase tracking-[var(--tracking-label)] text-[var(--color-brand-violet)]">
                <MessageSquareText className="h-4 w-4" aria-hidden="true" />
                <span>Example commuter prompts</span>
              </div>
              <span className="text-[length:var(--text-xs)] text-[var(--color-text-muted)]">
                Click to pre-fill planner
              </span>
            </div>

            <ul className="mt-2 divide-y divide-[var(--color-border)]">
              {EXAMPLE_QUERIES.map((query, idx) => (
                <li key={query}>
                  <button
                    type="button"
                    onClick={() => handleSelectQuery(query)}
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
                    <ArrowUpRight
                      className="h-4 w-4 shrink-0 text-[var(--color-text-muted)] transition-transform duration-[var(--transition-fast)] group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:text-[var(--color-brand-violet)]"
                      aria-hidden="true"
                    />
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
