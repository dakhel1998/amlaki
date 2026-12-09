import { createI18n } from 'vue-i18n'
import ar from './ar'
import en from './en'

export const i18n = createI18n({
  legacy: false,
  locale: 'ar',
  fallbackLocale: 'ar',
  messages: { ar, en },
  missingWarn: false,
  fallbackWarn: false,
})

export function setLanguage(lang: 'ar' | 'en') {
  i18n.global.locale.value = lang
  document.documentElement.lang = lang
  document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr'
  try { localStorage.setItem('amlak_lang', lang) } catch { /* noop */ }
}

export function currentLang(): 'ar' | 'en' {
  return i18n.global.locale.value as 'ar' | 'en'
}
