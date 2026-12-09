<script setup lang="ts">
import {
  LayoutDashboard, Building2, Users, FileText, Wallet, TrendingUp, CalendarDays, BarChart3, Settings,
  Menu, Bell, LogOut, Languages, X, CalendarClock,
} from 'lucide-vue-next'
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { store, logout, loadProperties, refreshUnread } from '@/store'
import { setLanguage } from '@/i18n'
import { initials as toInitials, longDate } from '@/utils/format'
import NotificationsPanel from './NotificationsPanel.vue'
import BrandLogo from './BrandLogo.vue'

const { t, locale } = useI18n()
const route = useRoute()
const router = useRouter()
const notifOpen = ref(false)

interface NavItem { to: string; key: string; icon: unknown; match?: (p: string) => boolean; also?: string[] }
const groups: { key: string; items: NavItem[] }[] = [
  { key: 'overview', items: [{ to: '/', key: 'dashboard', icon: LayoutDashboard, match: (p) => p === '/' }] },
  {
    key: 'manage',
    items: [
      { to: '/properties', key: 'properties', icon: Building2 },
      { to: '/tenants', key: 'tenants', icon: Users },
      { to: '/contracts', key: 'contracts', icon: FileText },
    ],
  },
  {
    key: 'finance',
    items: [
      { to: '/collections', key: 'collections', icon: Wallet, also: ['/payments'] },
      { to: '/cashflow', key: 'cashflow', icon: TrendingUp },
      { to: '/calendar', key: 'calendar', icon: CalendarDays },
      { to: '/reports', key: 'reports', icon: BarChart3 },
    ],
  },
  { key: 'system', items: [{ to: '/settings', key: 'settings', icon: Settings }] },
]

function isActive(item: NavItem) {
  const p = route.path
  if (item.match) return item.match(p)
  return p.startsWith(item.to) || (item.also || []).some((a) => p.startsWith(a))
}

const userInitials = computed(() => toInitials(store.user?.name))
const today = computed(() => { void locale.value; return longDate() })

function toggleLang() {
  setLanguage(locale.value === 'ar' ? 'en' : 'ar')
}
async function doLogout() {
  await logout()
  router.push('/login')
}

onMounted(() => {
  loadProperties()
  refreshUnread()
  setInterval(refreshUnread, 5 * 60 * 1000)
})
watch(() => route.fullPath, () => { notifOpen.value = false; store.sidebarOpen = false })
</script>

<template>
  <div class="min-h-screen flex">
    <!-- Mobile scrim -->
    <Transition name="scrim">
      <div v-if="store.sidebarOpen" class="fixed inset-0 bg-ink/25 backdrop-blur-[2px] z-30 lg:hidden no-print"
        @click="store.sidebarOpen = false" />
    </Transition>

    <!-- Sidebar: sits at the start edge (right in Arabic, left in English) — light and airy -->
    <aside
      class="fixed lg:sticky top-0 z-40 h-screen w-[264px] shrink-0 flex flex-col text-ink-soft no-print start-0
             bg-white transition-transform duration-300 ease-out border-e border-surface-line"
      :class="store.sidebarOpen ? 'translate-x-0' : 'ltr:-translate-x-full rtl:translate-x-full lg:!translate-x-0'"
    >
      <!-- soft pastel glow -->
      <div class="pointer-events-none absolute inset-0 overflow-hidden">
        <div class="absolute -top-24 start-[-60px] w-64 h-64 rounded-full bg-brand-100/70 blur-3xl" />
        <div class="absolute bottom-[-60px] end-[-80px] w-64 h-64 rounded-full bg-accent-100/70 blur-3xl" />
      </div>

      <div class="relative h-[76px] flex items-center gap-3 px-5">
        <BrandLogo :size="40" />
        <button class="ms-auto lg:hidden w-8 h-8 rounded-lg flex items-center justify-center hover:bg-surface text-ink-muted"
          :aria-label="t('common.close')" @click="store.sidebarOpen = false">
          <X class="w-4 h-4" />
        </button>
      </div>

      <nav class="relative flex-1 overflow-y-auto px-3 pt-3 pb-4 space-y-5">
        <div v-for="g in groups" :key="g.key">
          <div class="px-3 mb-1.5 text-[11px] font-semibold tracking-wide text-ink-faint">{{ t(`navGroup.${g.key}`) }}</div>
          <div class="space-y-0.5">
            <RouterLink
              v-for="item in g.items" :key="item.key" :to="item.to"
              class="group relative flex items-center gap-3 px-3 h-10 rounded-xl text-[13.5px] font-medium transition-all duration-150"
              :class="isActive(item) ? 'bg-brand-50 text-brand-700 font-semibold' : 'hover:bg-surface hover:text-ink'"
            >
              <span v-if="isActive(item)" class="absolute start-0 top-2 bottom-2 w-[3px] rounded-full bg-gradient-to-b from-accent-400 to-brand-500" />
              <span class="w-7 h-7 rounded-lg flex items-center justify-center transition-colors"
                :class="isActive(item) ? 'bg-white text-brand-600 shadow-[0_2px_8px_-2px_rgba(36,87,230,.35)]' : 'text-ink-muted group-hover:text-brand-600'">
                <component :is="item.icon" class="w-[17px] h-[17px]" :stroke-width="isActive(item) ? 2.2 : 1.9" />
              </span>
              {{ t(`nav.${item.key}`) }}
            </RouterLink>
          </div>
        </div>
      </nav>

      <div class="relative p-3">
        <div class="flex items-center gap-3 p-2.5 rounded-2xl bg-surface-sunken border border-surface-line">
          <div class="avatar w-9 h-9 bg-gradient-to-br from-accent-300 to-brand-500 text-white">{{ userInitials }}</div>
          <div class="min-w-0 flex-1 leading-tight">
            <div class="text-[13px] font-semibold text-ink truncate">{{ store.user?.name }}</div>
            <div class="text-[11px] text-ink-muted truncate">{{ t('layout.owner') }} · <span class="num">@{{ store.user?.username }}</span></div>
          </div>
          <button class="w-8 h-8 rounded-lg flex items-center justify-center text-ink-muted hover:bg-white hover:text-bad-text transition"
            :title="t('common.logout')" :aria-label="t('common.logout')" @click="doLogout">
            <LogOut class="w-4 h-4 rtl:-scale-x-100" />
          </button>
        </div>
      </div>
    </aside>

    <div class="flex-1 min-w-0 flex flex-col">
      <header class="h-16 sticky top-0 z-20 bg-surface/80 backdrop-blur-xl flex items-center gap-2 px-4 lg:px-8 no-print">
        <button class="btn-ghost btn-icon lg:hidden" :aria-label="t('layout.menu')" @click="store.sidebarOpen = true"><Menu class="w-5 h-5" /></button>
        <RouterLink to="/" class="lg:hidden"><BrandLogo :size="32" :tagline="false" /></RouterLink>
        <div class="hidden sm:flex items-center gap-2 text-[13px] text-ink-muted">
          <CalendarClock class="w-4 h-4 text-ink-faint" />
          <span>{{ today }}</span>
        </div>
        <div class="flex-1" />
        <button class="btn-secondary btn-sm h-9 rounded-xl" @click="toggleLang">
          <Languages class="w-4 h-4" /> {{ t('common.language') }}
        </button>
        <div class="relative">
          <button class="btn-secondary btn-icon w-9 h-9 relative" :aria-label="t('notifications.title')" @click="notifOpen = !notifOpen">
            <Bell class="w-[18px] h-[18px]" />
            <span v-if="store.unread"
              class="absolute -top-1.5 -end-1.5 min-w-[19px] h-[19px] px-1 rounded-full bg-bad text-white text-[10.5px] font-bold flex items-center justify-center ring-2 ring-surface num">
              {{ store.unread > 99 ? '99+' : store.unread }}
            </span>
          </button>
          <NotificationsPanel v-if="notifOpen" @close="notifOpen = false" />
        </div>
      </header>
      <main class="flex-1 px-4 lg:px-8 pt-2 pb-10 max-w-[1520px] w-full mx-auto">
        <RouterView v-slot="{ Component, route: r }">
          <div :key="r.path" class="animate-rise"><component :is="Component" /></div>
        </RouterView>
      </main>
    </div>
  </div>
</template>

<style scoped>
.scrim-enter-active, .scrim-leave-active { transition: opacity .2s ease; }
.scrim-enter-from, .scrim-leave-to { opacity: 0; }
</style>
