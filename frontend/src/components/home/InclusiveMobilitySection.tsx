import { useState } from 'react'
import type { KeyboardEvent, ReactNode } from 'react'
import {
  Accessibility,
  GraduationCap,
  HeartHandshake,
  Info,
  Signpost,
} from 'lucide-react'

interface PersonaItem {
  id: string
  title: string
  summary: string
  focusPoints: string[]
  icon: ReactNode
}

const PERSONAS: PersonaItem[] = [
  {
    id: 'elderly',
    title: 'Elderly commuters',
    summary:
      'Prioritise comfortable pacing with shorter walking connections, fewer transfers, and seating preference cues.',
    focusPoints: [
      'Configurable maximum walking distance per journey',
      'Fewer-transfer ranking to reduce boarding strain',
      'Clear step-by-step instructions readable at a glance',
    ],
    icon: <HeartHandshake className="h-4 w-4" />,
  },
  {
    id: 'students',
    title: 'Students',
    summary:
      'Compare affordable daily routes and understand how city buses, shared transit, and walking links connect.',
    focusPoints: [
      'Transparent INR cost ranges across candidate options',
      'Side-by-side comparison of duration vs. fare',
      'Campus and city landmark search support (planned)',
    ],
    icon: <GraduationCap className="h-4 w-4" />,
  },
  {
    id: 'disabilities',
    title: 'Persons with disabilities',
    summary:
      'Filter journeys with step-free and accessibility preferences while seeing honest labels whenever stop data is unverified.',
    focusPoints: [
      'Distinguishes verified accessible, inaccessible, and unknown stops',
      'Keyboard-navigable controls and screen-reader text itineraries',
      'Never assumes wheelchair accessibility without confirmed data',
    ],
    icon: <Accessibility className="h-4 w-4" />,
  },
  {
    id: 'visitors',
    title: 'First-time visitors',
    summary:
      'Navigate unfamiliar corridors across Chhatrapati Sambhajinagar with plain-language explanations and multilingual intent.',
    focusPoints: [
      'Plain-language journey requests interpreted cleanly',
      'Clear transfer point naming and landmark context',
      'Planned support for English, Hindi, and Marathi',
    ],
    icon: <Signpost className="h-4 w-4" />,
  },
]

export function InclusiveMobilitySection() {
  const [activeIndex, setActiveIndex] = useState(0)
  const activePersona = PERSONAS[activeIndex] ?? PERSONAS[0]

  function handleTabKeyDown(event: KeyboardEvent<HTMLButtonElement>, index: number) {
    if (event.key === 'ArrowDown' || event.key === 'ArrowRight') {
      event.preventDefault()
      setActiveIndex((index + 1) % PERSONAS.length)
    } else if (event.key === 'ArrowUp' || event.key === 'ArrowLeft') {
      event.preventDefault()
      setActiveIndex((index - 1 + PERSONAS.length) % PERSONAS.length)
    }
  }

  return (
    <section
      aria-labelledby="inclusive-heading"
      data-reveal
      className="border-b border-[var(--color-border)] bg-[var(--color-white)] py-14 sm:py-18 lg:py-20"
    >
      <div className="saarthi-container">
        <div className="max-w-2xl">
          <p className="saarthi-label text-[var(--color-accent-hover)]">
            Inclusive Mobility
          </p>
          <h2
            id="inclusive-heading"
            className="mt-2 font-[var(--font-display)] text-[length:var(--text-section)] font-bold text-[var(--color-navy)]"
          >
            Built for Every Commuter
          </h2>
          <p className="mt-3 text-[length:var(--text-sm)] leading-[var(--leading-relaxed)] text-[var(--color-text-secondary)] sm:text-[length:var(--text-base)]">
            Explore how SAARTHI adapts journey preferences for different
            mobility needs without hiding missing data.
          </p>
        </div>

        {/* Interactive Split Persona Console */}
        <div className="mt-10 grid grid-cols-1 gap-8 border-t border-[var(--color-border)] pt-8 lg:grid-cols-12 lg:gap-10">
          {/* Left: Interactive Tablist */}
          <div
            role="tablist"
            aria-label="Commuter groups"
            className="flex flex-col divide-y divide-[var(--color-border)] border-b border-t border-[var(--color-border)] lg:col-span-5"
          >
            {PERSONAS.map((persona, index) => {
              const isSelected = index === activeIndex
              return (
                <button
                  key={persona.id}
                  id={`persona-tab-${persona.id}`}
                  role="tab"
                  type="button"
                  aria-selected={isSelected}
                  aria-controls={`persona-panel-${persona.id}`}
                  tabIndex={isSelected ? 0 : -1}
                  onClick={() => setActiveIndex(index)}
                  onKeyDown={(e) => handleTabKeyDown(e, index)}
                  className={[
                    'flex w-full cursor-pointer items-center justify-between gap-3 px-4 py-4 text-left transition-colors duration-[var(--transition-fast)]',
                    isSelected
                      ? 'border-l-4 border-l-[var(--color-cyan)] bg-[var(--color-surface)] text-[var(--color-navy)]'
                      : 'text-[var(--color-text-secondary)] hover:bg-[var(--color-surface)] hover:text-[var(--color-navy)]',
                  ].join(' ')}
                >
                  <span className="flex items-center gap-3">
                    <span
                      className={
                        isSelected
                          ? 'text-[var(--color-accent-hover)]'
                          : 'text-[var(--color-text-muted)]'
                      }
                      aria-hidden="true"
                    >
                      {persona.icon}
                    </span>
                    <span className="font-[var(--font-display)] text-[length:var(--text-base)] font-semibold">
                      {persona.title}
                    </span>
                  </span>
                  <span
                    className={[
                      'saarthi-nums text-[length:var(--text-xs)] font-semibold',
                      isSelected
                        ? 'text-[var(--color-accent-hover)]'
                        : 'text-[var(--color-text-muted)]',
                    ].join(' ')}
                  >
                    0{index + 1}
                  </span>
                </button>
              )
            })}
          </div>

          {/* Right: Active Persona Detail & Honesty Pledge */}
          <div className="flex flex-col justify-between gap-6 lg:col-span-7">
            <div
              id={`persona-panel-${activePersona.id}`}
              role="tabpanel"
              aria-labelledby={`persona-tab-${activePersona.id}`}
              className="rounded-[var(--radius-panel)] border border-[var(--color-border)] bg-[var(--color-surface)] p-6 sm:p-8"
            >
              <div className="flex items-center gap-2.5 text-[length:var(--text-xs)] font-semibold uppercase tracking-[var(--tracking-label)] text-[var(--color-accent-hover)]">
                <span aria-hidden="true">{activePersona.icon}</span>
                <span>Commuter Focus</span>
              </div>

              <h3 className="mt-2 font-[var(--font-display)] text-[length:var(--text-xl)] font-bold text-[var(--color-navy)]">
                {activePersona.title}
              </h3>

              <p className="mt-2 text-[length:var(--text-sm)] leading-[var(--leading-relaxed)] text-[var(--color-text-secondary)] sm:text-[length:var(--text-base)]">
                {activePersona.summary}
              </p>

              <ul className="mt-5 flex flex-col gap-2.5 border-t border-[var(--color-border)] pt-5">
                {activePersona.focusPoints.map((point) => (
                  <li
                    key={point}
                    className="flex items-start gap-2.5 text-[length:var(--text-sm)] text-[var(--color-text-primary)]"
                  >
                    <span
                      className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[var(--color-cyan)]"
                      aria-hidden="true"
                    />
                    <span>{point}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="flex items-start gap-3 rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-white)] px-4 py-3.5">
              <Info
                className="mt-0.5 h-4 w-4 shrink-0 text-[var(--color-accent-hover)]"
                aria-hidden="true"
              />
              <p className="text-[length:var(--text-xs)] leading-[var(--leading-relaxed)] text-[var(--color-text-secondary)]">
                <strong className="font-semibold text-[var(--color-navy)]">
                  Data honesty commitment:
                </strong>{' '}
                Wheelchair accessibility and live service availability are never
                assumed. Unverified stops or missing feeds are labelled
                explicitly as unverified or unavailable.
              </p>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
