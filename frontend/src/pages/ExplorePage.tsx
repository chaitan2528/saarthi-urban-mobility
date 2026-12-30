import { Badge, Card, CardDescription, CardHeader } from '../components/ui'

export function ExplorePage() {
  return (
    <section aria-labelledby="explore-heading" className="mx-auto max-w-2xl py-8">
      <Card>
        <CardHeader>
          <Badge variant="default" dot className="mb-2 w-fit">
            Coming Next
          </Badge>
          <h1
            id="explore-heading"
            className="text-[var(--text-2xl)] font-bold leading-[var(--leading-tight)] text-[var(--color-navy)]"
          >
            Explore Public Transport
          </h1>
          <CardDescription>
            Stops, routes, and transport provenance details for Chhatrapati
            Sambhajinagar will appear here once verified datasets are onboarded.
          </CardDescription>
        </CardHeader>
      </Card>
    </section>
  )
}
