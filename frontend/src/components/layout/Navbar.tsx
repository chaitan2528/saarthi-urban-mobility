import { useEffect, useRef, useState } from 'react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { Globe, Menu, X } from 'lucide-react'
import { Button } from '../ui'
import { BrandLogo } from '../ui/BrandLogo'

interface NavItem {
  label: string
  to: string
  end?: boolean
}

interface LanguageOption {
  code: 'en' | 'hi' | 'mr'
  label: string
}

const NAV_ITEMS: NavItem[] = [
  { label: 'Home', to: '/', end: true },
  { label: 'Plan Journey', to: '/plan' },
  { label: 'Explore', to: '/explore' },
  { label: 'About', to: '/about' },
]

const LANGUAGE_OPTIONS: LanguageOption[] = [
  { code: 'en', label: 'English' },
  { code: 'hi', label: 'हिंदी' },
  { code: 'mr', label: 'मराठी' },
]

export function Navbar() {
  const [selectedLanguage, setSelectedLanguage] = useState<LanguageOption['code']>('en')
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false)
  const menuButtonRef = useRef<HTMLButtonElement>(null)
  const navigate = useNavigate()

  useEffect(() => {
    if (!isMobileMenuOpen) return

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        setIsMobileMenuOpen(false)
        menuButtonRef.current?.focus()
      }
    }

    document.addEventListener('keydown', handleKeyDown)
    return () => document.removeEventListener('keydown', handleKeyDown)
  }, [isMobileMenuOpen])

  function closeMobileMenu() {
    setIsMobileMenuOpen(false)
  }

  function handleSignIn() {
    if (isMobileMenuOpen) menuButtonRef.current?.focus()
    closeMobileMenu()
    navigate('/sign-in')
  }

  function getDesktopLinkClasses({ isActive }: { isActive: boolean }) {
    return [
      'relative inline-flex h-full items-center px-2.5 text-[var(--text-sm)] font-medium',
      'after:absolute after:inset-x-2.5 after:bottom-0 after:h-px after:content-[\'\']',
      'transition-colors duration-[var(--transition-fast)]',
      isActive
        ? 'font-semibold text-[var(--color-navy)] after:bg-[var(--color-cyan)]'
        : 'text-[var(--color-text-secondary)] after:bg-transparent hover:text-[var(--color-navy)] hover:after:bg-[var(--color-border-strong)]',
    ].join(' ')
  }

  function getMobileLinkClasses({ isActive }: { isActive: boolean }) {
    return [
      'flex min-h-11 w-full items-center border-l-2 px-4 py-2.5 text-[var(--text-sm)] font-medium',
      'transition-[color,background-color] duration-[var(--transition-fast)]',
      isActive
        ? 'border-[var(--color-cyan)] font-semibold text-[var(--color-navy)]'
        : 'border-transparent text-[var(--color-text-secondary)] hover:bg-[var(--color-surface)] hover:text-[var(--color-navy)]',
    ].join(' ')
  }

  return (
    <header className="sticky top-0 z-40 border-b border-[var(--color-border)] bg-white/95 backdrop-blur">
      <div className="mx-auto flex h-[var(--layout-header-height)] w-full max-w-[var(--layout-max-width)] items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
        <Link
          to="/"
          onClick={closeMobileMenu}
          className="inline-flex shrink-0 items-center rounded-[var(--radius-md)] py-1 transition-opacity duration-[var(--transition-fast)] hover:opacity-90"
          aria-label="SAARTHI — Smart Urban Mobility, go to home"
        >
          <BrandLogo variant="inline" size="sm" subtitle="Smart Urban Mobility" />
        </Link>

        <nav
          aria-label="Primary navigation"
          className="hidden h-full items-center gap-5 lg:flex"
        >
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={getDesktopLinkClasses}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="hidden items-center gap-3 lg:flex">
          <div className="relative inline-flex items-center">
            <Globe
              className="pointer-events-none absolute left-1.5 h-4 w-4 text-[var(--color-text-muted)]"
              aria-hidden="true"
            />
            <label htmlFor="desktop-language-select" className="sr-only">
              Select language
            </label>
            <select
              id="desktop-language-select"
              value={selectedLanguage}
              onChange={(event) =>
                setSelectedLanguage(event.target.value as LanguageOption['code'])
              }
              aria-label="Select language"
              className="h-9 cursor-pointer rounded-[var(--radius-sm)] border-0 bg-transparent py-1 pl-8 pr-6 text-[var(--text-sm)] font-medium text-[var(--color-text-secondary)] transition-colors duration-[var(--transition-fast)] hover:text-[var(--color-navy)]"
            >
              {LANGUAGE_OPTIONS.map((option) => (
                <option key={option.code} value={option.code}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>

          <Button
            variant="ghost"
            size="sm"
            onClick={handleSignIn}
            className="text-[var(--color-navy)]"
          >
            Sign In
          </Button>
        </div>

        <button
          ref={menuButtonRef}
          type="button"
          onClick={() => setIsMobileMenuOpen((open) => !open)}
          aria-expanded={isMobileMenuOpen}
          aria-controls="mobile-navigation"
          aria-label={
            isMobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'
          }
          className="inline-flex h-10 w-10 items-center justify-center rounded-[var(--radius-md)] text-[var(--color-navy)] transition-colors duration-[var(--transition-fast)] hover:bg-[var(--color-surface)] lg:hidden"
        >
          {isMobileMenuOpen ? (
            <X className="h-5 w-5" aria-hidden="true" />
          ) : (
            <Menu className="h-5 w-5" aria-hidden="true" />
          )}
        </button>
      </div>

      <div
        id="mobile-navigation"
        hidden={!isMobileMenuOpen}
        className="border-t border-[var(--color-border)] bg-[var(--color-white)] lg:hidden"
      >
        <div className="mx-auto flex w-full max-w-[var(--layout-max-width)] flex-col gap-4 px-4 py-4 sm:px-6">
          <nav aria-label="Mobile navigation" className="flex flex-col gap-1">
            {NAV_ITEMS.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={(event) => {
                  closeMobileMenu()
                  if (event.detail === 0) menuButtonRef.current?.focus()
                }}
                className={getMobileLinkClasses}
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="flex flex-col gap-3 border-t border-[var(--color-border)] pt-4">
            <div className="flex items-center justify-between gap-3">
              <label
                htmlFor="mobile-language-select"
                className="inline-flex items-center gap-2 text-[var(--text-sm)] font-medium text-[var(--color-text-secondary)]"
              >
                <Globe
                  className="h-4 w-4 text-[var(--color-text-muted)]"
                  aria-hidden="true"
                />
                <span>Language</span>
              </label>
              <select
                id="mobile-language-select"
                value={selectedLanguage}
                onChange={(event) =>
                  setSelectedLanguage(
                    event.target.value as LanguageOption['code'],
                  )
                }
                aria-label="Select language"
                className="h-10 cursor-pointer rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[var(--color-white)] px-3 text-[var(--text-sm)] font-medium text-[var(--color-text-primary)]"
              >
                {LANGUAGE_OPTIONS.map((option) => (
                  <option key={option.code} value={option.code}>
                    {option.label}
                  </option>
                ))}
              </select>
            </div>

            <Button
              variant="primary"
              size="md"
              fullWidth
              onClick={handleSignIn}
            >
              Sign In
            </Button>
          </div>
        </div>
      </div>
    </header>
  )
}
