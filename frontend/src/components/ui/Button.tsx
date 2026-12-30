import type { ComponentPropsWithRef, ReactNode } from 'react'
import { Loader2 } from 'lucide-react'

export type ButtonVariant =
  | 'primary'
  | 'accent'
  | 'secondary'
  | 'outline'
  | 'ghost'
  | 'danger'

export type ButtonSize = 'sm' | 'md' | 'lg'

export interface ButtonProps extends ComponentPropsWithRef<'button'> {
  variant?: ButtonVariant
  size?: ButtonSize
  isLoading?: boolean
  leftIcon?: ReactNode
  rightIcon?: ReactNode
  fullWidth?: boolean
}

const variantClasses: Record<ButtonVariant, string> = {
  primary:
    'bg-[var(--color-navy)] text-[var(--color-text-inverse)] border border-transparent shadow-[var(--shadow-xs)] hover:bg-[var(--color-navy-hover)]',
  accent:
    'bg-[var(--color-cyan)] text-[var(--color-navy)] border border-transparent shadow-[var(--shadow-xs)] hover:bg-[var(--color-accent-hover)] hover:text-[var(--color-text-inverse)]',
  secondary:
    'bg-[var(--color-white)] text-[var(--color-text-primary)] border border-[var(--color-border)] shadow-[var(--shadow-xs)] hover:bg-[var(--color-surface)] hover:border-[var(--color-border-strong)]',
  outline:
    'bg-transparent text-[var(--color-navy)] border border-[var(--color-border-strong)] hover:bg-[var(--color-light-blue)] hover:border-[var(--color-cyan)]',
  ghost:
    'bg-transparent text-[var(--color-text-primary)] border border-transparent hover:bg-[var(--color-neutral-bg)]',
  danger:
    'bg-[var(--color-error)] text-[var(--color-text-inverse)] border border-transparent shadow-[var(--shadow-xs)] hover:bg-[var(--color-error-hover)]',
}

const sizeClasses: Record<ButtonSize, string> = {
  sm: 'h-9 px-3.5 text-sm gap-1.5 rounded-[var(--radius-md)]',
  md: 'h-11 px-5 text-sm gap-2 rounded-[var(--radius-lg)]',
  lg: 'h-12 px-6 text-base gap-2.5 rounded-[var(--radius-lg)]',
}

export function Button({
  variant = 'primary',
  size = 'md',
  isLoading = false,
  leftIcon,
  rightIcon,
  fullWidth = false,
  disabled,
  type = 'button',
  className = '',
  children,
  ...props
}: ButtonProps) {
  const isDisabled = Boolean(disabled || isLoading)

  const classes = [
    'inline-flex items-center justify-center font-semibold whitespace-nowrap select-none cursor-pointer',
    'transition-[background-color,border-color,color,box-shadow,transform] duration-[var(--transition-fast)]',
    'active:scale-[0.99]',
    'disabled:cursor-not-allowed disabled:opacity-55 disabled:active:scale-100',
    variantClasses[variant],
    sizeClasses[size],
    fullWidth ? 'w-full' : '',
    className,
  ]
    .filter(Boolean)
    .join(' ')

  return (
    <button
      type={type}
      disabled={isDisabled}
      aria-busy={isLoading || undefined}
      className={classes}
      {...props}
    >
      {isLoading ? (
        <Loader2
          className="h-4 w-4 shrink-0 animate-spin"
          aria-hidden="true"
        />
      ) : (
        leftIcon && (
          <span className="inline-flex shrink-0 items-center" aria-hidden="true">
            {leftIcon}
          </span>
        )
      )}
      <span>{children}</span>
      {!isLoading && rightIcon && (
        <span className="inline-flex shrink-0 items-center" aria-hidden="true">
          {rightIcon}
        </span>
      )}
    </button>
  )
}
