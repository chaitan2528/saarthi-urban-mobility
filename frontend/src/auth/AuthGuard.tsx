import type { ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from './AuthContext'
import { useI18n } from '../i18n'

export function AuthGuard({ children }: { children: ReactNode }) {
  const { user, isLoading } = useAuth()
  const { t } = useI18n()
  const location = useLocation()
  if (isLoading) return <div className="saarthi-container py-16 text-center text-[var(--color-text-secondary)]" role="status">{t('common.checkingSession')}</div>
  if (!user) return <Navigate to="/sign-in" replace state={{ from: `${location.pathname}${location.search}${location.hash}` }} />
  return <>{children}</>
}
