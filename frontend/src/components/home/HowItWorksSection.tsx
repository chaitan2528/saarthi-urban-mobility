import type { ReactNode } from 'react'
import { useI18n } from '../../i18n'
import { CheckCircle2, GitCompareArrows, MapPin } from 'lucide-react'

interface StepItem {
  number: string
  title: string
  description: string
  icon: ReactNode
}

const STEPS: StepItem[] = [
  {
    number: '01',
    title: 'Enter your destination',
    description:
      'Set your starting point, destination, and any mobility or accessibility preferences.',
    icon: <MapPin className="h-4 w-4" />,
  },
  {
    number: '02',
    title: 'Compare available journeys',
    description:
      'Review estimated durations, fare bands, transfers, walking links, and data reliability side by side.',
    icon: <GitCompareArrows className="h-4 w-4" />,
  },
  {
    number: '03',
    title: 'Choose the journey that suits you',
    description:
      'Select the route aligned with your budget, pace, and comfort with clear step-by-step guidance.',
    icon: <CheckCircle2 className="h-4 w-4" />,
  },
]

export function HowItWorksSection() {
  const { t } = useI18n()
  return (
    <section
      aria-labelledby="how-it-works-heading"
      data-reveal
      className="border-b border-[var(--color-border)] bg-[var(--color-white)] py-14 sm:py-18 lg:py-20"
    >
      <div className="saarthi-container">
        <div className="flex flex-col justify-between gap-4 border-b border-[var(--color-border)] pb-8 md:flex-row md:items-end">
          <div>
            <p className="saarthi-label text-[var(--color-accent-hover)]">
              {t('home.process')}
            </p>
            <h2
              id="how-it-works-heading"
              className="mt-2 font-[var(--font-display)] text-[length:var(--text-section)] font-bold text-[var(--color-navy)]"
            >
              {t('home.how')}
            </h2>
          </div>
          <p className="max-w-md text-[length:var(--text-sm)] leading-[var(--leading-relaxed)] text-[var(--color-text-secondary)]">
            {t('home.howDescription')}
          </p>
        </div>

        {/* Horizontal Numbered Timetable Rail */}
        <ol className="relative mt-10 grid grid-cols-1 gap-8 md:grid-cols-3 md:gap-0">
          {STEPS.map((step, index) => (
            <li
              key={step.number}
              className={[
                'relative flex flex-col gap-4 md:pr-8',
                index > 0
                  ? 'border-t border-[var(--color-border)] pt-6 md:border-l md:border-t-0 md:pl-8 md:pt-0'
                  : '',
              ].join(' ')}
            >
              <div className="flex items-center justify-between gap-3">
                <span className="saarthi-nums font-[var(--font-display)] text-[length:var(--text-2xl)] font-bold text-[var(--color-navy)]">
                  {step.number}
                </span>
                <span
                  className="inline-flex h-8 w-8 items-center justify-center rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[var(--color-surface)] text-[var(--color-accent-hover)]"
                  aria-hidden="true"
                >
                  {step.icon}
                </span>
              </div>

              <div className="flex flex-col gap-2">
                <h3 className="font-[var(--font-display)] text-[length:var(--text-lg)] font-semibold text-[var(--color-navy)]">
                  {t(`steps.${index}.0`, step.title)}
                </h3>
                <p className="text-[length:var(--text-sm)] leading-[var(--leading-relaxed)] text-[var(--color-text-secondary)]">
                  {t(`steps.${index}.1`, step.description)}
                </p>
              </div>
            </li>
          ))}
        </ol>
      </div>
    </section>
  )
}
