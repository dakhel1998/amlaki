<script setup lang="ts">
import { Plus, Search, Users, AlertTriangle, Phone, KeyRound, SearchX } from 'lucide-vue-next'
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '@/api'
import PageHeader from '@/components/PageHeader.vue'
import EmptyState from '@/components/EmptyState.vue'
import { initials, money, tint, toNum } from '@/utils/format'
import { toastError } from '@/composables/ui'

/* eslint-disable @typescript-eslint/no-explicit-any */
type Filter = 'all' | 'active' | 'overdue' | 'former'
const { t } = useI18n()
const items = ref<any[] | null>(null)
const q = ref('')
const filter = ref<Filter>('all')
const filters: Filter[] = ['all', 'active', 'overdue', 'former']

onMounted(async () => {
  try { items.value = (await api.get('/tenants/')).data } catch (e) { toastError(e) }
})
function matches(r: any, f: Filter) {
  if (f === 'active') return r.is_active
  if (f === 'former') return !!r.is_former
  if (f === 'overdue') return toNum(r.overdue) > 0
  return true
}
const searched = computed(() => (items.value || []).filter((r) =>
  !q.value || `${r.name} ${r.phone} ${r.id_number} ${r.activity} ${r.active_units}`.includes(q.value)))
const rows = computed(() => searched.value.filter((r) => matches(r, filter.value)))
const counts = computed(() => Object.fromEntries(filters.map((f) => [f, searched.value.filter((r) => matches(r, f)).length])))
function label(f: Filter) {
  return f === 'all' ? t('common.all') : f === 'active' ? t('tenants.active') : f === 'overdue' ? t('state.late') : t('tenants.former')
}
</script>

<template>
  <div>
    <PageHeader :title="t('tenants.title')" :subtitle="t('tenants.subtitle')">
      <RouterLink to="/tenants/new" class="btn-primary"><Plus class="w-4 h-4" />{{ t('tenants.add') }}</RouterLink>
    </PageHeader>

    <div class="flex flex-wrap items-center justify-between gap-3 mb-4">
      <div class="tabs">
        <button v-for="f in filters" :key="f" class="tab" :class="filter === f ? 'tab-active' : ''" @click="filter = f">
          {{ label(f) }}
          <span v-if="items" class="min-w-[20px] h-5 px-1.5 rounded-full text-[11px] font-bold num flex items-center justify-center"
            :class="f === 'overdue' && counts[f] ? 'bg-bad text-white' : filter === f ? 'bg-brand-50 text-brand-700' : 'bg-white/70 text-ink-muted'">
            {{ counts[f] }}
          </span>
        </button>
      </div>
      <div class="relative w-full sm:w-72">
        <Search class="w-4 h-4 absolute top-1/2 -translate-y-1/2 start-3.5 text-ink-faint pointer-events-none" />
        <input v-model="q" class="input ps-10" :placeholder="t('common.search')" />
      </div>
    </div>

    <div class="card overflow-hidden">
      <div v-if="items === null" class="divide-y divide-surface-line/70">
        <div v-for="i in 6" :key="i" class="flex items-center gap-3 px-5 py-4">
          <div class="skeleton w-10 h-10 rounded-full" />
          <div class="flex-1 space-y-2"><div class="skeleton h-3.5 w-48" /><div class="skeleton h-3 w-28" /></div>
          <div class="skeleton h-4 w-20" />
        </div>
      </div>
      <EmptyState v-else-if="!items.length" :title="t('tenants.empty')" :icon="Users">
        <RouterLink to="/tenants/new" class="btn-primary"><Plus class="w-4 h-4" />{{ t('tenants.add') }}</RouterLink>
      </EmptyState>
      <!-- Mobile cards -->
      <ul v-else-if="rows.length" class="sm:hidden divide-y divide-surface-line/70">
        <li v-for="r in rows" :key="r.id">
          <RouterLink :to="`/tenants/${r.id}`" class="flex items-center gap-3 px-4 py-3.5 active:bg-brand-50/40">
            <span class="avatar w-10 h-10 text-[14px]" :class="tint(r.id)">{{ initials(r.name) }}</span>
            <div class="flex-1 min-w-0">
              <div class="font-semibold text-ink truncate">{{ r.name }}</div>
              <div class="text-[11.5px] text-ink-muted truncate">{{ r.active_units || t(`kind.tenant.${r.kind}`) }}</div>
            </div>
            <div class="text-end">
              <div class="num kpi text-[14px]" :class="toNum(r.overdue) ? 'text-bad-text' : 'text-ink'">{{ money(toNum(r.overdue) ? r.overdue : r.remaining) }}</div>
              <div class="text-[10.5px] font-semibold" :class="toNum(r.overdue) ? 'text-bad-text' : 'text-ink-faint'">{{ toNum(r.overdue) ? t('fin.overdue') : t('fin.remaining') }}</div>
            </div>
          </RouterLink>
        </li>
      </ul>
      <div v-if="items && items.length" class="table-wrap" :class="rows.length ? 'hidden sm:block' : ''">
        <table class="table">
          <thead>
            <tr>
              <th>{{ t('tenants.name') }}</th><th>{{ t('common.phone') }}</th>
              <th>{{ t('tenants.activeUnits') }}</th><th class="num">{{ t('fin.remaining') }}</th><th class="num">{{ t('fin.overdue') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in rows" :key="r.id" class="clickable" @click="$router.push(`/tenants/${r.id}`)">
              <td>
                <div class="flex items-center gap-3 min-w-[220px]">
                  <span class="avatar w-10 h-10 text-[14px]" :class="tint(r.id)">{{ initials(r.name) }}</span>
                  <div class="min-w-0">
                    <div class="font-semibold text-ink truncate flex items-center gap-2">
                      {{ r.name }}
                      <span v-if="r.is_former" class="chip h-5 px-2 bg-idle-bg text-idle-text ring-idle-line/70 text-[10.5px]">{{ t('tenants.former') }}</span>
                    </div>
                    <div class="text-[12px] text-ink-muted truncate">
                      {{ t(`kind.tenant.${r.kind}`) }}<template v-if="r.activity || r.id_number"> · {{ r.activity || r.id_number }}</template>
                    </div>
                  </div>
                </div>
              </td>
              <td>
                <span v-if="r.phone" class="inline-flex items-center gap-1.5 text-ink-soft"><Phone class="w-3.5 h-3.5 text-ink-faint" /><span class="num">{{ r.phone }}</span></span>
                <span v-else class="text-ink-faint">—</span>
              </td>
              <td>
                <span v-if="r.active_units" class="inline-flex items-center gap-1.5 text-ink-soft"><KeyRound class="w-3.5 h-3.5 text-brand-500" />{{ r.active_units }}</span>
                <span v-else class="text-ink-faint">—</span>
              </td>
              <td class="num kpi text-[14px]" :class="toNum(r.remaining) ? 'text-ink' : 'text-ink-faint'">{{ money(r.remaining) }}</td>
              <td class="num">
                <span v-if="toNum(r.overdue)" class="inline-flex items-center gap-1.5 kpi text-[14px] text-bad-text">
                  <AlertTriangle class="w-3.5 h-3.5" />{{ money(r.overdue) }}
                </span>
                <span v-else class="text-ink-faint">0</span>
              </td>
            </tr>
          </tbody>
        </table>
        <EmptyState v-if="!rows.length" :title="t('common.noData')" :icon="SearchX" />
      </div>
    </div>
  </div>
</template>
