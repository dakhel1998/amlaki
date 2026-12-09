<script setup lang="ts">
import {
  Plus, Search, Wallet, Receipt, Trash2, ChevronRight, ChevronLeft, CalendarRange, CheckCircle2, AlertTriangle,
  CalendarClock, ListChecks, HandCoins, Banknote, Landmark, CreditCard, FileSignature, CircleEllipsis,
} from 'lucide-vue-next'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { api } from '@/api'
import PageHeader from '@/components/PageHeader.vue'
import StatCard from '@/components/StatCard.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import EmptyState from '@/components/EmptyState.vue'
import { store } from '@/store'
import { cents, currency, fmtDate, fromCents, initials, money, pct, tint, toNum } from '@/utils/format'
import { confirmDialog, toast, toastError } from '@/composables/ui'

/* eslint-disable @typescript-eslint/no-explicit-any */
const { t, locale } = useI18n()
const route = useRoute()
const router = useRouter()

const view = ref<'installments' | 'payments'>(route.query.view === 'payments' ? 'payments' : 'installments')
const tab = ref((route.query.tab as string) || 'all')
const year = ref<number | ''>(route.query.tab ? '' : new Date().getFullYear())
const month = ref<number | ''>('')
const property = ref<number | ''>('')
const search = ref('')
const page = ref(1)
const data = ref<any>(null)
const payments = ref<any[] | null>(null)
const loading = ref(false)
const tabs = ['all', 'paid', 'partial', 'overdue', 'due_today', 'upcoming']

async function load() {
  const params: any = { year: year.value || undefined, month: month.value || undefined, property: property.value || undefined, search: search.value || undefined }
  loading.value = true
  try {
    if (view.value === 'installments') {
      data.value = (await api.get('/installments/', { params: { ...params, tab: tab.value, page: page.value, page_size: 50 } })).data
    } else {
      payments.value = (await api.get('/payments/', { params })).data
    }
  } catch (e) { toastError(e) } finally { loading.value = false }
}
let timer: ReturnType<typeof setTimeout> | undefined
watch([view, tab, year, month, property, page], load, { immediate: true })
watch(search, () => { clearTimeout(timer); timer = setTimeout(() => { page.value = 1; load() }, 300) })
watch([tab, year, month, property], () => { page.value = 1 })
watch([view, tab], () => router.replace({ query: { view: view.value === 'payments' ? 'payments' : undefined, tab: tab.value } }))

const pages = computed(() => (data.value ? Math.max(1, Math.ceil(data.value.count / data.value.page_size)) : 1))
const rangeFrom = computed(() => (data.value?.count ? (page.value - 1) * data.value.page_size + 1 : 0))
const rangeTo = computed(() => (data.value ? Math.min(data.value.count, page.value * data.value.page_size) : 0))
const paymentsTotal = computed(() => fromCents((payments.value || []).reduce((s, p) => s + cents(p.amount), 0)))
const years = computed(() => { const y = new Date().getFullYear(); return [y + 1, y, y - 1, y - 2, y - 3] })
const sm = computed(() => data.value?.summary || {})
const rate = computed(() => Math.min(100, toNum(sm.value.collection_rate)))
const prevIcon = computed(() => (locale.value === 'ar' ? ChevronRight : ChevronLeft))
const nextIcon = computed(() => (locale.value === 'ar' ? ChevronLeft : ChevronRight))

const methodIcon: Record<string, unknown> = {
  bank_transfer: Landmark, cash: Banknote, cheque: FileSignature, pos: CreditCard, other: CircleEllipsis,
}
const day = (iso: string) => iso.slice(8, 10)
const mon = (iso: string) => t(`months.${Number(iso.slice(5, 7))}`)
const yr = (iso: string) => iso.slice(0, 4)
function dateTone(r: any) {
  if (r.state === 'overdue') return 'bg-bad-bg text-bad-text ring-bad-line/70'
  if (r.state === 'due_today') return 'bg-warn-bg text-warn-text ring-warn-line/70'
  if (r.state === 'paid') return 'bg-good-bg text-good-text ring-good-line/70'
  return 'bg-brand-50 text-brand-700 ring-brand-100'
}
function countTone(k: string) {
  const n = data.value?.counts?.[k] || 0
  if (k === 'overdue' && n) return 'bg-bad text-white'
  if (k === 'due_today' && n) return 'bg-warn text-white'
  return tab.value === k ? 'bg-brand-100 text-brand-700' : 'bg-white text-ink-muted ring-1 ring-inset ring-surface-line'
}

async function removePayment(p: any) {
  if (!(await confirmDialog(t('payments.deleteConfirm'), true))) return
  try {
    await api.delete(`/payments/${p.id}/`)
    toast(t('common.deleted'))
    load()
  } catch (e) { toastError(e) }
}
</script>

<template>
  <div>
    <PageHeader :title="t('collections.title')" :subtitle="t('collections.subtitle')">
      <RouterLink to="/payments/new" class="btn-success"><Plus class="w-4 h-4" />{{ t('collections.record') }}</RouterLink>
    </PageHeader>

    <!-- Toolbar -->
    <div class="card p-2.5 mb-5 flex flex-wrap items-center gap-2">
      <div class="tabs">
        <button class="tab" :class="view === 'installments' ? 'tab-active' : ''" @click="view = 'installments'">
          <ListChecks class="w-4 h-4" />{{ t('collections.installments') }}
        </button>
        <button class="tab" :class="view === 'payments' ? 'tab-active' : ''" @click="view = 'payments'">
          <HandCoins class="w-4 h-4" />{{ t('collections.payments') }}
        </button>
      </div>
      <div class="flex-1" />
      <select v-model="year" class="input input-sm w-auto min-w-[110px]" :aria-label="t('common.year')">
        <option value="">{{ t('common.year') }}: {{ t('common.all') }}</option>
        <option v-for="y in years" :key="y" :value="y">{{ y }}</option>
      </select>
      <select v-model="month" class="input input-sm w-auto min-w-[120px]" :aria-label="t('common.month')">
        <option value="">{{ t('common.month') }}: {{ t('common.all') }}</option>
        <option v-for="m in 12" :key="m" :value="m">{{ t(`months.${m}`) }}</option>
      </select>
      <select v-model="property" class="input input-sm w-auto min-w-[160px]" :aria-label="t('common.property')">
        <option value="">{{ t('common.allProperties') }}</option>
        <option v-for="p in store.properties" :key="p.id" :value="p.id">{{ p.name }}</option>
      </select>
      <div class="relative w-full sm:w-56">
        <Search class="w-4 h-4 absolute top-1/2 -translate-y-1/2 start-3 text-ink-faint pointer-events-none" />
        <input v-model="search" class="input input-sm ps-9" :placeholder="t('common.search')" />
      </div>
    </div>

    <!-- ── Installments ── -->
    <template v-if="view === 'installments'">
      <!-- Summary -->
      <div v-if="!data" class="grid grid-cols-2 xl:grid-cols-4 gap-4 mb-5">
        <div v-for="i in 4" :key="i" class="skeleton h-[118px] rounded-2xl" />
      </div>
      <div v-else class="grid grid-cols-2 xl:grid-cols-4 gap-4 mb-5">
        <StatCard compact :label="t('collections.installmentAmount')" :value="sm.due" :icon="CalendarRange" tone="brand">
          <span class="num font-semibold text-ink">{{ data.count }}</span> {{ t('dashboard.installments') }}
        </StatCard>
        <StatCard compact :label="t('fin.paid')" :value="sm.collected" :icon="CheckCircle2" tone="aqua">
          <div class="flex items-center gap-2">
            <div class="flex-1 h-1.5 rounded-full bg-surface overflow-hidden">
              <div class="h-full rounded-full bg-gradient-to-r from-collected/60 to-collected transition-all duration-700" :style="{ width: `${rate}%` }" />
            </div>
            <span class="num font-semibold text-ink">{{ pct(sm.collection_rate) }}</span>
          </div>
        </StatCard>
        <StatCard compact :label="t('fin.overdue')" :value="sm.overdue" :icon="AlertTriangle" tone="bad" />
        <StatCard compact :label="t('fin.upcoming')" :value="sm.upcoming" :icon="CalendarClock" tone="idle">
          {{ t('fin.remaining') }}: <span class="num font-semibold text-ink">{{ money(sm.remaining) }}</span>
        </StatCard>
      </div>

      <div class="card overflow-hidden">
        <!-- Status tabs -->
        <div class="px-4 pt-4 pb-3 border-b border-surface-line/80">
          <div class="tabs">
            <button v-for="k in tabs" :key="k" class="tab" :class="tab === k ? 'tab-active' : ''" @click="tab = k">
              {{ t(`collections.tabs.${k}`) }}
              <span v-if="data" class="min-w-[20px] h-5 px-1.5 rounded-full text-[11px] font-bold num inline-flex items-center justify-center" :class="countTone(k)">{{ data.counts[k] }}</span>
            </button>
          </div>
        </div>

        <div v-if="!data" class="p-4 space-y-3">
          <div v-for="i in 6" :key="i" class="skeleton h-12" />
        </div>
        <div v-else class="table-wrap transition-opacity" :class="loading ? 'opacity-60' : ''">
          <table class="table">
            <thead>
              <tr>
                <th>{{ t('common.tenant') }}</th><th>{{ t('common.unit') }}</th><th>{{ t('collections.due') }}</th>
                <th class="num">{{ t('collections.installmentAmount') }}</th><th class="num">{{ t('fin.paid') }}</th><th class="num">{{ t('fin.remaining') }}</th>
                <th>{{ t('common.status') }}</th><th></th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="r in data.results" :key="r.id">
                <td>
                  <RouterLink :to="`/tenants/${r.tenant_id}`" class="flex items-center gap-2.5 group min-w-[170px]">
                    <span class="avatar" :class="tint(r.tenant_id)">{{ initials(r.tenant) }}</span>
                    <span class="min-w-0">
                      <span class="block font-semibold text-ink group-hover:text-brand-700 truncate">{{ r.tenant }}</span>
                      <span v-if="r.tenant_phone" class="block text-[11.5px] text-ink-faint"><span class="num">{{ r.tenant_phone }}</span></span>
                    </span>
                  </RouterLink>
                </td>
                <td>
                  <RouterLink :to="`/contracts/${r.contract_id}`" class="block group whitespace-nowrap">
                    <span class="block font-medium text-ink-soft group-hover:text-brand-700">{{ r.units }}</span>
                    <span class="block text-[11.5px] text-ink-faint">{{ r.property }}</span>
                  </RouterLink>
                </td>
                <td>
                  <div class="flex items-center gap-2.5">
                    <span class="w-11 shrink-0 rounded-xl text-center py-1 ring-1 ring-inset" :class="dateTone(r)">
                      <span class="block kpi text-[15px] leading-5 num">{{ day(r.due_date) }}</span>
                      <span class="block text-[10px] font-semibold leading-4">{{ mon(r.due_date) }}</span>
                    </span>
                    <span class="leading-5">
                      <span class="block text-[12px] text-ink-muted num">{{ yr(r.due_date) }}</span>
                      <span v-if="r.days_late" class="block text-[11.5px] font-semibold text-bad-text whitespace-nowrap"><span class="num">{{ r.days_late }}</span> {{ t('dashboard.daysLate') }}</span>
                    </span>
                  </div>
                </td>
                <td class="num text-ink-soft">{{ money(r.amount) }}</td>
                <td class="num" :class="toNum(r.paid) ? 'text-good-text font-medium' : 'text-ink-faint'">{{ money(r.paid) }}</td>
                <td class="num">
                  <span class="kpi text-[14.5px]" :class="toNum(r.remaining) ? (r.state === 'overdue' ? 'text-bad-text' : 'text-ink') : 'text-ink-faint'">{{ money(r.remaining) }}</span>
                </td>
                <td>
                  <div class="flex flex-wrap gap-1"><StatusBadge :state="r.state" /><StatusBadge v-if="r.is_partial && r.state === 'overdue'" state="partial" /></div>
                </td>
                <td class="text-end">
                  <RouterLink v-if="Number(r.remaining) > 0" :to="`/payments/new?tenant=${r.tenant_id}&installment=${r.id}`" class="btn-secondary btn-sm">
                    <Wallet class="w-3.5 h-3.5" />{{ t('collections.pay') }}
                  </RouterLink>
                </td>
              </tr>
            </tbody>
          </table>
          <EmptyState v-if="!data.results.length" :title="t('common.noData')" :icon="ListChecks" />
        </div>

        <div v-if="data && data.count" class="flex flex-wrap items-center justify-between gap-3 px-5 py-3.5 border-t border-surface-line/80 bg-surface-sunken">
          <span class="text-[12.5px] text-ink-muted">
            <span class="num font-semibold text-ink">{{ rangeFrom }}–{{ rangeTo }}</span> {{ t('common.of') }} <span class="num font-semibold text-ink">{{ data.count }}</span>
          </span>
          <div v-if="pages > 1" class="flex items-center gap-1.5">
            <button class="btn-secondary btn-sm" :disabled="page <= 1" @click="page--"><component :is="prevIcon" class="w-4 h-4" />{{ t('common.prev') }}</button>
            <span class="h-8 min-w-[64px] px-3 rounded-lg bg-white border border-surface-line text-[12.5px] font-semibold flex items-center justify-center num">{{ page }} / {{ pages }}</span>
            <button class="btn-secondary btn-sm" :disabled="page >= pages" @click="page++">{{ t('common.next') }}<component :is="nextIcon" class="w-4 h-4" /></button>
          </div>
        </div>
      </div>
    </template>

    <!-- ── Payments ledger ── -->
    <div v-else class="card overflow-hidden">
      <div v-if="!payments" class="p-4 space-y-3">
        <div v-for="i in 6" :key="i" class="skeleton h-12" />
      </div>
      <template v-else>
        <div class="flex flex-wrap items-center gap-4 px-5 py-4 border-b border-surface-line/80">
          <span class="w-10 h-10 rounded-xl bg-collected-bg text-collected-text ring-1 ring-inset ring-collected-line flex items-center justify-center"><HandCoins class="w-5 h-5" /></span>
          <div>
            <div class="eyebrow">{{ t('collections.payments') }}</div>
            <div class="flex items-baseline gap-1.5">
              <span class="kpi text-[22px] text-ink num">{{ money(paymentsTotal) }}</span>
              <span class="text-[12px] font-semibold text-ink-faint">{{ currency() }}</span>
            </div>
          </div>
          <span class="chip bg-surface text-ink-soft ms-auto"><span class="num">{{ payments.length }}</span> {{ t('payments.receipt') }}</span>
        </div>
        <div class="table-wrap transition-opacity" :class="loading ? 'opacity-60' : ''">
          <table class="table">
            <thead>
              <tr><th>{{ t('common.tenant') }}</th><th>{{ t('payments.receiptNo') }}</th><th>{{ t('payments.receivedDate') }}</th><th>{{ t('payments.method') }}</th><th>{{ t('payments.allocation') }}</th><th class="num">{{ t('common.amount') }}</th><th></th></tr>
            </thead>
            <tbody>
              <tr v-for="p in payments" :key="p.id">
                <td>
                  <RouterLink :to="`/tenants/${p.tenant}`" class="flex items-center gap-2.5 group min-w-[160px]">
                    <span class="avatar" :class="tint(p.tenant)">{{ initials(p.tenant_name) }}</span>
                    <span class="font-semibold text-ink group-hover:text-brand-700">{{ p.tenant_name }}</span>
                  </RouterLink>
                </td>
                <td>
                  <RouterLink :to="`/payments/${p.id}/receipt`" class="kbd hover:border-brand-300 hover:text-brand-700 transition">{{ p.receipt_number }}</RouterLink>
                  <span v-if="p.is_historical" class="block text-[11px] text-ink-faint mt-1">{{ t('payments.historical') }}</span>
                </td>
                <td class="num text-ink-soft">{{ fmtDate(p.received_date) }}</td>
                <td>
                  <span class="inline-flex items-center gap-1.5 text-ink-soft">
                    <component :is="methodIcon[p.method] || CircleEllipsis" class="w-4 h-4 text-ink-faint" />{{ t(`kind.method.${p.method}`) }}
                  </span>
                  <span v-if="p.reference" class="block text-[11px] text-ink-faint mt-0.5"><span class="num">{{ p.reference }}</span></span>
                </td>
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
                <td class="num"><span class="kpi text-[14.5px] text-good-text">+{{ money(p.amount) }}</span></td>
                <td class="whitespace-nowrap text-end">
                  <RouterLink :to="`/payments/${p.id}/receipt`" class="btn-ghost btn-icon btn-sm" :title="t('collections.receipt')" :aria-label="t('collections.receipt')"><Receipt class="w-4 h-4" /></RouterLink>
                  <button class="btn-ghost btn-icon btn-sm hover:!text-bad-text hover:!bg-bad-bg" :title="t('common.delete')" :aria-label="t('common.delete')" @click="removePayment(p)"><Trash2 class="w-4 h-4" /></button>
                </td>
              </tr>
            </tbody>
            <tfoot v-if="payments.length">
              <tr><td colspan="5">{{ t('common.total') }}</td><td class="num text-end"><span class="kpi text-[15px]">{{ money(paymentsTotal) }}</span></td><td></td></tr>
            </tfoot>
          </table>
          <EmptyState v-if="!payments.length" :title="t('common.noData')" :icon="HandCoins" />
        </div>
      </template>
    </div>
  </div>
</template>
