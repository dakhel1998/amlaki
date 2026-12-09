<script setup lang="ts">
import {
  Hourglass, AlertTriangle, CalendarClock, DoorOpen, Building2, Store, Home, KeyRound, UserX, FileWarning, Wallet,
  TrendingUp, BarChart3, PieChart, Receipt, ArrowUpLeft, ArrowUpRight, LayoutGrid, Landmark, CalendarRange,
} from 'lucide-vue-next'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '@/api'
import { store } from '@/store'
import StatCard from '@/components/StatCard.vue'
import Panel from '@/components/Panel.vue'
import FilterSelects from '@/components/FilterSelects.vue'
import BarChart from '@/components/BarChart.vue'
import ComboChart from '@/components/ComboChart.vue'
import DonutChart from '@/components/DonutChart.vue'
import GaugeChart from '@/components/GaugeChart.vue'
import Illustration from '@/components/Illustration.vue'
import { currency, fmtDate, initials, longDate, money, pct, tint, toNum } from '@/utils/format'
import { SERIES, STATUS } from '@/utils/colors'
import { toastError } from '@/composables/ui'

/* eslint-disable @typescript-eslint/no-explicit-any */
const { t, locale } = useI18n()
const year = ref(new Date().getFullYear())
const property = ref<number | ''>('')
const d = ref<any>(null)
const loading = ref(false)
const LIST_ROWS = 5

async function load() {
  loading.value = true
  try {
    const { data } = await api.get('/dashboard/', { params: { year: year.value, property: property.value || undefined } })
    d.value = data
  } catch (e) { toastError(e) } finally { loading.value = false }
}
watch([year, property], load, { immediate: true })

const f = computed(() => d.value?.finance || {})
const s = computed(() => d.value?.stats || {})
const goIcon = computed(() => (locale.value === 'ar' ? ArrowUpLeft : ArrowUpRight))
const today = computed(() => { void locale.value; return longDate() })
const monthLabels = computed(() => Array.from({ length: 12 }, (_, i) => t(`months.${i + 1}`)))
const currentMonth = computed(() => (d.value && Number(d.value.today?.slice(0, 4)) === year.value ? Number(d.value.today.slice(5, 7)) - 1 : -1))

/* Hero: the year's dues as one bar — collected (filled) / overdue / still upcoming. */
const split = computed(() => {
  const total = toNum(f.value.year_due)
  const parts = [
    { k: 'collected', v: toNum(f.value.collected), dot: 'bg-collected', label: t('fin.collected') },
    { k: 'overdue', v: toNum(f.value.overdue), dot: 'bg-bad', label: t('fin.overdue') },
    { k: 'upcoming', v: toNum(f.value.upcoming), dot: 'bg-brand-200', label: t('fin.upcoming') },
  ]
  return parts.map((p) => ({ ...p, w: total ? (p.v / total) * 100 : 0 }))
})

const monthlyDue = computed(() => ({ label: t('fin.due'), color: SERIES.due, data: (d.value?.charts.monthly || []).map((m: any) => m.due) }))
const monthlyCash = computed(() => ({ label: t('dashboard.cashLine'), color: SERIES.cash, data: (d.value?.charts.monthly || []).map((m: any) => m.cash) }))
const breakdown = computed(() => [
  { label: t('fin.collected'), value: f.value.collected || 0, color: SERIES.collected },
  { label: t('fin.overdue'), value: f.value.overdue || 0, color: STATUS.overdue },
  { label: t('fin.upcoming'), value: f.value.upcoming || 0, color: STATUS.neutral },
])
const props = computed(() => d.value?.charts.properties || [])
const propSeries = computed(() => [
  { label: t('fin.due'), data: props.value.map((p: any) => p.due), color: SERIES.due },
  { label: t('fin.collected'), data: props.value.map((p: any) => p.collected), color: SERIES.collected },
])
const yearly = computed(() => d.value?.charts.yearly || [])
const yearlySeries = computed(() => [
  { label: t('fin.due'), data: yearly.value.map((y: any) => y.due), color: SERIES.due },
  { label: t('fin.cash'), data: yearly.value.map((y: any) => y.cash), color: SERIES.cash },
  { label: t('fin.collected'), data: yearly.value.map((y: any) => y.collected), color: SERIES.collected },
])
interface Tile { k: string; v: string | number; i: unknown; to: string; tone?: 'bad' | 'warn' }
const tiles = computed<Tile[]>(() => [
  { k: 'properties', v: s.value.properties, i: Building2, to: '/properties' },
  { k: 'units', v: s.value.units, i: LayoutGrid, to: '/properties' },
  { k: 'shops', v: s.value.shops, i: Store, to: '/properties' },
  { k: 'apartments', v: s.value.apartments, i: Home, to: '/properties' },
  { k: 'occupied', v: s.value.occupied, i: KeyRound, to: '/properties' },
  { k: 'vacant', v: s.value.vacant, i: DoorOpen, to: '/reports?r=occupancy&status=vacant' },
  { k: 'lateTenants', v: s.value.late_tenants, i: UserX, to: '/collections?tab=overdue', tone: s.value.late_tenants > 0 ? 'bad' : undefined },
  { k: 'expiring', v: s.value.expiring_contracts, i: FileWarning, to: '/contracts?state=expiring', tone: s.value.expiring_contracts > 0 ? 'warn' : undefined },
])
const windows = computed(() => {
  const w = [{ k: 'due30', v: toNum(f.value.due_30) }, { k: 'due60', v: toNum(f.value.due_60) }, { k: 'due90', v: toNum(f.value.due_90) }]
  const max = Math.max(1, ...w.map((x) => x.v))
  return w.map((x) => ({ ...x, h: Math.max(6, (x.v / max) * 100) }))
})
const compareHeight = computed(() => Math.max(200, props.value.length * 70 + 40))
const showAllOverdue = computed(() => toNum(f.value.all_overdue) !== toNum(f.value.overdue))
const more = (arr: any[] | undefined) => Math.max(0, (arr?.length || 0) - LIST_ROWS)
</script>

<template>
  <div>
    <!-- Page bar -->
    <div class="flex flex-wrap items-end justify-between gap-3 mb-5 pt-2">
      <div>
        <h1 class="font-display text-[26px] font-semibold text-ink leading-tight">{{ t('dashboard.title') }}</h1>
        <p class="text-[13.5px] text-ink-muted mt-1">{{ t('dashboard.subtitle') }}</p>
      </div>
      <div class="flex flex-wrap items-center gap-2"><FilterSelects v-model:year="year" v-model:property="property" :years="d?.years" /></div>
    </div>

    <!-- Skeleton -->
    <div v-if="!d" class="space-y-5">
      <div class="skeleton h-[290px] rounded-3xl" />
      <div class="grid grid-cols-2 xl:grid-cols-4 gap-4"><div v-for="i in 4" :key="i" class="skeleton h-[136px] rounded-2xl" /></div>
      <div class="grid grid-cols-1 xl:grid-cols-3 gap-5"><div class="skeleton h-96 rounded-2xl xl:col-span-2" /><div class="skeleton h-96 rounded-2xl" /></div>
    </div>

    <div v-else class="space-y-5 transition-opacity" :class="loading ? 'opacity-60' : ''">
      <!-- ══ 1. Hero ══ -->
      <section class="relative overflow-hidden rounded-[26px] bg-hero text-ink shadow-card ring-1 ring-inset ring-brand-100">
        <div class="absolute inset-0 pattern-grid" />
        <div class="absolute -top-32 -start-24 w-96 h-96 rounded-full bg-white/70 blur-3xl" />
        <Illustration name="skyline" class="absolute bottom-[68px] end-[290px] w-[340px] max-w-[30%] h-auto text-brand-400/[.07] pointer-events-none hidden 2xl:block" />

        <div class="relative grid grid-cols-1 lg:grid-cols-[1fr_auto] gap-8 p-6 sm:p-8">
          <div class="min-w-0">
            <div class="flex flex-wrap items-center gap-x-3 gap-y-1 text-[13px]">
              <span class="font-semibold text-brand-700">{{ t('dashboard.greeting', { name: store.user?.name || '' }) }}</span>
              <span class="w-1 h-1 rounded-full bg-accent-400" />
              <span class="text-ink-muted">{{ today }}</span>
            </div>

            <div class="mt-6 text-[13px] text-ink-soft font-medium flex items-center gap-2">
              <CalendarRange class="w-4 h-4 text-brand-500" />{{ t('fin.yearDue') }} · <span class="num">{{ year }}</span>
            </div>
            <div class="mt-2 flex items-baseline gap-2.5">
              <span class="kpi text-[44px] sm:text-[54px] leading-none num text-brand-900">{{ money(f.year_due) }}</span>
              <span class="text-[16px] font-semibold text-brand-500">{{ currency() }}</span>
            </div>

            <div class="mt-7 max-w-[600px]">
              <div class="flex h-2.5 rounded-full overflow-hidden bg-white ring-1 ring-inset ring-brand-100 gap-[3px]">
                <div v-for="p in split" v-show="p.w > 0" :key="p.k" :class="p.dot" class="h-full rounded-full transition-all duration-700" :style="{ width: `${p.w}%` }" />
              </div>
              <div class="mt-4 grid grid-cols-3 gap-4">
                <div v-for="p in split" :key="p.k" class="min-w-0">
                  <div class="flex items-center gap-1.5 text-[12px] text-ink-muted"><span class="w-2 h-2 rounded-full" :class="p.dot" />{{ p.label }}</div>
                  <div class="kpi text-[18px] sm:text-[20px] num mt-1 truncate text-ink">{{ money(p.v) }}</div>
                </div>
              </div>
            </div>
          </div>

          <div class="flex flex-col items-center justify-center lg:ps-8 lg:border-s border-brand-100">
            <GaugeChart :value="f.collection_rate" :label="t('fin.collectionRate')" color="#2457e6" track="#ffffff" :size="230" />
            <RouterLink to="/collections" class="mt-4 inline-flex items-center gap-1.5 text-[12.5px] font-semibold text-brand-700 hover:text-brand-900 transition">
              {{ t('nav.collections') }}<component :is="goIcon" class="w-3.5 h-3.5" />
            </RouterLink>
          </div>
        </div>

        <div class="relative grid grid-cols-1 sm:grid-cols-3 border-t border-brand-100 bg-white/60 backdrop-blur-sm">
          <div class="flex items-center gap-3 px-6 sm:px-8 py-4">
            <span class="w-10 h-10 rounded-xl bg-collected-bg ring-1 ring-inset ring-collected-line flex items-center justify-center"><Wallet class="w-5 h-5 text-collected-text" /></span>
            <div class="min-w-0">
              <div class="text-[12px] text-ink-muted">{{ t('fin.cashCollected') }}</div>
              <div class="kpi text-[17px] num text-ink">{{ money(f.cash_collected) }} <span class="text-[11px] text-ink-faint font-sans">{{ currency() }}</span></div>
            </div>
          </div>
          <div class="flex items-center gap-3 px-6 sm:px-8 py-4 sm:border-s border-brand-100">
            <span class="w-10 h-10 rounded-xl bg-brand-50 ring-1 ring-inset ring-brand-100 flex items-center justify-center"><TrendingUp class="w-5 h-5 text-brand-600" /></span>
            <div class="min-w-0">
              <div class="text-[12px] text-ink-muted">{{ t('fin.expectedByYearEnd') }}</div>
              <div class="kpi text-[17px] num text-ink">{{ money(f.expected_by_year_end) }} <span class="text-[11px] text-ink-faint font-sans">{{ currency() }}</span></div>
            </div>
          </div>
          <div class="flex items-center gap-3 px-6 sm:px-8 py-4 sm:border-s border-brand-100">
            <span class="w-10 h-10 rounded-xl bg-cash-bg ring-1 ring-inset ring-cash-line flex items-center justify-center"><Landmark class="w-5 h-5 text-cash-text" /></span>
            <div class="min-w-0">
              <div class="text-[12px] text-ink-muted">{{ t('fin.nextYear') }}</div>
              <div class="kpi text-[17px] num text-ink">{{ money(f.next_year_due) }} <span class="text-[11px] text-ink-faint font-sans">{{ currency() }}</span></div>
            </div>
          </div>
        </div>
      </section>

      <!-- ══ 2. KPIs ══ -->
      <div class="grid grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard :label="t('fin.overdue')" :value="f.overdue" :icon="AlertTriangle" tone="bad" to="/collections?tab=overdue">
          <template v-if="showAllOverdue">{{ t('dashboard.allOverdueShort') }}: <span class="num font-semibold text-ink">{{ money(f.all_overdue) }}</span></template>
          <template v-else>{{ t('dashboard.lateTenants') }}: <span class="num font-semibold text-ink">{{ s.late_tenants }}</span></template>
        </StatCard>
        <StatCard :label="t('fin.upcoming')" :value="f.upcoming" :icon="CalendarClock" tone="due" to="/collections?tab=upcoming" :hint="t('fin.ofYearDues')" />
        <StatCard :label="t('fin.remaining')" :value="f.remaining" :icon="Hourglass" tone="idle" :hint="t('fin.ofYearDues')" />
        <StatCard :label="t('fin.vacancyPotential')" :value="f.vacancy_potential" :icon="DoorOpen" tone="cash" to="/reports?r=occupancy&status=vacant">
          {{ t('dashboard.vacant') }}: <span class="num font-semibold text-ink">{{ s.vacant }}</span>
        </StatCard>
      </div>

      <!-- ══ 3. Money over time ══ -->
      <div class="grid grid-cols-1 xl:grid-cols-3 gap-5">
        <Panel :title="t('dashboard.monthlyChart')" :subtitle="t('fin.cashHint')" :icon="BarChart3" class="xl:col-span-2">
          <ComboChart :labels="monthLabels" :bars="monthlyDue" :line="monthlyCash" :height="320" :highlight="currentMonth" />
        </Panel>
        <div class="flex flex-col gap-5">
          <Panel :title="t('dashboard.yearDistribution')" :icon="PieChart">
            <DonutChart :items="breakdown" :center="pct(f.collection_rate)" :center-label="t('fin.collectionRate')" :size="150" />
          </Panel>
          <section class="card p-5 flex-1">
            <div class="flex items-center justify-between mb-4">
              <h2 class="card-title">{{ t('dashboard.dueWindows') }}</h2>
              <RouterLink to="/cashflow" class="text-[12px] link">{{ t('nav.cashflow') }}</RouterLink>
            </div>
            <div class="grid grid-cols-3 gap-3 items-end">
              <div v-for="w in windows" :key="w.k" class="flex flex-col">
                <div class="h-16 flex items-end">
                  <div class="w-full rounded-t-lg bg-gradient-to-t from-due/25 to-due/75 transition-all duration-700" :style="{ height: `${w.h}%` }" />
                </div>
                <div class="h-px bg-surface-strong" />
                <div class="kpi text-[15px] text-ink num mt-2">{{ money(w.v) }}</div>
                <div class="text-[11px] text-ink-muted font-medium leading-4 mt-0.5">{{ t(`fin.${w.k}`) }}</div>
              </div>
            </div>
          </section>
        </div>
      </div>

      <!-- ══ 4. Portfolio ══ -->
      <section class="card overflow-hidden">
        <div class="card-header">
          <div class="flex items-center gap-2.5">
            <span class="w-8 h-8 rounded-lg bg-surface-sunken border border-surface-line flex items-center justify-center text-ink-soft"><Building2 class="w-4 h-4" /></span>
            <h2 class="card-title">{{ t('dashboard.portfolioCard') }}</h2>
          </div>
          <RouterLink to="/properties" class="btn-ghost btn-sm">{{ t('nav.properties') }}<component :is="goIcon" class="w-3.5 h-3.5" /></RouterLink>
        </div>
        <div class="grid grid-cols-1 lg:grid-cols-[1fr_290px]">
          <div class="grid grid-cols-2 sm:grid-cols-4 p-2 content-center">
            <RouterLink v-for="x in tiles" :key="x.k" :to="x.to" class="group flex items-center gap-3 rounded-xl p-3.5 hover:bg-accent-50 transition-colors">
              <span class="w-10 h-10 rounded-xl flex items-center justify-center ring-1 ring-inset shrink-0 transition-transform group-hover:scale-105"
                :class="x.tone === 'bad' ? 'bg-bad-bg text-bad-text ring-bad-line/70' : x.tone === 'warn' ? 'bg-warn-bg text-warn-text ring-warn-line/70' : 'bg-brand-50 text-brand-700 ring-brand-100'">
                <component :is="x.i" class="w-[18px] h-[18px]" />
              </span>
              <span class="min-w-0">
                <span class="block kpi text-[21px] text-ink num leading-7">{{ x.v }}</span>
                <span class="block text-[12px] text-ink-muted font-medium truncate">{{ t(`dashboard.${x.k}`) }}</span>
              </span>
            </RouterLink>
          </div>
          <div class="border-t lg:border-t-0 lg:border-s border-surface-line bg-surface-sunken/70 flex flex-col items-center justify-center p-6">
            <GaugeChart :value="s.occupancy_rate" :label="t('dashboard.occupancy')" :color="SERIES.due" :size="190" />
            <div class="mt-3 text-[12px] text-ink-muted"><span class="num font-semibold text-ink">{{ s.occupied }}</span> / <span class="num">{{ s.units }}</span> · {{ t('dashboard.occupied') }}</div>
          </div>
        </div>
      </section>

      <!-- ══ 5. Comparisons ══ -->
      <div class="grid grid-cols-1 xl:grid-cols-2 gap-5">
        <Panel :title="t('dashboard.propertiesChart')" :icon="Building2">
          <BarChart :labels="props.map((p: any) => p.property)" :series="propSeries" horizontal :height="compareHeight" />
        </Panel>
        <Panel :title="t('dashboard.yearlyChart')" :icon="TrendingUp">
          <BarChart :labels="yearly.map((y: any) => String(y.year))" :series="yearlySeries" :height="compareHeight" />
        </Panel>
      </div>

      <!-- ══ 6. Action lists ══ -->
      <div class="grid grid-cols-1 xl:grid-cols-2 gap-5">
        <Panel :title="t('dashboard.overdueList')" :icon="UserX" flush>
          <template #actions><RouterLink to="/collections?tab=overdue" class="btn-ghost btn-sm">{{ t('common.viewAll') }}<component :is="goIcon" class="w-3.5 h-3.5" /></RouterLink></template>
          <ul class="divide-y divide-surface-line/70">
            <li v-for="r in d.lists.overdue_tenants.slice(0, LIST_ROWS)" :key="r.tenant_id">
              <RouterLink :to="`/tenants/${r.tenant_id}`" class="flex items-center gap-3 px-5 py-3.5 hover:bg-accent-50 transition-colors">
                <span class="avatar w-9 h-9" :class="tint(r.tenant_id)">{{ initials(r.tenant) }}</span>
                <span class="flex-1 min-w-0">
                  <span class="block font-semibold text-[13.5px] text-ink truncate">{{ r.tenant }}</span>
                  <span class="block text-[12px] text-ink-muted truncate">{{ r.units }}</span>
                </span>
                <span class="chip bg-bad-bg text-bad-text ring-bad-line/70"><AlertTriangle class="w-3 h-3" /><span class="num">{{ r.days_late }}</span> {{ t('common.days') }}</span>
                <span class="num kpi text-[14.5px] text-bad-text w-24 text-end">{{ money(r.overdue) }}</span>
              </RouterLink>
            </li>
            <li v-if="!d.lists.overdue_tenants.length" class="px-5 py-10 text-center text-ink-muted text-[13px]">{{ t('common.noData') }}</li>
          </ul>
        </Panel>

        <Panel :title="t('dashboard.upcomingList')" :icon="CalendarClock" flush>
          <template #actions><RouterLink to="/collections?tab=upcoming" class="btn-ghost btn-sm">{{ t('common.viewAll') }}<component :is="goIcon" class="w-3.5 h-3.5" /></RouterLink></template>
          <ul class="divide-y divide-surface-line/70">
            <li v-for="r in d.lists.upcoming.slice(0, LIST_ROWS)" :key="r.id">
              <RouterLink :to="`/tenants/${r.tenant_id}`" class="flex items-center gap-3 px-5 py-3.5 hover:bg-accent-50 transition-colors">
                <span class="w-11 shrink-0 rounded-xl bg-due-bg text-due-text text-center py-1 ring-1 ring-inset ring-due-line/70">
                  <span class="block kpi text-[15px] leading-5 num">{{ r.due_date.slice(8, 10) }}</span>
                  <span class="block text-[10px] font-semibold leading-4">{{ t(`months.${Number(r.due_date.slice(5, 7))}`) }}</span>
                </span>
                <span class="flex-1 min-w-0">
                  <span class="block font-semibold text-[13.5px] text-ink truncate">{{ r.tenant }}</span>
                  <span class="block text-[12px] text-ink-muted truncate">{{ r.units }} · {{ r.property }}</span>
                </span>
                <span class="num kpi text-[14.5px] text-ink w-24 text-end">{{ money(r.remaining) }}</span>
              </RouterLink>
            </li>
            <li v-if="!d.lists.upcoming.length" class="px-5 py-10 text-center text-ink-muted text-[13px]">{{ t('common.noData') }}</li>
          </ul>
        </Panel>

        <Panel :title="t('dashboard.expiringList')" :icon="FileWarning" flush>
          <template #actions><RouterLink to="/contracts?state=expiring" class="btn-ghost btn-sm">{{ t('common.viewAll') }}<component :is="goIcon" class="w-3.5 h-3.5" /></RouterLink></template>
          <ul class="divide-y divide-surface-line/70">
            <li v-for="r in d.lists.expiring.slice(0, LIST_ROWS)" :key="r.id">
              <RouterLink :to="`/contracts/${r.id}`" class="flex items-center gap-3 px-5 py-3.5 hover:bg-accent-50 transition-colors">
                <span class="avatar w-9 h-9" :class="tint(r.tenant)">{{ initials(r.tenant) }}</span>
                <span class="flex-1 min-w-0">
                  <span class="block font-semibold text-[13.5px] text-ink truncate">{{ r.tenant }}</span>
                  <span class="block text-[12px] text-ink-muted truncate">{{ r.units }} · {{ r.property }}</span>
                </span>
                <span class="text-[12px] text-ink-muted num hidden sm:block">{{ fmtDate(r.end_date) }}</span>
                <span class="chip bg-warn-bg text-warn-text ring-warn-line/70"><Hourglass class="w-3 h-3" /><span class="num">{{ r.days_left }}</span> {{ t('common.days') }}</span>
              </RouterLink>
            </li>
            <li v-if="!d.lists.expiring.length" class="px-5 py-10 text-center text-ink-muted text-[13px]">{{ t('common.noData') }}</li>
          </ul>
        </Panel>

        <Panel :title="t('dashboard.vacantList')" :icon="DoorOpen" flush>
          <template #actions>
            <RouterLink v-if="more(d.lists.vacant_units)" to="/reports?r=occupancy&status=vacant" class="btn-ghost btn-sm">
              {{ t('dashboard.moreRows', { n: more(d.lists.vacant_units) }) }}<component :is="goIcon" class="w-3.5 h-3.5" />
            </RouterLink>
          </template>
          <ul class="divide-y divide-surface-line/70">
            <li v-for="r in d.lists.vacant_units.slice(0, LIST_ROWS)" :key="r.id">
              <RouterLink :to="`/properties/${r.property_id}?unit=${r.id}`" class="flex items-center gap-3 px-5 py-3.5 hover:bg-accent-50 transition-colors">
                <span class="w-9 h-9 rounded-xl bg-idle-bg text-idle-text ring-1 ring-inset ring-idle-line/70 flex items-center justify-center shrink-0"><DoorOpen class="w-4 h-4" /></span>
                <span class="flex-1 min-w-0">
                  <span class="block font-semibold text-[13.5px] text-ink truncate">{{ r.name }}</span>
                  <span class="block text-[12px] text-ink-muted truncate">{{ r.property }} · {{ r.floor }}</span>
                </span>
                <span class="text-end">
                  <span class="block num kpi text-[14.5px] text-ink">{{ money(r.expected_annual_rent) }}</span>
                  <span class="block text-[11px] text-ink-faint">{{ t('units.expectedRent') }}</span>
                </span>
              </RouterLink>
            </li>
            <li v-if="!d.lists.vacant_units.length" class="px-5 py-10 text-center text-ink-muted text-[13px]">{{ t('common.noData') }}</li>
          </ul>
        </Panel>

        <Panel :title="t('dashboard.latestPayments')" :icon="Receipt" flush class="xl:col-span-2">
          <template #actions><RouterLink to="/collections?view=payments" class="btn-ghost btn-sm">{{ t('common.viewAll') }}<component :is="goIcon" class="w-3.5 h-3.5" /></RouterLink></template>
          <div class="table-wrap">
            <table class="table">
              <thead><tr><th>{{ t('common.tenant') }}</th><th>{{ t('payments.receiptNo') }}</th><th>{{ t('common.unit') }}</th><th>{{ t('payments.receivedDate') }}</th><th>{{ t('payments.method') }}</th><th class="num">{{ t('common.amount') }}</th></tr></thead>
              <tbody>
                <tr v-for="p in d.lists.latest_payments" :key="p.id" class="clickable" @click="$router.push(`/payments/${p.id}/receipt`)">
                  <td>
                    <span class="flex items-center gap-2.5">
                      <span class="avatar w-8 h-8 text-[11.5px]" :class="tint(p.tenant)">{{ initials(p.tenant_name) }}</span>
                      <span class="font-semibold">{{ p.tenant_name }}</span>
                    </span>
                  </td>
                  <td><span class="kbd">{{ p.receipt_number }}</span></td>
                  <td class="text-ink-soft">{{ [...new Set(p.allocations.map((a: any) => a.units))].join('، ') }}</td>
                  <td class="num text-ink-soft">{{ fmtDate(p.received_date) }}</td>
                  <td class="text-ink-soft">{{ t(`kind.method.${p.method}`) }}</td>
                  <td class="num"><span class="kpi text-[14.5px] text-collected-text">+{{ money(p.amount) }}</span></td>
                </tr>
                <tr v-if="!d.lists.latest_payments.length"><td colspan="6" class="text-center text-ink-muted py-10">{{ t('common.noData') }}</td></tr>
              </tbody>
            </table>
          </div>
        </Panel>
      </div>
    </div>
  </div>
</template>
