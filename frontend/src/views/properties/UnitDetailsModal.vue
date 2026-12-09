<script setup lang="ts">
import {
  Pencil, Trash2, FilePlus2, Wallet, Hash, Ruler, Banknote, CalendarClock, CalendarRange, Users, AlertTriangle,
  DoorOpen, History, FileText, Info,
} from 'lucide-vue-next'
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '@/api'
import Modal from '@/components/Modal.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import { currency, fmtDate, initials, money, moneyCur, tint, toNum } from '@/utils/format'
import { confirmDialog, toast, toastError } from '@/composables/ui'

/* eslint-disable @typescript-eslint/no-explicit-any */
const props = defineProps<{ unitId: number | null; floors: { id: number; name: string }[] }>()
const emit = defineEmits<{ close: []; changed: [] }>()
const { t } = useI18n()
const d = ref<any>(null)
const editing = ref(false)
const form = ref<any>({})

watch(() => props.unitId, async (id) => {
  d.value = null
  editing.value = false
  if (!id) return
  try { d.value = (await api.get(`/units/${id}/details/`)).data } catch (e) { toastError(e) }
}, { immediate: true })

function startEdit() {
  const u = d.value.unit
  form.value = { number: u.number, name: u.name, kind: u.kind, area: u.area, expected_annual_rent: u.expected_annual_rent,
    floor: u.floor, notes: u.notes, sort_order: u.sort_order }
  editing.value = true
}
async function save() {
  try {
    await api.patch(`/units/${props.unitId}/`, { ...form.value, area: form.value.area || null })
    toast(t('common.saved'))
    d.value = (await api.get(`/units/${props.unitId}/details/`)).data
    editing.value = false
    emit('changed')
  } catch (e) { toastError(e) }
}
async function remove() {
  if (!(await confirmDialog(t('common.confirmDelete'), true))) return
  try {
    await api.delete(`/units/${props.unitId}/`)
    toast(t('common.deleted'))
    emit('changed')
    emit('close')
  } catch (e) { toastError(e) }
}
</script>

<template>
  <Modal :open="!!unitId" :title="d ? (editing ? t('units.edit') : d.unit.name) : t('common.loading')"
    :subtitle="d ? `${d.unit.floor_name} · ${t(`kind.unit.${d.unit.kind}`)}` : undefined" size="lg" @close="emit('close')">
    <!-- Loading -->
    <div v-if="!d" class="space-y-4">
      <div class="flex gap-2"><div class="skeleton h-6 w-20 rounded-full" /><div class="skeleton h-6 w-24 rounded-full" /></div>
      <div class="grid grid-cols-3 gap-3"><div v-for="i in 3" :key="i" class="skeleton h-16" /></div>
      <div class="skeleton h-40" />
    </div>

    <!-- Edit -->
    <div v-else-if="editing" class="space-y-5">
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div><label class="label">{{ t('units.number') }}</label><input v-model="form.number" class="input" /></div>
        <div><label class="label">{{ t('units.name') }}</label><input v-model="form.name" class="input" /></div>
        <div>
          <label class="label">{{ t('units.kind') }}</label>
          <select v-model="form.kind" class="input">
            <option v-for="k in ['shop', 'apartment', 'office', 'warehouse']" :key="k" :value="k">{{ t(`kind.unit.${k}`) }}</option>
          </select>
        </div>
        <div>
          <label class="label">{{ t('units.floor') }}</label>
          <select v-model="form.floor" class="input">
            <option v-for="f in floors" :key="f.id" :value="f.id">{{ f.name }}</option>
          </select>
        </div>
        <div><label class="label">{{ t('units.area') }} <span class="text-ink-faint font-normal">({{ t('common.optional') }})</span></label><input v-model="form.area" type="number" step="0.01" class="input" /></div>
        <div><label class="label">{{ t('units.expectedRent') }}</label><input v-model="form.expected_annual_rent" type="number" step="0.01" class="input" /></div>
        <div class="sm:col-span-2"><label class="label">{{ t('common.notes') }}</label><textarea v-model="form.notes" class="input" rows="2" /></div>
      </div>
    </div>

    <!-- View -->
    <div v-else class="space-y-5">
      <div class="flex flex-wrap gap-2">
        <StatusBadge :state="d.state.occupancy" />
        <StatusBadge v-if="d.state.payment" :state="d.state.payment" />
      </div>

      <div class="grid grid-cols-3 gap-3">
        <div class="well p-3">
          <div class="eyebrow flex items-center gap-1.5"><Hash class="w-3.5 h-3.5" />{{ t('units.number') }}</div>
          <div class="kpi text-[17px] text-ink num mt-1">{{ d.unit.number }}</div>
        </div>
        <div class="well p-3">
          <div class="eyebrow flex items-center gap-1.5"><Ruler class="w-3.5 h-3.5" />{{ t('units.area') }}</div>
          <div class="kpi text-[17px] text-ink num mt-1">{{ d.unit.area || '—' }}</div>
        </div>
        <div class="well p-3 min-w-0">
          <div class="eyebrow flex items-center gap-1.5 truncate"><Banknote class="w-3.5 h-3.5 shrink-0" />{{ t('units.expectedRent') }}</div>
          <div class="kpi text-[17px] text-ink num mt-1 truncate">{{ money(d.unit.expected_annual_rent) }} <span class="text-[11px] text-ink-faint font-sans">{{ currency() }}</span></div>
        </div>
      </div>

      <p v-if="d.unit.notes" class="flex gap-2 text-[13px] text-ink-soft leading-6"><Info class="w-4 h-4 mt-1 text-ink-faint shrink-0" />{{ d.unit.notes }}</p>

      <!-- Current lease -->
      <section v-if="d.current" class="rounded-2xl border border-surface-line overflow-hidden">
        <div class="flex flex-wrap items-center justify-between gap-3 px-4 py-3.5 bg-surface-sunken border-b border-surface-line">
          <RouterLink :to="`/tenants/${d.current.tenant_id}`" class="flex items-center gap-3 min-w-0 group" @click="emit('close')">
            <span class="avatar w-10 h-10 text-[14px]" :class="tint(d.current.tenant_id)">{{ initials(d.current.tenant) }}</span>
            <span class="min-w-0">
              <span class="block eyebrow">{{ t('units.currentTenant') }}</span>
              <span class="block font-display font-semibold text-[15px] text-ink truncate group-hover:text-brand-600 transition-colors">{{ d.current.tenant }}</span>
            </span>
          </RouterLink>
          <RouterLink :to="`/contracts/${d.current.id}`" class="chip bg-white text-ink-soft ring-surface-line hover:text-brand-600" @click="emit('close')">
            <FileText class="w-3.5 h-3.5" /><span class="num">{{ d.current.contract_number }}</span>
          </RouterLink>
        </div>

        <div class="p-4 space-y-4">
          <p v-if="d.current.units_count > 1" class="flex items-start gap-2 text-[12.5px] text-warn-text bg-warn-bg ring-1 ring-inset ring-warn-line/70 rounded-xl px-3 py-2 leading-5">
            <Users class="w-4 h-4 shrink-0 mt-0.5" />
            <span>{{ t('units.sharedContract', { n: d.current.units_count }) }} ({{ d.current.units }})</span>
          </p>

          <div class="grid grid-cols-3 gap-x-4 gap-y-4 text-[13px]">
            <div>
              <div class="eyebrow">{{ t('units.actualRent') }}</div>
              <div class="kpi text-[15px] text-ink num mt-1">{{ money(d.current.annual_rent) }}</div>
            </div>
            <div>
              <div class="eyebrow">{{ t('units.start') }}</div>
              <div class="font-semibold text-ink num mt-1">{{ fmtDate(d.current.start_date) }}</div>
            </div>
            <div>
              <div class="eyebrow">{{ t('units.end') }}</div>
              <div class="font-semibold text-ink num mt-1">{{ fmtDate(d.current.end_date) }}</div>
            </div>
          </div>

          <div class="grid grid-cols-3 gap-3">
            <div class="rounded-xl bg-collected-bg ring-1 ring-inset ring-collected-line p-3">
              <div class="text-[11.5px] font-semibold text-collected-text">{{ t('units.paid') }}</div>
              <div class="kpi text-[16px] text-collected-text num mt-1">{{ money(d.current.balance.collected) }}</div>
            </div>
            <div class="rounded-xl bg-surface-sunken ring-1 ring-inset ring-surface-line p-3">
              <div class="text-[11.5px] font-semibold text-ink-muted">{{ t('units.remaining') }}</div>
              <div class="kpi text-[16px] text-ink num mt-1">{{ money(d.current.balance.remaining) }}</div>
            </div>
            <div class="rounded-xl p-3 ring-1 ring-inset" :class="toNum(d.current.balance.overdue) ? 'bg-bad-bg ring-bad-line/70' : 'bg-surface-sunken ring-surface-line'">
              <div class="text-[11.5px] font-semibold flex items-center gap-1" :class="toNum(d.current.balance.overdue) ? 'text-bad-text' : 'text-ink-muted'">
                <AlertTriangle v-if="toNum(d.current.balance.overdue)" class="w-3.5 h-3.5" />{{ t('fin.overdue') }}
              </div>
              <div class="kpi text-[16px] num mt-1" :class="toNum(d.current.balance.overdue) ? 'text-bad-text' : 'text-ink'">{{ money(d.current.balance.overdue) }}</div>
            </div>
          </div>

          <div class="flex items-center gap-3 rounded-xl border border-surface-line px-3.5 py-3">
            <span class="w-9 h-9 rounded-xl bg-brand-50 text-brand-600 ring-1 ring-inset ring-brand-100 flex items-center justify-center shrink-0"><CalendarClock class="w-[18px] h-[18px]" /></span>
            <div class="flex-1 min-w-0">
              <div class="eyebrow">{{ t('units.nextPayment') }}</div>
              <div v-if="d.current.balance.next_installment" class="text-[13.5px] font-semibold text-ink mt-0.5">
                <span class="num">{{ fmtDate(d.current.balance.next_installment.due_date) }}</span>
              </div>
              <div v-else class="text-[13.5px] text-ink-muted mt-0.5">—</div>
            </div>
            <span v-if="d.current.balance.next_installment" class="kpi text-[16px] text-ink num">{{ moneyCur(d.current.balance.next_installment.remaining) }}</span>
          </div>
        </div>
      </section>

      <section v-else class="unit-vacant rounded-2xl border-2 border-dashed border-idle-line px-5 py-6 flex flex-col items-center text-center gap-2">
        <span class="w-11 h-11 rounded-2xl bg-white border border-surface-line shadow-xs flex items-center justify-center text-ink-muted"><DoorOpen class="w-5 h-5" /></span>
        <div class="font-display font-semibold text-ink">{{ t('units.vacantNow') }}</div>
      </section>

      <RouterLink v-if="d.upcoming" :to="`/contracts/${d.upcoming.id}`"
        class="flex items-center gap-3 rounded-xl bg-brand-50/60 ring-1 ring-inset ring-brand-100 px-3.5 py-3 hover:bg-brand-50 transition" @click="emit('close')">
        <CalendarRange class="w-4 h-4 text-brand-600 shrink-0" />
        <span class="text-[13px] text-ink-soft">{{ t('units.upcomingContract') }}:</span>
        <span class="font-semibold text-[13px] text-brand-700 truncate">{{ d.upcoming.tenant }}</span>
        <span class="ms-auto text-[12px] text-ink-muted num">{{ fmtDate(d.upcoming.start_date) }}</span>
      </RouterLink>

      <!-- History -->
      <section>
        <h4 class="section-title mb-2.5"><History class="w-4 h-4 text-ink-faint" />{{ t('units.history') }}</h4>
        <div v-if="!d.history.length" class="text-[13px] text-ink-muted well px-4 py-3">{{ t('units.noHistory') }}</div>
        <ul v-else class="rounded-xl border border-surface-line divide-y divide-surface-line/70 overflow-hidden">
          <li v-for="h in d.history" :key="h.id">
            <RouterLink :to="`/contracts/${h.id}`" class="flex items-center gap-3 px-3.5 py-2.5 hover:bg-brand-50/40 transition-colors" @click="emit('close')">
              <span class="avatar w-8 h-8" :class="tint(h.tenant)">{{ initials(h.tenant) }}</span>
              <span class="flex-1 min-w-0">
                <span class="block text-[13px] font-semibold text-ink truncate">{{ h.tenant }}</span>
                <span class="block text-[11.5px] text-ink-muted num">{{ h.contract_number }} · {{ fmtDate(h.start_date) }} — {{ fmtDate(h.end_date) }}</span>
              </span>
              <StatusBadge :state="h.state" />
            </RouterLink>
          </li>
        </ul>
      </section>
    </div>

    <template #footer>
      <template v-if="editing">
        <button class="btn-secondary" @click="editing = false">{{ t('common.cancel') }}</button>
        <button class="btn-primary" @click="save">{{ t('common.save') }}</button>
      </template>
      <template v-else-if="d">
        <button v-if="!d.unit.has_history" class="btn-danger me-auto" @click="remove"><Trash2 class="w-4 h-4" />{{ t('common.delete') }}</button>
        <button class="btn-secondary" @click="startEdit"><Pencil class="w-4 h-4" />{{ t('common.edit') }}</button>
        <RouterLink v-if="d.current" :to="`/payments/new?tenant=${d.current.tenant_id}&contract=${d.current.id}`" class="btn-success" @click="emit('close')">
          <Wallet class="w-4 h-4" />{{ t('tenants.recordPayment') }}
        </RouterLink>
        <RouterLink v-else :to="`/contracts/new?property=${d.unit.property}&unit=${d.unit.id}`" class="btn-primary" @click="emit('close')">
          <FilePlus2 class="w-4 h-4" />{{ t('units.lease') }}
        </RouterLink>
      </template>
    </template>
  </Modal>
</template>

<style scoped>
.unit-vacant {
  background-color: #fafbfd;
  background-image: repeating-linear-gradient(135deg, rgba(163, 168, 189, .12) 0 6px, transparent 6px 12px);
}
</style>
