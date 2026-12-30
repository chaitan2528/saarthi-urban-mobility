import { Link } from 'react-router-dom'
import { Accessibility } from 'lucide-react'
import { BrandLogo } from '../ui/BrandLogo'

const FOOTER_LINKS = [
  { label: 'Home', to: '/' },
  { label: 'Plan Journey', to: '/plan' },
  { label: 'Explore', to: '/explore' },
  { label: 'About', to: '/about' },
  { label: 'Sign In', to: '/sign-in' },
]

export function Footer() {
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
              A journey-planning prototype exploring clearer, more inclusive
              urban mobility in Chhatrapati Sambhajinagar.
            </p>
          </div>

          <nav aria-label="Footer navigation" className="flex flex-col gap-3">
            <h2 className="text-[var(--text-sm)] font-semibold text-[var(--color-text-on-dark)]">
              Navigation
            </h2>
            <ul className="flex flex-col gap-2">
              {FOOTER_LINKS.map((link) => (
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
                Designed for access
              </h2>
              <p className="text-[var(--text-sm)] leading-[var(--leading-relaxed)] text-[var(--color-text-on-dark-muted)]">
                Keyboard access, visible focus indicators, and clear information
                hierarchy are considered throughout the experience.
              </p>
            </div>
          </div>
        </div>

        <div className="mt-10 flex flex-col items-start justify-between gap-2 border-t border-[var(--color-border-on-dark)] pt-6 sm:flex-row sm:items-center">
          <p className="text-[var(--text-xs)] text-[var(--color-text-on-dark-muted)]">
            &copy; {currentYear} SAARTHI. Urban mobility journey-planning prototype.
          </p>
        </div>
      </div>
    </footer>
  )
}
