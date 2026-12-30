import { useNavigate } from 'react-router-dom'
import { ArrowRight } from 'lucide-react'
import { Button } from '../ui'
import { useI18n } from '../../i18n'

export function CtaSection() {
  const navigate = useNavigate()
  const { t } = useI18n()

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
              {t('home.ready')}
            </p>
            <h2
              id="cta-heading"
              className="mt-2 font-[var(--font-display)] text-[length:var(--text-page)] font-bold leading-[var(--leading-tight)] text-[var(--color-text-inverse)]"
            >
              {t('home.cta')}
            </h2>
            <p className="mt-3 text-[length:var(--text-sm)] leading-[var(--leading-relaxed)] text-[var(--color-text-on-dark-muted)] sm:text-[length:var(--text-base)]">
              {t('home.ctaDescription')}
            </p>
          </div>

          <Button
            variant="accent"
            size="lg"
            rightIcon={<ArrowRight className="h-4 w-4" />}
            onClick={() => navigate('/plan')}
            className="shrink-0"
          >
            {t('home.planYour')}
          </Button>
        </div>
      </div>
    </section>
  )
}
