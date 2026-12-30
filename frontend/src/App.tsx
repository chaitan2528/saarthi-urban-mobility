import { BrowserRouter, Link, Outlet, Route, Routes } from 'react-router-dom'
import { MainLayout } from './layouts/MainLayout'
import {
  AboutPage,
  ExplorePage,
  HomePage,
  PlannerPage,
  SignInPage,
} from './pages'
import { Card, CardContent, CardDescription, CardHeader } from './components/ui'
import { AuthGuard } from './auth/AuthGuard'
import { AuthProvider } from './auth/AuthContext'
import { I18nProvider, useI18n } from './i18n'

function SubpageShell() {
  return (
    <div className="saarthi-container py-8">
      <Outlet />
    </div>
  )
}

function NotFoundPage() {
  const { t } = useI18n()
  return (
    <section aria-labelledby="not-found-heading" className="mx-auto max-w-xl py-8">
      <Card>
        <CardHeader>
          <h1
            id="not-found-heading"
            className="text-[length:var(--text-2xl)] font-bold leading-[var(--leading-tight)] text-[var(--color-navy)]"
          >
            {t('notFound.title')}
          </h1>
          <CardDescription>
            {t('notFound.description')}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Link
            to="/"
            className="text-[length:var(--text-sm)] font-semibold text-[var(--color-accent-hover)] underline underline-offset-4 hover:text-[var(--color-navy)]"
          >
            {t('common.backHome')}
          </Link>
        </CardContent>
      </Card>
    </section>
  )
}

function App() {
  return (
    <BrowserRouter>
      <I18nProvider>
        <AuthProvider>
          <Routes>
          <Route element={<MainLayout />}>
            <Route index element={<HomePage />} />
            <Route element={<SubpageShell />}>
              <Route path="plan" element={<AuthGuard><PlannerPage /></AuthGuard>} />
              <Route path="explore" element={<AuthGuard><ExplorePage /></AuthGuard>} />
              <Route path="about" element={<AboutPage />} />
              <Route path="sign-in" element={<SignInPage />} />
              <Route path="*" element={<NotFoundPage />} />
            </Route>
          </Route>
          </Routes>
        </AuthProvider>
      </I18nProvider>
    </BrowserRouter>
  )
}

export default App
