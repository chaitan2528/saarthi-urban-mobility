import { useId } from 'react'
import type { ComponentPropsWithRef, ReactNode } from 'react'

export interface InputProps extends ComponentPropsWithRef<'input'> {
  label?: string
  helperText?: string
  error?: string
  leftIcon?: ReactNode
  rightIcon?: ReactNode
  fullWidth?: boolean
  containerClassName?: string
}

export function Input({
  id,
  label,
  helperText,
  error,
  leftIcon,
  rightIcon,
  fullWidth = true,
  containerClassName = '',
  className = '',
  disabled,
  required,
  ...props
}: InputProps) {
  const generatedId = useId()
  const inputId = id ?? generatedId
  const helperId = `${inputId}-helper`
  const errorId = `${inputId}-error`

  const describedBy = [
    error ? errorId : null,
    helperText && !error ? helperId : null,
    props['aria-describedby'] ?? null,
  ]
    .filter(Boolean)
    .join(' ') || undefined

  const inputClasses = [
    'block h-11 w-full rounded-[var(--radius-lg)] bg-[var(--color-white)]',
    'text-[var(--text-sm)] font-normal text-[var(--color-text-primary)]',
    'placeholder:text-[var(--color-text-muted)]',
    'border shadow-[var(--shadow-xs)]',
    'transition-[border-color,box-shadow,background-color] duration-[var(--transition-fast)]',
    'focus-visible:outline-2 focus-visible:outline-offset-0',
    error
      ? 'border-[var(--color-error)] focus-visible:outline-[var(--color-error)]'
      : 'border-[var(--color-border)] hover:border-[var(--color-border-strong)] focus-visible:border-[var(--color-cyan)] focus-visible:outline-[var(--color-cyan)]',
    'disabled:cursor-not-allowed disabled:bg-[var(--color-neutral-bg)] disabled:text-[var(--color-text-muted)]',
    leftIcon ? 'pl-10' : 'pl-3.5',
    rightIcon ? 'pr-10' : 'pr-3.5',
    className,
  ]
    .filter(Boolean)
    .join(' ')

  return (
    <div
      className={[
        'flex flex-col gap-1.5',
        fullWidth ? 'w-full' : 'w-auto',
        containerClassName,
      ]
        .filter(Boolean)
        .join(' ')}
    >
      {label && (
        <label
          htmlFor={inputId}
          className="text-[var(--text-sm)] font-medium text-[var(--color-text-primary)]"
        >
          {label}
          {required && (
            <span
              className="ml-1 text-[var(--color-error)]"
              aria-hidden="true"
            >
              *
            </span>
          )}
        </label>
      )}

      <div className="relative flex items-center">
        {leftIcon && (
          <span
            className="pointer-events-none absolute left-3 inline-flex items-center text-[var(--color-text-muted)]"
            aria-hidden="true"
          >
            {leftIcon}
          </span>
        )}

        <input
          id={inputId}
          disabled={disabled}
          required={required}
          aria-invalid={error ? true : undefined}
          aria-describedby={describedBy}
          className={inputClasses}
          {...props}
        />

        {rightIcon && (
          <span
            className="absolute right-3 inline-flex items-center text-[var(--color-text-muted)]"
            aria-hidden="true"
          >
            {rightIcon}
          </span>
        )}
      </div>

      {error ? (
        <p
          id={errorId}
          role="alert"
          className="text-[var(--text-xs)] font-medium text-[var(--color-error-text)]"
        >
          {error}
        </p>
      ) : (
        helperText && (
          <p
            id={helperId}
            className="text-[var(--text-xs)] text-[var(--color-text-secondary)]"
          >
            {helperText}
          </p>
        )
      )}
    </div>
  )
}
