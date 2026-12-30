import { Suspense, lazy, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, Compass } from 'lucide-react'
import { Button } from '../ui'
import { CitySceneFallback } from './CitySceneFallback'

const CityMobilityScene = lazy(() => import('./CityMobilityScene'))

interface HeroSectionProps {
  onFocusPlanner: () => void
}

export function HeroSection({ onFocusPlanner }: HeroSectionProps) {
  const [reducedMotion, setReducedMotion] = useState(false)
  const [isCompactViewport, setIsCompactViewport] = useState(false)

  useEffect(() => {
    const motionQuery = window.matchMedia('(prefers-reduced-motion: reduce)')
    const viewportQuery = window.matchMedia('(max-width: 1023px)')

    const sync = () => {
      setReducedMotion(motionQuery.matches)
      setIsCompactViewport(viewportQuery.matches)
    }

    sync()
    motionQuery.addEventListener('change', sync)
    viewportQuery.addEventListener('change', sync)
    return () => {
      motionQuery.removeEventListener('change', sync)
      viewportQuery.removeEventListener('change', sync)
    }
  }, [])

  return (
    <section
      aria-labelledby="hero-heading"
      className="relative overflow-hidden border-b border-[var(--color-border)] bg-[var(--color-surface)]"
      style={{
        backgroundImage:
          'linear-gradient(to right, rgba(226, 232, 240, 0.42) 1px, transparent 1px), linear-gradient(to bottom, rgba(226, 232, 240, 0.42) 1px, transparent 1px)',
        backgroundSize: '48px 48px',
      }}
    >
      <div className="saarthi-container pb-16 pt-10 sm:pb-20 sm:pt-12 lg:pb-24 lg:pt-14">
        <div className="grid grid-cols-1 items-center gap-8 lg:grid-cols-12 lg:gap-10">
          {/* Left: Editorial Copy & Actions */}
          <div className="flex flex-col items-start gap-6 lg:col-span-6">
            <div className="inline-flex items-center gap-2.5 text-[length:var(--text-xs)] font-semibold uppercase tracking-[var(--tracking-label)] text-[var(--color-text-secondary)]">
              <span
                className="h-2 w-2 rounded-full bg-[var(--color-cyan)]"
                aria-hidden="true"
              />
              <span>Chhatrapati Sambhajinagar · Urban Mobility</span>
            </div>

            <h1
              id="hero-heading"
              className="font-[var(--font-display)] text-[length:var(--text-display)] font-bold leading-[var(--leading-display)] tracking-[var(--tracking-display)] text-[var(--color-navy)]"
            >
              Your City.
              <br />
              Your Journey.{' '}
              <span className="text-[var(--color-accent-hover)]">
                Simplified.
              </span>
            </h1>

            <p className="max-w-lg text-[length:var(--text-base)] leading-[var(--leading-relaxed)] text-[var(--color-text-secondary)] sm:text-[length:var(--text-lg)]">
              Discover smarter, more accessible ways to move around Chhatrapati
              Sambhajinagar—bringing multimodal connectivity, transparent cost
              estimates, and commuter accessibility into one clear interface.
            </p>

            <div className="flex w-full flex-col gap-3 pt-1 sm:w-auto sm:flex-row sm:items-center">
              <Button
                variant="primary"
                size="lg"
                rightIcon={<ArrowRight className="h-4 w-4" />}
                onClick={onFocusPlanner}
              >
                Plan Journey
              </Button>

              <Link
                to="/explore"
                className="inline-flex h-12 items-center justify-center gap-2 rounded-[var(--radius-md)] border border-[var(--color-border-strong)] bg-[var(--color-white)] px-6 text-[length:var(--text-base)] font-semibold text-[var(--color-navy)] transition-[background-color,border-color] duration-[var(--transition-fast)] hover:border-[var(--color-navy)] hover:bg-[var(--color-surface)]"
              >
                <Compass
                  className="h-4 w-4 text-[var(--color-accent-hover)]"
                  aria-hidden="true"
                />
                <span>Explore City</span>
              </Link>
            </div>
          </div>

          {/* Right: Integrated 3D Urban Mobility Visualization */}
          <div className="flex flex-col items-center lg:col-span-6">
            <Suspense fallback={<CitySceneFallback />}>
              <CityMobilityScene
                reducedMotion={reducedMotion}
                isCompactViewport={isCompactViewport}
              />
            </Suspense>

            <p className="mt-2 text-center text-[length:var(--text-xs)] text-[var(--color-text-muted)]">
              Illustrative 3D urban mobility concept — not live vehicle or route
              data.
            </p>
          </div>
        </div>
      </div>
    </section>
  )
}
