import { Link, useLocation } from 'react-router-dom'
import { ArrowLeft, Info } from 'lucide-react'
import {
  Badge,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
} from '../components/ui'
import {
  ACCESSIBILITY_PREFERENCE_LABELS,
  TRAVEL_PREFERENCE_LABELS,
} from '../types/journeyDraft'
import type { JourneyDraftState } from '../types/journeyDraft'

export function PlannerPage() {
  const location = useLocation()
  const draft = (location.state as JourneyDraftState | null) ?? null
  const hasDraft = Boolean(
    draft &&
      (draft.origin ||
        draft.destination ||
        draft.assistantPrompt ||
        draft.travelPreference ||
        (draft.accessibilityPreferences &&
          draft.accessibilityPreferences.length > 0)),
  )

  return (
    <section
      aria-labelledby="planner-heading"
      className="mx-auto flex max-w-2xl flex-col gap-6 py-8"
    >
      <Card>
        <CardHeader>
          <Badge variant="default" dot className="mb-2 w-fit">
            Routing Engine Pending
          </Badge>
          <h1
            id="planner-heading"
            className="text-[var(--text-2xl)] font-bold leading-[var(--leading-tight)] text-[var(--color-navy)]"
          >
            Plan Journey
          </h1>
          <CardDescription>
            The multimodal, accessibility-aware journey planner will be
            connected here once backend routing services and verified transit
            datasets are ready. No routes, fares, or schedules are generated
            yet.
          </CardDescription>
        </CardHeader>

        {hasDraft && draft && (
          <CardContent className="flex flex-col gap-4 border-t border-[var(--color-border)] pt-5">
            <div className="flex items-start gap-2 rounded-[var(--radius-lg)] border border-[var(--color-info-border)] bg-[var(--color-info-bg)] p-3">
              <Info
                className="mt-0.5 h-4 w-4 shrink-0 text-[var(--color-info-text)]"
                aria-hidden="true"
              />
              <p className="text-[var(--text-xs)] leading-[var(--leading-relaxed)] text-[var(--color-info-text)]">
                Your draft inputs were carried over from the homepage (frontend
                state only — no backend request was sent).
              </p>
            </div>

            <dl className="grid grid-cols-1 gap-3 text-[var(--text-sm)] sm:grid-cols-2">
              {draft.origin && (
                <div>
                  <dt className="font-medium text-[var(--color-text-muted)]">
                    Starting location
                  </dt>
                  <dd className="mt-0.5 font-medium text-[var(--color-navy)]">
                    {draft.origin}
                  </dd>
                </div>
              )}

              {draft.destination && (
                <div>
                  <dt className="font-medium text-[var(--color-text-muted)]">
                    Destination
                  </dt>
                  <dd className="mt-0.5 font-medium text-[var(--color-navy)]">
                    {draft.destination}
                  </dd>
                </div>
              )}

              {draft.travelPreference && (
                <div>
                  <dt className="font-medium text-[var(--color-text-muted)]">
                    Travel preference
                  </dt>
                  <dd className="mt-0.5 font-medium text-[var(--color-navy)]">
                    {TRAVEL_PREFERENCE_LABELS[draft.travelPreference]}
                  </dd>
                </div>
              )}

              {draft.accessibilityPreferences &&
                draft.accessibilityPreferences.length > 0 && (
                  <div className="sm:col-span-2">
                    <dt className="font-medium text-[var(--color-text-muted)]">
                      Accessibility preferences
                    </dt>
                    <dd className="mt-1.5 flex flex-wrap gap-1.5">
                      {draft.accessibilityPreferences.map((pref) => (
                        <Badge key={pref} variant="navy" size="sm">
                          {ACCESSIBILITY_PREFERENCE_LABELS[pref]}
                        </Badge>
                      ))}
                    </dd>
                  </div>
                )}

              {draft.assistantPrompt && (
                <div className="sm:col-span-2">
                  <dt className="font-medium text-[var(--color-text-muted)]">
                    Draft AI assistant query
                  </dt>
                  <dd className="mt-0.5 rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-surface)] px-3 py-2 text-[var(--color-navy)]">
                    &ldquo;{draft.assistantPrompt}&rdquo;
                  </dd>
                </div>
              )}
            </dl>
          </CardContent>
        )}

        <CardContent>
          <Link
            to="/"
            className="inline-flex items-center gap-1.5 text-[var(--text-sm)] font-semibold text-[var(--color-accent-hover)] transition-colors duration-[var(--transition-fast)] hover:text-[var(--color-navy)]"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            <span>Back to Home</span>
          </Link>
        </CardContent>
      </Card>
    </section>
  )
}
