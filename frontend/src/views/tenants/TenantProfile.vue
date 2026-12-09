<script setup lang="ts">
import {
  Pencil, Trash2, Wallet, MessageCircle, FileText, Phone, FilePlus2, Download, Upload, IdCard, Briefcase,
  Banknote, CalendarRange, CheckCircle2, Hourglass, AlertTriangle, CalendarClock, KeyRound, Receipt, FileSpreadsheet,
  File as FileIcon, FileImage, Paperclip, StickyNote, Building2, X,
} from 'lucide-vue-next'
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { api, download } from '@/api'
import PageHeader from '@/components/PageHeader.vue'
import StatCard from '@/components/StatCard.vue'
import Panel from '@/components/Panel.vue'
import Modal from '@/components/Modal.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import EmptyState from '@/components/EmptyState.vue'
import { fmtDate, initials, mediaUrl, money, tint, toNum } from '@/utils/format'
import { confirmDialog, toast, toastError } from '@/composables/ui'

/* eslint-disable @typescript-eslint/no-explicit-any */
const { t, locale } = useI18n()
const route = useRoute()
const router = useRouter()
const id = computed(() => route.params.id as string)
const d = ref<any>(null)
const docOpen = ref(false)
const docTitle = ref('')
const docFile = ref<File | null>(null)

async function load() {
  try { d.value = (await api.get(`/tenants/${id.value}/profile/`)).data } catch (e) { toastError(e) }
}
onMounted(load)

async function remove() {
  if (!(await confirmDialog(t('common.confirmDelete'), true))) return
  try {
    await api.delete(`/tenants/${id.value}/`)
    toast(t('common.deleted'))
    router.push('/tenants')
  } catch (e) { toastError(e) }
}
async function addDoc() {
  if (!docFile.value) return
  const fd = new FormData()
  fd.append('title', docTitle.value || docFile.value.name)
  fd.append('file', docFile.value)
  fd.append('tenant', id.value)
  try {
    await api.post('/documents/', fd)
    docOpen.value = false
    docTitle.value = ''
    docFile.value = null
    load()
  } catch (e) { toastError(e) }
}
async function removeDoc(docId: number) {
  if (!(await confirmDialog(t('common.confirmDelete'), true))) return
  await api.delete(`/documents/${docId}/`)
  load()
}
function statement(format: 'xlsx' | 'pdf') {
  download(`/reports/statement/`, { tenant: id.value, export: format, lang: locale.value }, `statement-${id.value}.${format}`)
    .catch(toastError)
}
const b = computed(() => d.value?.balance || {})

function paidPct(c: any) {
  const total = toNum(c.total_value)
  return total && c.balance ? Math.min(100, (toNum(c.balance.collected) / total) * 100) : 0
}
function ext(path: string) {
  return (String(path || '').split('?')[0].split('.').pop() || '').toLowerCase()
}
function docIcon(path: string) {
  const e = ext(path)
  if (['png', 'jpg', 'jpeg', 'gif', 'webp'].includes(e)) return FileImage
  if (['xls', 'xlsx', 'csv'].includes(e)) return FileSpreadsheet
  if (e === 'pdf') return FileText
  return FileIcon
}
</script>

<template>
  <!-- Skeleton -->
  <div v-if="!d" class="space-y-5 pt-2">
    <div class="skeleton h-10 w-64" />
    <div class="skeleton h-[150px] rounded-3xl" />
    <div class="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-4"><div v-for="i in 6" :key="i" class="skeleton h-[112px] rounded-2xl" /></div>
    <div class="grid grid-cols-1 xl:grid-cols-3 gap-5"><div class="skeleton h-64 rounded-2xl" /><div class="skeleton h-64 rounded-2xl xl:col-span-2" /></div>
  </div>

  <div v-else class="space-y-5">
    <PageHeader :title="t('tenants.profile')" back="/tenants">
      <button class="btn-secondary" @click="statement('pdf')"><FileText class="w-4 h-4" />{{ t('tenants.statement') }}</button>
      <button class="btn-secondary btn-icon" title="Excel" aria-label="Excel" @click="statement('xlsx')"><Download class="w-4 h-4" /></button>
      <RouterLink :to="`/tenants/${d.tenant.id}/edit`" class="btn-secondary btn-icon" :title="t('common.edit')" :aria-label="t('common.edit')"><Pencil class="w-4 h-4" /></RouterLink>
      <button class="btn-danger btn-icon" :title="t('common.delete')" :aria-label="t('common.delete')" @click="remove"><Trash2 class="w-4 h-4" /></button>
    </PageHeader>

    <!-- ── Hero ── -->
    <section class="card relative overflow-hidden p-6">
      <div class="absolute inset-x-0 top-0 h-24 bg-gradient-to-b from-brand-50/80 to-transparent pointer-events-none" />
      <div class="relative flex flex-col lg:flex-row lg:items-center gap-5">
        <div class="flex items-center gap-4 min-w-0 flex-1">
          <span class="avatar w-[72px] h-[72px] text-[26px] ring-4 ring-white shadow-card" :class="tint(d.tenant.id)">{{ initials(d.tenant.name) }}</span>
          <div class="min-w-0">
            <div class="flex flex-wrap items-center gap-2">
              <h2 class="font-display text-[22px] font-semibold text-ink leading-tight">{{ d.tenant.name }}</h2>
              <span class="chip bg-brand-50 text-brand-700 ring-brand-200/70">{{ t(`kind.tenant.${d.tenant.kind}`) }}</span>
              <span v-if="toNum(b.overdue) > 0" class="chip bg-bad-bg text-bad-text ring-bad-line/70"><AlertTriangle class="w-3.5 h-3.5" />{{ t('state.late') }}</span>
            </div>
            <div class="mt-2.5 flex flex-wrap items-center gap-x-5 gap-y-1.5 text-[13px] text-ink-soft">
              <a v-if="d.tenant.phone" :href="`tel:${d.tenant.phone}`" class="inline-flex items-center gap-1.5 hover:text-brand-600">
                <Phone class="w-4 h-4 text-ink-faint" /><span class="num">{{ d.tenant.phone }}</span>
              </a>
              <span v-if="d.tenant.id_number" class="inline-flex items-center gap-1.5"><IdCard class="w-4 h-4 text-ink-faint" /><span class="num">{{ d.tenant.id_number }}</span></span>
              <span v-if="d.tenant.activity" class="inline-flex items-center gap-1.5"><Briefcase class="w-4 h-4 text-ink-faint" />{{ d.tenant.activity }}</span>
            </div>
          </div>
        </div>
        <div class="flex flex-wrap items-center gap-2 lg:justify-end">
          <a v-if="d.whatsapp" :href="d.whatsapp.url" target="_blank" rel="noopener"
            class="btn bg-good-bg text-good-text border border-good-line shadow-xs hover:bg-[#dcf7e7] hover:border-good/50">
            <MessageCircle class="w-4 h-4" />{{ t('tenants.whatsapp') }}
          </a>
          <span v-else class="chip bg-idle-bg text-idle-text ring-idle-line/70 h-8"><Phone class="w-3.5 h-3.5" />{{ t('tenants.noPhone') }}</span>
          <RouterLink :to="`/contracts/new?tenant=${d.tenant.id}`" class="btn-secondary"><FilePlus2 class="w-4 h-4" />{{ t('contracts.add') }}</RouterLink>
          <RouterLink :to="`/payments/new?tenant=${d.tenant.id}`" class="btn-success"><Wallet class="w-4 h-4" />{{ t('tenants.recordPayment') }}</RouterLink>
        </div>
      </div>
    </section>

    <!-- ── Balances ── -->
    <div class="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-4">
      <StatCard compact :label="t('tenants.totalValue')" :value="b.contracts_value" :icon="Banknote" tone="brand" />
      <StatCard compact :label="t('fin.due')" :value="b.due" :icon="CalendarRange" tone="brand" />
      <StatCard compact :label="t('fin.paid')" :value="b.collected" :icon="CheckCircle2" tone="aqua" />
      <StatCard compact :label="t('fin.remaining')" :value="b.remaining" :icon="Hourglass" tone="idle" />
      <StatCard compact :label="t('fin.overdue')" :value="b.overdue" :icon="AlertTriangle" :tone="toNum(b.overdue) ? 'bad' : 'idle'" />
      <div class="card p-4 flex flex-col gap-2 min-w-0">
        <div class="flex items-center gap-2.5">
          <span class="w-9 h-9 rounded-xl flex items-center justify-center shrink-0 ring-1 ring-inset bg-warn-bg text-warn-text ring-warn-line/60"><CalendarClock class="w-[18px] h-[18px]" /></span>
          <span class="text-[12.5px] text-ink-muted font-semibold leading-5">{{ t('tenants.nearestEnd') }}</span>
        </div>
        <div class="kpi text-[21px] text-ink num leading-none">{{ fmtDate(d.nearest_end_date) }}</div>
      </div>
    </div>

    <!-- ── Units + open installments ── -->
    <div class="grid grid-cols-1 xl:grid-cols-3 gap-5">
      <Panel :title="t('tenants.currentUnits')" :icon="KeyRound">
        <div v-if="d.current_units.length" class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-1 gap-2.5">
          <RouterLink v-for="u in d.current_units" :key="`${u.contract_id}-${u.unit_id}`" :to="`/properties/${u.property_id}?unit=${u.unit_id}`"
            class="group flex items-center gap-3 p-3 rounded-xl border border-surface-line hover:border-brand-200 hover:bg-brand-50/40 transition">
            <span class="w-10 h-10 rounded-xl bg-brand-50 text-brand-600 ring-1 ring-inset ring-brand-100 flex items-center justify-center shrink-0"><KeyRound class="w-[18px] h-[18px]" /></span>
            <span class="min-w-0 flex-1">
              <span class="block font-semibold text-[13.5px] text-ink truncate group-hover:text-brand-700">{{ u.unit }}</span>
              <span class="flex items-center gap-1 text-[12px] text-ink-muted truncate"><Building2 class="w-3.5 h-3.5 shrink-0" />{{ u.property }}</span>
            </span>
          </RouterLink>
        </div>
        <EmptyState v-else :title="t('common.none')" :icon="KeyRound" class="!py-6" />
      </Panel>

      <Panel :title="t('tenants.upcoming')" :icon="CalendarClock" flush class="xl:col-span-2">
        <div class="table-wrap">
          <table class="table">
            <thead><tr><th>{{ t('collections.due') }}</th><th>{{ t('common.unit') }}</th><th class="num">{{ t('collections.installmentAmount') }}</th><th class="num">{{ t('fin.paid') }}</th><th class="num">{{ t('fin.remaining') }}</th><th>{{ t('common.status') }}</th></tr></thead>
            <tbody>
              <tr v-for="r in d.open_installments" :key="r.id">
                <td>
                  <span class="inline-flex items-center gap-2.5">
                    <span class="w-10 shrink-0 rounded-lg bg-surface-sunken text-ink text-center py-0.5 ring-1 ring-inset ring-surface-line">
                      <span class="block kpi text-[13px] leading-5 num">{{ r.due_date.slice(8, 10) }}</span>
                      <span class="block text-[9.5px] font-semibold leading-3 text-ink-muted pb-0.5">{{ t(`months.${Number(r.due_date.slice(5, 7))}`) }}</span>
                    </span>
                    <span class="num text-[12px] text-ink-muted">{{ r.due_date.slice(0, 4) }}</span>
                  </span>
                </td>
                <td class="text-ink-soft">{{ r.units }}</td>
                <td class="num">{{ money(r.amount) }}</td>
                <td class="num text-ink-soft">{{ money(r.paid) }}</td>
                <td class="num kpi text-[14px]" :class="r.state === 'overdue' ? 'text-bad-text' : 'text-ink'">{{ money(r.remaining) }}</td>
                <td><StatusBadge :state="r.state" /></td>
              </tr>
            </tbody>
          </table>
          <EmptyState v-if="!d.open_installments.length" :title="t('common.noData')" :icon="CheckCircle2" class="!py-8" />
        </div>
      </Panel>
    </div>

    <!-- ── Contracts ── -->
    <section>
      <div class="flex items-center justify-between mb-3">
        <h2 class="section-title text-[15px]"><FileText class="w-4 h-4 text-ink-faint" />{{ t('tenants.contracts') }}
          <span class="chip bg-surface text-ink-muted num">{{ d.contracts.length }}</span></h2>
      </div>
      <div v-if="d.contracts.length" class="grid grid-cols-1 md:grid-cols-2 2xl:grid-cols-3 gap-4">
        <RouterLink v-for="c in d.contracts" :key="c.id" :to="`/contracts/${c.id}`"
          class="card p-5 group hover:shadow-lift hover:-translate-y-0.5 hover:border-surface-strong transition-all">
          <div class="flex items-start justify-between gap-3">
            <div class="min-w-0">
              <div class="kbd inline-block">{{ c.contract_number }}</div>
              <div class="mt-2 font-semibold text-ink flex items-center gap-1.5 truncate"><Building2 class="w-4 h-4 text-ink-faint shrink-0" />{{ c.property }}</div>
              <div class="text-[12.5px] text-ink-muted mt-0.5 truncate">{{ c.units }}</div>
            </div>
            <StatusBadge :state="c.state" />
          </div>
          <div class="mt-4 flex items-center gap-2 text-[12.5px] text-ink-soft">
            <CalendarRange class="w-4 h-4 text-ink-faint" />
            <span class="num">{{ fmtDate(c.start_date) }}</span><span class="text-ink-faint">—</span><span class="num">{{ fmtDate(c.end_date) }}</span>
          </div>
          <div class="mt-4">
            <div class="flex items-baseline justify-between gap-2 mb-1.5">
              <span class="kpi text-[18px] text-ink num">{{ money(c.total_value) }}</span>
              <span class="text-[11.5px] text-ink-muted">{{ t('contracts.paidShare') }} <span class="num font-semibold text-ink-soft">{{ paidPct(c).toFixed(0) }}%</span></span>
            </div>
            <div class="h-1.5 rounded-full bg-surface overflow-hidden">
              <div class="h-full rounded-full bg-gradient-to-r from-collected/60 to-collected" :style="{ width: `${paidPct(c)}%` }" />
            </div>
            <div class="mt-3 flex items-center justify-between text-[12px]">
              <span class="text-ink-muted">{{ t('fin.paid') }}: <span class="num font-semibold text-ink-soft">{{ c.balance ? money(c.balance.collected) : '—' }}</span></span>
              <span v-if="c.balance && toNum(c.balance.overdue)" class="inline-flex items-center gap-1 font-semibold text-bad-text">
                <AlertTriangle class="w-3.5 h-3.5" /><span class="num">{{ money(c.balance.overdue) }}</span>
              </span>
            </div>
          </div>
        </RouterLink>
      </div>
      <div v-else class="card"><EmptyState :title="t('contracts.empty')" :icon="FileText">
        <RouterLink :to="`/contracts/new?tenant=${d.tenant.id}`" class="btn-primary"><FilePlus2 class="w-4 h-4" />{{ t('contracts.add') }}</RouterLink>
      </EmptyState></div>
    </section>

    <!-- ── Payments + attachments ── -->
    <div class="grid grid-cols-1 xl:grid-cols-3 gap-5">
      <Panel :title="t('tenants.payments')" :icon="Receipt" flush class="xl:col-span-2">
        <div class="table-wrap">
          <table class="table">
            <thead><tr><th>{{ t('payments.receiptNo') }}</th><th>{{ t('payments.receivedDate') }}</th><th>{{ t('payments.method') }}</th><th>{{ t('payments.allocation') }}</th><th class="num">{{ t('common.amount') }}</th></tr></thead>
            <tbody>
              <tr v-for="p in d.payments" :key="p.id" class="clickable" @click="$router.push(`/payments/${p.id}/receipt`)">
                <td><span class="kbd">{{ p.receipt_number }}</span></td>
                <td class="num text-ink-soft">{{ fmtDate(p.received_date) }}</td>
                <td class="text-ink-soft">{{ t(`kind.method.${p.method}`) }}</td>
                <td>
                  <div class="flex flex-wrap gap-1.5">
                    <span v-for="a in p.allocations" :key="a.id" class="inline-flex items-center gap-1.5 h-6 px-2 rounded-md bg-surface-sunken border border-surface-line text-[11.5px] text-ink-soft">
                      <span class="num">{{ fmtDate(a.due_date) }}</span><span class="text-ink-faint">·</span>{{ a.units }}<span class="text-ink-faint">·</span><span class="num font-semibold text-ink">{{ money(a.amount) }}</span>
                    </span>
                  </div>
                </td>
                <td class="num kpi text-[14px] text-good-text">+{{ money(p.amount) }}</td>
              </tr>
            </tbody>
          </table>
          <EmptyState v-if="!d.payments.length" :title="t('common.noData')" :icon="Receipt" class="!py-8" />
        </div>
      </Panel>

      <Panel :title="t('common.attachments')" :icon="Paperclip">
        <template #actions><button class="btn-secondary btn-sm" @click="docOpen = true"><Upload class="w-3.5 h-3.5" />{{ t('tenants.addAttachment') }}</button></template>
        <div v-if="d.documents.length" class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-1 gap-2.5">
          <div v-for="doc in d.documents" :key="doc.id" class="group flex items-center gap-3 p-3 rounded-xl border border-surface-line hover:border-brand-200 hover:bg-brand-50/30 transition">
            <span class="w-10 h-10 rounded-xl bg-brand-50 text-brand-600 ring-1 ring-inset ring-brand-100 flex items-center justify-center shrink-0">
              <component :is="docIcon(doc.file)" class="w-[18px] h-[18px]" />
            </span>
            <a :href="mediaUrl(doc.file) || ''" target="_blank" rel="noopener" class="min-w-0 flex-1">
              <span class="block text-[13px] font-semibold text-ink truncate group-hover:text-brand-700">{{ doc.title }}</span>
              <span class="block text-[11px] text-ink-faint uppercase num">{{ ext(doc.file) || '—' }}</span>
            </a>
            <button class="w-8 h-8 rounded-lg flex items-center justify-center text-ink-faint hover:bg-bad-bg hover:text-bad-text transition"
              :aria-label="t('common.delete')" @click="removeDoc(doc.id)"><X class="w-4 h-4" /></button>
          </div>
        </div>
        <button v-else class="w-full rounded-xl border-2 border-dashed border-surface-line py-8 flex flex-col items-center gap-2 text-ink-muted hover:border-brand-200 hover:text-brand-600 transition" @click="docOpen = true">
          <Upload class="w-5 h-5" /><span class="text-[13px] font-medium">{{ t('tenants.addAttachment') }}</span>
        </button>
        <div v-if="d.tenant.notes" class="mt-5 well p-4 text-[13px]">
          <div class="eyebrow mb-1.5 flex items-center gap-1.5"><StickyNote class="w-3.5 h-3.5" />{{ t('common.notes') }}</div>
          <p class="whitespace-pre-line text-ink-soft leading-6">{{ d.tenant.notes }}</p>
        </div>
      </Panel>
    </div>

    <Modal :open="docOpen" :title="t('tenants.addAttachment')" size="sm" @close="docOpen = false">
      <div class="space-y-4">
        <div><label class="label">{{ t('common.title') }}</label><input v-model="docTitle" class="input" /></div>
        <div>
          <label class="label">{{ t('common.file') }}</label>
          <label class="flex flex-col items-center gap-2 rounded-xl border-2 border-dashed border-surface-line py-6 px-4 text-center cursor-pointer hover:border-brand-300 hover:bg-brand-50/30 transition">
            <Upload class="w-5 h-5 text-brand-500" />
            <span class="text-[13px] font-medium text-ink-soft truncate max-w-full">{{ docFile?.name || t('common.upload') }}</span>
            <input type="file" class="sr-only" @change="docFile = ($event.target as HTMLInputElement).files?.[0] || null" />
          </label>
        </div>
      </div>
      <template #footer>
        <button class="btn-secondary" @click="docOpen = false">{{ t('common.cancel') }}</button>
        <button class="btn-primary" :disabled="!docFile" @click="addDoc">{{ t('common.save') }}</button>
      </template>
    </Modal>
  </div>
</template>
