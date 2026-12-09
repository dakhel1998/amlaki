<script setup lang="ts">
import {
  Info, CalendarRange, Wallet, TrendingUp, CalendarPlus, Hourglass, AlertTriangle, CalendarClock, FileSpreadsheet,
  FileDown, BarChart3, Table2, DoorOpen, Building2, MousePointerClick, HandCoins, ListChecks, Gauge,
} from 'lucide-vue-next'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, download } from '@/api'
import PageHeader from '@/components/PageHeader.vue'
import StatCard from '@/components/StatCard.vue'
import Panel from '@/components/Panel.vue'
import Modal from '@/components/Modal.vue'
import FilterSelects from '@/components/FilterSelects.vue'
import BarChart from '@/components/BarChart.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import EmptyState from '@/components/EmptyState.vue'
import { cents, currency, fmtDate, fromCents, initials, money, tint, todayIso, toNum } from '@/utils/format'
import { SERIES } from '@/utils/colors'
import { toastError } from '@/composables/ui'

/* eslint-disable @typescript-eslint/no-explicit-any */
const { t, locale } = useI18n()
const year = ref(new Date().getFullYear())
const property = ref<number | ''>('')
const d = ref<any>(null)
const loading = ref(false)
const month = ref<number | null>(null)
const monthData = ref<any>(null)

async function load() {
  loading.value = true
  try {
    d.value = (await api.get('/cashflow/', { params: { year: year.value, property: property.value || undefined } })).data
  } catch (e) { toastError(e) } finally { loading.value = false }
}
watch([year, property], load, { immediate: true })

async function openMonth(m: number) {
  month.value = m
  monthData.value = null
  try {
    monthData.value = (await api.get('/cashflow/month/', { params: { year: year.value, month: m, property: property.value || undefined } })).data
  } catch (e) { toastError(e) }
}

const s = computed(() => d.value?.summary || {})
const labels = computed(() => Array.from({ length: 12 }, (_, i) => t(`months.${i + 1}`)))
const series = computed(() => [
  { label: t('fin.due'), data: (d.value?.months || []).map((m: any) => m.due), color: SERIES.due },
  { label: t('fin.cash'), data: (d.value?.months || []).map((m: any) => m.cash), color: SERIES.cash },
  { label: t('fin.collectedOfDue'), data: (d.value?.months || []).map((m: any) => m.collected), color: SERIES.collected },
])
const nextSeries = computed(() => [
  { label: `${t('fin.due')} ${year.value + 1}`, data: (d.value?.next_year_months || []).map((m: any) => m.remaining), color: SERIES.due },
])

/* 30 / 60 / 90-day windows (cumulative), drawn as a three-step band. */
const windows = computed(() => {
  const w = [
    { k: 'due30', days: 30, v: toNum(s.value.due_30) },
    { k: 'due60', days: 60, v: toNum(s.value.due_60) },
    { k: 'due90', days: 90, v: toNum(s.value.due_90) },
  ]
  const max = Math.max(...w.map((x) => x.v), 1)
  return w.map((x, i) => ({ ...x, w: (x.v / max) * 100, add: i ? x.v - w[i - 1].v : x.v }))
})
const today = todayIso()
const currentMonth = computed(() => (Number(today.slice(0, 4)) === year.value ? Number(today.slice(5, 7)) : 0))
const collectedShare = (m: any) => (toNum(m.due) ? Math.min(100, (toNum(m.collected) / toNum(m.due)) * 100) : 0)
const vacancyShare = computed(() => {
  const cap = toNum(s.value.total_capacity)
  return cap ? Math.min(100, (toNum(s.value.contractual_annual) / cap) * 100) : 0
})

const monthDue = computed(() => fromCents((monthData.value?.installments || []).reduce((a: number, r: any) => a + cents(r.amount), 0)))
const monthRemaining = computed(() => fromCents((monthData.value?.installments || []).reduce((a: number, r: any) => a + cents(r.remaining), 0)))
const monthCash = computed(() => fromCents((monthData.value?.payments || []).reduce((a: number, p: any) => a + cents(p.amount), 0)))

function exportReport(fmt: 'xlsx' | 'pdf') {
  download('/reports/monthly/', { year: year.value, property: property.value || undefined, export: fmt, lang: locale.value }, `cashflow-${year.value}.${fmt}`).catch(toastError)
}
</script>

<template>
  <div>
    <PageHeader :title="t('cashflow.title')" :subtitle="t('cashflow.subtitle')">
      <FilterSelects v-model:year="year" v-model:property="property" :years="d?.years" />
      <button class="btn-secondary btn-sm h-9" @click="exportReport('xlsx')"><FileSpreadsheet class="w-4 h-4 text-good-text" />{{ t('common.exportExcel') }}</button>
      <button class="btn-secondary btn-sm h-9" @click="exportReport('pdf')"><FileDown class="w-4 h-4 text-bad" />{{ t('common.exportPdf') }}</button>
    </PageHeader>

    <!-- Skeleton -->
    <div v-if="!d" class="space-y-5">
      <div class="grid grid-cols-2 xl:grid-cols-4 gap-4"><div v-for="i in 4" :key="i" class="skeleton h-[136px] rounded-2xl" /></div>
      <div class="skeleton h-40 rounded-2xl" />
      <div class="skeleton h-80 rounded-2xl" />
    </div>

    <div v-else class="space-y-5 transition-opacity" :class="loading ? 'opacity-60' : ''">
      <!-- Headline KPIs -->
      <div class="grid grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard :label="`${t('fin.yearDue')} ${year}`" :value="s.year_due" :icon="CalendarRange" tone="brand" :hint="t('dashboard.heroCaption')" />
        <StatCard :label="t('fin.cashCollected')" :value="s.cash_collected" :icon="Wallet" tone="cash" :hint="t('fin.cashHint')" />
        <StatCard :label="t('fin.expectedByYearEnd')" :value="s.expected_by_year_end" :icon="TrendingUp" tone="aqua">
          {{ t('fin.toCollect') }}: <span class="num font-semibold text-ink">{{ money(s.to_collect_until_year_end) }}</span>
        </StatCard>
        <StatCard :label="`${t('fin.nextYear')} (${year + 1})`" :value="s.next_year_due" :icon="CalendarPlus" tone="idle" />
      </div>
      <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <StatCard compact :label="t('fin.remaining')" :value="s.remaining" :icon="Hourglass" tone="idle" :hint="t('fin.ofYearDues')" />
        <StatCard compact :label="t('fin.overdue')" :value="s.overdue" :icon="AlertTriangle" tone="bad" to="/collections?tab=overdue">
          <template v-if="toNum(s.all_overdue) !== toNum(s.overdue)">{{ t('fin.allOverdue') }}: <span class="num font-semibold text-ink">{{ money(s.all_overdue) }}</span></template>
        </StatCard>
        <StatCard compact :label="t('fin.upcoming')" :value="s.upcoming" :icon="CalendarClock" tone="brand" to="/collections?tab=upcoming" />
      </div>

      <!-- 30 / 60 / 90 band -->
      <section class="card p-5">
        <div class="flex items-center justify-between gap-3 mb-5">
          <h2 class="card-title flex items-center gap-2"><CalendarClock class="w-4 h-4 text-ink-muted" />{{ t('dashboard.dueWindows') }}</h2>
          <span class="chip bg-surface text-ink-soft"><span class="num">{{ fmtDate(today) }}</span></span>
        </div>
        <div class="relative grid grid-cols-3 gap-3 sm:gap-5">
          <div v-for="(w, i) in windows" :key="w.k" class="relative">
            <div class="flex items-center gap-2 mb-3">
              <span class="w-7 h-7 rounded-full flex items-center justify-center text-[11px] font-bold num ring-4 ring-white shrink-0"
                :class="['bg-brand-600 text-white', 'bg-brand-400 text-white', 'bg-brand-200 text-brand-800'][i]">{{ w.days }}</span>
              <span class="flex-1 h-px bg-gradient-to-l from-surface-line to-brand-200 rtl:bg-gradient-to-r" />
            </div>
            <div class="text-[12px] text-ink-muted font-semibold">{{ t(`fin.${w.k}`) }}</div>
            <div class="flex items-baseline gap-1 mt-1">
              <span class="kpi text-[20px] sm:text-[24px] text-ink num leading-none">{{ money(w.v) }}</span>
              <span class="text-[11px] font-semibold text-ink-faint hidden sm:inline">{{ currency() }}</span>
            </div>
            <div class="mt-3 h-2 rounded-full bg-surface overflow-hidden">
              <div class="h-full rounded-full transition-all duration-700" :class="['bg-brand-600', 'bg-brand-400', 'bg-brand-300'][i]" :style="{ width: `${w.w}%` }" />
            </div>
            <div v-if="i" class="mt-1.5 text-[11.5px] text-ink-muted"><span class="num font-semibold text-ink-soft">+{{ money(w.add) }}</span></div>
          </div>
        </div>
      </section>

      <p class="well flex items-start gap-2.5 px-4 py-3 text-[12.5px] text-ink-muted leading-6">
        <Info class="w-4 h-4 mt-1 shrink-0 text-brand-500" />{{ t('fin.notGuaranteed') }}
      </p>

      <!-- Chart -->
      <Panel :title="t('cashflow.chart')" :icon="BarChart3">
        <template #actions>
          <span class="hidden md:inline-flex items-center gap-1.5 text-[12px] text-ink-muted"><MousePointerClick class="w-3.5 h-3.5" />{{ t('cashflow.clickMonth') }}</span>
        </template>
        <BarChart :labels="labels" :series="series" :height="310" @select="(i) => openMonth(i + 1)" />
      </Panel>

      <!-- Monthly table -->
      <Panel :title="`${t('cashflow.monthly')} — ${year}`" :icon="Table2" flush>
        <div class="table-wrap">
          <table class="table">
            <thead>
              <tr>
                <th>{{ t('common.month') }}</th>
                <th class="num">{{ t('fin.due') }}</th>
                <th class="num">{{ t('fin.collectedOfDue') }}</th>
                <th class="num">{{ t('fin.remainingOfDue') }}</th>
                <th class="num">{{ t('fin.overdue') }}</th>
                <th class="num !bg-cash-bg !text-cash-text cash-head">
                  <span class="inline-flex items-center gap-1.5"><Wallet class="w-3.5 h-3.5" />{{ t('fin.cash') }}</span>
                </th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="m in d.months" :key="m.month" class="clickable" :class="m.month === currentMonth ? 'is-current' : ''" @click="openMonth(m.month)">
                <td>
                  <div class="flex items-center gap-2.5">
                    <span class="w-8 h-8 rounded-lg flex items-center justify-center text-[12px] font-bold num shrink-0"
                      :class="m.month === currentMonth ? 'bg-brand-600 text-white' : 'bg-surface-sunken text-ink-soft border border-surface-line'">{{ m.month }}</span>
                    <span>
                      <span class="block font-semibold text-ink">{{ t(`months.${m.month}`) }}</span>
                      <span v-if="m.count" class="block text-[11px] text-ink-faint"><span class="num">{{ m.count }}</span> {{ t('dashboard.installments') }}</span>
                    </span>
                  </div>
                </td>
                <td class="num font-medium">{{ money(m.due) }}</td>
                <td class="num">
                  <div class="inline-flex flex-col items-end gap-1">
                    <span :class="toNum(m.collected) ? 'text-collected-text font-medium' : 'text-ink-faint'">{{ money(m.collected) }}</span>
                    <span v-if="toNum(m.due)" class="w-16 h-1 rounded-full bg-surface overflow-hidden"><span class="block h-full bg-series-collected rounded-full" :style="{ width: `${collectedShare(m)}%` }" /></span>
                  </div>
                </td>
                <td class="num" :class="toNum(m.remaining) ? 'text-ink' : 'text-ink-faint'">{{ money(m.remaining) }}</td>
                <td class="num">
                  <span v-if="toNum(m.overdue)" class="inline-flex items-center gap-1 text-bad-text font-semibold"><AlertTriangle class="w-3.5 h-3.5" />{{ money(m.overdue) }}</span>
                  <span v-else class="text-ink-faint">{{ money(m.overdue) }}</span>
                </td>
                <td class="num cash-cell">
                  <span class="kpi text-[14.5px]" :class="toNum(m.cash) ? 'text-cash-text' : 'text-ink-faint'">{{ money(m.cash) }}</span>
                </td>
              </tr>
            </tbody>
            <tfoot>
              <tr>
                <td>{{ t('common.total') }}</td>
                <td class="num text-end">{{ money(d.totals.due) }}</td>
                <td class="num text-end text-collected-text">{{ money(d.totals.collected) }}</td>
                <td class="num text-end">{{ money(d.totals.remaining) }}</td>
                <td class="num text-end" :class="toNum(d.totals.overdue) ? 'text-bad-text' : ''">{{ money(d.totals.overdue) }}</td>
                <td class="num text-end !bg-cash-bg text-cash-text"><span class="kpi text-[15px]">{{ money(d.totals.cash) }}</span></td>
              </tr>
            </tfoot>
          </table>
        </div>
      </Panel>

      <!-- Next year + vacancy -->
      <div class="grid grid-cols-1 xl:grid-cols-2 gap-5">
        <Panel :title="`${t('cashflow.nextYear')} — ${year + 1}`" :icon="CalendarPlus">
          <template #actions>
            <span class="kpi text-[15px] text-ink num">{{ money(s.next_year_due) }} <span class="text-[11px] text-ink-faint font-sans">{{ currency() }}</span></span>
          </template>
          <BarChart :labels="labels" :series="nextSeries" :height="240" :legend="false" />
        </Panel>

        <Panel :title="t('cashflow.vacancy')" :icon="DoorOpen">
          <div class="grid grid-cols-2 gap-3">
            <div class="well p-3.5">
              <div class="text-[11.5px] text-ink-muted font-semibold">{{ t('fin.contractual') }}</div>
              <div class="kpi text-[17px] text-ink num mt-1">{{ money(s.contractual_annual) }}</div>
            </div>
            <div class="well p-3.5">
              <div class="text-[11.5px] text-ink-muted font-semibold">{{ t('fin.capacity') }}</div>
              <div class="kpi text-[17px] text-ink num mt-1">{{ money(s.total_capacity) }}</div>
            </div>
            <div class="rounded-xl p-3.5 bg-warn-bg border border-warn-line/70">
              <div class="text-[11.5px] text-warn-text font-semibold">{{ t('fin.vacancyPotential') }}</div>
              <div class="kpi text-[17px] text-ink num mt-1">{{ money(s.vacancy_potential) }}</div>
            </div>
            <div class="well p-3.5">
              <div class="text-[11.5px] text-ink-muted font-semibold">{{ t('cashflow.vacantCount') }}</div>
              <div class="kpi text-[17px] text-ink num mt-1">{{ d.vacant_units.length }}</div>
            </div>
          </div>
          <div class="mt-4 flex items-center gap-3">
            <Gauge class="w-4 h-4 text-ink-faint shrink-0" />
            <div class="flex-1 h-2 rounded-full bg-warn-bg overflow-hidden ring-1 ring-inset ring-warn-line/60">
              <div class="h-full rounded-full bg-gradient-to-r from-brand-400 to-brand-600" :style="{ width: `${vacancyShare}%` }" />
            </div>
            <span class="kpi text-[12.5px] text-ink num">{{ vacancyShare.toFixed(0) }}%</span>
          </div>
          <p class="text-[12px] text-ink-muted mt-3 leading-5">{{ t('cashflow.vacancyNote') }}</p>

          <div v-if="d.vacant_units.length" class="mt-4 grid grid-cols-1 sm:grid-cols-2 gap-2.5 max-h-[264px] overflow-y-auto pe-1">
            <RouterLink v-for="u in d.vacant_units" :key="u.id" :to="u.property_id ? `/properties/${u.property_id}?unit=${u.id}` : '/properties'"
              class="flex items-center gap-3 rounded-xl border border-surface-line p-3 hover:border-surface-strong hover:bg-surface-sunken transition">
              <span class="w-9 h-9 rounded-xl bg-idle-bg text-idle-text ring-1 ring-inset ring-idle-line/70 flex items-center justify-center shrink-0"><DoorOpen class="w-4 h-4" /></span>
              <span class="min-w-0 flex-1">
                <span class="block font-semibold text-[13px] text-ink truncate">{{ u.name }}</span>
                <span class="block text-[11.5px] text-ink-muted truncate"><Building2 class="w-3 h-3 inline -mt-0.5" /> {{ u.property }} · {{ u.floor }}</span>
              </span>
              <span class="kpi text-[13.5px] text-ink num">{{ money(u.expected_annual_rent) }}</span>
            </RouterLink>
          </div>
          <EmptyState v-else :title="t('common.none')" :icon="DoorOpen" />
        </Panel>
      </div>
    </div>

    <!-- Month drill-down -->
    <Modal :open="month !== null" :title="month ? t('cashflow.monthDetails', { month: `${t(`months.${month}`)} ${year}` }) : ''" size="xl" @close="month = null">
      <div v-if="!monthData" class="space-y-3">
        <div class="grid grid-cols-3 gap-3"><div v-for="i in 3" :key="i" class="skeleton h-20 rounded-2xl" /></div>
        <div class="skeleton h-48 rounded-2xl" />
      </div>
      <div v-else class="space-y-6">
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div class="rounded-2xl p-4 bg-brand-50 border border-brand-100">
            <div class="text-[11.5px] font-semibold text-brand-700 flex items-center gap-1.5"><ListChecks class="w-3.5 h-3.5" />{{ t('cashflow.dueInMonth') }}</div>
            <div class="kpi text-[20px] text-ink num mt-1">{{ money(monthDue) }}</div>
            <div class="text-[11.5px] text-ink-muted"><span class="num">{{ monthData.installments.length }}</span> {{ t('dashboard.installments') }}</div>
          </div>
          <div class="rounded-2xl p-4 bg-surface-sunken border border-surface-line">
            <div class="text-[11.5px] font-semibold text-ink-muted flex items-center gap-1.5"><Hourglass class="w-3.5 h-3.5" />{{ t('fin.remaining') }}</div>
            <div class="kpi text-[20px] text-ink num mt-1">{{ money(monthRemaining) }}</div>
          </div>
          <div class="rounded-2xl p-4 bg-cash-bg border border-cash-line">
            <div class="text-[11.5px] font-semibold text-cash-text flex items-center gap-1.5"><Wallet class="w-3.5 h-3.5" />{{ t('cashflow.receivedInMonth') }}</div>
            <div class="kpi text-[20px] text-ink num mt-1">{{ money(monthCash) }}</div>
            <div class="text-[11.5px] text-ink-muted"><span class="num">{{ monthData.payments.length }}</span> {{ t('payments.receipt') }}</div>
          </div>
        </div>

        <section>
          <h4 class="section-title mb-2.5"><ListChecks class="w-4 h-4 text-ink-muted" />{{ t('cashflow.dueInMonth') }}</h4>
          <div class="table-wrap border border-surface-line rounded-2xl">
            <table class="table">
              <thead><tr><th>{{ t('common.tenant') }}</th><th>{{ t('common.unit') }}</th><th>{{ t('collections.due') }}</th><th class="num">{{ t('collections.installmentAmount') }}</th><th class="num">{{ t('fin.paid') }}</th><th class="num">{{ t('fin.remaining') }}</th><th>{{ t('common.status') }}</th></tr></thead>
              <tbody>
                <tr v-for="r in monthData.installments" :key="r.id">
                  <td>
                    <RouterLink :to="`/tenants/${r.tenant_id}`" class="flex items-center gap-2.5 group" @click="month = null">
                      <span class="avatar w-7 h-7 text-[11px]" :class="tint(r.tenant_id)">{{ initials(r.tenant) }}</span>
                      <span class="font-semibold group-hover:text-brand-700">{{ r.tenant }}</span>
                    </RouterLink>
                  </td>
                  <td><span class="block text-ink-soft font-medium">{{ r.units }}</span><span class="block text-[11.5px] text-ink-faint">{{ r.property }}</span></td>
                  <td class="num text-ink-soft">{{ fmtDate(r.due_date) }}</td>
                  <td class="num">{{ money(r.amount) }}</td>
                  <td class="num" :class="toNum(r.paid) ? 'text-good-text' : 'text-ink-faint'">{{ money(r.paid) }}</td>
                  <td class="num"><span class="kpi text-[14px]" :class="r.state === 'overdue' ? 'text-bad-text' : 'text-ink'">{{ money(r.remaining) }}</span></td>
                  <td><StatusBadge :state="r.state" /></td>
                </tr>
              </tbody>
            </table>
            <EmptyState v-if="!monthData.installments.length" :title="t('common.noData')" :icon="ListChecks" />
          </div>
        </section>

        <section>
          <h4 class="section-title mb-2.5"><HandCoins class="w-4 h-4 text-ink-muted" />{{ t('cashflow.receivedInMonth') }}</h4>
          <div class="table-wrap border border-surface-line rounded-2xl">
            <table class="table">
              <thead><tr><th>{{ t('common.tenant') }}</th><th>{{ t('payments.receiptNo') }}</th><th>{{ t('payments.receivedDate') }}</th><th>{{ t('payments.allocation') }}</th><th class="num">{{ t('common.amount') }}</th></tr></thead>
              <tbody>
                <tr v-for="p in monthData.payments" :key="p.id">
                  <td>
                    <span class="flex items-center gap-2.5">
                      <span class="avatar w-7 h-7 text-[11px]" :class="tint(p.tenant)">{{ initials(p.tenant_name) }}</span>
                      <span class="font-semibold">{{ p.tenant_name }}</span>
                    </span>
                  </td>
                  <td><RouterLink :to="`/payments/${p.id}/receipt`" class="kbd hover:border-brand-300 hover:text-brand-700 transition" @click="month = null">{{ p.receipt_number }}</RouterLink></td>
                  <td class="num text-ink-soft">{{ fmtDate(p.received_date) }}</td>
                  <td>
                    <div class="flex flex-col gap-1">
                      <span v-for="a in p.allocations" :key="a.id" class="inline-flex items-center gap-1.5 text-[12px] text-ink-soft whitespace-nowrap">
                        <span class="w-1.5 h-1.5 rounded-full bg-series-collected shrink-0" />
                        <span class="font-medium">{{ a.units }}</span>
                        <span class="text-ink-faint num">{{ fmtDate(a.due_date) }}</span>
                        <span class="num font-semibold text-ink">{{ money(a.amount) }}</span>
                      </span>
                    </div>
                  </td>
                  <td class="num"><span class="kpi text-[14px] text-cash-text">{{ money(p.amount) }}</span></td>
                </tr>
              </tbody>
            </table>
            <EmptyState v-if="!monthData.payments.length" :title="t('common.noData')" :icon="HandCoins" />
          </div>
        </section>
      </div>
    </Modal>
  </div>
</template>

<style scoped>
.table tbody td.cash-cell { background: #fffaf5; }
.cash-head { box-shadow: inset 0 3px 0 #f2892e; }
.table tbody tr:hover td.cash-cell { background: #fff1e3; }
.table tbody tr.is-current td { background: rgba(243, 243, 255, .7); }
.table tbody tr.is-current td.cash-cell { background: #fff1e3; }
</style>
