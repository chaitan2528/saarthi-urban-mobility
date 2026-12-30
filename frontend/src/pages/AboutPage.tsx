import { Badge, Card, CardContent, CardDescription, CardHeader } from '../components/ui'
import { useI18n } from '../i18n'

export function AboutPage() {
  const { t } = useI18n()
  return (
    <section aria-labelledby="about-heading" className="mx-auto max-w-2xl py-8">
      <Card>
        <CardHeader>
          <Badge variant="info" dot className="mb-2 w-fit">
            {t('about.badge')}
          </Badge>
          <h1
            id="about-heading"
            className="text-[var(--text-2xl)] font-bold leading-[var(--leading-tight)] text-[var(--color-navy)]"
          >
            {t('about.title')}
          </h1>
          <CardDescription>
            {t('about.description')}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <p className="text-[var(--text-sm)] leading-[var(--leading-relaxed)] text-[var(--color-text-secondary)]">
            {t('about.body')}
          </p>
        </CardContent>
      </Card>
    </section>
  )
}
