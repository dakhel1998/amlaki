<script setup lang="ts">
import {
  Plus, Trash2, RefreshCw, AlertTriangle, Info, CheckCircle2, UserPlus, Check, Lock, Upload, Building2, CalendarRange,
  ListOrdered, Save, Loader2, Layers,
} from 'lucide-vue-next'
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { api, fieldErrors, upload } from '@/api'
import PageHeader from '@/components/PageHeader.vue'
import { store } from '@/store'
import { cents, fmtDate, fromCents, isoDate, money } from '@/utils/format'
import { toast, toastError } from '@/composables/ui'

/* eslint-disable @typescript-eslint/no-explicit-any */
interface Row { due_date: string; amount: string; period_start?: string | null; period_end?: string | null }

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const id = computed(() => route.params.id as string | undefined)

const form = reactive({
  tenant: '' as number | '', property: '' as number | '', contract_number: '', ejar_number: '',
  start_date: '', end_date: '', annual_rent: '', total_value: '', payment_frequency: 'annual',
  first_payment_date: '', notes: '', renewed_from: null as number | null,
})
const unitIds = ref<number[]>([])
const rows = ref<Row[]>([])
const tenants = ref<any[]>([])
const units = ref<any[]>([])
const conflicts = ref<any[]>([])
const file = ref<File | null>(null)
const errors = ref<Record<string, string>>({})
const busy = ref(false)
const status = ref('draft')
const locked = ref(false)
const months = ref<number | null>(null)
const computedTotal = ref<string>('')
const totalTouched = ref(false)
const scheduleTouched = ref(false)
const ready = ref(false)

function addDays(iso: string, n: number) {
  const d = new Date(`${iso}T00:00:00`)
  d.setDate(d.getDate() + n)
  return isoDate(d)
}
function addYears(iso: string, n: number) {
  const d = new Date(`${iso}T00:00:00`)
  d.setFullYear(d.getFullYear() + n)
  return isoDate(d)
}

async function loadUnits() {
  if (!form.property) { units.value = []; return }
  units.value = (await api.get('/units/', { params: { property: form.property } })).data
}

onMounted(async () => {
  tenants.value = (await api.get('/tenants/')).data
  const q = route.query
  if (id.value) {
    const { data } = await api.get(`/contracts/${id.value}/`)
    Object.assign(form, {
      tenant: data.tenant, property: data.property, contract_number: data.contract_number, ejar_number: data.ejar_number,
      start_date: data.start_date, end_date: data.end_date, annual_rent: data.annual_rent, total_value: data.total_value,
      payment_frequency: data.payment_frequency, first_payment_date: data.first_payment_date, notes: data.notes,
      renewed_from: data.renewed_from,
    })
    unitIds.value = data.unit_ids
    rows.value = data.installments.map((i: any) => ({ due_date: i.due_date, amount: i.amount, period_start: i.period_start, period_end: i.period_end }))
    status.value = data.status
    locked.value = data.has_payments
    totalTouched.value = true
    scheduleTouched.value = true
  } else if (q.renew) {
    const { data } = await api.get(`/contracts/${q.renew}/`)
    const start = addDays(data.end_date, 1)
    Object.assign(form, {
      tenant: data.tenant, property: data.property, annual_rent: data.annual_rent,
      payment_frequency: data.payment_frequency, start_date: start, end_date: addDays(addYears(start, 1), -1),
      first_payment_date: start, renewed_from: data.id, ejar_number: '',
    })
    unitIds.value = data.unit_ids
  } else {
    if (q.tenant) form.tenant = Number(q.tenant)
    if (q.property) form.property = Number(q.property)
    if (q.unit) unitIds.value = [Number(q.unit)]
  }
  await loadUnits()
  ready.value = true
  if (!id.value) await preview()
})

watch(() => form.property, async (p, old) => {
  if (!ready.value || p === old) return
  unitIds.value = []
  await loadUnits()
})
watch(() => form.start_date, (v, old) => {
  if (!ready.value || !v) return
  if (!form.first_payment_date || form.first_payment_date === old) form.first_payment_date = v
  if (!form.end_date) form.end_date = addDays(addYears(v, 1), -1)
})

let timer: ReturnType<typeof setTimeout> | undefined
watch(
  () => [form.start_date, form.end_date, form.annual_rent, form.payment_frequency, form.first_payment_date, form.total_value],
  () => {
    if (!ready.value || locked.value) return
    clearTimeout(timer)
    timer = setTimeout(() => preview(), 350)
  },
)
watch(() => [unitIds.value.slice(), form.start_date, form.end_date], checkAvailability, { deep: true })

async function preview(force = false) {
  if (!form.start_date || !form.end_date || form.annual_rent === '' || form.end_date < form.start_date) return
  try {
    const { data } = await api.post('/contracts/preview-schedule/', {
      start_date: form.start_date, end_date: form.end_date, annual_rent: form.annual_rent,
      payment_frequency: form.payment_frequency, first_payment_date: form.first_payment_date || form.start_date,
      total_value: totalTouched.value ? form.total_value : '',
    })
    months.value = data.months
    computedTotal.value = data.default_total_value
    if (!totalTouched.value) form.total_value = data.default_total_value
    if (force || !scheduleTouched.value) {
      rows.value = data.installments.map((r: any) => ({ ...r, amount: String(r.amount) }))
      scheduleTouched.value = false
    }
  } catch { /* incomplete input */ }
}

async function checkAvailability() {
  if (!unitIds.value.length || !form.start_date || !form.end_date) { conflicts.value = []; return }
  try {
    conflicts.value = (await api.post('/contracts/check-availability/', {
      unit_ids: unitIds.value, start_date: form.start_date, end_date: form.end_date, exclude: id.value || null,
    })).data
  } catch { conflicts.value = [] }
}

const sumCents = computed(() => rows.value.reduce((s, r) => s + cents(r.amount), 0))
const diffCents = computed(() => cents(form.total_value) - sumCents.value)

function toggleUnit(uid: number) {
  const i = unitIds.value.indexOf(uid)
  if (i >= 0) unitIds.value.splice(i, 1)
  else unitIds.value.push(uid)
}
function addRow() {
  const last = rows.value[rows.value.length - 1]
  rows.value.push({ due_date: last ? last.due_date : form.start_date, amount: diffCents.value > 0 ? fromCents(diffCents.value) : '0' })
  scheduleTouched.value = true
}
function removeRow(i: number) {
  rows.value.splice(i, 1)
  scheduleTouched.value = true
}

async function submit(activate: boolean) {
  busy.value = true
  errors.value = {}
  try {
    const payload: any = { ...form, unit_ids: unitIds.value, activate }
    if (!locked.value) payload.installments = rows.value
    const { data } = id.value
      ? await api.put(`/contracts/${id.value}/`, payload)
      : await api.post('/contracts/', payload)
    if (file.value) await upload(`/contracts/${data.id}/upload/`, file.value)
    toast(t('common.saved'))
    router.push(`/contracts/${data.id}`)
  } catch (e) {
    errors.value = fieldErrors(e)
    toastError(e)
  } finally { busy.value = false }
}

const groupedUnits = computed(() => {
  const g: Record<string, any[]> = {}
  for (const u of units.value) (g[u.floor_name] ||= []).push(u)
  return Object.entries(g)
})
const frequencies = ['monthly', 'quarterly', 'semiannual', 'annual', 'custom']
const selectedNames = computed(() => units.value.filter((u) => unitIds.value.includes(u.id)).map((u) => u.name))
const title = computed(() => (id.value ? t('contracts.edit') : route.query.renew ? t('contracts.renew') : t('contracts.add')))
</script>


<template>
  <form class="pb-4" @submit.prevent="submit(false)">
    <PageHeader :title="title" :subtitle="t('contracts.subtitle')" :back="id ? `/contracts/${id}` : '/contracts'" />

    <div v-if="locked" class="mb-5 flex items-start gap-3 rounded-2xl bg-warn-bg border border-warn-line text-warn-text px-4 py-3.5 text-[13px]">
      <span class="w-8 h-8 rounded-lg bg-white/70 flex items-center justify-center shrink-0"><Lock class="w-4 h-4" /></span>
      <span class="pt-1.5 font-medium">{{ t('contracts.locked') }}</span>
    </div>
    <div v-else-if="!id" class="mb-5 flex items-start gap-3 rounded-2xl bg-brand-50 border border-brand-100 text-brand-800 px-4 py-3.5 text-[13px]">
      <span class="w-8 h-8 rounded-lg bg-white/70 flex items-center justify-center shrink-0"><Info class="w-4 h-4" /></span>
      <span class="pt-1.5 leading-6">{{ t('contracts.legacyHint') }}</span>
    </div>

    <div class="grid grid-cols-1 xl:grid-cols-5 gap-5 items-start">
      <div class="xl:col-span-3 space-y-5">
        <!-- ── 1. Tenant & units ── -->
        <section class="card overflow-hidden">
          <header class="flex items-center gap-3 px-6 pt-5 pb-4 border-b border-surface-line/80">
            <span class="w-8 h-8 rounded-lg bg-gradient-to-br from-brand-400 to-brand-600 text-white shadow-brand flex items-center justify-center font-display font-semibold text-[13px]">1</span>
            <h2 class="card-title">{{ t('contracts.sectionParties') }}</h2>
          </header>
          <div class="p-6 space-y-6">
            <fieldset :disabled="locked" class="grid grid-cols-1 md:grid-cols-2 gap-5">
              <div>
                <label class="label">{{ t('common.tenant') }} <span class="text-bad">*</span></label>
                <div class="flex gap-2">
                  <select v-model="form.tenant" class="input" required>
                    <option value="" disabled>{{ t('common.select') }}</option>
                    <option v-for="tn in tenants" :key="tn.id" :value="tn.id">{{ tn.name }}</option>
                  </select>
                  <RouterLink :to="`/tenants/new?back=${encodeURIComponent('/contracts/new')}`" class="btn-secondary btn-icon shrink-0" :title="t('tenants.add')" :aria-label="t('tenants.add')"><UserPlus class="w-4 h-4" /></RouterLink>
                </div>
                <p v-if="errors.tenant" class="field-error">{{ errors.tenant }}</p>
              </div>
              <div>
                <label class="label">{{ t('common.property') }} <span class="text-bad">*</span></label>
                <div class="relative">
                  <Building2 class="w-4 h-4 text-ink-faint absolute top-1/2 -translate-y-1/2 start-3.5 pointer-events-none" />
                  <select v-model="form.property" class="input ps-10" required>
                    <option value="" disabled>{{ t('common.select') }}</option>
                    <option v-for="p in store.properties" :key="p.id" :value="p.id">{{ p.name }}</option>
                  </select>
                </div>
              </div>
            </fieldset>

            <div>
              <div class="flex items-center justify-between gap-3 mb-3">
                <label class="label !mb-0">{{ t('contracts.units') }} <span class="text-bad">*</span></label>
                <span v-if="unitIds.length" class="chip bg-brand-50 text-brand-700 ring-brand-200/70"><Check class="w-3.5 h-3.5" /><span class="num">{{ unitIds.length }}</span></span>
              </div>
              <div v-if="!form.property" class="rounded-xl border-2 border-dashed border-surface-line py-8 flex flex-col items-center gap-2 text-ink-muted">
                <Building2 class="w-5 h-5 text-ink-faint" /><span class="text-[13px]">{{ t('common.select') }} {{ t('common.property') }}</span>
              </div>
              <fieldset v-else :disabled="locked" class="space-y-4">
                <div v-for="[floor, list] in groupedUnits" :key="floor">
                  <div class="flex items-center gap-2 mb-2 text-[12px] font-semibold text-ink-muted"><Layers class="w-3.5 h-3.5" />{{ floor }}</div>
                  <div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-2">
                    <button
                      v-for="u in list" :key="u.id" type="button"
                      class="relative text-start rounded-xl border px-3 py-2.5 transition-all disabled:cursor-not-allowed"
                      :class="unitIds.includes(u.id)
                        ? 'border-brand-400 bg-brand-50 ring-4 ring-brand-100'
                        : u.occupancy === 'occupied' ? 'border-surface-line bg-surface-sunken' : 'border-surface-line bg-white hover:border-brand-300 hover:shadow-xs'"
                      @click="toggleUnit(u.id)"
                    >
                      <span class="flex items-center justify-between gap-2">
                        <span class="font-semibold text-[13px] truncate" :class="unitIds.includes(u.id) ? 'text-brand-800' : u.occupancy === 'occupied' ? 'text-ink-muted' : 'text-ink'">{{ u.name }}</span>
                        <span class="w-[18px] h-[18px] rounded-md flex items-center justify-center shrink-0 transition"
                          :class="unitIds.includes(u.id) ? 'bg-brand-600 text-white' : 'border border-surface-strong bg-white'">
                          <Check v-if="unitIds.includes(u.id)" class="w-3 h-3" :stroke-width="3" />
                        </span>
                      </span>
                      <span class="block text-[11px] mt-0.5" :class="u.occupancy === 'occupied' && !unitIds.includes(u.id) ? 'text-ink-faint' : 'text-good-text'">
                        {{ u.occupancy === 'occupied' && !unitIds.includes(u.id) ? t('state.occupied') : t('state.vacant') }}
                      </span>
                    </button>
                  </div>
                </div>
                <p v-if="errors.units" class="field-error">{{ errors.units }}</p>
              </fieldset>
              <div v-if="conflicts.length" class="mt-4 rounded-xl bg-bad-bg border border-bad-line text-bad-text p-4 text-[13px] space-y-1.5">
                <div class="font-semibold flex items-center gap-1.5"><AlertTriangle class="w-4 h-4" />{{ t('contracts.conflict') }}</div>
                <div v-for="c in conflicts" :key="`${c.unit_id}-${c.contract_number}`" class="flex flex-wrap items-center gap-x-2">
                  <span class="font-semibold">{{ c.unit }}</span> — {{ c.tenant }} <span class="kbd">{{ c.contract_number }}</span>
                  <span class="num">{{ fmtDate(c.start_date) }} → {{ fmtDate(c.end_date) }}</span>
                </div>
              </div>
            </div>
          </div>
        </section>

        <!-- ── 2. Term & value ── -->
        <section class="card overflow-hidden">
          <header class="flex items-center gap-3 px-6 pt-5 pb-4 border-b border-surface-line/80">
            <span class="w-8 h-8 rounded-lg bg-gradient-to-br from-brand-400 to-brand-600 text-white shadow-brand flex items-center justify-center font-display font-semibold text-[13px]">2</span>
            <h2 class="card-title flex-1">{{ t('contracts.sectionTerms') }}</h2>
            <span v-if="months" class="chip bg-surface text-ink-soft"><CalendarRange class="w-3.5 h-3.5" />{{ t('contracts.months') }}: <span class="num">{{ months }}</span></span>
          </header>
          <div class="p-6 space-y-5">
            <fieldset :disabled="locked" class="grid grid-cols-1 md:grid-cols-2 gap-5">
              <div>
                <label class="label">{{ t('contracts.number') }} <span class="text-bad">*</span></label>
                <input v-model="form.contract_number" class="input" dir="ltr" required />
                <p v-if="errors.contract_number" class="field-error">{{ errors.contract_number }}</p>
              </div>
              <div class="hidden md:block" />
              <div>
                <label class="label">{{ t('contracts.start') }} <span class="text-bad">*</span></label>
                <input v-model="form.start_date" type="date" class="input" required />
              </div>
              <div>
                <label class="label">{{ t('contracts.end') }} <span class="text-bad">*</span></label>
                <input v-model="form.end_date" type="date" class="input" required />
                <p v-if="errors.end_date" class="field-error">{{ errors.end_date }}</p>
              </div>
              <div>
                <label class="label">{{ t('contracts.annualRent') }} <span class="text-bad">*</span></label>
                <input v-model="form.annual_rent" type="number" min="0" step="0.01" class="input num text-start" required />
              </div>
              <div>
                <label class="label">{{ t('contracts.totalValue') }} <span class="text-bad">*</span></label>
                <input v-model="form.total_value" type="number" min="0" step="0.01" class="input num text-start font-semibold" required @input="totalTouched = true" />
                <p v-if="computedTotal && computedTotal !== form.total_value" class="hint">
                  {{ t('contracts.computedTotal') }}: <button type="button" class="link num" @click="form.total_value = computedTotal; totalTouched = false">{{ money(computedTotal) }}</button>
                </p>
              </div>
              <div class="md:col-span-2">
                <label class="label">{{ t('contracts.frequency') }}</label>
                <div class="tabs w-full sm:w-auto">
                  <button v-for="f in frequencies" :key="f" type="button" class="tab flex-1 sm:flex-none justify-center"
                    :class="form.payment_frequency === f ? 'tab-active' : ''" @click="form.payment_frequency = f">
                    {{ t(`kind.frequency.${f}`) }}
                  </button>
                </div>
              </div>
              <div>
                <label class="label">{{ t('contracts.firstPayment') }}</label>
                <input v-model="form.first_payment_date" type="date" class="input" />
              </div>
            </fieldset>

            <div class="grid grid-cols-1 md:grid-cols-2 gap-5 pt-5 border-t border-surface-line/80">
              <div>
                <label class="label">{{ t('contracts.ejar') }} <span class="text-ink-faint font-medium">({{ t('common.optional') }})</span></label>
                <input v-model="form.ejar_number" class="input" dir="ltr" />
              </div>
              <div>
                <label class="label">{{ t('contracts.file') }}</label>
                <label class="flex items-center gap-3 h-10 px-3.5 rounded-xl border border-dashed border-surface-strong bg-surface-sunken cursor-pointer hover:border-brand-300 hover:bg-brand-50/40 transition">
                  <Upload class="w-4 h-4 text-brand-500 shrink-0" />
                  <span class="text-[13px] truncate" :class="file ? 'text-ink font-medium' : 'text-ink-muted'">{{ file?.name || t('contracts.uploadFile') }}</span>
                  <input type="file" accept="image/*,application/pdf" class="sr-only" @change="file = ($event.target as HTMLInputElement).files?.[0] || null" />
                </label>
              </div>
              <div class="md:col-span-2">
                <label class="label">{{ t('contracts.notes') }}</label>
                <textarea v-model="form.notes" class="input" rows="2" />
              </div>
            </div>
          </div>
        </section>
      </div>

      <!-- ── 3. Schedule ── -->
      <section class="xl:col-span-2 card overflow-hidden xl:sticky xl:top-20">
        <header class="flex items-center gap-3 px-6 pt-5 pb-4 border-b border-surface-line/80">
          <span class="w-8 h-8 rounded-lg bg-gradient-to-br from-brand-400 to-brand-600 text-white shadow-brand flex items-center justify-center font-display font-semibold text-[13px]">3</span>
          <h2 class="card-title flex-1">{{ t('contracts.schedule') }}</h2>
          <button v-if="!locked" type="button" class="btn-ghost btn-sm" @click="preview(true)"><RefreshCw class="w-3.5 h-3.5" />{{ t('contracts.generate') }}</button>
        </header>
        <p class="px-6 pt-3.5 text-[12px] text-ink-muted leading-5">{{ t('contracts.scheduleHint') }}</p>
        <div v-if="rows.length" class="px-4 py-3 space-y-2 max-h-[52vh] overflow-y-auto">
          <div v-for="(r, i) in rows" :key="i" class="flex items-center gap-2 p-2 rounded-xl border border-surface-line bg-surface-sunken/60 hover:border-surface-strong transition">
            <span class="w-7 h-7 rounded-lg bg-white ring-1 ring-inset ring-surface-line text-[12px] font-semibold text-ink-muted flex items-center justify-center shrink-0 num">{{ i + 1 }}</span>
            <input v-model="r.due_date" type="date" class="input input-sm flex-1 min-w-0" :disabled="locked" :aria-label="t('collections.due')" @input="scheduleTouched = true" />
            <input v-model="r.amount" type="number" step="0.01" min="0" class="input input-sm w-28 sm:w-32 num text-end font-semibold" :disabled="locked" :aria-label="t('common.amount')" @input="scheduleTouched = true" />
            <button v-if="!locked" type="button" class="w-8 h-8 rounded-lg flex items-center justify-center text-ink-faint hover:bg-bad-bg hover:text-bad-text transition shrink-0"
              :aria-label="t('common.delete')" @click="removeRow(i)"><Trash2 class="w-4 h-4" /></button>
          </div>
        </div>
        <div v-else class="mx-6 my-4 rounded-xl border-2 border-dashed border-surface-line py-8 flex flex-col items-center gap-2 text-ink-muted">
          <ListOrdered class="w-5 h-5 text-ink-faint" /><span class="text-[13px]">{{ t('common.noData') }}</span>
        </div>
        <div class="px-6 pb-4">
          <button v-if="!locked" type="button" class="btn-secondary btn-sm w-full border-dashed" @click="addRow"><Plus class="w-4 h-4" />{{ t('contracts.addRow') }}</button>
        </div>
        <div class="px-6 py-4 border-t border-surface-line bg-surface-sunken space-y-2.5">
          <div class="flex items-center justify-between text-[13px]">
            <span class="text-ink-muted font-medium">{{ t('contracts.scheduleTotal') }}</span>
            <span class="kpi text-[17px] text-ink num">{{ money(fromCents(sumCents)) }}</span>
          </div>
          <div class="flex items-center justify-between text-[13px]">
            <span class="text-ink-muted font-medium">{{ t('contracts.totalValue') }}</span>
            <span class="num font-semibold text-ink-soft">{{ money(form.total_value) }}</span>
          </div>
          <div v-if="diffCents !== 0" class="flex items-center justify-between rounded-xl bg-bad-bg border border-bad-line px-3 py-2 text-bad-text text-[12.5px] font-semibold">
            <span class="flex items-center gap-1.5"><AlertTriangle class="w-4 h-4" />{{ t('contracts.difference') }}</span>
            <span class="num">{{ money(fromCents(diffCents)) }}</span>
          </div>
          <div v-else-if="rows.length" class="flex items-center gap-1.5 rounded-xl bg-good-bg border border-good-line px-3 py-2 text-good-text text-[12.5px] font-semibold">
            <CheckCircle2 class="w-4 h-4" />{{ t('contracts.scheduleTotal') }} = {{ t('contracts.totalValue') }}
          </div>
          <p v-if="errors.installments" class="field-error">{{ errors.installments }}</p>
        </div>
      </section>
    </div>

    <!-- ── Sticky action bar ── -->
    <div class="sticky bottom-4 z-10 mt-6">
      <div class="card shadow-pop px-4 sm:px-5 py-3 flex flex-wrap items-center gap-3 bg-white/95 backdrop-blur">
        <div class="flex-1 min-w-0 flex flex-wrap items-center gap-x-4 gap-y-1 text-[12.5px] text-ink-muted">
          <span v-if="selectedNames.length" class="flex items-center gap-1.5 min-w-0"><Building2 class="w-4 h-4 text-ink-faint shrink-0" /><span class="truncate font-semibold text-ink-soft">{{ selectedNames.join('، ') }}</span></span>
          <span class="flex items-center gap-1.5"><ListOrdered class="w-4 h-4 text-ink-faint" /><span class="num font-semibold text-ink-soft">{{ rows.length }}</span> · <span class="num font-semibold text-ink-soft">{{ money(fromCents(sumCents)) }}</span></span>
          <span v-if="conflicts.length" class="chip bg-bad-bg text-bad-text ring-bad-line/70"><AlertTriangle class="w-3.5 h-3.5" />{{ t('contracts.conflict') }}</span>
        </div>
        <div class="flex items-center gap-2">
          <RouterLink :to="id ? `/contracts/${id}` : '/contracts'" class="btn-ghost">{{ t('common.cancel') }}</RouterLink>
          <button v-if="status === 'draft'" type="submit" class="btn-secondary" :disabled="busy">
            <Save class="w-4 h-4" />{{ t('contracts.saveDraft') }}
          </button>
          <button v-if="status === 'draft'" type="button" class="btn-primary" :disabled="busy || !rows.length || diffCents !== 0 || conflicts.length > 0" @click="submit(true)">
            <Loader2 v-if="busy" class="w-4 h-4 animate-spin" /><CheckCircle2 v-else class="w-4 h-4" />{{ t('contracts.saveActivate') }}
          </button>
          <button v-else type="submit" class="btn-primary" :disabled="busy || (!locked && diffCents !== 0)">
            <Loader2 v-if="busy" class="w-4 h-4 animate-spin" /><Save v-else class="w-4 h-4" />{{ t('common.save') }}
          </button>
        </div>
      </div>
    </div>
  </form>
</template>
