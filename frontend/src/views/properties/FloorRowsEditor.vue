<script setup lang="ts">
/** Editor for floors to create, each with an automatic unit generator. */
import { Plus, Trash2, Wand2 } from 'lucide-vue-next'
import { useI18n } from 'vue-i18n'
import { defaultFloor, type FloorRow } from './floors'

const rows = defineModel<FloorRow[]>({ required: true })
const { t } = useI18n()

function add() {
  const level = rows.value.length ? Math.max(...rows.value.map((r) => r.level)) + 1 : 0
  rows.value.push(defaultFloor(level, t))
}
function onKind(r: FloorRow) {
  r.prefix = t(`kind.unit.${r.kind}`)
}
function preview(r: FloorRow) {
  const out: string[] = []
  for (let i = 0; i < Math.min(r.units_count || 0, 5); i++) {
    out.push(`${r.prefix} ${String(r.start_number + i).padStart(r.pad, '0')}`.trim())
  }
  return out
}
</script>

<template>
  <div class="space-y-3">
    <div v-for="(r, i) in rows" :key="i" class="rounded-2xl border border-surface-line bg-white shadow-xs overflow-hidden flex flex-col sm:flex-row">
      <!-- Level pillar -->
      <div class="sm:w-[92px] shrink-0 bg-gradient-to-b from-brand-50 to-white border-b sm:border-b-0 sm:border-e border-brand-100 text-brand-800 flex sm:flex-col items-center justify-between sm:justify-center gap-1 px-4 py-2.5 sm:py-4">
        <span class="text-[10.5px] text-brand-600 font-semibold">{{ t('properties.level') }}</span>
        <span class="kpi text-[26px] num leading-none">{{ r.level }}</span>
        <button type="button" class="sm:mt-2 w-8 h-8 rounded-lg flex items-center justify-center bg-white ring-1 ring-inset ring-brand-100 text-ink-muted hover:bg-bad-bg hover:text-bad-text transition"
          :aria-label="t('common.delete')" :title="t('common.delete')" @click="rows.splice(i, 1)">
          <Trash2 class="w-4 h-4" />
        </button>
      </div>

      <div class="flex-1 p-4 space-y-3">
        <div class="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-3">
          <div class="col-span-2">
            <label class="label">{{ t('properties.floorName') }}</label>
            <input v-model="r.name" class="input input-sm" required />
          </div>
          <div>
            <label class="label">{{ t('properties.level') }}</label>
            <input v-model.number="r.level" type="number" class="input input-sm" />
          </div>
          <div>
            <label class="label">{{ t('properties.unitsInFloor') }}</label>
            <input v-model.number="r.units_count" type="number" min="0" max="200" class="input input-sm" />
          </div>
          <div>
            <label class="label">{{ t('properties.unitKind') }}</label>
            <select v-model="r.kind" class="input input-sm" @change="onKind(r)">
              <option v-for="k in ['shop', 'apartment', 'office', 'warehouse']" :key="k" :value="k">{{ t(`kind.unit.${k}`) }}</option>
            </select>
          </div>
          <div>
            <label class="label">{{ t('properties.prefix') }}</label>
            <input v-model="r.prefix" class="input input-sm" />
          </div>
          <div>
            <label class="label">{{ t('properties.startNumber') }}</label>
            <input v-model.number="r.start_number" type="number" min="0" class="input input-sm" />
          </div>
          <div>
            <label class="label">{{ t('properties.pad') }}</label>
            <input v-model.number="r.pad" type="number" min="0" max="5" class="input input-sm" />
          </div>
          <div class="col-span-2 lg:col-span-3">
            <label class="label">{{ t('properties.expectedRent') }}</label>
            <input v-model="r.expected_annual_rent" type="number" min="0" step="0.01" class="input input-sm" />
          </div>
          <div class="col-span-2 md:col-span-4 lg:col-span-3 flex items-end">
            <div class="w-full well px-3 py-2 min-h-9 flex flex-wrap items-center gap-1.5">
              <span class="eyebrow flex items-center gap-1 me-1"><Wand2 class="w-3.5 h-3.5" />{{ t('properties.preview') }}</span>
              <span v-for="n in preview(r)" :key="n" class="chip h-5 px-2 bg-white text-ink-soft ring-surface-line text-[11px]">{{ n }}</span>
              <span v-if="(r.units_count || 0) > 5" class="text-[11.5px] text-ink-muted num">+{{ r.units_count - 5 }}</span>
              <span v-if="!preview(r).length" class="text-[12px] text-ink-muted">—</span>
            </div>
          </div>
        </div>
      </div>
    </div>
    <button type="button" class="w-full h-12 rounded-2xl border-2 border-dashed border-surface-strong text-ink-muted font-semibold text-[13px] flex items-center justify-center gap-2 hover:border-brand-300 hover:text-brand-600 hover:bg-brand-50/40 transition"
      @click="add">
      <Plus class="w-4 h-4" />{{ t('properties.addFloor') }}
    </button>
  </div>
</template>
