import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import en from './locales/en.json'
import mr from './locales/mr.json'
import hi from './locales/hi.json'

export type Language = 'en' | 'mr' | 'hi'
type Dictionary = typeof en

const dictionaries: Record<Language, Dictionary> = { en, mr, hi }
const LANGUAGE_STORAGE_KEY = 'saarthi.language'

function getInitialLanguage(): Language {
  if (typeof window === 'undefined') return 'en'
  const saved = window.localStorage.getItem(LANGUAGE_STORAGE_KEY)
  return saved === 'mr' || saved === 'hi' || saved === 'en' ? saved : 'en'
}

function resolve(dictionary: Dictionary, key: string): string | undefined {
  return key.split('.').reduce<unknown>((value, part) => {
    if (!value || typeof value !== 'object') return undefined
    return (value as Record<string, unknown>)[part]
  }, dictionary) as string | undefined
}

interface I18nContextValue {
  language: Language
  setLanguage: (language: Language) => void
  t: (key: string, fallback?: string) => string
}

const I18nContext = createContext<I18nContextValue | null>(null)

export function I18nProvider({ children }: { children: ReactNode }) {
  const [language, setLanguageState] = useState<Language>(getInitialLanguage)
  const setLanguage = (next: Language) => {
    setLanguageState(next)
    window.localStorage.setItem(LANGUAGE_STORAGE_KEY, next)
  }

  useEffect(() => {
    document.documentElement.lang = language === 'mr' ? 'mr' : language === 'hi' ? 'hi' : 'en'
  }, [language])

  const value = useMemo<I18nContextValue>(() => ({
    language,
    setLanguage,
    t: (key, fallback) => resolve(dictionaries[language], key) ?? resolve(en, key) ?? fallback ?? key,
  }), [language])

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>
}

// eslint-disable-next-line react-refresh/only-export-components
export function useI18n(): I18nContextValue {
  const value = useContext(I18nContext)
  if (!value) throw new Error('useI18n must be used within I18nProvider')
  return value
}
