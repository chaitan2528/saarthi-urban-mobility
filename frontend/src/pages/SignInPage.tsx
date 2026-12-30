import { useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { ApiClientError } from '../services/apiClient'
import { useAuth } from '../auth/AuthContext'
import { Button, Card, CardContent, CardDescription, CardHeader } from '../components/ui'

export function SignInPage() {
  const { user, isLoading, signIn } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const destination = (location.state as { from?: string } | null)?.from ?? '/'

  if (!isLoading && user) {
    navigate(destination, { replace: true })
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (isSubmitting) return
    setIsSubmitting(true)
    setError(null)
    try {
      await signIn(email.trim(), password)
      navigate(destination, { replace: true })
    } catch (caught: unknown) {
      setError(caught instanceof ApiClientError && caught.status === 429
        ? 'Too many attempts. Please wait and try again.'
        : 'Sign-in failed. Check your email and password and try again.')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <section aria-labelledby="signin-heading" className="mx-auto max-w-lg py-8">
      <Card>
        <CardHeader>
          <h1
            id="signin-heading"
            className="text-[var(--text-2xl)] font-bold leading-[var(--leading-tight)] text-[var(--color-navy)]"
          >
            Sign in to SAARTHI
          </h1>
          <CardDescription>
            Sign in to use journey planning, the Gemini assistant and the protected mobility explorer.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="flex flex-col gap-4" noValidate>
            <label className="flex flex-col gap-1.5 text-sm font-semibold text-[var(--color-navy)]">
              Email
              <input required type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} className="h-11 rounded-md border border-[var(--color-border-strong)] px-3 font-normal" />
            </label>
            <label className="flex flex-col gap-1.5 text-sm font-semibold text-[var(--color-navy)]">
              Password
              <input required type="password" autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} className="h-11 rounded-md border border-[var(--color-border-strong)] px-3 font-normal" />
            </label>
            {error && <p role="alert" className="rounded-md bg-[var(--color-warning-bg)] px-3 py-2 text-sm text-[var(--color-warning-text)]">{error}</p>}
            <Button type="submit" variant="primary" isLoading={isSubmitting}>{isSubmitting ? 'Signing in…' : 'Sign in'}</Button>
          </form>
        </CardContent>
      </Card>
    </section>
  )
}
