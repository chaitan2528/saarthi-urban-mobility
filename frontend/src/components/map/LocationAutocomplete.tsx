import { useEffect, useId, useRef, useState } from 'react'
import type { ReactNode, RefObject } from 'react'
import { CheckCircle2, Loader2, MapPin, X } from 'lucide-react'
import { ApiClientError } from '../../services/apiClient'
import {
  searchLocations,
  type LocationSuggestion,
} from '../../services/locationService'
import { useI18n } from '../../i18n'

export interface SelectedLocationValue {
  name: string
  lat: number
  lon: number
}

export interface LocationAutocompleteProps {
  label: string
  placeholder: string
  value: string
  selectedLocation: SelectedLocationValue | null
  onChangeText: (text: string) => void
  onSelectLocation: (loc: SelectedLocationValue) => void
  onClearSelection: () => void
  leftIcon?: ReactNode
  error?: string
  inputRef?: RefObject<HTMLInputElement | null>
}

function highlightMatch(text: string, query: string): ReactNode {
  const cleaned = query.trim()
  if (cleaned.length < 2) return text
  const idx = text.toLowerCase().indexOf(cleaned.toLowerCase())
  if (idx === -1) return text
  const before = text.slice(0, idx)
  const match = text.slice(idx, idx + cleaned.length)
  const after = text.slice(idx + cleaned.length)
  return (
    <>
      {before}
      <mark className="rounded bg-[var(--color-info-bg)] px-0.5 font-semibold text-[var(--color-navy)]">
        {match}
      </mark>
      {after}
    </>
  )
}

export function LocationAutocomplete({
  label,
  placeholder,
  value,
  selectedLocation,
  onChangeText,
  onSelectLocation,
  onClearSelection,
  leftIcon,
  error,
  inputRef,
}: LocationAutocompleteProps) {
  const { t } = useI18n()
  const inputId = useId()
  const listboxId = `${inputId}-listbox`
  const containerRef = useRef<HTMLDivElement>(null)
  const abortRef = useRef<AbortController | null>(null)

  const [isOpen, setIsOpen] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [suggestions, setSuggestions] = useState<LocationSuggestion[]>([])
  const [searchError, setSearchError] = useState<string | null>(null)
  const [hasSearched, setHasSearched] = useState(false)
  const [activeIndex, setActiveIndex] = useState(-1)

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (
        containerRef.current &&
        !containerRef.current.contains(event.target as Node)
      ) {
        setIsOpen(false)
      }
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  useEffect(() => {
    const trimmed = value.trim()
    if (selectedLocation && selectedLocation.name === value) {
      return
    }
    if (trimmed.length < 2) {
      abortRef.current?.abort()
      return
    }

    const timer = window.setTimeout(async () => {
      abortRef.current?.abort()
      const controller = new AbortController()
      abortRef.current = controller

      setIsLoading(true)
      setSearchError(null)
      try {
        const res = await searchLocations(trimmed, {
          limit: 6,
          signal: controller.signal,
        })
        if (!controller.signal.aborted) {
          setSuggestions(res.results)
          setHasSearched(true)
          setActiveIndex(res.results.length > 0 ? 0 : -1)
          setIsOpen(true)
        }
      } catch (err) {
        if (controller.signal.aborted) return
        setSuggestions([])
        setHasSearched(true)
        setIsOpen(true)
        setSearchError(
          err instanceof ApiClientError
            ? err.detail
            : 'Unable to fetch location suggestions.',
        )
      } finally {
        if (!controller.signal.aborted) {
          setIsLoading(false)
        }
      }
    }, 350)

    return () => {
      window.clearTimeout(timer)
    }
  }, [value, selectedLocation])

  useEffect(() => {
    return () => abortRef.current?.abort()
  }, [])

  const handleChoose = (item: LocationSuggestion) => {
    const labelText = item.short_name || item.display_name
    onSelectLocation({
      name: labelText,
      lat: item.latitude,
      lon: item.longitude,
    })
    setIsOpen(false)
    setActiveIndex(-1)
  }

  const handleKeyDown = (event: React.KeyboardEvent<HTMLInputElement>) => {
    if (!isOpen) {
      if (event.key === 'ArrowDown' && suggestions.length > 0) {
        setIsOpen(true)
      }
      return
    }
    if (event.key === 'ArrowDown') {
      event.preventDefault()
      setActiveIndex((prev) =>
        suggestions.length === 0 ? -1 : (prev + 1) % suggestions.length,
      )
    } else if (event.key === 'ArrowUp') {
      event.preventDefault()
      setActiveIndex((prev) =>
        suggestions.length === 0
          ? -1
          : (prev - 1 + suggestions.length) % suggestions.length,
      )
    } else if (event.key === 'Enter' && activeIndex >= 0 && suggestions[activeIndex]) {
      event.preventDefault()
      handleChoose(suggestions[activeIndex])
    } else if (event.key === 'Escape') {
      setIsOpen(false)
      setActiveIndex(-1)
    }
  }

  return (
    <div ref={containerRef} className="relative flex flex-col gap-1.5">
      <div className="flex items-center justify-between gap-2">
        <label
          htmlFor={inputId}
          className="text-[var(--text-sm)] font-medium text-[var(--color-navy)]"
        >
          {label}
        </label>
        {selectedLocation && (
          <span className="inline-flex items-center gap-1 text-[var(--text-xs)] font-medium text-[var(--color-success-text)]">
            <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
            <span>{t('common.verified')}</span>
          </span>
        )}
      </div>

      <div className="relative">
        {leftIcon && (
          <span className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-[var(--color-text-muted)]">
            {leftIcon}
          </span>
        )}

        <input
          ref={inputRef}
          id={inputId}
          type="text"
          role="combobox"
          aria-expanded={isOpen}
          aria-controls={listboxId}
          aria-autocomplete="list"
          aria-activedescendant={
            activeIndex >= 0 ? `${listboxId}-opt-${activeIndex}` : undefined
          }
          placeholder={placeholder}
          value={value}
          onChange={(e) => {
            const next = e.target.value
            onChangeText(next)
            if (next.trim().length < 2) {
              setSuggestions([])
              setHasSearched(false)
              setSearchError(null)
              setIsOpen(false)
            }
          }}
          onFocus={() => {
            if (suggestions.length > 0 || searchError) {
              setIsOpen(true)
            }
          }}
          onKeyDown={handleKeyDown}
          className={`block h-11 w-full rounded-[var(--radius-md)] border bg-[var(--color-white)] ${
            leftIcon ? 'pl-9' : 'pl-3'
          } pr-9 text-[var(--text-sm)] text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-accent-hover)] ${
            error
              ? 'border-[var(--color-error)]'
              : 'border-[var(--color-border-strong)]'
          }`}
        />

        <span className="absolute top-1/2 right-2.5 flex -translate-y-1/2 items-center">
          {isLoading ? (
            <Loader2
              className="h-4 w-4 animate-spin text-[var(--color-accent-hover)]"
              aria-label={t('common.search')}
            />
          ) : value ? (
            <button
              type="button"
              onClick={() => {
                onClearSelection()
                setSuggestions([])
                setHasSearched(false)
                setSearchError(null)
                setIsOpen(false)
              }}
              aria-label={`${t('common.clear')} ${label}`}
              className="rounded p-0.5 text-[var(--color-text-muted)] hover:bg-[var(--color-surface)] hover:text-[var(--color-navy)]"
            >
              <X className="h-4 w-4" aria-hidden="true" />
            </button>
          ) : null}
        </span>
      </div>

      {error && (
        <p className="text-[var(--text-xs)] text-[var(--color-error-text)]">
          {error}
        </p>
      )}

      {isOpen && (
        <div
          id={listboxId}
          role="listbox"
          className="absolute top-full right-0 left-0 z-[600] mt-1 max-h-64 overflow-y-auto rounded-[var(--radius-md)] border border-[var(--color-border-strong)] bg-[var(--color-white)] shadow-lg"
        >
          {searchError && (
            <div className="px-3 py-2.5 text-[var(--text-xs)] text-[var(--color-error-text)]">
              {searchError}
            </div>
          )}

          {!searchError && hasSearched && suggestions.length === 0 && (
            <div className="px-3 py-2.5 text-[var(--text-xs)] text-[var(--color-text-muted)]">
              {t('common.notAvailable')}: no matching places found.
            </div>
          )}

          {suggestions.map((item, idx) => {
            const isActive = idx === activeIndex
            return (
              <button
                key={`${item.place_id}-${idx}`}
                id={`${listboxId}-opt-${idx}`}
                role="option"
                aria-selected={isActive}
                type="button"
                onMouseDown={(e) => {
                  e.preventDefault()
                  handleChoose(item)
                }}
                className={`flex w-full items-start gap-2.5 border-b border-[var(--color-border)] px-3 py-2 text-left text-[var(--text-xs)] last:border-b-0 ${
                  isActive
                    ? 'bg-[var(--color-info-bg)]'
                    : 'hover:bg-[var(--color-surface)]'
                }`}
              >
                <MapPin
                  className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--color-accent-hover)]"
                  aria-hidden="true"
                />
                <div className="min-w-0 flex-1">
                  <p className="truncate font-semibold text-[var(--color-navy)]">
                    {highlightMatch(item.short_name, value)}
                  </p>
                  <p className="line-clamp-2 text-[var(--color-text-secondary)]">
                    {highlightMatch(item.display_name, value)}
                  </p>
                  <p className="mt-0.5 text-[11px] text-[var(--color-text-muted)]">
                    {item.latitude.toFixed(4)}, {item.longitude.toFixed(4)} •{' '}
                    {item.data_status}
                  </p>
                </div>
              </button>
            )
          })}
        </div>
      )}
    </div>
  )
}
