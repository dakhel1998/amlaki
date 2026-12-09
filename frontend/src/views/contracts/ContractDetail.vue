<script setup lang="ts">
import {
  Pencil, Trash2, RefreshCw, CheckCircle2, Undo2, Ban, Wallet, Paperclip, Upload, Building2, Banknote, Hourglass,
  AlertTriangle, Percent, CalendarClock, CalendarRange, Receipt, ListOrdered, Info, FileClock, Hash, Repeat,
} from 'lucide-vue-next'
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { api, upload } from '@/api'
import PageHeader from '@/components/PageHeader.vue'
import StatCard from '@/components/StatCard.vue'
import Panel from '@/components/Panel.vue'
import Modal from '@/components/Modal.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import EmptyState from '@/components/EmptyState.vue'
import { currency, fmtDate, initials, mediaUrl, money, tint, todayIso, toNum } from '@/utils/format'
import { confirmDialog, toast, toastError } from '@/composables/ui'

/* eslint-disable @typescript-eslint/no-explicit-any */
const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const id = computed(() => route.params.id as string)
const c = ref<any>(null)
const termOpen = ref(false)
const termDate = ref(todayIso())
const today = todayIso()

async function load() {
  try { c.value = (await api.get(`/contracts/${id.value}/`)).data } catch (e) { toastError(e) }
}
onMounted(load)

async function act(path: string, confirmText?: string, body: object = {}) {
  if (confirmText && !(await confirmDialog(confirmText))) return
  try {
    await api.post(`/contracts/${id.value}/${path}/`, body)
    toast(t('common.saved'))
    termOpen.value = false
    load()
  } catch (e) { toastError(e) }
}
async function remove() {
  if (!(await confirmDialog(t('common.confirmDelete'), true))) return
  try {
    await api.delete(`/contracts/${id.value}/`)
    toast(t('common.deleted'))
    router.push('/contracts')
  } catch (e) { toastError(e) }
}
async function onFile(e: Event) {
  const f = (e.target as HTMLInputElement).files?.[0]
  if (!f) return
  try {
    await upload(`/contracts/${id.value}/upload/`, f)
    toast(t('common.saved'))
    load()
  } catch (err) { toastError(err) }
}
const b = computed(() => c.value?.balance)
const units = computed(() => String(c.value?.unit_names || '').split('، ').filter(Boolean))

/* Term timeline */
const DAY = 86_400_000
const term = computed(() => {
  if (!c.value) return { pct: 0, left: 0, total: 0, ended: false }
  const s = Date.parse(c.value.start_date)
  const e = Date.parse(c.value.terminated_on || c.value.end_date)
  const now = Date.parse(today)
  const total = Math.max(1, Math.round((e - s) / DAY) + 1)
  const pct = e > s ? Math.max(0, Math.min(100, ((now - s) / (e - s)) * 100)) : 0
  return { pct, left: Math.max(0, Math.round((e - now) / DAY)), total, ended: now > e }
})

function paidPct(i: any) {
  const a = toNum(i.amount)
  return a ? Math.min(100, (toNum(i.paid) / a) * 100) : 0
}

/* Unique payments that touched this contract, with the amount applied here. */
const payments = computed(() => {
  const map = new Map<number, any>()
  for (const i of c.value?.installments || []) {
    for (const p of i.payments || []) {
      const cur = map.get(p.payment_id) || { ...p, applied: 0, count: 0 }
      cur.applied += toNum(p.amount)
      cur.count += 1
      map.set(p.payment_id, cur)
    }
  }
  return [...map.values()].sort((a, b2) => String(b2.received_date).localeCompare(String(a.received_date)))
})
</script>

<template>
  <!-- Skeleton -->
  <div v-if="!c" class="space-y-5 pt-2">
    <div class="skeleton h-10 w-72" />
    <div class="skeleton h-[190px] rounded-3xl" />
    <div class="grid grid-cols-2 md:grid-cols-5 gap-4"><div v-for="i in 5" :key="i" class="skeleton h-[112px] rounded-2xl" /></div>
    <div class="skeleton h-80 rounded-2xl" />
  </div>

  <div v-else class="space-y-5">
    <PageHeader :title="`${t('common.contract')} ${c.contract_number}`" :subtitle="c.property_name" back="/contracts">
      <RouterLink v-if="c.status !== 'draft'" :to="`/payments/new?tenant=${c.tenant}&contract=${c.id}`" class="btn-success"><Wallet class="w-4 h-4" />{{ t('tenants.recordPayment') }}</RouterLink>
      <button v-if="c.status === 'draft'" class="btn-primary" @click="act('activate', t('contracts.activateConfirm'))"><CheckCircle2 class="w-4 h-4" />{{ t('contracts.activate') }}</button>
      <RouterLink v-if="c.status !== 'draft'" :to="`/contracts/new?renew=${c.id}`" class="btn-secondary"><RefreshCw class="w-4 h-4" />{{ t('contracts.renew') }}</RouterLink>
      <RouterLink :to="`/contracts/${c.id}/edit`" class="btn-secondary"><Pencil class="w-4 h-4" />{{ t('common.edit') }}</RouterLink>
      <button v-if="c.status === 'active'" class="btn-secondary" @click="termOpen = true"><Ban class="w-4 h-4" />{{ t('contracts.terminate') }}</button>
      <button v-if="c.status !== 'draft' && !c.has_payments" class="btn-ghost" @click="act('revert-draft', t('contracts.revertDraft') + '?')"><Undo2 class="w-4 h-4" />{{ t('contracts.revertDraft') }}</button>
      <button v-if="!c.has_payments" class="btn-danger btn-icon" :title="t('common.delete')" :aria-label="t('common.delete')" @click="remove"><Trash2 class="w-4 h-4" /></button>
    </PageHeader>

    <!-- ── Hero ── -->
    <section class="card relative overflow-hidden p-6">
      <div class="absolute inset-x-0 top-0 h-28 bg-gradient-to-b from-brand-50/80 to-transparent pointer-events-none" />
      <div class="relative flex flex-col lg:flex-row lg:items-start gap-6">
        <div class="flex items-start gap-4 flex-1 min-w-0">
          <span class="avatar w-14 h-14 text-[20px] ring-4 ring-white shadow-card" :class="tint(c.tenant)">{{ initials(c.tenant_name) }}</span>
          <div class="min-w-0">
            <div class="flex flex-wrap items-center gap-2">
              <RouterLink :to="`/tenants/${c.tenant}`" class="font-display text-[20px] font-semibold text-ink hover:text-brand-700 transition-colors">{{ c.tenant_name }}</RouterLink>
              <StatusBadge :state="c.state" />
            </div>
            <div class="mt-1.5 flex items-center gap-1.5 text-[13px] text-ink-muted"><Building2 class="w-4 h-4" />{{ c.property_name }}</div>
            <div class="mt-3 flex flex-wrap gap-1.5">
              <span v-for="u in units" :key="u" class="inline-flex items-center h-7 px-2.5 rounded-lg bg-brand-50 text-brand-700 text-[12px] font-semibold ring-1 ring-inset ring-brand-100">{{ u }}</span>
            </div>
          </div>
        </div>
        <div class="lg:text-end shrink-0">
          <div class="eyebrow">{{ t('contracts.totalValue') }}</div>
          <div class="mt-1.5 flex items-baseline gap-1.5 lg:justify-end">
            <span class="kpi text-[32px] text-ink num leading-none">{{ money(c.total_value) }}</span>
            <span class="text-[13px] font-semibold text-ink-faint">{{ currency() }}</span>
          </div>
          <div class="mt-2 text-[12.5px] text-ink-muted">
            {{ t('contracts.annualRent') }}: <span class="num font-semibold text-ink-soft">{{ money(c.annual_rent) }}</span>
            · {{ t(`kind.frequency.${c.payment_frequency}`) }}
          </div>
        </div>
      </div>

      <!-- timeline -->
      <div class="relative mt-6 pt-5 border-t border-surface-line/80">
        <div class="flex items-center justify-between text-[12px] mb-2">
          <span class="flex items-center gap-1.5 text-ink-soft"><CalendarRange class="w-4 h-4 text-ink-faint" />{{ t('contracts.start') }} <span class="num font-semibold text-ink">{{ fmtDate(c.start_date) }}</span></span>
          <span class="flex items-center gap-1.5" :class="c.terminated_on ? 'text-bad-text' : 'text-ink-soft'">
            {{ c.terminated_on ? t('contracts.terminateDate') : t('contracts.end') }}
            <span class="num font-semibold" :class="c.terminated_on ? '' : 'text-ink'">{{ fmtDate(c.terminated_on || c.end_date) }}</span>
          </span>
        </div>
        <div class="relative h-2.5 rounded-full bg-surface">
          <div class="absolute inset-y-0 start-0 rounded-full bg-gradient-to-r rtl:bg-gradient-to-l from-brand-300 to-brand-600 transition-all duration-700" :style="{ width: `${term.pct}%` }" />
          <div v-if="term.pct > 0 && term.pct < 100" class="absolute top-1/2 -translate-y-1/2 w-4 h-4 rounded-full bg-white border-[3px] border-brand-600 shadow-card"
            :style="{ insetInlineStart: `calc(${term.pct}% - 8px)` }" />
        </div>
        <div class="mt-2.5 flex flex-wrap items-center justify-between gap-2 text-[12px] text-ink-muted">
          <span>{{ t('contracts.elapsed') }} <span class="num font-semibold text-ink-soft">{{ term.pct.toFixed(0) }}%</span></span>
          <span v-if="!term.ended && c.status !== 'draft'" class="chip" :class="term.left <= 90 ? 'bg-warn-bg text-warn-text ring-warn-line/70' : 'bg-surface text-ink-soft'">
            <Hourglass class="w-3 h-3" />{{ t('contracts.daysToEnd') }} <span class="num">{{ term.left }}</span> {{ t('common.days') }}
          </span>
          <span v-if="b?.next_installment" class="inline-flex items-center gap-1.5">
            <CalendarClock class="w-3.5 h-3.5" />{{ t('fin.upcoming') }}:
            <span class="num font-semibold text-ink-soft">{{ fmtDate(b.next_installment.due_date) }}</span> ·
            <span class="num font-semibold text-ink-soft">{{ money(b.next_installment.remaining) }}</span>
          </span>
        </div>
      </div>
    </section>

    <!-- ── KPIs ── -->
    <div v-if="b" class="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-5 gap-4">
      <StatCard compact :label="t('fin.due')" :value="b.due" :icon="Banknote" tone="brand" />
      <StatCard compact :label="t('fin.paid')" :value="b.collected" :icon="CheckCircle2" tone="aqua" />
      <StatCard compact :label="t('fin.remaining')" :value="b.remaining" :icon="Hourglass" tone="idle" />
      <StatCard compact :label="t('fin.overdue')" :value="b.overdue" :icon="AlertTriangle" :tone="toNum(b.overdue) ? 'bad' : 'idle'" />
      <StatCard compact :label="t('fin.collectionRate')" :value="b.collection_rate" kind="pct" :icon="Percent" tone="good" class="col-span-2 md:col-span-1">
        <div class="h-1.5 rounded-full bg-surface overflow-hidden">
          <div class="h-full rounded-full bg-gradient-to-r rtl:bg-gradient-to-l from-collected/60 to-collected" :style="{ width: `${Math.min(100, toNum(b.collection_rate))}%` }" />
        </div>
      </StatCard>
    </div>
    <div v-else class="card p-5 flex items-center gap-3 text-[13px] text-ink-soft">
      <span class="w-9 h-9 rounded-xl bg-idle-bg text-idle-text ring-1 ring-inset ring-idle-line/60 flex items-center justify-center"><FileClock class="w-[18px] h-[18px]" /></span>
      <span><span class="font-semibold text-ink">{{ t('state.draft') }}</span> — {{ t('contracts.scheduleHint') }}</span>
    </div>

    <!-- ── Schedule + details ── -->
    <div class="grid grid-cols-1 xl:grid-cols-3 gap-5 items-start">
      <Panel :title="t('contracts.schedule')" :icon="ListOrdered" flush class="xl:col-span-2">
        <template #actions><span class="chip bg-surface text-ink-muted num">{{ c.installments.length }}</span></template>
        <div class="table-wrap">
          <table class="table">
            <thead>
              <tr><th>#</th><th>{{ t('collections.due') }}</th><th class="num">{{ t('collections.installmentAmount') }}</th><th>{{ t('fin.paid') }}</th><th class="num">{{ t('fin.remaining') }}</th><th>{{ t('common.status') }}</th><th>{{ t('collections.receipt') }}</th></tr>
            </thead>
            <tbody>
              <tr v-for="i in c.installments" :key="i.id">
                <td><span class="w-7 h-7 rounded-lg bg-surface-sunken ring-1 ring-inset ring-surface-line text-[12px] font-semibold text-ink-muted flex items-center justify-center num">{{ i.sequence }}</span></td>
                <td>
                  <div class="num font-semibold text-ink">{{ fmtDate(i.due_date) }}</div>
                  <div v-if="i.period_start" class="num text-[11px] text-ink-faint">{{ fmtDate(i.period_start) }} → {{ fmtDate(i.period_end) }}</div>
                </td>
                <td class="num kpi text-[14px] text-ink">{{ money(i.amount) }}</td>
                <td class="min-w-[120px]">
                  <div class="flex items-center gap-2">
                    <div class="flex-1 h-1.5 rounded-full bg-surface overflow-hidden">
                      <div class="h-full rounded-full" :class="paidPct(i) >= 100 ? 'bg-collected' : 'bg-collected/70'" :style="{ width: `${paidPct(i)}%` }" />
                    </div>
                    <span class="num text-[12px] text-ink-soft w-16 text-end">{{ money(i.paid) }}</span>
                  </div>
                </td>
                <td class="num font-semibold" :class="i.state === 'overdue' ? 'text-bad-text' : toNum(i.remaining) ? 'text-ink' : 'text-ink-faint'">{{ money(i.remaining) }}</td>
                <td><StatusBadge v-if="c.status !== 'draft'" :state="i.state" /></td>
                <td>
                  <div class="flex flex-col gap-1">
                    <RouterLink v-for="p in i.payments" :key="p.payment_id" :to="`/payments/${p.payment_id}/receipt`"
                      class="inline-flex items-center gap-1.5 text-[11.5px] text-brand-700 hover:underline underline-offset-2">
                      <Receipt class="w-3 h-3" /><span class="num">{{ p.receipt_number }}</span>
                    </RouterLink>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </Panel>

      <div class="space-y-5">
        <Panel :title="t('common.details')" :icon="Info">
          <dl class="grid grid-cols-2 gap-x-4 gap-y-4 text-[13px]">
            <div><dt class="eyebrow">{{ t('contracts.frequency') }}</dt><dd class="font-semibold text-ink mt-1 flex items-center gap-1.5"><Repeat class="w-3.5 h-3.5 text-ink-faint" />{{ t(`kind.frequency.${c.payment_frequency}`) }}</dd></div>
            <div><dt class="eyebrow">{{ t('contracts.ejar') }}</dt><dd class="font-semibold text-ink mt-1 flex items-center gap-1.5"><Hash class="w-3.5 h-3.5 text-ink-faint" /><span class="num">{{ c.ejar_number || '—' }}</span></dd></div>
            <div><dt class="eyebrow">{{ t('contracts.annualRent') }}</dt><dd class="kpi text-ink mt-1 num">{{ money(c.annual_rent) }}</dd></div>
            <div><dt class="eyebrow">{{ t('contracts.totalValue') }}</dt><dd class="kpi text-ink mt-1 num">{{ money(c.total_value) }}</dd></div>
            <div v-if="c.renewed_from" class="col-span-2"><dt class="eyebrow">{{ t('contracts.renewedFrom') }}</dt>
              <dd class="mt-1"><RouterLink :to="`/contracts/${c.renewed_from}`" class="link num inline-flex items-center gap-1"><RefreshCw class="w-3.5 h-3.5" />{{ c.renewed_from_number }}</RouterLink></dd></div>
            <div v-if="c.renewals.length" class="col-span-2"><dt class="eyebrow">{{ t('contracts.renewals') }}</dt>
              <dd class="mt-1 flex flex-wrap gap-2"><RouterLink v-for="r in c.renewals" :key="r.id" :to="`/contracts/${r.id}`" class="link num inline-flex items-center gap-1"><RefreshCw class="w-3.5 h-3.5" />{{ r.contract_number }}</RouterLink></dd></div>
            <div v-if="c.notes" class="col-span-2"><dt class="eyebrow">{{ t('common.notes') }}</dt><dd class="mt-1 whitespace-pre-line text-ink-soft leading-6">{{ c.notes }}</dd></div>
          </dl>
          <div class="mt-5 pt-4 border-t border-surface-line flex flex-wrap items-center gap-2">
            <a v-if="c.contract_file" :href="mediaUrl(c.contract_file) || ''" target="_blank" rel="noopener" class="btn-secondary btn-sm"><Paperclip class="w-3.5 h-3.5" />{{ t('contracts.viewFile') }}</a>
            <label class="btn-ghost btn-sm cursor-pointer"><Upload class="w-3.5 h-3.5" />{{ t('contracts.uploadFile') }}<input type="file" class="hidden" accept="image/*,application/pdf" @change="onFile" /></label>
          </div>
        </Panel>

        <Panel :title="t('tenants.payments')" :icon="Receipt" flush>
          <ul v-if="payments.length" class="divide-y divide-surface-line/70">
            <li v-for="p in payments" :key="p.payment_id">
              <RouterLink :to="`/payments/${p.payment_id}/receipt`" class="flex items-center gap-3 px-5 py-3 hover:bg-brand-50/40 transition-colors">
                <span class="w-9 h-9 rounded-xl bg-good-bg text-good-text ring-1 ring-inset ring-good-line/60 flex items-center justify-center shrink-0"><Receipt class="w-4 h-4" /></span>
                <span class="flex-1 min-w-0">
                  <span class="block kbd w-fit">{{ p.receipt_number }}</span>
                  <span class="block text-[11.5px] text-ink-muted num mt-1">{{ fmtDate(p.received_date) }}</span>
                </span>
                <span class="num kpi text-[14px] text-good-text">+{{ money(p.applied) }}</span>
              </RouterLink>
            </li>
          </ul>
          <EmptyState v-else :title="t('common.noData')" :icon="Receipt" class="!py-8" />
        </Panel>
      </div>
    </div>

    <Modal :open="termOpen" :title="t('contracts.terminate')" size="sm" @close="termOpen = false">
      <label class="label">{{ t('contracts.terminateDate') }}</label>
      <input v-model="termDate" type="date" class="input" :min="c.start_date" :max="c.end_date" />
      <p class="mt-3 rounded-xl bg-warn-bg border border-warn-line text-warn-text text-[12.5px] px-3.5 py-2.5 flex items-start gap-2">
        <AlertTriangle class="w-4 h-4 shrink-0 mt-0.5" />{{ t('contracts.terminateHint') }}
      </p>
      <template #footer>
        <button class="btn-secondary" @click="termOpen = false">{{ t('common.cancel') }}</button>
        <button class="btn-danger" @click="act('terminate', undefined, { terminated_on: termDate })">{{ t('common.confirm') }}</button>
      </template>
    </Modal>
  </div>
</template>
