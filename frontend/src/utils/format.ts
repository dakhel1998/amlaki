import { i18n } from '@/i18n'

type Num = string | number | null | undefined

export function toNum(v: Num): number {
  if (v == null || v === '') return 0
  const n = typeof v === 'number' ? v : Number(v)
  return Number.isFinite(n) ? n : 0
}

/** Exact integer cents from a decimal string (used for client-side sum checks). */
export function cents(v: Num): number {
  if (v == null || v === '') return 0
  const s = String(v).trim()
  const neg = s.startsWith('-')
  const [i, f = ''] = s.replace('-', '').split('.')
  const c = Number(i || '0') * 100 + Number((f + '00').slice(0, 2))
  return neg ? -c : c
}
export function fromCents(c: number): string {
  const neg = c < 0
  const a = Math.abs(c)
  return `${neg ? '-' : ''}${Math.floor(a / 100)}.${String(a % 100).padStart(2, '0')}`
}

const nf0 = new Intl.NumberFormat('en-US', { maximumFractionDigits: 0 })
const nf2 = new Intl.NumberFormat('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })

/** 12,345 (whole riyals) or 12,345.50 when there are halalas. */
export function money(v: Num, opts: { decimals?: boolean } = {}): string {
  const n = toNum(v)
  if (opts.decimals) return nf2.format(n)
  return Number.isInteger(Math.round(n * 100) / 100) ? nf0.format(n) : nf2.format(n)
}

export function currency(): string {
  return i18n.global.locale.value === 'en' ? 'SAR' : 'ر.س'
}

export function moneyCur(v: Num): string {
  return `${money(v)} ${currency()}`
}

export function compact(v: Num): string {
  const n = toNum(v)
  const abs = Math.abs(n)
  const en = i18n.global.locale.value === 'en'
  if (abs >= 1_000_000) return `${(n / 1_000_000).toFixed(abs >= 10_000_000 ? 0 : 1)}${en ? 'M' : ' مليون'}`
  if (abs >= 1_000) return `${(n / 1_000).toFixed(abs >= 100_000 ? 0 : 1).replace(/\.0$/, '')}${en ? 'K' : ' ألف'}`
  return nf0.format(n)
}

export function pct(v: Num): string {
  return `${toNum(v).toFixed(1).replace(/\.0$/, '')}%`
}

/** dd/mm/yyyy from an ISO date. */
export function fmtDate(v: string | null | undefined): string {
  if (!v) return '—'
  const [y, m, d] = v.slice(0, 10).split('-')
  return `${d}/${m}/${y}`
}

export function isoDate(d: Date): string {
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

/** Today's date in Asia/Riyadh. */
export function todayIso(): string {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Riyadh' }).format(new Date())
}

export function monthName(m: number, short = false): string {
  return i18n.global.t(`months.${m}`) + (short ? '' : '')
}

export function mediaUrl(path: string | null | undefined): string | null {
  if (!path) return null
  if (path.startsWith('http')) {
    try {
      const u = new URL(path)
      return u.pathname
    } catch { return path }
  }
  return path
}

/** Long, human date in the current language, e.g. "الثلاثاء، 8 ديسمبر 2026" (Gregorian, Riyadh). */
export function longDate(iso?: string): string {
  const en = i18n.global.locale.value === 'en'
  const d = iso ? new Date(`${iso.slice(0, 10)}T12:00:00`) : new Date()
  return new Intl.DateTimeFormat(en ? 'en-GB' : 'ar-SA-u-ca-gregory-nu-latn', {
    weekday: 'long', day: 'numeric', month: 'long', year: 'numeric', timeZone: 'Asia/Riyadh',
  }).format(d)
}

/** One or two initials for an avatar. */
export function initials(name: string | null | undefined): string {
  const parts = String(name || '').trim().split(/\s+/).filter(Boolean)
  if (!parts.length) return '؟'
  // Arabic letters join into a "word" when paired, so Arabic names get a single initial.
  if (/[؀-ۿ]/.test(parts[0]) || parts.length === 1) return parts[0].slice(0, 1).toUpperCase()
  return `${parts[0].slice(0, 1)}${parts[1].slice(0, 1)}`.toUpperCase()
}

/** Stable soft tint for an avatar (identity only — never a status). */
const TINTS = [
  'bg-brand-100 text-brand-800', 'bg-accent-100 text-accent-800', 'bg-[#ede9fe] text-[#5b3fc4]',
  'bg-[#e0e7ff] text-[#3730a3]', 'bg-[#e2f3f3] text-[#0b6e6e]', 'bg-[#eef1f6] text-[#3b4560]',
]
export function tint(key: string | number | null | undefined): string {
  const s = String(key ?? '')
  let h = 0
  for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0
  return TINTS[h % TINTS.length]
}
