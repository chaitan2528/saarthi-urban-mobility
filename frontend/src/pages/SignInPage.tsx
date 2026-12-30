import { Link } from 'react-router-dom'
import {
  Badge,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
} from '../components/ui'

export function SignInPage() {
  return (
    <section aria-labelledby="signin-heading" className="mx-auto max-w-xl py-8">
      <Card>
        <CardHeader>
          <Badge variant="warning" dot className="mb-2 w-fit">
            Not Yet Available
          </Badge>
          <h1
            id="signin-heading"
            className="text-[var(--text-2xl)] font-bold leading-[var(--leading-tight)] text-[var(--color-navy)]"
          >
            Sign In
          </h1>
          <CardDescription>
            Authentication is not connected yet. No login credentials are
            accepted or stored on this placeholder page.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Link
            to="/"
            className="text-[var(--text-sm)] font-semibold text-[var(--color-accent-hover)] underline underline-offset-4 hover:text-[var(--color-navy)]"
          >
            Return to Home
          </Link>
        </CardContent>
      </Card>
    </section>
  )
}
