import { Badge, Card, CardContent, CardDescription, CardHeader } from '../components/ui'

export function AboutPage() {
  return (
    <section aria-labelledby="about-heading" className="mx-auto max-w-2xl py-8">
      <Card>
        <CardHeader>
          <Badge variant="info" dot className="mb-2 w-fit">
            About SAARTHI
          </Badge>
          <h1
            id="about-heading"
            className="text-[var(--text-2xl)] font-bold leading-[var(--leading-tight)] text-[var(--color-navy)]"
          >
            Smart AI-Assisted Route, Transit &amp; Human-centric Intelligence
          </h1>
          <CardDescription>
            An inclusive urban mobility prototype designed to help commuters in
            Chhatrapati Sambhajinagar discover, understand, and compare public
            transportation options transparently.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <p className="text-[var(--text-sm)] leading-[var(--leading-relaxed)] text-[var(--color-text-secondary)]">
            This placeholder page is part of the initial application shell. Full
            project details and data reliability notices will be added in a
            subsequent step.
          </p>
        </CardContent>
      </Card>
    </section>
  )
}
