<script setup lang="ts">
import Illustration from '@/components/Illustration.vue'
import {
  Pencil, Trash2, Plus, FilePlus2, MapPin, AlertTriangle, Clock, CheckCircle2, CircleDashed, MoreHorizontal,
  Building2, CalendarRange, CalendarClock, Wallet, LayoutGrid, KeyRound, DoorOpen, Gauge, Store, Home, Briefcase,
  Warehouse, Layers, Hash, Wand2,
} from 'lucide-vue-next'
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { api } from '@/api'
import PageHeader from '@/components/PageHeader.vue'
import StatCard from '@/components/StatCard.vue'
import Modal from '@/components/Modal.vue'
import FloorRowsEditor from './FloorRowsEditor.vue'
import { defaultFloor, type FloorRow } from './floors'
import UnitDetailsModal from './UnitDetailsModal.vue'
import { loadProperties } from '@/store'
import { confirmDialog, toast, toastError } from '@/composables/ui'
import { currency, mediaUrl, money, pct, toNum } from '@/utils/format'

/* eslint-disable @typescript-eslint/no-explicit-any */
const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const id = computed(() => route.params.id as string)
const year = ref(new Date().getFullYear())
const layout = ref<any>(null)
const summary = ref<any>(null)
const unitId = ref<number | null>(null)

const addFloorOpen = ref(false)
const newFloors = ref<FloorRow[]>([])
const genFloor = ref<any>(null)
const gen = ref({ count: 1, kind: 'shop', prefix: '', start_number: 1, pad: 2, expected_annual_rent: '0' })
const editFloor = ref<any>(null)
const floorMenu = ref<number | null>(null)

async function load() {
  try {
    const [l, s] = await Promise.all([
      api.get(`/properties/${id.value}/layout/`),
      api.get(`/properties/${id.value}/summary/`, { params: { year: year.value } }),
    ])
    layout.value = l.data
    summary.value = s.data
  } catch (e) { toastError(e) }
}
onMounted(() => {
  load()
  if (route.query.unit) unitId.value = Number(route.query.unit)
})
watch(year, async () => {
  summary.value = (await api.get(`/properties/${id.value}/summary/`, { params: { year: year.value } })).data
})

const floorsLite = computed(() => (layout.value?.floors || []).map((f: any) => ({ id: f.id, name: f.name })))
/** Highest level on top, ground floor at the bottom — like a real façade. */
const floorsTopDown = computed(() => [...(layout.value?.floors || [])].sort((a: any, b: any) => b.level - a.level || b.id - a.id))

/* ── Unit status (occupancy kept separate from payment) ── */
type Status = 'good' | 'late' | 'due_soon' | 'vacant'
function statusOf(u: any): Status {
  if (u.occupancy !== 'occupied') return 'vacant'
  if (u.payment === 'late') return 'late'
  if (u.payment === 'due_soon') return 'due_soon'
  return 'good'
}
const STATUS: Record<Status, { bar: string; chip: string; icon: unknown; legend: string; state: string }> = {
  good: { bar: 'bg-good', chip: 'bg-good-bg text-good-text ring-good-line/70', icon: CheckCircle2, legend: 'properties.legendGood', state: 'state.good' },
  late: { bar: 'bg-bad', chip: 'bg-bad-bg text-bad-text ring-bad-line/70', icon: AlertTriangle, legend: 'properties.legendLate', state: 'state.late' },
  due_soon: { bar: 'bg-warn', chip: 'bg-warn-bg text-warn-text ring-warn-line/70', icon: Clock, legend: 'properties.legendSoon', state: 'state.due_soon' },
  vacant: { bar: 'bg-idle', chip: 'bg-idle-bg text-idle-text ring-idle-line/70', icon: CircleDashed, legend: 'properties.legendVacant', state: 'state.vacant' },
}
const ORDER: Status[] = ['good', 'late', 'due_soon', 'vacant']
const counts = computed(() => {
  const c: Record<Status, number> = { good: 0, late: 0, due_soon: 0, vacant: 0 }
  for (const f of layout.value?.floors || []) for (const u of f.units) c[statusOf(u)]++
  return c
})
const KIND_ICON: Record<string, unknown> = { shop: Store, apartment: Home, office: Briefcase, warehouse: Warehouse }
function floorOccupied(f: any) { return f.units.filter((u: any) => u.occupancy === 'occupied').length }

function openAddFloor() {
  const levels = (layout.value?.floors || []).map((f: any) => f.level)
  newFloors.value = [defaultFloor(levels.length ? Math.max(...levels) + 1 : 0, t)]
  addFloorOpen.value = true
}
async function saveFloors() {
  try {
    await api.post(`/properties/${id.value}/setup-floors/`, { floors: newFloors.value })
    addFloorOpen.value = false
    toast(t('common.saved'))
    load()
  } catch (e) { toastError(e) }
}
function openGenerate(f: any) {
  floorMenu.value = null
  const ground = f.level === 0
  const nums = f.units.map((u: any) => parseInt(u.number, 10)).filter((n: number) => !Number.isNaN(n))
  gen.value = {
    count: 1, kind: ground ? 'shop' : 'apartment', prefix: ground ? t('kind.unit.shop') : t('kind.unit.apartment'),
    start_number: nums.length ? Math.max(...nums) + 1 : ground ? 1 : f.level * 100 + 1, pad: ground ? 2 : 0,
    expected_annual_rent: f.units[0]?.expected_annual_rent || '0',
  }
  genFloor.value = f
}
async function generate() {
  try {
    await api.post(`/floors/${genFloor.value.id}/generate-units/`, gen.value)
    genFloor.value = null
    toast(t('common.saved'))
    load()
  } catch (e) { toastError(e) }
}
function openEditFloor(f: any) {
  floorMenu.value = null
  editFloor.value = { id: f.id, name: f.name, level: f.level }
}
async function saveFloor() {
  try {
    await api.patch(`/floors/${editFloor.value.id}/`, { name: editFloor.value.name, level: editFloor.value.level })
    editFloor.value = null
    load()
  } catch (e) { toastError(e) }
}
async function deleteFloor(f: any) {
  floorMenu.value = null
  if (!(await confirmDialog(t('properties.floorDeleteConfirm'), true))) return
  try {
    await api.delete(`/floors/${f.id}/`)
    toast(t('common.deleted'))
    load()
  } catch (e) { toastError(e) }
}
async function deleteProperty() {
  if (!(await confirmDialog(t('properties.deleteConfirm'), true))) return
  try {
    await api.delete(`/properties/${id.value}/`)
    await loadProperties()
    toast(t('common.deleted'))
    router.push('/properties')
  } catch (e) { toastError(e) }
}
const p = computed(() => layout.value?.property)
const st = computed(() => summary.value?.stats || {})
const fin = computed(() => summary.value?.finance || {})
const unitsTotal = computed(() => (layout.value?.floors || []).reduce((s: number, f: any) => s + f.units.length, 0))
const genPreview = computed(() => {
  const g = gen.value
  const out: string[] = []
  for (let i = 0; i < Math.min(g.count || 0, 6); i++) out.push(`${g.prefix} ${String(g.start_number + i).padStart(g.pad, '0')}`.trim())
  return out
})
</script>

<template>
  <!-- Skeleton -->
  <div v-if="!layout" class="space-y-5 pt-2">
    <div class="skeleton h-10 w-72" />
    <div class="grid grid-cols-1 lg:grid-cols-[340px_1fr] gap-5">
      <div class="skeleton h-80 rounded-2xl" />
      <div class="space-y-4"><div class="grid grid-cols-2 xl:grid-cols-5 gap-4"><div v-for="i in 5" :key="i" class="skeleton h-28 rounded-2xl" /></div><div class="skeleton h-36 rounded-2xl" /></div>
    </div>
    <div class="skeleton h-[420px] rounded-3xl" />
  </div>

  <div v-else class="space-y-5">
    <PageHeader :title="p.name" back="/properties">
      <template #meta>
        <p class="text-[13px] text-ink-muted flex flex-wrap items-center gap-x-2 gap-y-1 mt-1.5">
          <span class="flex items-center gap-1"><MapPin class="w-3.5 h-3.5" />{{ [p.city, p.district, p.address].filter(Boolean).join(' — ') || '—' }}</span>
          <span v-if="p.code" class="kbd">#{{ p.code }}</span>
        </p>
      </template>
      <select v-model.number="year" class="input w-auto min-w-[100px]" :aria-label="t('common.year')">
        <option v-for="y in [year - 2, year - 1, year, year + 1, year + 2].filter((v, i, a) => a.indexOf(v) === i)" :key="y" :value="y">{{ y }}</option>
      </select>
      <RouterLink :to="`/contracts/new?property=${p.id}`" class="btn-primary"><FilePlus2 class="w-4 h-4" />{{ t('properties.newContract') }}</RouterLink>
      <RouterLink :to="`/properties/${p.id}/edit`" class="btn-secondary"><Pencil class="w-4 h-4" />{{ t('common.edit') }}</RouterLink>
      <button class="btn-danger btn-icon" :title="t('common.delete')" :aria-label="t('common.delete')" @click="deleteProperty"><Trash2 class="w-4 h-4" /></button>
    </PageHeader>

    <!-- ── Overview ── -->
    <div class="grid grid-cols-1 lg:grid-cols-[340px_1fr] gap-5">
      <section class="card overflow-hidden h-fit">
        <div class="relative h-36 overflow-hidden">
          <img v-if="p.image" :src="mediaUrl(p.image) || ''" :alt="p.name" class="absolute inset-0 w-full h-full object-cover" />
          <template v-else>
            <div class="absolute inset-0 bg-hero" />
            <div class="absolute inset-0 pattern-grid opacity-70" />
            <Illustration name="skyline" class="absolute bottom-0 end-0 w-[240px] h-auto text-brand-400/30" />
          </template>
          <div v-if="p.image" class="absolute inset-0 bg-gradient-to-t from-ink/40 to-transparent" />
          <div class="absolute bottom-3.5 inset-x-4 flex items-center gap-2">
            <span class="chip bg-white/85 text-brand-800 ring-brand-100 backdrop-blur">{{ t(`kind.property.${p.kind}`) }}</span>
            <span class="chip bg-white/85 text-brand-800 ring-brand-100 backdrop-blur"><Layers class="w-3.5 h-3.5" /><span class="num">{{ layout.floors.length }}</span> {{ t('properties.floors') }}</span>
          </div>
        </div>
        <dl class="p-5 grid grid-cols-2 gap-x-4 gap-y-4 text-[13px]">
          <div>
            <dt class="eyebrow flex items-center gap-1.5"><Hash class="w-3.5 h-3.5" />{{ t('properties.code') }}</dt>
            <dd class="font-semibold text-ink mt-1 num">{{ p.code || '—' }}</dd>
          </div>
          <div>
            <dt class="eyebrow flex items-center gap-1.5"><LayoutGrid class="w-3.5 h-3.5" />{{ t('properties.unitsCount') }}</dt>
            <dd class="font-semibold text-ink mt-1 num">{{ unitsTotal }}</dd>
          </div>
          <div>
            <dt class="eyebrow">{{ t('properties.city') }}</dt>
            <dd class="font-semibold text-ink mt-1">{{ p.city || '—' }}</dd>
          </div>
          <div>
            <dt class="eyebrow">{{ t('properties.district') }}</dt>
            <dd class="font-semibold text-ink mt-1">{{ p.district || '—' }}</dd>
          </div>
          <div v-if="p.address" class="col-span-2">
            <dt class="eyebrow">{{ t('properties.address') }}</dt>
            <dd class="text-ink-soft mt-1 leading-6">{{ p.address }}</dd>
          </div>
          <div v-if="p.notes" class="col-span-2 well p-3">
            <dt class="eyebrow">{{ t('common.notes') }}</dt>
            <dd class="whitespace-pre-line text-ink-soft mt-1 leading-6">{{ p.notes }}</dd>
          </div>
        </dl>
      </section>

      <section class="card p-5 flex flex-col gap-5 min-w-0">
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div class="section-title"><Gauge class="w-4 h-4 text-ink-faint" />{{ t('properties.occupancyCard') }}</div>
          <div class="flex items-center gap-2.5 min-w-[220px] flex-1 max-w-sm">
            <div class="flex-1 h-2.5 rounded-full bg-surface overflow-hidden">
              <div class="h-full rounded-full bg-gradient-to-r from-brand-400 to-brand-600 transition-all duration-700" :style="{ width: `${Math.min(100, toNum(st.occupancy_rate))}%` }" />
            </div>
            <span class="kpi text-[18px] text-ink num">{{ pct(st.occupancy_rate) }}</span>
          </div>
        </div>
        <div class="grid grid-cols-2 xl:grid-cols-[1fr_1fr_1fr_1.45fr] gap-3">
          <div class="well p-3.5 flex items-center gap-3">
            <span class="w-10 h-10 shrink-0 rounded-xl bg-brand-50 text-brand-600 ring-1 ring-inset ring-brand-100 flex items-center justify-center"><LayoutGrid class="w-[18px] h-[18px]" /></span>
            <div class="min-w-0"><div class="kpi text-[22px] text-ink num leading-7">{{ st.units }}</div><div class="text-[11.5px] text-ink-muted font-medium truncate">{{ t('properties.unitsCount') }}</div></div>
          </div>
          <div class="well p-3.5 flex items-center gap-3">
            <span class="w-10 h-10 shrink-0 rounded-xl bg-brand-50 text-brand-600 ring-1 ring-inset ring-brand-100 flex items-center justify-center"><KeyRound class="w-[18px] h-[18px]" /></span>
            <div class="min-w-0"><div class="kpi text-[22px] text-ink num leading-7">{{ st.occupied }}</div><div class="text-[11.5px] text-ink-muted font-medium truncate">{{ t('dashboard.occupied') }}</div></div>
          </div>
          <div class="well p-3.5 flex items-center gap-3">
            <span class="w-10 h-10 shrink-0 rounded-xl bg-idle-bg text-idle-text ring-1 ring-inset ring-idle-line/70 flex items-center justify-center"><DoorOpen class="w-[18px] h-[18px]" /></span>
            <div class="min-w-0"><div class="kpi text-[22px] text-ink num leading-7">{{ st.vacant }}</div><div class="text-[11.5px] text-ink-muted font-medium truncate">{{ t('dashboard.vacant') }}</div></div>
          </div>
          <div class="well p-3.5 flex items-center gap-3 min-w-0">
            <span class="w-10 h-10 shrink-0 rounded-xl bg-warn-bg text-warn-text ring-1 ring-inset ring-warn-line/70 flex items-center justify-center"><Wallet class="w-[18px] h-[18px]" /></span>
            <div class="min-w-0">
              <div class="kpi text-[19px] text-ink num leading-7 whitespace-nowrap">{{ money(st.vacancy_potential) }} <span class="text-[11px] text-ink-faint font-sans font-semibold">{{ currency() }}</span></div>
              <div class="text-[11.5px] text-ink-muted font-medium leading-4">{{ t('fin.vacancyPotential') }}</div>
            </div>
          </div>
        </div>
        <!-- Per-floor occupancy -->
        <div v-if="floorsTopDown.length" class="border-t border-surface-line pt-4 space-y-2.5">
          <div v-for="f in floorsTopDown" :key="f.id" class="flex items-center gap-3 text-[12.5px]">
            <span class="w-28 sm:w-36 shrink-0 font-semibold text-ink-soft truncate">{{ f.name }}</span>
            <div class="flex-1 flex gap-1">
              <span v-for="u in f.units" :key="u.id" class="h-2.5 flex-1 rounded-[3px] max-w-[48px]" :class="STATUS[statusOf(u)].bar" :title="`${u.name} — ${t(STATUS[statusOf(u)].state)}`" />
            </div>
            <span class="num text-ink-muted w-10 text-end">{{ floorOccupied(f) }}/{{ f.units.length }}</span>
          </div>
        </div>
      </section>
    </div>

    <div>
      <div class="section-title mb-3"><CalendarRange class="w-4 h-4 text-ink-faint" />{{ t('properties.financeYear', { year }) }}</div>
      <div class="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-5 gap-4">
        <StatCard compact :label="t('fin.yearDue')" :value="fin.year_due" :icon="CalendarRange" tone="brand" />
        <StatCard compact :label="t('fin.collected')" :value="fin.collected" :icon="CheckCircle2" tone="aqua" />
        <StatCard compact :label="t('fin.overdue')" :value="fin.overdue" :icon="AlertTriangle" tone="bad" />
        <StatCard compact :label="t('fin.upcoming')" :value="fin.upcoming" :icon="CalendarClock" tone="idle" />
        <StatCard compact :label="t('fin.cashCollected')" :value="fin.cash_collected" :icon="Wallet" tone="cash" />
      </div>
    </div>

    <!-- ── Visual building ── -->
    <section class="card overflow-hidden">
      <header class="card-header flex-wrap">
        <div class="flex items-center gap-2.5">
          <span class="w-8 h-8 rounded-lg bg-surface-sunken border border-surface-line flex items-center justify-center text-ink-soft"><Building2 class="w-4 h-4" /></span>
          <h2 class="card-title">{{ t('properties.visual') }}</h2>
        </div>
        <button class="btn-secondary btn-sm" @click="openAddFloor"><Plus class="w-4 h-4" />{{ t('properties.addFloor') }}</button>
      </header>

      <div class="px-5 pt-4 flex flex-wrap gap-2">
        <span v-for="s in ORDER" :key="s" class="inline-flex items-center gap-2 h-8 ps-1.5 pe-3 rounded-full bg-white border border-surface-line shadow-xs text-[12.5px] font-medium text-ink-soft">
          <span class="w-5 h-5 rounded-full flex items-center justify-center ring-1 ring-inset" :class="STATUS[s].chip">
            <component :is="STATUS[s].icon" class="w-3 h-3" :stroke-width="2.4" />
          </span>
          {{ t(STATUS[s].legend) }}
          <span class="kpi text-[13px] text-ink num">{{ counts[s] }}</span>
        </span>
      </div>

      <div class="p-4 sm:p-6">
        <div v-if="!layout.floors.length" class="rounded-2xl border-2 border-dashed border-surface-line py-14 text-center">
          <Building2 class="w-10 h-10 mx-auto text-ink-faint mb-3" :stroke-width="1.5" />
          <div class="text-ink-muted mb-4">{{ t('properties.layoutEmpty') }}</div>
          <button class="btn-primary" @click="openAddFloor"><Plus class="w-4 h-4" />{{ t('properties.addFloor') }}</button>
        </div>

        <div v-else class="building mx-auto">
          <!-- Rooftop: water tanks + parapet -->
          <div class="flex items-end justify-between px-6 sm:px-10" aria-hidden="true">
            <div class="flex items-end gap-2">
              <span class="w-10 h-6 rounded-t-xl bg-gradient-to-b from-brand-200 to-brand-300" />
              <span class="w-7 h-4 rounded-t-lg bg-gradient-to-b from-accent-200 to-accent-300" />
            </div>
            <span class="w-1.5 h-8 rounded-t-full bg-brand-300 me-6" />
          </div>
          <div class="h-4 rounded-t-2xl bg-gradient-to-b from-brand-300 to-brand-400" aria-hidden="true" />

          <!-- Body -->
          <div class="relative bg-gradient-to-b from-[#f4f8ff] to-[#eaf1fd] border-x-[6px] border-brand-300 p-2.5 sm:p-3.5 space-y-2.5 sm:space-y-3">
            <div v-for="f in floorsTopDown" :key="f.id" class="flex flex-col sm:flex-row gap-2.5 sm:gap-3 rounded-2xl bg-white/50 ring-1 ring-white/80 p-2">
              <!-- Floor pillar -->
              <div class="relative sm:w-[148px] shrink-0 rounded-xl bg-gradient-to-b from-brand-50 to-white ring-1 ring-inset ring-brand-100 text-ink px-3.5 py-3 flex sm:flex-col items-center sm:items-stretch justify-between gap-2">
                <div class="min-w-0">
                  <div class="text-[10.5px] font-semibold tracking-wide text-brand-600">{{ t('properties.floorLevel', { n: f.level }) }}</div>
                  <div class="font-display font-semibold text-[14.5px] leading-6 truncate">{{ f.name }}</div>
                  <div class="text-[11.5px] text-ink-muted mt-0.5"><span class="num text-ink font-semibold">{{ floorOccupied(f) }}/{{ f.units.length }}</span> {{ t('state.occupied') }}</div>
                </div>
                <div class="flex items-center gap-2 sm:mt-2">
                  <div class="hidden sm:block flex-1 h-1.5 rounded-full bg-brand-100 overflow-hidden">
                    <div class="h-full rounded-full bg-brand-500" :style="{ width: f.units.length ? `${(floorOccupied(f) / f.units.length) * 100}%` : '0%' }" />
                  </div>
                  <div class="relative">
                    <button class="w-8 h-8 rounded-lg flex items-center justify-center bg-white ring-1 ring-inset ring-brand-100 text-ink-soft hover:bg-brand-50 hover:text-brand-700 transition" :aria-label="t('common.actions')"
                      @click="floorMenu = floorMenu === f.id ? null : f.id">
                      <MoreHorizontal class="w-4 h-4" />
                    </button>
                    <template v-if="floorMenu === f.id">
                      <div class="fixed inset-0 z-20" @click="floorMenu = null" />
                      <div class="absolute end-0 top-10 z-30 w-48 bg-white rounded-xl border border-surface-line shadow-pop p-1.5 text-[13px] text-ink animate-rise">
                        <button class="w-full flex items-center gap-2 text-start px-3 py-2 rounded-lg hover:bg-surface-hover" @click="openGenerate(f)"><Plus class="w-4 h-4 text-ink-muted" />{{ t('properties.addUnits') }}</button>
                        <button class="w-full flex items-center gap-2 text-start px-3 py-2 rounded-lg hover:bg-surface-hover" @click="openEditFloor(f)"><Pencil class="w-4 h-4 text-ink-muted" />{{ t('properties.editFloor') }}</button>
                        <button class="w-full flex items-center gap-2 text-start px-3 py-2 rounded-lg hover:bg-bad-bg text-bad-text" @click="deleteFloor(f)"><Trash2 class="w-4 h-4" />{{ t('properties.deleteFloor') }}</button>
                      </div>
                    </template>
                  </div>
                </div>
              </div>

              <!-- Units (windows) -->
              <div class="flex-1 flex gap-2 min-w-0">
              <div class="flex-1 grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 xl:grid-cols-6 2xl:grid-cols-7 gap-2 content-start">
                <button
                  v-for="u in f.units" :key="u.id"
                  class="unit relative text-start rounded-xl border overflow-hidden min-h-[104px] flex flex-col transition-all duration-150
                         hover:-translate-y-0.5 hover:shadow-lift focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-400"
                  :class="statusOf(u) === 'vacant' ? 'unit-vacant border-dashed border-idle-line' : 'bg-white border-surface-line shadow-xs'"
                  @click="unitId = u.id"
                >
                  <span class="absolute top-0 inset-x-0 h-1" :class="STATUS[statusOf(u)].bar" />
                  <span class="flex-1 flex flex-col gap-1.5 p-3 pt-3.5">
                    <span class="flex items-center justify-between gap-1.5">
                      <span class="font-display font-semibold text-[14px] text-ink truncate">{{ u.name }}</span>
                      <component :is="KIND_ICON[u.kind] || LayoutGrid" class="w-3.5 h-3.5 text-ink-faint shrink-0" />
                    </span>
                    <span v-if="u.tenant_name" class="text-[12px] text-ink-soft truncate leading-5">{{ u.tenant_name }}</span>
                    <span v-else class="text-[12px] text-ink-muted truncate leading-5">
                      <span class="num font-semibold text-ink-soft">{{ money(u.expected_annual_rent) }}</span> {{ currency() }}
                    </span>
                    <span class="mt-auto chip self-start h-[22px] px-2 text-[10.5px] gap-1" :class="STATUS[statusOf(u)].chip">
                      <component :is="STATUS[statusOf(u)].icon" class="w-3 h-3" :stroke-width="2.4" />{{ t(STATUS[statusOf(u)].state) }}
                    </span>
                  </span>
                </button>
              </div>
              <button class="w-11 shrink-0 rounded-xl border-2 border-dashed border-surface-strong/80 flex items-center justify-center text-ink-faint hover:text-brand-600 hover:border-brand-300 hover:bg-white/60 transition"
                :aria-label="t('properties.addUnits')" :title="t('properties.addUnits')" @click="openGenerate(f)">
                <Plus class="w-5 h-5" />
              </button>
              </div>
            </div>
          </div>

          <!-- Base + ground line -->
          <div class="h-3.5 bg-brand-300 rounded-b-md -mx-1.5" aria-hidden="true" />
          <div class="h-1.5 -mx-6 mt-1.5 rounded-full bg-gradient-to-r from-transparent via-surface-strong to-transparent" aria-hidden="true" />
        </div>
      </div>
    </section>

    <UnitDetailsModal :unit-id="unitId" :floors="floorsLite" @close="unitId = null" @changed="load" />

    <Modal :open="addFloorOpen" :title="t('properties.addFloor')" :subtitle="t('properties.setupHint')" size="xl" @close="addFloorOpen = false">
      <FloorRowsEditor v-model="newFloors" />
      <template #footer>
        <button class="btn-secondary" @click="addFloorOpen = false">{{ t('common.cancel') }}</button>
        <button class="btn-primary" @click="saveFloors">{{ t('common.save') }}</button>
      </template>
    </Modal>

    <Modal :open="!!genFloor" :title="t('properties.addUnits')" :subtitle="genFloor?.name" @close="genFloor = null">
      <div class="grid grid-cols-2 gap-4">
        <div><label class="label">{{ t('properties.unitsInFloor') }}</label><input v-model.number="gen.count" type="number" min="1" class="input" /></div>
        <div>
          <label class="label">{{ t('properties.unitKind') }}</label>
          <select v-model="gen.kind" class="input" @change="gen.prefix = t(`kind.unit.${gen.kind}`)">
            <option v-for="k in ['shop', 'apartment', 'office', 'warehouse']" :key="k" :value="k">{{ t(`kind.unit.${k}`) }}</option>
          </select>
        </div>
        <div><label class="label">{{ t('properties.prefix') }}</label><input v-model="gen.prefix" class="input" /></div>
        <div><label class="label">{{ t('properties.startNumber') }}</label><input v-model.number="gen.start_number" type="number" class="input" /></div>
        <div><label class="label">{{ t('properties.pad') }}</label><input v-model.number="gen.pad" type="number" min="0" max="5" class="input" /></div>
        <div><label class="label">{{ t('properties.expectedRent') }}</label><input v-model="gen.expected_annual_rent" type="number" step="0.01" class="input" /></div>
      </div>
      <div class="well mt-5 p-3.5">
        <div class="eyebrow flex items-center gap-1.5 mb-2"><Wand2 class="w-3.5 h-3.5" />{{ t('properties.preview') }}</div>
        <div class="flex flex-wrap gap-1.5">
          <span v-for="n in genPreview" :key="n" class="chip bg-white text-ink-soft ring-surface-line">{{ n }}</span>
          <span v-if="(gen.count || 0) > genPreview.length" class="chip bg-white text-ink-muted ring-surface-line">…</span>
          <span v-if="!genPreview.length" class="text-[12.5px] text-ink-muted">—</span>
        </div>
      </div>
      <template #footer>
        <button class="btn-secondary" @click="genFloor = null">{{ t('common.cancel') }}</button>
        <button class="btn-primary" @click="generate"><Plus class="w-4 h-4" />{{ t('common.add') }}</button>
      </template>
    </Modal>

    <Modal :open="!!editFloor" :title="t('properties.editFloor')" size="sm" @close="editFloor = null">
      <div v-if="editFloor" class="space-y-4">
        <div><label class="label">{{ t('properties.floorName') }}</label><input v-model="editFloor.name" class="input" /></div>
        <div><label class="label">{{ t('properties.level') }}</label><input v-model.number="editFloor.level" type="number" class="input" /></div>
      </div>
      <template #footer>
        <button class="btn-secondary" @click="editFloor = null">{{ t('common.cancel') }}</button>
        <button class="btn-primary" @click="saveFloor">{{ t('common.save') }}</button>
      </template>
    </Modal>
  </div>
</template>

<style scoped>
/* Vacant units get a light hatch — a texture cue that doesn't rely on colour. */
.unit-vacant {
  background-color: #fafbfd;
  background-image: repeating-linear-gradient(135deg, rgba(163, 168, 189, .12) 0 6px, transparent 6px 12px);
}
</style>
