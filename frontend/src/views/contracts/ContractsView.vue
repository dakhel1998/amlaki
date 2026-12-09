<script setup lang="ts">
import { Plus, Search, FileText, Building2, Hourglass, SearchX } from 'lucide-vue-next'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import { api } from '@/api'
import PageHeader from '@/components/PageHeader.vue'
import EmptyState from '@/components/EmptyState.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import FilterSelects from '@/components/FilterSelects.vue'
import { fmtDate, initials, money, tint, todayIso } from '@/utils/format'
import { toastError } from '@/composables/ui'

/* eslint-disable @typescript-eslint/no-explicit-any */
const { t } = useI18n()
const route = useRoute()
const state = ref((route.query.state as string) || '')
const property = ref<number | ''>('')
const q = ref('')
const items = ref<any[] | null>(null)
const today = todayIso()

async function load() {
  try {
    items.value = (await api.get('/contracts/', {
      params: { state: state.value || undefined, property: property.value || undefined },
    })).data
  } catch (e) { toastError(e) }
}
watch([state, property], load, { immediate: true })

const rows = computed(() => (items.value || []).filter((c) =>
  !q.value || `${c.contract_number} ${c.ejar_number} ${c.tenant_name} ${c.unit_names}`.includes(q.value)))
const tabs = ['', 'active', 'expiring', 'upcoming', 'expired', 'renewed', 'draft', 'terminated']

/** Share of the contract term already elapsed (0–100). */
function elapsed(c: any) {
  const s = Date.parse(c.start_date)
  const e = Date.parse(c.terminated_on || c.end_date)
  const now = Date.parse(today)
  if (!(e > s)) return 0
  return Math.max(0, Math.min(100, ((now - s) / (e - s)) * 100))
}
function barCls(c: any) {
  if (c.state === 'active' && c.days_to_end <= 90) return 'from-warn/60 to-warn'
  if (c.state === 'active') return 'from-brand-400 to-brand-600'
  return 'from-idle/60 to-idle'
}
const unitList = (c: any) => String(c.unit_names || '').split('، ').filter(Boolean)
</script>

<template>
  <div>
    <PageHeader :title="t('contracts.title')" :subtitle="t('contracts.subtitle')">
      <RouterLink to="/contracts/new" class="btn-primary"><Plus class="w-4 h-4" />{{ t('contracts.add') }}</RouterLink>
    </PageHeader>

    <div class="flex flex-wrap items-center justify-between gap-3 mb-4">
      <div class="tabs">
        <button v-for="s in tabs" :key="s" class="tab" :class="state === s ? 'tab-active' : ''" @click="state = s">
          {{ s === '' ? t('common.all') : s === 'expiring' ? t('contracts.expiring') : t(`state.${s}`) }}
        </button>
      </div>
      <div class="flex flex-wrap items-center gap-2 w-full sm:w-auto">
        <FilterSelects v-model:property="property" :show-year="false" />
        <div class="relative flex-1 sm:flex-none sm:w-60">
          <Search class="w-4 h-4 absolute top-1/2 -translate-y-1/2 start-3.5 text-ink-faint pointer-events-none" />
          <input v-model="q" class="input input-sm ps-10" :placeholder="t('common.search')" />
        </div>
      </div>
    </div>

    <div class="card overflow-hidden">
      <div v-if="items === null" class="divide-y divide-surface-line/70">
        <div v-for="i in 6" :key="i" class="flex items-center gap-4 px-5 py-4">
          <div class="skeleton h-6 w-24" />
          <div class="skeleton w-9 h-9 rounded-full" />
          <div class="flex-1 space-y-2"><div class="skeleton h-3.5 w-40" /><div class="skeleton h-3 w-24" /></div>
          <div class="skeleton h-2 w-40" />
          <div class="skeleton h-6 w-16 rounded-full" />
        </div>
      </div>
      <EmptyState v-else-if="!items.length" :title="t('contracts.empty')" :icon="FileText">
        <RouterLink to="/contracts/new" class="btn-primary"><Plus class="w-4 h-4" />{{ t('contracts.add') }}</RouterLink>
      </EmptyState>
      <!-- Mobile cards -->
      <ul v-else-if="rows.length" class="sm:hidden divide-y divide-surface-line/70">
        <li v-for="c in rows" :key="c.id">
          <RouterLink :to="`/contracts/${c.id}`" class="block px-4 py-4 active:bg-brand-50/40">
            <div class="flex items-center gap-3">
              <span class="avatar w-9 h-9" :class="tint(c.tenant)">{{ initials(c.tenant_name) }}</span>
              <div class="flex-1 min-w-0">
                <div class="font-semibold text-ink truncate">{{ c.tenant_name }}</div>
                <div class="text-[11.5px] text-ink-muted truncate">{{ c.unit_names }} · {{ c.property_name }}</div>
              </div>
              <StatusBadge :state="c.state" />
            </div>
            <div class="mt-3 flex items-center justify-between gap-2 text-[11.5px] text-ink-soft">
              <span class="kbd">{{ c.contract_number }}</span>
              <span class="num">{{ fmtDate(c.start_date) }} → {{ fmtDate(c.terminated_on || c.end_date) }}</span>
            </div>
            <div class="mt-2 h-1.5 rounded-full bg-surface overflow-hidden">
              <div class="h-full rounded-full bg-gradient-to-r rtl:bg-gradient-to-l" :class="barCls(c)" :style="{ width: `${elapsed(c)}%` }" />
            </div>
            <div class="mt-2.5 flex items-center justify-between gap-2">
              <span class="kpi text-[15px] text-ink num">{{ money(c.annual_rent) }} <span class="text-[11px] font-sans font-medium text-ink-muted">{{ t(`kind.frequency.${c.payment_frequency}`) }}</span></span>
              <StatusBadge v-if="c.payment_flag && ['active', 'expired', 'terminated', 'renewed'].includes(c.state)" :state="c.payment_flag" />
            </div>
          </RouterLink>
        </li>
      </ul>
      <div v-if="items && items.length" class="table-wrap" :class="rows.length ? 'hidden sm:block' : ''">
        <table class="table">
          <thead>
            <tr>
              <th>{{ t('contracts.number') }}</th><th>{{ t('common.tenant') }}</th><th>{{ t('common.units') }}</th>
              <th>{{ t('contracts.period') }}</th><th class="num">{{ t('contracts.annualRent') }}</th>
              <th>{{ t('contracts.paymentFlag') }}</th><th>{{ t('common.status') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="c in rows" :key="c.id" class="clickable" @click="$router.push(`/contracts/${c.id}`)">
              <td>
                <span class="kbd">{{ c.contract_number }}</span>
                <div v-if="c.ejar_number" class="text-[11px] text-ink-faint num mt-1">{{ c.ejar_number }}</div>
              </td>
              <td>
                <span class="flex items-center gap-2.5 min-w-[170px]">
                  <span class="avatar w-8 h-8" :class="tint(c.tenant)">{{ initials(c.tenant_name) }}</span>
                  <span class="font-semibold text-ink truncate">{{ c.tenant_name }}</span>
                </span>
              </td>
              <td>
                <div class="flex flex-wrap gap-1 max-w-[220px]">
                  <span v-for="u in unitList(c)" :key="u" class="inline-flex items-center whitespace-nowrap h-6 px-2 rounded-md bg-brand-50 text-brand-700 text-[11.5px] font-semibold ring-1 ring-inset ring-brand-100">{{ u }}</span>
                </div>
                <div class="text-[11.5px] text-ink-muted mt-1 flex items-center gap-1"><Building2 class="w-3 h-3" />{{ c.property_name }}</div>
              </td>
              <td class="min-w-[190px]">
                <div class="flex items-center justify-between gap-2 text-[12px] text-ink-soft">
                  <span class="num">{{ fmtDate(c.start_date) }}</span>
                  <span class="num" :class="c.terminated_on ? 'text-bad-text' : ''">{{ fmtDate(c.terminated_on || c.end_date) }}</span>
                </div>
                <div class="mt-1.5 h-1.5 rounded-full bg-surface overflow-hidden">
                  <div class="h-full rounded-full bg-gradient-to-r rtl:bg-gradient-to-l" :class="barCls(c)" :style="{ width: `${elapsed(c)}%` }" />
                </div>
                <div v-if="c.state === 'active' && c.days_to_end <= 90" class="mt-1 text-[11px] font-semibold text-warn-text flex items-center gap-1">
                  <Hourglass class="w-3 h-3" /><span class="num">{{ c.days_to_end }}</span> {{ t('common.days') }}
                </div>
              </td>
              <td class="num">
                <div class="kpi text-[14px] text-ink">{{ money(c.annual_rent) }}</div>
                <div class="text-[11px] text-ink-muted font-sans">{{ t(`kind.frequency.${c.payment_frequency}`) }}</div>
              </td>
              <td><StatusBadge v-if="c.payment_flag && ['active', 'expired', 'terminated', 'renewed'].includes(c.state)" :state="c.payment_flag" /></td>
              <td><StatusBadge :state="c.state" /></td>
            </tr>
          </tbody>
        </table>
        <EmptyState v-if="!rows.length" :title="t('common.noData')" :icon="SearchX" />
      </div>
    </div>
  </div>
</template>
