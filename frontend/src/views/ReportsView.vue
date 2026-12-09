<script setup lang="ts">
import {
  FileSpreadsheet, FileText, Printer, Building2, KeyRound, Users, CheckCircle2, AlertTriangle, CalendarClock,
  FileWarning, BarChart3, CalendarRange, TrendingUp, ScrollText, Coins, Info, SlidersHorizontal, UserSearch,
} from 'lucide-vue-next'
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import { api, download } from '@/api'
import PageHeader from '@/components/PageHeader.vue'
import EmptyState from '@/components/EmptyState.vue'
import { store } from '@/store'
import { fmtDate, money, pct } from '@/utils/format'
import { toastError } from '@/composables/ui'

/* eslint-disable @typescript-eslint/no-explicit-any */
const { t, locale } = useI18n()
const route = useRoute()
const list = ref<{ key: string; title: string }[]>([])
const key = ref((route.query.r as string) || 'property_revenue')
const tenants = ref<any[]>([])
const report = ref<any>(null)
const loading = ref(false)
const params = reactive({
  year: new Date().getFullYear(), property: '' as number | '', tenant: '' as number | '',
  status: (route.query.status as string) || '', days: '', date_from: '', date_to: '',
})

const uses: Record<string, string[]> = {
  properties: ['year', 'property'], occupancy: ['property', 'status'], tenants: ['property'],
  paid: ['year', 'property', 'tenant', 'date_from', 'date_to'], overdue: ['property', 'tenant'],
  upcoming: ['property', 'tenant', 'date_to'], expiring: ['property', 'days'], monthly: ['year', 'property'],
  annual: ['property'], forecast: ['property'], statement: ['tenant', 'property', 'date_to'],
  property_revenue: ['year', 'property'],
}
const has = (p: string) => (uses[key.value] || []).includes(p)

/* Visual identity per report (icon + tone). Status tones only where the report is about that status. */
const BRAND = 'bg-brand-50 text-brand-600 ring-brand-100'
const meta: Record<string, { icon: unknown; tone: string }> = {
  properties: { icon: Building2, tone: BRAND },
  occupancy: { icon: KeyRound, tone: BRAND },
  tenants: { icon: Users, tone: BRAND },
  paid: { icon: CheckCircle2, tone: 'bg-good-bg text-good-text ring-good-line/60' },
  overdue: { icon: AlertTriangle, tone: 'bg-bad-bg text-bad-text ring-bad-line/60' },
  upcoming: { icon: CalendarClock, tone: BRAND },
  expiring: { icon: FileWarning, tone: 'bg-warn-bg text-warn-text ring-warn-line/60' },
  monthly: { icon: BarChart3, tone: BRAND },
  annual: { icon: CalendarRange, tone: BRAND },
  forecast: { icon: TrendingUp, tone: BRAND },
  statement: { icon: ScrollText, tone: BRAND },
  property_revenue: { icon: Coins, tone: BRAND },
}
const m = (k: string) => meta[k] || { icon: FileText, tone: BRAND }
const current = computed(() => list.value.find((r) => r.key === key.value))

function query() {
  const q: Record<string, unknown> = { lang: locale.value }
  for (const p of uses[key.value] || []) {
    const v = (params as any)[p]
    if (v !== '' && v != null) q[p] = v
  }
  return q
}
async function run() {
  if (key.value === 'statement' && !params.tenant) { report.value = null; return }
  loading.value = true
  try { report.value = (await api.get(`/reports/${key.value}/`, { params: query() })).data } catch (e) { toastError(e) } finally { loading.value = false }
}
async function loadList() {
  list.value = (await api.get('/reports/', { params: { lang: locale.value } })).data
}
onMounted(async () => {
  await loadList()
  tenants.value = (await api.get('/tenants/')).data
})
watch(key, () => { report.value = null })
watch([key, () => ({ ...params }), locale], run, { immediate: true, deep: true })
watch(locale, loadList)

function exportAs(fmt: 'xlsx' | 'pdf') {
  download(`/reports/${key.value}/`, { ...query(), export: fmt }, `${key.value}.${fmt}`).catch(toastError)
}
function printHtml() {
  download(`/reports/${key.value}/`, { ...query(), export: 'html' }, `${key.value}.html`).catch(toastError)
}
function cell(v: any, type: string) {
  if (v === null || v === undefined || v === '') return ''
  if (type === 'money') return money(v)
  if (type === 'pct') return pct(v)
  if (type === 'date') return fmtDate(v)
  if (type === 'int' && /^-?\d+(\.0+)?$/.test(String(v))) return String(Number(v))
  return v
}
const isNum = (type: string) => ['money', 'pct', 'int'].includes(type)
const years = computed(() => { const y = new Date().getFullYear(); return [y + 1, y, y - 1, y - 2, y - 3, y - 4] })
const needsTenant = computed(() => key.value === 'statement' && !params.tenant)
</script>

<template>
  <div>
    <PageHeader :title="t('reports.title')" :subtitle="t('reports.subtitle')" />

    <div class="grid grid-cols-1 lg:grid-cols-[256px_1fr] gap-5 items-start">
      <!-- ── Report catalogue ── -->
      <nav class="card p-2 lg:sticky lg:top-20">
        <div class="eyebrow px-3 pt-2 pb-2.5">{{ t('reports.catalog') }}</div>
        <div v-if="!list.length" class="space-y-1.5 p-1"><div v-for="i in 8" :key="i" class="skeleton h-11 rounded-xl" /></div>
        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-1 gap-0.5">
          <button
            v-for="r in list" :key="r.key"
            class="group w-full flex items-center gap-3 text-start px-2.5 py-2 rounded-xl transition-all"
            :class="key === r.key ? 'bg-brand-50 ring-1 ring-inset ring-brand-200/80' : 'hover:bg-surface-sunken'"
            @click="key = r.key"
          >
            <span class="w-8 h-8 rounded-lg flex items-center justify-center shrink-0 ring-1 ring-inset transition-all"
              :class="key === r.key ? 'bg-gradient-to-br from-brand-400 to-brand-600 text-white ring-transparent shadow-[0_4px_12px_-4px_rgba(91,87,224,.7)]' : m(r.key).tone">
              <component :is="m(r.key).icon" class="w-4 h-4" :stroke-width="2.1" />
            </span>
            <span class="text-[12.5px] leading-5 font-semibold" :class="key === r.key ? 'text-brand-800' : 'text-ink-soft group-hover:text-ink'">{{ r.title }}</span>
          </button>
        </div>
      </nav>

      <!-- ── Report output ── -->
      <section class="card overflow-hidden min-w-0">
        <header class="flex flex-wrap items-center justify-between gap-3 px-5 py-4 border-b border-surface-line/80">
          <div class="flex items-center gap-3 min-w-0">
            <span class="w-11 h-11 rounded-2xl flex items-center justify-center shrink-0 ring-1 ring-inset" :class="m(key).tone">
              <component :is="m(key).icon" class="w-5 h-5" />
            </span>
            <div class="min-w-0">
              <h2 class="font-display text-[18px] font-semibold text-ink leading-7 truncate">{{ report?.title || current?.title || '…' }}</h2>
              <p class="text-[12.5px] text-ink-muted truncate">
                {{ report?.subtitle }}
                <span v-if="report" class="chip bg-surface-sunken text-ink-soft ms-1 h-5 px-2">{{ t('reports.rows', { n: report.rows.length }) }}</span>
              </p>
            </div>
          </div>
          <div class="flex items-center gap-2 no-print">
            <button class="btn-secondary btn-sm h-9" :disabled="!report" @click="exportAs('xlsx')">
              <FileSpreadsheet class="w-4 h-4 text-good-text" />{{ t('common.exportExcel') }}
            </button>
            <button class="btn-secondary btn-sm h-9" :disabled="!report" @click="exportAs('pdf')">
              <FileText class="w-4 h-4 text-bad" />{{ t('common.exportPdf') }}
            </button>
            <button class="btn-secondary btn-icon btn-sm w-9 h-9" :disabled="!report" :title="t('common.print')" :aria-label="t('common.print')" @click="printHtml">
              <Printer class="w-4 h-4" />
            </button>
          </div>
        </header>

        <!-- Filters -->
        <div class="flex flex-wrap items-end gap-3 px-5 py-3.5 bg-surface-sunken border-b border-surface-line/80">
          <span class="hidden md:inline-flex items-center gap-1.5 text-[12px] font-semibold text-ink-muted h-9 me-1">
            <SlidersHorizontal class="w-4 h-4" />{{ t('reports.filters') }}
          </span>
          <div v-if="has('year')"><label class="label">{{ t('common.year') }}</label>
            <select v-model.number="params.year" class="input input-sm w-28"><option v-for="y in years" :key="y" :value="y">{{ y }}</option></select></div>
          <div v-if="has('property')"><label class="label">{{ t('common.property') }}</label>
            <select v-model="params.property" class="input input-sm w-48"><option value="">{{ t('common.allProperties') }}</option><option v-for="p in store.properties" :key="p.id" :value="p.id">{{ p.name }}</option></select></div>
          <div v-if="has('tenant')"><label class="label">{{ t('common.tenant') }}</label>
            <select v-model="params.tenant" class="input input-sm w-56" :class="needsTenant ? 'ring-4 ring-brand-100 border-brand-300' : ''"><option value="">{{ key === 'statement' ? t('common.select') : t('common.all') }}</option><option v-for="tn in tenants" :key="tn.id" :value="tn.id">{{ tn.name }}</option></select></div>
          <div v-if="has('status')"><label class="label">{{ t('reports.status') }}</label>
            <select v-model="params.status" class="input input-sm w-36"><option value="">{{ t('common.all') }}</option><option value="occupied">{{ t('state.occupied') }}</option><option value="vacant">{{ t('state.vacant') }}</option></select></div>
          <div v-if="has('days')"><label class="label">{{ t('reports.days') }}</label>
            <input v-model="params.days" type="number" min="1" class="input input-sm w-28" placeholder="60" /></div>
          <div v-if="has('date_from')"><label class="label">{{ t('common.from') }}</label><input v-model="params.date_from" type="date" class="input input-sm" /></div>
          <div v-if="has('date_to')"><label class="label">{{ has('date_from') ? t('common.to') : t('reports.dateTo') }}</label><input v-model="params.date_to" type="date" class="input input-sm" /></div>
        </div>

        <!-- Body -->
        <EmptyState v-if="needsTenant" :title="t('reports.pickTenant')" :icon="UserSearch" />
        <div v-else-if="!report" class="p-5 space-y-2.5">
          <div class="skeleton h-9 rounded-lg" />
          <div v-for="i in 6" :key="i" class="skeleton h-11 rounded-lg" :style="{ opacity: 1 - i * 0.12 }" />
        </div>
        <template v-else>
          <div class="table-wrap transition-opacity" :class="loading ? 'opacity-60' : ''">
            <table class="table [&_th]:px-3 [&_td]:px-3 [&_th:first-child]:ps-5 [&_td:first-child]:ps-5 [&_th:last-child]:pe-5 [&_td:last-child]:pe-5">
              <thead><tr><th v-for="c in report.columns" :key="c.key" :class="isNum(c.type) ? 'num' : ''">{{ c.label }}</th></tr></thead>
              <tbody>
                <tr v-for="(row, i) in report.rows" :key="i">
                  <td v-for="(c, j) in report.columns" :key="c.key"
                    class="whitespace-nowrap" :class="[isNum(c.type) || c.type === 'date' ? 'num' : '', j === 0 ? 'font-semibold' : 'text-ink-soft', c.type === 'money' ? 'font-semibold !text-ink' : '']">
                    {{ cell(row[c.key], c.type) }}
                  </td>
                </tr>
                <tr v-if="!report.rows.length"><td :colspan="report.columns.length" class="!p-0"><EmptyState :title="t('common.noData')" /></td></tr>
              </tbody>
              <tfoot v-if="report.rows.length && Object.keys(report.totals).length">
                <tr>
                  <td v-for="(c, i) in report.columns" :key="c.key" class="!bg-brand-50/60 !border-t-2 !border-brand-200/70"
                    :class="isNum(c.type) ? 'num text-end' : ''">
                    <span v-if="i === 0" class="font-display text-brand-800">{{ t('common.total') }}</span>
                    <span v-else-if="c.key in report.totals" class="kpi text-[14px] text-ink">{{ cell(report.totals[c.key], c.type === 'text' ? 'int' : c.type) }}</span>
                  </td>
                </tr>
              </tfoot>
            </table>
          </div>
          <div v-if="report.notes.length" class="px-5 py-3.5 border-t border-surface-line/80 bg-surface-sunken space-y-1.5">
            <p v-for="n in report.notes" :key="n" class="flex items-start gap-2 text-[12px] text-ink-muted leading-5">
              <Info class="w-3.5 h-3.5 mt-0.5 shrink-0 text-ink-faint" />{{ n }}
            </p>
          </div>
        </template>
      </section>
    </div>
  </div>
</template>
