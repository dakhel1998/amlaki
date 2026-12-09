import axios, { AxiosError } from 'axios'

const TOKEN_KEY = 'amlak_token'

export const api = axios.create({ baseURL: '/api' })

export function getToken(): string | null {
  try { return localStorage.getItem(TOKEN_KEY) } catch { return null }
}
export function setToken(token: string | null) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token)
    else localStorage.removeItem(TOKEN_KEY)
  } catch { /* storage unavailable */ }
}

api.interceptors.request.use((config) => {
  const token = getToken()
  if (token) config.headers.Authorization = `Token ${token}`
  return config
})

let onUnauthorized: () => void = () => {}
export function setUnauthorizedHandler(fn: () => void) { onUnauthorized = fn }

api.interceptors.response.use(
  (r) => r,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      setToken(null)
      onUnauthorized()
    }
    return Promise.reject(error)
  },
)

function flatten(data: unknown): string[] {
  if (data == null) return []
  if (typeof data === 'string') return [data]
  if (Array.isArray(data)) return data.flatMap(flatten)
  if (typeof data === 'object') {
    return Object.entries(data as Record<string, unknown>)
      .filter(([k]) => k !== 'conflicts')
      .flatMap(([, v]) => flatten(v))
  }
  return [String(data)]
}

/** Human-readable message from a DRF error; picks the current language half of "ar / en" messages. */
export function errorMessage(e: unknown, lang = 'ar'): string {
  const err = e as AxiosError
  const data = err?.response?.data
  let msgs = flatten(data)
  if (data instanceof Blob || (typeof data === 'string' && data.startsWith('<'))) msgs = []
  if (!msgs.length) msgs = [err?.message || 'Error']
  return msgs
    .map((m) => {
      const parts = m.split(' / ')
      return parts.length === 2 ? (lang === 'en' ? parts[1] : parts[0]) : m
    })
    .join(' — ')
}

export function fieldErrors(e: unknown): Record<string, string> {
  const data = (e as AxiosError)?.response?.data as Record<string, unknown> | undefined
  const out: Record<string, string> = {}
  if (data && typeof data === 'object' && !Array.isArray(data)) {
    for (const [k, v] of Object.entries(data)) out[k] = flatten(v).join(' ')
  }
  return out
}

/** Download a binary export using the auth header. */
export async function download(url: string, params: Record<string, unknown>, filename: string) {
  const r = await api.get(url, { params, responseType: 'blob' })
  const type = String(r.headers['content-type'] || '')
  const blobUrl = URL.createObjectURL(r.data)
  if (type.includes('text/html')) {
    window.open(blobUrl, '_blank')
    return
  }
  const a = document.createElement('a')
  a.href = blobUrl
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(blobUrl), 2000)
}

export async function upload(url: string, file: File, extra: Record<string, string> = {}) {
  const fd = new FormData()
  fd.append('file', file)
  for (const [k, v] of Object.entries(extra)) fd.append(k, v)
  return api.post(url, fd)
}
