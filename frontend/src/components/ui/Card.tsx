import type { ComponentPropsWithRef } from 'react'

export type CardVariant = 'default' | 'surface' | 'outlined' | 'flat'
export type CardPadding = 'none' | 'sm' | 'md' | 'lg'

export interface CardProps extends ComponentPropsWithRef<'div'> {
  variant?: CardVariant
  padding?: CardPadding
  interactive?: boolean
}

const variantClasses: Record<CardVariant, string> = {
  default:
    'bg-[var(--color-white)] border border-[var(--color-border)] shadow-[var(--shadow-xs)]',
  surface:
    'bg-[var(--color-surface)] border border-[var(--color-border)]',
  outlined:
    'bg-[var(--color-white)] border border-[var(--color-border-strong)]',
  flat:
    'bg-[var(--color-white)] border border-[var(--color-border)]',
}

const paddingClasses: Record<CardPadding, string> = {
  none: 'p-0',
  sm: 'p-4',
  md: 'p-6',
  lg: 'p-7 sm:p-8',
}

export function Card({
  variant = 'default',
  padding = 'md',
  interactive = false,
  className = '',
  children,
  ...props
}: CardProps) {
  const classes = [
    'rounded-[var(--radius-panel)]',
    variantClasses[variant],
    paddingClasses[padding],
    interactive
      ? 'transition-[border-color,box-shadow] duration-[var(--transition-base)] hover:border-[var(--color-border-strong)] hover:shadow-[var(--shadow-sm)]'
      : '',
    className,
  ]
    .filter(Boolean)
    .join(' ')

  return (
    <div className={classes} {...props}>
      {children}
    </div>
  )
}

export function CardHeader({
  className = '',
  children,
  ...props
}: ComponentPropsWithRef<'div'>) {
  return (
    <div className={`flex flex-col gap-1.5 ${className}`.trim()} {...props}>
      {children}
    </div>
  )
}

export function CardTitle({
  className = '',
  children,
  ...props
}: ComponentPropsWithRef<'h3'>) {
  return (
    <h3
      className={`font-[var(--font-display)] text-[var(--text-lg)] font-semibold leading-[var(--leading-snug)] text-[var(--color-text-primary)] ${className}`.trim()}
      {...props}
    >
      {children}
    </h3>
  )
}

export function CardDescription({
  className = '',
  children,
  ...props
}: ComponentPropsWithRef<'p'>) {
  return (
    <p
      className={`text-[var(--text-sm)] leading-[var(--leading-relaxed)] text-[var(--color-text-secondary)] ${className}`.trim()}
      {...props}
    >
      {children}
    </p>
  )
}

export function CardContent({
  className = '',
  children,
  ...props
}: ComponentPropsWithRef<'div'>) {
  return (
    <div className={`mt-4 ${className}`.trim()} {...props}>
      {children}
    </div>
  )
}

export function CardFooter({
  className = '',
  children,
  ...props
}: ComponentPropsWithRef<'div'>) {
  return (
    <div
      className={`mt-6 flex items-center justify-end gap-3 border-t border-[var(--color-border)] pt-4 ${className}`.trim()}
      {...props}
    >
      {children}
    </div>
  )
}
