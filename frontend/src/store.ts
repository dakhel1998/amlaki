import { reactive } from 'vue'
import { api, getToken, setToken } from '@/api'
import { setLanguage } from '@/i18n'

export interface PropertyLite { id: number; name: string }

export const store = reactive({
  user: null as null | { id: number; username: string; name: string },
  properties: [] as PropertyLite[],
  unread: 0,
  sidebarOpen: false,
})

export async function loadUser(): Promise<boolean> {
  if (!getToken()) return false
  try {
    const { data } = await api.get('/auth/me/')
    store.user = data
    return true
  } catch {
    return false
  }
}

export async function login(username: string, password: string) {
  const { data } = await api.post('/auth/login/', { username, password })
  setToken(data.token)
  store.user = data.user
}

export async function logout() {
  try { await api.post('/auth/logout/') } catch { /* ignore */ }
  setToken(null)
  store.user = null
}

export async function loadProperties() {
  const { data } = await api.get('/properties/')
  store.properties = data.map((p: PropertyLite) => ({ id: p.id, name: p.name }))
}

export async function refreshUnread() {
  try {
    const { data } = await api.get('/notifications/', { params: { unread: 1 } })
    store.unread = data.unread
    return data
  } catch { return null }
}

export function initLanguage() {
  let lang = 'ar'
  try { lang = localStorage.getItem('amlak_lang') || 'ar' } catch { /* noop */ }
  setLanguage(lang === 'en' ? 'en' : 'ar')
}
