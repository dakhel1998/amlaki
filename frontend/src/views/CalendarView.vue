<script setup lang="ts">
import {
  ChevronLeft, ChevronRight, AlertTriangle, FileCheck2, FileX2, CheckCircle2, CircleDashed, Clock, CalendarClock,
  CalendarDays, Wallet, Hourglass, ArrowUpLeft, ArrowUpRight,
} from 'lucide-vue-next'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '@/api'
import PageHeader from '@/components/PageHeader.vue'
import FilterSelects from '@/components/FilterSelects.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import EmptyState from '@/components/EmptyState.vue'
import { cents, currency, fromCents, initials, isoDate, longDate, money, tint, todayIso } from '@/utils/format'
import { toastError } from '@/composables/ui'

/* eslint-disable @typescript-eslint/no-explicit-any */
const { t, tm, rt, locale } = useI18n()
const today = todayIso()
const cursor = ref(new Date(`${today.slice(0, 7)}-01T00:00:00`))
const property = ref<number | ''>('')
const data = ref<any>(null)
const loading = ref(false)
const selected = ref<string>(today)

const gridStart = computed(() => {
  const d = new Date(cursor.value)
  d.setDate(1 - d.getDay())
  return d
})
const days = computed(() => Array.from({ length: 42 }, (_, i) => {
  const d = new Date(gridStart.value)
  d.setDate(d.getDate() + i)
  return isoDate(d)
}))

async function load() {
  loading.value = true
  try {
    data.value = (await api.get('/calendar/', {
      params: { start: days.value[0], end: days.value[41], property: property.value || undefined },
    })).data
  } catch (e) { toastError(e) } finally { loading.value = false }
}
watch([cursor, property], load, { immediate: true })

const byDay = computed(() => {
  const m: Record<string, any[]> = {}
  for (const e of data.value?.events || []) (m[e.date] ||= []).push(e)
  return m
})
function shift(n: number) {
  const d = new Date(cursor.value)
  d.setMonth(d.getMonth() + n)
  cursor.value = d
}
function goToday() {
  cursor.value = new Date(`${today.slice(0, 7)}-01T00:00:00`)
  selected.value = today
}
const monthKey = computed(() => isoDate(cursor.value).slice(0, 7))
const monthName = computed(() => t(`months.${cursor.value.getMonth() + 1}`))

/* Event tone: status colour + icon (never colour alone). */
interface Tone { pill: string; chip: string; dot: string; icon: unknown }
const TONES: Record<string, Tone> = {
  paid: { pill: 'bg-good-bg text-good-text ring-good-line/70', chip: 'bg-good-bg text-good-text ring-good-line/60', dot: 'bg-good', icon: CheckCircle2 },
  overdue: { pill: 'bg-bad-bg text-bad-text ring-bad-line/70', chip: 'bg-bad-bg text-bad-text ring-bad-line/60', dot: 'bg-bad', icon: AlertTriangle },
  partial: { pill: 'bg-warn-bg text-warn-text ring-warn-line/70', chip: 'bg-warn-bg text-warn-text ring-warn-line/60', dot: 'bg-warn', icon: CircleDashed },
  due_today: { pill: 'bg-warn-bg text-warn-text ring-warn-line/70', chip: 'bg-warn-bg text-warn-text ring-warn-line/60', dot: 'bg-warn', icon: Clock },
  upcoming: { pill: 'bg-white text-ink-soft ring-surface-strong', chip: 'bg-surface-sunken text-ink-soft ring-surface-line', dot: 'bg-ink-faint', icon: CalendarClock },
  contract_start: { pill: 'bg-brand-50 text-brand-700 ring-brand-200/70', chip: 'bg-brand-50 text-brand-600 ring-brand-100', dot: 'bg-brand-400', icon: FileCheck2 },
  contract_end: { pill: 'bg-brand-100/70 text-brand-800 ring-brand-200', chip: 'bg-brand-100/70 text-brand-700 ring-brand-200', dot: 'bg-brand-700', icon: FileX2 },
}
function tone(e: any): Tone {
  return TONES[e.type === 'installment' ? e.state : e.type] || TONES.upcoming
}
function eventLabel(e: any) {
  if (e.type === 'contract_start') return t('calendar.contractStart')
  if (e.type === 'contract_end') return t('calendar.contractEnd')
  return t(`state.${e.state}`)
}
const legend = computed(() => [
  { k: 'paid', label: t('state.paid') }, { k: 'overdue', label: t('state.overdue') },
  { k: 'due_today', label: t('state.due_today') }, { k: 'partial', label: t('state.partial') },
  { k: 'upcoming', label: t('state.upcoming') },
  { k: 'contract_start', label: t('calendar.contractStart') }, { k: 'contract_end', label: t('calendar.contractEnd') },
])

/* Month figures — computed from the loaded events (exact, in cents). */
const monthStats = computed(() => {
  let due = 0
  let rem = 0
  let count = 0
  for (const e of data.value?.events || []) {
    if (!String(e.date).startsWith(monthKey.value)) continue
    count++
    if (e.type === 'installment') { due += cents(e.amount); rem += cents(e.remaining) }
  }
  return { due: fromCents(due), remaining: fromCents(rem), count }
})

const selectedEvents = computed(() => byDay.value[selected.value] || [])
const weekdays = computed(() => (tm('weekdays') as unknown as Parameters<typeof rt>[0][]).map((w) => rt(w)))
const shortName = (n: string) => String(n || '').split(/\s+/).slice(0, 2).join(' ')
const shortDay = (w: string) => (locale.value === 'ar' ? w.replace(/^ال/, '') : w.slice(0, 3))
const ChevronPrev = computed(() => (locale.value === 'ar' ? ChevronRight : ChevronLeft))
const ChevronNext = computed(() => (locale.value === 'ar' ? ChevronLeft : ChevronRight))
const goIcon = computed(() => (locale.value === 'ar' ? ArrowUpLeft : ArrowUpRight))
const selectedLong = computed(() => { void locale.value; return longDate(selected.value) })
</script>

<template>
  <div>
    <PageHeader :title="t('calendar.title')" :subtitle="t('calendar.subtitle')">
      <FilterSelects v-model:property="property" :show-year="false" />
    </PageHeader>

    <div class="grid grid-cols-1 xl:grid-cols-[1fr_330px] gap-5 items-start">
      <!-- ── Month grid ── -->
      <section class="card overflow-hidden">
        <div class="flex flex-wrap items-center justify-between gap-3 px-5 py-4 border-b border-surface-line/80">
          <div class="flex items-center gap-3">
            <span class="w-11 h-11 rounded-2xl bg-gradient-to-br from-brand-400 to-brand-600 text-white flex items-center justify-center shadow-brand">
              <CalendarDays class="w-5 h-5" />
            </span>
            <div class="leading-tight">
              <h2 class="font-display text-[22px] font-semibold text-ink">{{ monthName }}</h2>
              <div class="text-[12.5px] text-ink-muted num">{{ cursor.getFullYear() }}</div>
            </div>
          </div>
          <div class="flex items-center gap-2">
            <button class="btn-secondary btn-sm" @click="goToday">{{ t('common.today') }}</button>
            <div class="inline-flex rounded-xl border border-surface-line bg-white shadow-xs overflow-hidden">
              <button class="w-9 h-8 flex items-center justify-center text-ink-soft hover:bg-surface-sunken hover:text-ink transition" :aria-label="t('common.prev')" @click="shift(-1)">
                <component :is="ChevronPrev" class="w-4 h-4" />
              </button>
              <span class="w-px bg-surface-line" />
              <button class="w-9 h-8 flex items-center justify-center text-ink-soft hover:bg-surface-sunken hover:text-ink transition" :aria-label="t('common.next')" @click="shift(1)">
                <component :is="ChevronNext" class="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>

        <div class="grid grid-cols-7 bg-surface-sunken border-b border-surface-line/80">
          <div v-for="(w, i) in weekdays" :key="w" class="py-2.5 text-center text-[12px] font-semibold"
            :class="i === 5 || i === 6 ? 'text-ink-faint' : 'text-ink-muted'">
            <span class="hidden sm:inline">{{ w }}</span><span class="sm:hidden">{{ shortDay(w) }}</span>
          </div>
        </div>

        <div class="grid grid-cols-7 transition-opacity" :class="loading ? 'opacity-60' : ''">
          <button
            v-for="(d, idx) in days" :key="d"
            class="group relative min-h-[60px] sm:min-h-[116px] p-1.5 sm:p-2 text-start flex flex-col gap-1 border-surface-line/70 transition-colors focus:outline-none"
            :class="[
              idx % 7 !== 6 ? 'border-e' : '', idx < 35 ? 'border-b' : '',
              d.slice(0, 7) !== monthKey ? 'bg-surface-sunken/70' : 'bg-white hover:bg-brand-50/40',
              d === today ? '!bg-brand-50/60' : '',
              selected === d ? 'ring-2 ring-inset ring-brand-400 z-[1]' : '',
            ]"
            @click="selected = d"
          >
            <span class="flex items-center justify-between w-full">
              <span class="text-[12.5px] num w-7 h-7 flex items-center justify-center rounded-full font-semibold"
                :class="d === today ? 'bg-brand-600 text-white shadow-brand' : d.slice(0, 7) !== monthKey ? 'text-ink-faint' : 'text-ink-soft group-hover:text-ink'">
                {{ Number(d.slice(8)) }}
              </span>
              <span v-if="(byDay[d] || []).length > 3" class="hidden sm:inline text-[10.5px] font-semibold text-ink-muted">
                {{ t('calendar.more', { n: byDay[d].length - 3 }) }}
              </span>
            </span>
            <span class="hidden sm:flex flex-col gap-1 w-full">
              <span v-for="(e, i) in (byDay[d] || []).slice(0, 3)" :key="i"
                class="inline-flex items-center gap-1 h-[22px] px-1.5 rounded-md text-[11px] font-semibold ring-1 ring-inset w-full min-w-0"
                :class="tone(e).pill">
                <component :is="tone(e).icon" class="w-3 h-3 shrink-0" :stroke-width="2.4" />
                <span class="truncate" :title="e.tenant">{{ shortName(e.tenant) }}</span>
              </span>
            </span>
            <span v-if="(byDay[d] || []).length" class="sm:hidden flex gap-[3px] flex-wrap px-1">
              <span v-for="(e, i) in byDay[d].slice(0, 4)" :key="i" class="w-1.5 h-1.5 rounded-full" :class="tone(e).dot" />
            </span>
          </button>
        </div>

        <div class="flex flex-wrap items-center gap-x-4 gap-y-2 px-5 py-3.5 border-t border-surface-line/80 bg-surface-sunken">
          <span class="eyebrow">{{ t('calendar.legend') }}</span>
          <span v-for="l in legend" :key="l.k" class="inline-flex items-center gap-1.5 text-[12px] font-medium text-ink-soft">
            <span class="w-5 h-5 rounded-md ring-1 ring-inset flex items-center justify-center" :class="TONES[l.k].pill">
              <component :is="TONES[l.k].icon" class="w-3 h-3" :stroke-width="2.4" />
            </span>
            {{ l.label }}
          </span>
        </div>
      </section>

      <!-- ── Side column ── -->
      <div class="space-y-4">
        <div v-if="!data" class="space-y-4"><div class="skeleton h-[150px] rounded-2xl" /><div class="skeleton h-[280px] rounded-2xl" /></div>
        <template v-else>
          <section class="card p-5">
            <div class="eyebrow mb-3">{{ monthName }} <span class="num">{{ cursor.getFullYear() }}</span></div>
            <div class="grid grid-cols-2 gap-4">
              <div>
                <div class="flex items-center gap-2 text-[12px] text-ink-muted font-semibold">
                  <span class="w-7 h-7 rounded-lg bg-brand-50 text-brand-600 ring-1 ring-inset ring-brand-100 flex items-center justify-center"><Wallet class="w-3.5 h-3.5" /></span>
                  {{ t('calendar.monthDue') }}
                </div>
                <div class="kpi text-[20px] text-ink num mt-2">{{ money(monthStats.due) }} <span class="text-[11px] text-ink-faint font-sans font-semibold">{{ currency() }}</span></div>
              </div>
              <div>
                <div class="flex items-center gap-2 text-[12px] text-ink-muted font-semibold">
                  <span class="w-7 h-7 rounded-lg bg-idle-bg text-idle-text ring-1 ring-inset ring-idle-line/60 flex items-center justify-center"><Hourglass class="w-3.5 h-3.5" /></span>
                  {{ t('calendar.monthRemaining') }}
                </div>
                <div class="kpi text-[20px] text-ink num mt-2">{{ money(monthStats.remaining) }} <span class="text-[11px] text-ink-faint font-sans font-semibold">{{ currency() }}</span></div>
              </div>
            </div>
            <RouterLink to="/collections?tab=overdue"
              class="group mt-4 flex items-center gap-3 rounded-xl bg-bad-bg/70 ring-1 ring-inset ring-bad-line/60 px-3.5 py-3 hover:bg-bad-bg transition-colors">
              <span class="w-9 h-9 rounded-xl bg-white text-bad-text ring-1 ring-inset ring-bad-line/60 flex items-center justify-center"><AlertTriangle class="w-[18px] h-[18px]" /></span>
              <span class="flex-1 min-w-0">
                <span class="block text-[12px] text-bad-text font-semibold">{{ t('calendar.overdueTotal') }}</span>
                <span class="block kpi text-[18px] text-bad-text num">{{ money(data.overdue_total) }} <span class="text-[11px] font-sans">{{ currency() }}</span></span>
              </span>
              <component :is="goIcon" class="w-4 h-4 text-bad-text/60 group-hover:text-bad-text transition" />
            </RouterLink>
          </section>

          <section class="card overflow-hidden">
            <header class="flex items-center gap-3 px-5 py-4 border-b border-surface-line/80">
              <span class="w-12 shrink-0 rounded-xl bg-brand-600 text-white text-center py-1.5 shadow-brand">
                <span class="block kpi text-[18px] leading-5 num">{{ Number(selected.slice(8, 10)) }}</span>
                <span class="block text-[10px] font-semibold leading-4 text-white/80">{{ t(`months.${Number(selected.slice(5, 7))}`) }}</span>
              </span>
              <div class="min-w-0">
                <h3 class="card-title truncate">{{ selectedLong }}</h3>
                <p class="text-[12px] text-ink-muted">{{ t('calendar.eventsCount', selectedEvents.length) }}</p>
              </div>
            </header>
            <ul class="divide-y divide-surface-line/70 max-h-[560px] overflow-y-auto">
              <li v-for="(e, i) in selectedEvents" :key="i" class="px-5 py-3.5 hover:bg-brand-50/30 transition-colors">
                <div class="flex items-start gap-3">
                  <span class="avatar" :class="tint(e.tenant_id)">{{ initials(e.tenant) }}</span>
                  <div class="flex-1 min-w-0">
                    <div class="flex items-center justify-between gap-2">
                      <RouterLink :to="`/tenants/${e.tenant_id}`" class="font-semibold text-[13.5px] text-ink hover:text-brand-600 truncate">{{ e.tenant }}</RouterLink>
                      <StatusBadge v-if="e.type === 'installment'" :state="e.state" />
                      <span v-else class="chip" :class="tone(e).chip"><component :is="tone(e).icon" class="w-3.5 h-3.5" :stroke-width="2.2" />{{ eventLabel(e) }}</span>
                    </div>
                    <div class="text-[12px] text-ink-muted mt-0.5 truncate">{{ e.units }} · {{ e.property }}</div>
                    <div v-if="e.type === 'installment'" class="mt-2 flex items-center gap-3 text-[12px]">
                      <span class="text-ink-muted">{{ t('collections.installmentAmount') }}
                        <span class="num kpi text-[13px] text-ink ms-1">{{ money(e.amount) }}</span></span>
                      <span v-if="Number(e.remaining) > 0" class="text-ink-muted">· {{ t('calendar.remainingShort') }}
                        <span class="num kpi text-[13px] ms-1" :class="e.state === 'overdue' ? 'text-bad-text' : 'text-ink'">{{ money(e.remaining) }}</span></span>
                    </div>
                    <RouterLink v-else :to="`/contracts/${e.contract_id}`" class="mt-2 inline-flex items-center gap-1 text-[12px] link">
                      <span class="kbd">{{ e.contract_number }}</span>
                    </RouterLink>
                  </div>
                </div>
              </li>
              <li v-if="!selectedEvents.length"><EmptyState :title="t('calendar.noEvents')" :icon="CalendarDays" /></li>
            </ul>
          </section>
        </template>
      </div>
    </div>
  </div>
</template>
