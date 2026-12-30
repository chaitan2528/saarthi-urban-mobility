import type { ComponentPropsWithRef, ReactNode } from 'react'

export type BadgeVariant =
  | 'default'
  | 'navy'
  | 'info'
  | 'violet'
  | 'success'
  | 'warning'
  | 'error'

export type BadgeSize = 'sm' | 'md'

export interface BadgeProps extends ComponentPropsWithRef<'span'> {
  variant?: BadgeVariant
  size?: BadgeSize
  icon?: ReactNode
  dot?: boolean
}

const variantClasses: Record<BadgeVariant, string> = {
  default:
    'bg-[var(--color-neutral-bg)] text-[var(--color-neutral-text)] border-[var(--color-neutral-border)]',
  navy:
    'bg-[var(--color-navy)] text-[var(--color-text-inverse)] border-[var(--color-navy)]',
  info:
    'bg-[var(--color-info-bg)] text-[var(--color-info-text)] border-[var(--color-info-border)]',
  violet:
    'bg-[var(--color-brand-violet-bg)] text-[var(--color-brand-violet)] border-[var(--color-brand-violet-border)]',
  success:
    'bg-[var(--color-success-bg)] text-[var(--color-success-text)] border-[var(--color-success-border)]',
  warning:
    'bg-[var(--color-warning-bg)] text-[var(--color-warning-text)] border-[var(--color-warning-border)]',
  error:
    'bg-[var(--color-error-bg)] text-[var(--color-error-text)] border-[var(--color-error-border)]',
}

const dotColorClasses: Record<BadgeVariant, string> = {
  default: 'bg-[var(--color-text-muted)]',
  navy: 'bg-[var(--color-cyan)]',
  info: 'bg-[var(--color-accent-hover)]',
  violet: 'bg-[var(--color-brand-violet)]',
  success: 'bg-[var(--color-success)]',
  warning: 'bg-[var(--color-warning)]',
  error: 'bg-[var(--color-error)]',
}

const sizeClasses: Record<BadgeSize, string> = {
  sm: 'px-2 py-0.5 text-[var(--text-xs)] gap-1',
  md: 'px-2.5 py-1 text-[var(--text-xs)] gap-1.5',
}

export function Badge({
  variant = 'default',
  size = 'md',
  icon,
  dot = false,
  className = '',
  children,
  ...props
}: BadgeProps) {
  const classes = [
    'inline-flex items-center rounded-[var(--radius-sm)] border font-[var(--font-sans)] font-medium leading-none whitespace-nowrap',
    variantClasses[variant],
    sizeClasses[size],
    className,
  ]
    .filter(Boolean)
    .join(' ')

  return (
    <span className={classes} {...props}>
      {dot && (
        <span
          className={`h-1.5 w-1.5 shrink-0 rounded-full ${dotColorClasses[variant]}`}
          aria-hidden="true"
        />
      )}
      {icon && (
        <span className="inline-flex shrink-0 items-center" aria-hidden="true">
          {icon}
        </span>
      )}
      <span>{children}</span>
    </span>
  )
}
