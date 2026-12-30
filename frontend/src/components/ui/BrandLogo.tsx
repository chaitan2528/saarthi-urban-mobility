import saarthiLogo from '../../assets/branding/saarthi-logo.webp'

export type BrandLogoVariant = 'bare' | 'lockup' | 'inline'
export type BrandLogoSize = 'sm' | 'md' | 'lg' | 'xl'

export interface BrandLogoProps {
  variant?: BrandLogoVariant
  size?: BrandLogoSize
  alt?: string
  subtitle?: string
  className?: string
  loading?: 'eager' | 'lazy'
}

const INTRINSIC_WIDTH = 880
const INTRINSIC_HEIGHT = 650

const bareHeightClasses: Record<BrandLogoSize, string> = {
  sm: 'h-9',
  md: 'h-14',
  lg: 'h-24',
  xl: 'h-32',
}

const lockupClasses: Record<BrandLogoSize, string> = {
  sm: 'h-11 px-2.5 py-1 rounded-[var(--radius-md)]',
  md: 'h-16 px-3.5 py-1.5 rounded-[var(--radius-lg)]',
  lg: 'h-28 px-5 py-2.5 rounded-[var(--radius-xl)]',
  xl: 'h-36 px-6 py-3 rounded-[var(--radius-xl)]',
}

const inlineTileClasses: Record<BrandLogoSize, string> = {
  sm: 'h-9 w-12 px-1 py-0.5 rounded-[var(--radius-md)]',
  md: 'h-10 w-14 px-1 py-0.5 rounded-[var(--radius-md)]',
  lg: 'h-12 w-16 px-1.5 py-1 rounded-[var(--radius-lg)]',
  xl: 'h-14 w-20 px-1.5 py-1 rounded-[var(--radius-lg)]',
}

export function BrandLogo({
  variant = 'bare',
  size = 'md',
  alt = 'SAARTHI — Inclusive Urban Mobility',
  subtitle,
  className = '',
  loading = 'eager',
}: BrandLogoProps) {
  if (variant === 'inline') {
    return (
      <span
        className={`inline-flex shrink-0 items-center gap-2.5 ${className}`.trim()}
      >
        <span
          className={`inline-flex shrink-0 items-center justify-center bg-[var(--color-navy)] shadow-[var(--shadow-xs)] ${inlineTileClasses[size]}`}
        >
          <img
            src={saarthiLogo}
            alt=""
            width={INTRINSIC_WIDTH}
            height={INTRINSIC_HEIGHT}
            loading={loading}
            decoding="async"
            aria-hidden="true"
            className="h-full w-full object-contain"
          />
        </span>
        <span className="flex flex-col leading-tight">
          <span className="text-[var(--text-base)] font-bold tracking-tight text-[var(--color-navy)]">
            SAARTHI
          </span>
          {subtitle && (
            <span className="text-[0.6875rem] font-medium text-[var(--color-text-secondary)]">
              {subtitle}
            </span>
          )}
        </span>
      </span>
    )
  }

  if (variant === 'lockup') {
    return (
      <span
        className={`inline-flex w-fit shrink-0 items-center justify-center bg-[var(--color-navy)] shadow-[var(--shadow-xs)] ${lockupClasses[size]} ${className}`.trim()}
      >
        <img
          src={saarthiLogo}
          alt={alt}
          width={INTRINSIC_WIDTH}
          height={INTRINSIC_HEIGHT}
          loading={loading}
          decoding="async"
          className="h-full w-auto object-contain"
        />
      </span>
    )
  }

  return (
    <img
      src={saarthiLogo}
      alt={alt}
      width={INTRINSIC_WIDTH}
      height={INTRINSIC_HEIGHT}
      loading={loading}
      decoding="async"
      className={`block w-auto shrink-0 object-contain ${bareHeightClasses[size]} ${className}`.trim()}
    />
  )
}
