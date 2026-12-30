import { Link } from 'react-router-dom'
import { Accessibility } from 'lucide-react'
import { BrandLogo } from '../ui/BrandLogo'
import { useI18n } from '../../i18n'

export function Footer() {
  const { t } = useI18n()
  const footerLinks = [
    { label: t('nav.home'), to: '/' },
    { label: t('nav.plan'), to: '/plan' },
    { label: t('nav.explore'), to: '/explore' },
    { label: t('nav.about'), to: '/about' },
    { label: t('nav.signIn'), to: '/sign-in' },
  ]
  const currentYear = new Date().getFullYear()

  return (
    <footer className="w-full border-t border-[var(--color-border-on-dark)] bg-[var(--color-navy)] text-[var(--color-text-on-dark)]">
      <div className="mx-auto w-full max-w-[var(--layout-max-width)] px-4 py-10 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 gap-10 md:grid-cols-[1.4fr_0.8fr_1fr] md:gap-12">
          <div className="flex flex-col items-start gap-4">
            <Link
              to="/"
              className="inline-flex w-fit items-center rounded-[var(--radius-md)] focus-visible:outline-offset-4"
              aria-label="SAARTHI home"
            >
              <BrandLogo size="md" className="h-14" />
            </Link>
            <p className="max-w-sm text-[var(--text-sm)] leading-[var(--leading-relaxed)] text-[var(--color-text-on-dark-muted)]">
              {t('footer.description')}
            </p>
          </div>

          <nav aria-label={t('footer.aria')} className="flex flex-col gap-3">
            <h2 className="text-[var(--text-sm)] font-semibold text-[var(--color-text-on-dark)]">
              {t('common.navigation')}
            </h2>
            <ul className="flex flex-col gap-2">
              {footerLinks.map((link) => (
                <li key={link.to}>
                  <Link
                    to={link.to}
                    className="w-fit rounded-sm text-[var(--text-sm)] text-[var(--color-text-on-dark-muted)] transition-colors duration-[var(--transition-fast)] hover:text-[var(--color-cyan)]"
                  >
                    {link.label}
                  </Link>
                </li>
              ))}
            </ul>
          </nav>

          <div className="flex items-start gap-3">
            <Accessibility
              className="mt-0.5 h-5 w-5 shrink-0 text-[var(--color-cyan)]"
              aria-hidden="true"
            />
            <div className="flex flex-col gap-2">
              <h2 className="text-[var(--text-sm)] font-semibold text-[var(--color-text-on-dark)]">
                {t('footer.access')}
              </h2>
              <p className="text-[var(--text-sm)] leading-[var(--leading-relaxed)] text-[var(--color-text-on-dark-muted)]">
                {t('footer.accessDescription')}
              </p>
            </div>
          </div>
        </div>

        <div className="mt-10 flex flex-col items-start justify-between gap-2 border-t border-[var(--color-border-on-dark)] pt-6 sm:flex-row sm:items-center">
          <p className="text-[var(--text-xs)] text-[var(--color-text-on-dark-muted)]">
            &copy; {currentYear} {t('footer.copyright')}
          </p>
        </div>
      </div>
    </footer>
  )
}
