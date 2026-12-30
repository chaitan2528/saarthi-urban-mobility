import { Outlet } from 'react-router-dom'
import { Footer, Navbar } from '../components/layout'

export function MainLayout() {
  return (
    <div className="flex min-h-screen flex-col overflow-x-clip bg-[var(--color-white)] text-[var(--color-text-primary)]">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-[var(--radius-md)] focus:bg-[var(--color-navy)] focus:px-4 focus:py-2 focus:text-[length:var(--text-sm)] focus:font-semibold focus:text-[var(--color-text-inverse)] focus:shadow-[var(--shadow-md)]"
      >
        Skip to main content
      </a>

      <Navbar />

      <main id="main-content" tabIndex={-1} className="w-full flex-1 outline-none">
        <Outlet />
      </main>

      <Footer />
    </div>
  )
}
