<script setup lang="ts">
import {
  Wand2, CheckCircle2, AlertTriangle, UserRound, Check, Paperclip, History, ReceiptText, ListChecks, Loader2,
} from 'lucide-vue-next'
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { api, upload } from '@/api'
import PageHeader from '@/components/PageHeader.vue'
import Panel from '@/components/Panel.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import EmptyState from '@/components/EmptyState.vue'
import { cents, currency, fromCents, initials, money, tint, todayIso, toNum } from '@/utils/format'
import { toast, toastError } from '@/composables/ui'

/* eslint-disable @typescript-eslint/no-explicit-any */
const { t } = useI18n()
const route = useRoute()
const router = useRouter()

const tenants = ref<any[]>([])
const contracts = ref<any[]>([])
const open = ref<any[]>([])
const loadingOpen = ref(false)
const alloc = ref<Record<number, string>>({})
const file = ref<File | null>(null)
const busy = ref(false)
const form = reactive({
  tenant: (route.query.tenant ? Number(route.query.tenant) : '') as number | '',
  contract: (route.query.contract ? Number(route.query.contract) : '') as number | '',
  amount: '', received_date: todayIso(), method: 'bank_transfer', reference: '', notes: '', is_historical: false,
})

onMounted(async () => {
  tenants.value = (await api.get('/tenants/')).data
  if (form.tenant) await loadOpen(true)
})

async function loadOpen(initial = false) {
  alloc.value = {}
  open.value = []
  if (!form.tenant) return
  loadingOpen.value = true
  try {
    const [o, c] = await Promise.all([
      api.get('/payments/open-installments/', { params: { tenant: form.tenant, contract: form.contract || undefined } }),
      api.get('/contracts/', { params: { tenant: form.tenant } }),
    ])
    open.value = o.data
    contracts.value = c.data.filter((x: any) => x.status !== 'draft')
    if (initial && route.query.installment) {
      const inst = open.value.find((i) => i.id === Number(route.query.installment))
      if (inst) {
        form.amount = String(inst.remaining)
        alloc.value = { [inst.id]: String(inst.remaining) }
      }
    }
  } catch (e) { toastError(e) } finally { loadingOpen.value = false }
}
watch(() => form.tenant, () => { form.contract = ''; loadOpen() })
watch(() => form.contract, () => loadOpen())

/** Oldest-due first, exact in cents. */
function autoAllocate() {
  let left = cents(form.amount)
  const out: Record<number, string> = {}
  for (const i of open.value) {
    if (left <= 0) break
    const part = Math.min(left, cents(i.remaining))
    out[i.id] = fromCents(part)
    left -= part
  }
  alloc.value = out
}
function payFull(i: any) {
  alloc.value[i.id] = String(i.remaining)
  form.amount = fromCents(allocatedCents.value)
}
/** Card toggle: select = pay this installment in full; deselect = drop it (keeping the total balanced if it was). */
function toggle(i: any) {
  if (cents(alloc.value[i.id]) > 0) {
    const wasBalanced = diff.value === 0
    const next = { ...alloc.value }
    delete next[i.id]
    alloc.value = next
    if (wasBalanced) form.amount = allocatedCents.value ? fromCents(allocatedCents.value) : ''
  } else {
    payFull(i)
  }
}

const allocatedCents = computed(() => Object.values(alloc.value).reduce((s, v) => s + cents(v), 0))
const diff = computed(() => cents(form.amount) - allocatedCents.value)
const openTotal = computed(() => open.value.reduce((s, i) => s + cents(i.remaining), 0))
const overLimit = computed(() => open.value.some((i) => cents(alloc.value[i.id]) > cents(i.remaining)))
const valid = computed(() => form.tenant && cents(form.amount) > 0 && diff.value === 0 && !overLimit.value)
const tenant = computed(() => tenants.value.find((x) => x.id === form.tenant))
const selectedCount = computed(() => Object.values(alloc.value).filter((v) => cents(v) > 0).length)
/** Money text input: Arabic-Indic digits → Latin, keep digits and a single dot with at most 2 decimals. */
function normNum(v: string | undefined): string {
  const s = String(v ?? '')
    .replace(/[٠-٩]/g, (c) => String(c.charCodeAt(0) - 0x0660))
    .replace(/[۰-۹]/g, (c) => String(c.charCodeAt(0) - 0x06F0))
    .replace(/٫/g, '.') // Arabic decimal separator; thousands commas are dropped below
    .replace(/[^\d.]/g, '')
  const [i, ...rest] = s.split('.')
  return rest.length ? `${i}.${rest.join('').slice(0, 2)}` : i
}
const day = (iso: string) => iso.slice(8, 10)
const mon = (iso: string) => t(`months.${Number(iso.slice(5, 7))}`)
const paidShare = (i: any) => (toNum(i.amount) ? Math.min(100, (toNum(i.paid) / toNum(i.amount)) * 100) : 0)

async function submit() {
  busy.value = true
  try {
    const allocations = Object.entries(alloc.value)
      .filter(([, v]) => cents(v) > 0)
      .map(([k, v]) => ({ installment: Number(k), amount: v }))
    const { data } = await api.post('/payments/', { ...form, contract: form.contract || null, allocations })
    if (file.value) await upload(`/payments/${data.id}/upload/`, file.value)
    toast(t('payments.saved'))
    router.push(`/payments/${data.id}/receipt`)
  } catch (e) { toastError(e) } finally { busy.value = false }
}
</script>

<template>
  <form @submit.prevent="submit">
    <PageHeader :title="t('payments.title')" :subtitle="t('collections.subtitle')" back="/collections">
      <button class="btn-success" :disabled="busy || !valid">
        <Loader2 v-if="busy" class="w-4 h-4 animate-spin" /><CheckCircle2 v-else class="w-4 h-4" />{{ t('common.save') }}
      </button>
    </PageHeader>

    <div class="grid grid-cols-1 xl:grid-cols-5 gap-5 items-start">
      <!-- Payment details -->
      <Panel class="xl:col-span-2" :title="t('common.details')" :icon="ReceiptText">
        <div class="space-y-4">
          <div>
            <label class="label">{{ t('common.tenant') }} *</label>
            <select v-model="form.tenant" class="input" required>
              <option value="" disabled>{{ t('common.select') }}</option>
              <option v-for="tn in tenants" :key="tn.id" :value="tn.id">{{ tn.name }}</option>
            </select>
          </div>

          <div v-if="tenant" class="well flex items-center gap-3 p-3">
            <span class="avatar w-10 h-10 text-[14px]" :class="tint(tenant.id)">{{ initials(tenant.name) }}</span>
            <div class="min-w-0 flex-1">
              <div class="font-semibold text-[13.5px] text-ink truncate">{{ tenant.name }}</div>
              <div v-if="tenant.phone" class="text-[12px] text-ink-muted"><span class="num">{{ tenant.phone }}</span></div>
            </div>
            <div class="text-end">
              <div class="text-[11px] text-ink-muted font-medium">{{ t('fin.remaining') }}</div>
              <div class="kpi text-[15px] text-ink num">{{ money(fromCents(openTotal)) }}</div>
            </div>
          </div>

          <div v-if="contracts.length > 1">
            <label class="label">{{ t('payments.contractFilter') }}</label>
            <select v-model="form.contract" class="input">
              <option value="">{{ t('common.all') }}</option>
              <option v-for="c in contracts" :key="c.id" :value="c.id">{{ c.contract_number }} — {{ c.unit_names }}</option>
            </select>
          </div>

          <div>
            <label class="label">{{ t('payments.amount') }} *</label>
            <div class="relative">
              <input v-model="form.amount" type="text" inputmode="decimal" autocomplete="off" dir="ltr" @input="form.amount = normNum(form.amount)"
                class="input h-14 text-[22px] font-display font-semibold tracking-tight pr-16 text-left" required />
              <span class="absolute top-1/2 -translate-y-1/2 right-4 text-[13px] font-semibold text-ink-faint pointer-events-none">{{ currency() }}</span>
            </div>
          </div>

          <div class="grid grid-cols-2 gap-4">
            <div>
              <label class="label">{{ t('payments.receivedDate') }} *</label>
              <input v-model="form.received_date" type="date" class="input" :max="todayIso()" required />
            </div>
            <div>
              <label class="label">{{ t('payments.method') }}</label>
              <select v-model="form.method" class="input">
                <option v-for="m in ['bank_transfer', 'cash', 'cheque', 'pos', 'other']" :key="m" :value="m">{{ t(`kind.method.${m}`) }}</option>
              </select>
            </div>
          </div>
          <div>
            <label class="label">{{ t('payments.reference') }}</label>
            <input v-model="form.reference" class="input" dir="ltr" />
          </div>
          <div>
            <label class="label">{{ t('payments.file') }}</label>
            <label class="flex items-center gap-3 rounded-xl border border-dashed border-surface-strong bg-surface-sunken px-3.5 py-3 cursor-pointer hover:border-brand-300 hover:bg-brand-50/40 transition">
              <span class="w-9 h-9 rounded-lg bg-white border border-surface-line flex items-center justify-center text-ink-soft"><Paperclip class="w-4 h-4" /></span>
              <span class="text-[13px] truncate" :class="file ? 'text-ink font-medium' : 'text-ink-muted'">{{ file ? file.name : t('common.upload') }}</span>
              <input type="file" accept="image/*,application/pdf" class="sr-only" @change="file = ($event.target as HTMLInputElement).files?.[0] || null" />
            </label>
          </div>
          <div>
            <label class="label">{{ t('payments.notes') }}</label>
            <textarea v-model="form.notes" class="input" rows="2" />
          </div>
          <label class="flex items-start gap-3 rounded-xl border p-3.5 cursor-pointer transition"
            :class="form.is_historical ? 'border-brand-300 bg-brand-50/50' : 'border-surface-line hover:bg-surface-sunken'">
            <input v-model="form.is_historical" type="checkbox" class="mt-1" />
            <span class="text-[13px]">
              <span class="font-semibold text-ink flex items-center gap-1.5"><History class="w-4 h-4 text-ink-muted" />{{ t('payments.historical') }}</span>
              <span class="block text-[12px] text-ink-muted mt-0.5 leading-5">{{ t('payments.historicalHint') }}</span>
            </span>
          </label>
        </div>
      </Panel>

      <!-- Allocation -->
      <div class="xl:col-span-3 space-y-4">
        <Panel :title="t('payments.allocation')" :icon="ListChecks" flush>
          <template #actions>
            <button type="button" class="btn-secondary btn-sm" :disabled="!form.amount || !open.length" @click="autoAllocate"><Wand2 class="w-4 h-4" />{{ t('payments.auto') }}</button>
          </template>

          <EmptyState v-if="!form.tenant" :title="`${t('common.select')} ${t('common.tenant')}`" :icon="UserRound" />
          <div v-else-if="loadingOpen" class="p-4 space-y-3"><div v-for="i in 3" :key="i" class="skeleton h-[76px] rounded-2xl" /></div>
          <EmptyState v-else-if="!open.length" :title="t('payments.noOpen')" :icon="CheckCircle2" />
          <ul v-else class="p-4 space-y-2.5">
            <li v-for="i in open" :key="i.id"
              class="rounded-2xl border transition-all"
              :class="cents(alloc[i.id]) > cents(i.remaining) ? 'border-bad-line bg-bad-bg/40'
                : cents(alloc[i.id]) > 0 ? 'border-brand-300 bg-brand-50/50 shadow-[0_0_0_3px_rgba(91,87,224,.08)]'
                  : 'border-surface-line hover:border-surface-strong bg-white'">
              <div class="flex flex-wrap sm:flex-nowrap items-center gap-3 p-3">
                <button type="button" class="flex items-center gap-3 basis-full sm:basis-auto flex-1 min-w-0 text-start" :aria-pressed="cents(alloc[i.id]) > 0" @click="toggle(i)">
                  <span class="w-5 h-5 rounded-md border-2 flex items-center justify-center shrink-0 transition"
                    :class="cents(alloc[i.id]) > 0 ? 'bg-brand-600 border-brand-600 text-white' : 'border-surface-strong bg-white'">
                    <Check v-if="cents(alloc[i.id]) > 0" class="w-3.5 h-3.5" :stroke-width="3" />
                  </span>
                  <span class="w-11 shrink-0 rounded-xl text-center py-1 ring-1 ring-inset"
                    :class="i.state === 'overdue' ? 'bg-bad-bg text-bad-text ring-bad-line/70' : 'bg-brand-50 text-brand-700 ring-brand-100'">
                    <span class="block kpi text-[15px] leading-5 num">{{ day(i.due_date) }}</span>
                    <span class="block text-[10px] font-semibold leading-4">{{ mon(i.due_date) }}</span>
                  </span>
                  <span class="min-w-0 flex-1">
                    <span class="flex items-center gap-2 flex-wrap">
                      <span class="font-semibold text-[13.5px] text-ink truncate">{{ i.units }}</span>
                      <StatusBadge :state="i.state" />
                    </span>
                    <span class="block text-[11.5px] text-ink-faint mt-0.5"><span class="num">{{ i.contract_number }}</span> · <span class="num">{{ i.due_date.slice(0, 4) }}</span></span>
                    <span v-if="toNum(i.paid) > 0" class="mt-1.5 flex items-center gap-2">
                      <span class="w-24 h-1 rounded-full bg-surface overflow-hidden"><span class="block h-full bg-series-collected rounded-full" :style="{ width: `${paidShare(i)}%` }" /></span>
                      <span class="text-[11px] text-ink-muted"><span class="num">{{ money(i.paid) }}</span> / <span class="num">{{ money(i.amount) }}</span></span>
                    </span>
                  </span>
                </button>
                <div class="flex items-center gap-3 ms-auto">
                  <div class="text-end">
                    <div class="text-[11px] text-ink-muted font-medium">{{ t('fin.remaining') }}</div>
                    <button type="button" class="kpi text-[15px] num hover:text-brand-600 transition-colors" :class="i.state === 'overdue' ? 'text-bad-text' : 'text-ink'"
                      :title="t('payments.payFull')" @click="payFull(i)">{{ money(i.remaining) }}</button>
                  </div>
                  <input v-model="alloc[i.id]" type="text" inputmode="decimal" autocomplete="off" dir="ltr" placeholder="0" @input="alloc[i.id] = normNum(alloc[i.id])"
                    class="input input-sm w-32 text-end font-semibold"
                    :class="cents(alloc[i.id]) > cents(i.remaining) ? '!border-bad !ring-bad/20' : ''" :aria-label="t('common.amount')" />
                </div>
              </div>
            </li>
          </ul>
        </Panel>

        <!-- Sticky balance summary -->
        <div v-if="form.tenant && open.length" class="sticky bottom-4 z-10">
          <div class="card shadow-pop p-4 flex flex-wrap items-center gap-x-6 gap-y-3">
            <div>
              <div class="eyebrow">{{ t('payments.amount') }}</div>
              <div class="kpi text-[18px] text-ink num">{{ money(fromCents(cents(form.amount))) }}</div>
            </div>
            <div>
              <div class="eyebrow">{{ t('payments.allocated') }} <span class="num">({{ selectedCount }})</span></div>
              <div class="kpi text-[18px] text-brand-700 num">{{ money(fromCents(allocatedCents)) }}</div>
            </div>
            <div>
              <div class="eyebrow">{{ t('payments.unallocated') }}</div>
              <div class="kpi text-[18px] num" :class="diff !== 0 ? 'text-bad-text' : 'text-good-text'">{{ money(fromCents(diff)) }}</div>
            </div>
            <div class="flex-1" />
            <span v-if="overLimit" class="chip bg-bad-bg text-bad-text ring-bad-line/70"><AlertTriangle class="w-3.5 h-3.5" />{{ t('fin.remaining') }}</span>
            <span v-else-if="diff !== 0" class="chip bg-bad-bg text-bad-text ring-bad-line/70"><AlertTriangle class="w-3.5 h-3.5" />{{ t('payments.unallocated') }}</span>
            <span v-else-if="cents(form.amount) > 0" class="chip bg-good-bg text-good-text ring-good-line/70"><CheckCircle2 class="w-3.5 h-3.5" />{{ money(form.amount) }} {{ currency() }}</span>
            <button class="btn-success" :disabled="busy || !valid">
              <Loader2 v-if="busy" class="w-4 h-4 animate-spin" /><CheckCircle2 v-else class="w-4 h-4" />{{ t('common.save') }}
            </button>
          </div>
        </div>
      </div>
    </div>
  </form>
</template>
