import { useNavigate } from 'react-router-dom'
import { ArrowRight } from 'lucide-react'
import { Button } from '../ui'

export function CtaSection() {
  const navigate = useNavigate()

  return (
    <section
      aria-labelledby="cta-heading"
      data-reveal
      className="bg-[var(--color-navy)] py-16 sm:py-20"
    >
      <div className="saarthi-container">
        <div className="flex flex-col items-start justify-between gap-8 md:flex-row md:items-center">
          <div className="max-w-2xl">
            <p className="saarthi-label text-[var(--color-cyan)]">
              Ready to plan
            </p>
            <h2
              id="cta-heading"
              className="mt-2 font-[var(--font-display)] text-[length:var(--text-page)] font-bold leading-[var(--leading-tight)] text-[var(--color-text-inverse)]"
            >
              Make every journey a smarter journey.
            </h2>
            <p className="mt-3 text-[length:var(--text-sm)] leading-[var(--leading-relaxed)] text-[var(--color-text-on-dark-muted)] sm:text-[length:var(--text-base)]">
              Begin with your starting point, destination, and accessibility
              preferences for Chhatrapati Sambhajinagar.
            </p>
          </div>

          <Button
            variant="accent"
            size="lg"
            rightIcon={<ArrowRight className="h-4 w-4" />}
            onClick={() => navigate('/plan')}
            className="shrink-0"
          >
            Plan Your Journey
          </Button>
        </div>
      </div>
    </section>
  )
}
