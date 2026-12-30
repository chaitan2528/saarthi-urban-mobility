import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { ApiClientError } from '../services/apiClient'
import { fetchCurrentUser, login, logout, type AuthUser } from '../services/authService'

interface AuthContextValue {
  user: AuthUser | null
  isLoading: boolean
  signIn: (email: string, password: string) => Promise<AuthUser>
  signOut: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    let active = true
    fetchCurrentUser()
      .then((currentUser) => active && setUser(currentUser))
      .catch((error: unknown) => {
        if (active && (!(error instanceof ApiClientError) || error.status === 401)) setUser(null)
      })
      .finally(() => active && setIsLoading(false))
    const handleExpired = () => setUser(null)
    window.addEventListener('saarthi:auth-expired', handleExpired)
    return () => {
      active = false
      window.removeEventListener('saarthi:auth-expired', handleExpired)
    }
  }, [])

  const value = useMemo<AuthContextValue>(() => ({
    user,
    isLoading,
    async signIn(email, password) {
      const response = await login(email, password)
      if (!response.user) throw new Error('Login response did not include a user profile.')
      setUser(response.user)
      return response.user
    },
    async signOut() {
      try { await logout() } finally { setUser(null) }
    },
  }), [isLoading, user])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext)
  if (!value) throw new Error('useAuth must be used within AuthProvider')
  return value
}
