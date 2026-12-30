import type { ReactNode } from 'react'
import { useI18n } from '../../i18n'
import {
  Accessibility,
  Bus,
  Compass,
  IndianRupee,
  Languages,
  Map,
} from 'lucide-react'

interface FeatureItem {
  code: string
  title: string
  description: string
  icon: ReactNode
}

const FEATURES: FeatureItem[] = [
  {
    code: '01',
    title: 'Smart Journey Planning',
    description:
      'Point-to-point trip planning with transfer clarity and structured step-by-step text itineraries.',
    icon: <Compass className="h-4 w-4" />,
  },
  {
    code: '02',
    title: 'Multimodal Connectivity',
    description:
      'Connect available city transit legs and walking links inside a single unified journey view.',
    icon: <Bus className="h-4 w-4" />,
  },
  {
    code: '03',
    title: 'Journey Cost Comparison',
    description:
      'Compare estimated fare ranges in INR alongside duration, transfer count, and walking distance.',
    icon: <IndianRupee className="h-4 w-4" />,
  },
  {
    code: '04',
    title: 'Accessibility Preferences',
    description:
      'Filter journeys by reduced walking, fewer transfers, seating priority, and step-free preference.',
    icon: <Accessibility className="h-4 w-4" />,
  },
  {
    code: '05',
    title: 'Multilingual AI Assistant',
    description:
      'Interpret natural-language queries and explain backend-computed options across supported languages.',
    icon: <Languages className="h-4 w-4" />,
  },
  {
    code: '06',
    title: 'Public Transport Explorer',
    description:
      'Browse stops, corridors, and explicit data-freshness indicators as verified datasets are onboarded.',
    icon: <Map className="h-4 w-4" />,
  },
]

export function FeaturesSection() {
  const { t } = useI18n()
  return (
    <section
      aria-labelledby="features-heading"
      data-reveal
      className="border-b border-[var(--color-border)] bg-[var(--color-surface)] py-14 sm:py-18 lg:py-20"
    >
      <div className="saarthi-container">
        <div className="grid grid-cols-1 gap-10 lg:grid-cols-12 lg:gap-12">
          {/* Left Sticky Editorial Column */}
          <div className="lg:col-span-4">
            <div className="lg:sticky lg:top-24">
              <p className="saarthi-label text-[var(--color-accent-hover)]">
                {t('home.featuresLabel')}
              </p>
              <h2
                id="features-heading"
                className="mt-2 font-[var(--font-display)] text-[length:var(--text-section)] font-bold text-[var(--color-navy)]"
              >
                {t('home.features')}
              </h2>
              <p className="mt-3 text-[length:var(--text-sm)] leading-[var(--leading-relaxed)] text-[var(--color-text-secondary)] sm:text-[length:var(--text-base)]">
                {t('home.featuresDescription')}
              </p>
            </div>
          </div>

          {/* Right Ruled 2-Column Architectural Index */}
          <div className="lg:col-span-8">
            <dl className="grid grid-cols-1 border-t border-[var(--color-border)] sm:grid-cols-2">
              {FEATURES.map((feature, idx) => (
                <div
                  key={feature.title}
                  className={[
                    'group flex flex-col gap-3 border-b border-[var(--color-border)] py-6 transition-colors duration-[var(--transition-fast)] hover:bg-[var(--color-white)]',
                    idx % 2 === 0 ? 'sm:pr-7' : 'sm:border-l sm:pl-7',
                  ].join(' ')}
                >
                  <div className="flex items-center justify-between">
                    <span
                      className="inline-flex h-8 w-8 items-center justify-center rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[var(--color-white)] text-[var(--color-navy)] transition-colors duration-[var(--transition-fast)] group-hover:border-[var(--color-cyan)] group-hover:text-[var(--color-accent-hover)]"
                      aria-hidden="true"
                    >
                      {feature.icon}
                    </span>
                    <span className="saarthi-nums text-[length:var(--text-xs)] font-semibold text-[var(--color-text-muted)]">
                      {feature.code}
                    </span>
                  </div>

                  <dt className="font-[var(--font-display)] text-[length:var(--text-base)] font-semibold text-[var(--color-navy)]">
                    {t(`featuresList.${idx}.0`, feature.title)}
                  </dt>
                  <dd className="m-0 text-[length:var(--text-sm)] leading-[var(--leading-relaxed)] text-[var(--color-text-secondary)]">
                    {t(`featuresList.${idx}.1`, feature.description)}
                  </dd>
                </div>
              ))}
            </dl>
          </div>
        </div>
      </div>
    </section>
  )
}
