<script setup lang="ts">
import Illustration from '@/components/Illustration.vue'
import {
  Plus, Building2, MapPin, Layers, Search, LayoutGrid, KeyRound, DoorOpen, ArrowUpLeft, ArrowUpRight,
} from 'lucide-vue-next'
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '@/api'
import PageHeader from '@/components/PageHeader.vue'
import EmptyState from '@/components/EmptyState.vue'
import { money, mediaUrl, pct, toNum } from '@/utils/format'
import { toastError } from '@/composables/ui'

/* eslint-disable @typescript-eslint/no-explicit-any */
const { t, locale } = useI18n()
const items = ref<any[] | null>(null)
const q = ref('')
const year = new Date().getFullYear()

onMounted(async () => {
  try { items.value = (await api.get('/properties/')).data } catch (e) { toastError(e) }
})
const filtered = computed(() =>
  (items.value || []).filter((p) => !q.value || `${p.name} ${p.city} ${p.district} ${p.code}`.includes(q.value)),
)
const goIcon = computed(() => (locale.value === 'ar' ? ArrowUpLeft : ArrowUpRight))
</script>

<template>
  <div>
    <PageHeader :title="t('properties.title')" :subtitle="t('properties.subtitle')">
      <div class="relative">
        <Search class="w-4 h-4 absolute top-1/2 -translate-y-1/2 start-3.5 text-ink-faint pointer-events-none" />
        <input v-model="q" class="input ps-10 w-60" :placeholder="t('common.search')" />
      </div>
      <RouterLink to="/properties/new" class="btn-primary"><Plus class="w-4 h-4" />{{ t('properties.add') }}</RouterLink>
    </PageHeader>

    <!-- Skeleton -->
    <div v-if="items === null" class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
      <div v-for="i in 3" :key="i" class="card overflow-hidden">
        <div class="skeleton h-40 rounded-none" />
        <div class="p-5 space-y-4"><div class="skeleton h-4 w-2/3" /><div class="skeleton h-2 w-full" /><div class="skeleton h-16 w-full" /></div>
      </div>
    </div>

    <div v-else-if="!items.length" class="card">
      <EmptyState :title="t('properties.empty')" :hint="t('properties.emptyHint')" :icon="Building2">
        <RouterLink to="/properties/new" class="btn-primary"><Plus class="w-4 h-4" />{{ t('properties.add') }}</RouterLink>
      </EmptyState>
    </div>

    <div v-else-if="!filtered.length" class="card">
      <EmptyState :title="t('common.noData')" :icon="Search" />
    </div>

    <div v-else class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
      <RouterLink
        v-for="p in filtered" :key="p.id" :to="`/properties/${p.id}`"
        class="card group overflow-hidden flex flex-col transition-all duration-200 hover:-translate-y-1 hover:shadow-lift hover:border-surface-strong"
      >
        <!-- Band: image or brand gradient -->
        <div class="relative h-40 overflow-hidden">
          <template v-if="p.image">
            <img :src="mediaUrl(p.image) || ''" :alt="p.name" class="absolute inset-0 w-full h-full object-cover transition-transform duration-500 group-hover:scale-105" />
            <div class="absolute inset-0 bg-gradient-to-t from-night-950/85 via-night-950/30 to-transparent" />
          </template>
          <template v-else>
            <div class="absolute inset-0 bg-hero" />
            <div class="absolute inset-0 pattern-grid opacity-70" />
            <Illustration name="skyline" class="absolute bottom-0 end-0 w-[230px] h-auto text-brand-400/30 transition-transform duration-500 group-hover:-translate-y-1" />
            <div class="absolute inset-x-0 bottom-0 h-20 bg-gradient-to-t from-white/90 to-transparent" />
          </template>

          <div class="absolute top-3.5 inset-x-3.5 flex items-center justify-between gap-2">
            <span v-if="p.code" class="chip h-6 bg-white/85 text-brand-800 ring-brand-100 backdrop-blur num">#{{ p.code }}</span>
            <span v-else />
            <span class="chip h-6 bg-white/85 text-brand-800 ring-brand-100 backdrop-blur">{{ t(`kind.property.${p.kind}`) }}</span>
          </div>
          <div class="absolute bottom-3.5 inset-x-4" :class="p.image ? 'text-white' : 'text-ink'">
            <h3 class="font-display font-semibold text-[19px] leading-7 truncate">{{ p.name }}</h3>
            <p class="text-[12.5px] flex items-center gap-1.5 mt-0.5 truncate" :class="p.image ? 'text-white/80' : 'text-ink-muted'">
              <MapPin class="w-3.5 h-3.5 shrink-0" />{{ [p.city, p.district].filter(Boolean).join(' — ') || '—' }}
            </p>
          </div>
        </div>

        <div class="p-5 flex-1 flex flex-col gap-4">
          <!-- Occupancy -->
          <div>
            <div class="flex items-center justify-between text-[12.5px] mb-2">
              <span class="font-semibold text-ink-soft">{{ t('properties.occupancy') }}</span>
              <span class="flex items-center gap-2">
                <span class="text-ink-muted num">{{ p.occupied }}/{{ p.units_count }}</span>
                <span class="kpi text-[14px] text-ink num">{{ pct(p.occupancy_rate) }}</span>
              </span>
            </div>
            <div class="h-2 rounded-full bg-surface overflow-hidden">
              <div class="h-full rounded-full bg-gradient-to-r from-brand-400 to-brand-600 transition-all duration-700" :style="{ width: `${Math.min(100, toNum(p.occupancy_rate))}%` }" />
            </div>
          </div>

          <!-- Unit counts -->
          <div class="grid grid-cols-3 gap-2">
            <div class="well px-3 py-2.5">
              <div class="flex items-center gap-1.5 text-[11.5px] text-ink-muted font-medium"><LayoutGrid class="w-3.5 h-3.5" />{{ t('common.units') }}</div>
              <div class="kpi text-[18px] text-ink num mt-0.5">{{ p.units_count }}</div>
            </div>
            <div class="well px-3 py-2.5">
              <div class="flex items-center gap-1.5 text-[11.5px] text-ink-muted font-medium"><KeyRound class="w-3.5 h-3.5" />{{ t('state.occupied') }}</div>
              <div class="kpi text-[18px] text-brand-700 num mt-0.5">{{ p.occupied }}</div>
            </div>
            <div class="well px-3 py-2.5">
              <div class="flex items-center gap-1.5 text-[11.5px] text-ink-muted font-medium"><DoorOpen class="w-3.5 h-3.5" />{{ t('state.vacant') }}</div>
              <div class="kpi text-[18px] text-ink-soft num mt-0.5">{{ p.vacant }}</div>
            </div>
          </div>

          <!-- Year finance -->
          <div class="border-t border-surface-line pt-4">
            <div class="eyebrow mb-2.5">{{ t('properties.financeYear', { year }) }}</div>
            <div class="grid grid-cols-3 gap-3">
              <div class="min-w-0">
                <div class="flex items-center gap-1.5 text-[11.5px] text-ink-muted"><span class="w-2 h-2 rounded-[3px] bg-series-due" />{{ t('fin.due') }}</div>
                <div class="kpi text-[15px] text-ink num mt-1 truncate">{{ money(p.year_due) }}</div>
              </div>
              <div class="min-w-0">
                <div class="flex items-center gap-1.5 text-[11.5px] text-ink-muted"><span class="w-2 h-2 rounded-[3px] bg-series-collected" />{{ t('fin.collected') }}</div>
                <div class="kpi text-[15px] text-collected-text num mt-1 truncate">{{ money(p.collected) }}</div>
              </div>
              <div class="min-w-0">
                <div class="flex items-center gap-1.5 text-[11.5px] text-ink-muted"><span class="w-2 h-2 rounded-[3px] bg-bad" />{{ t('fin.overdue') }}</div>
                <div class="kpi text-[15px] num mt-1 truncate" :class="toNum(p.overdue) ? 'text-bad-text' : 'text-ink-faint'">{{ money(p.overdue) }}</div>
              </div>
            </div>
          </div>
        </div>

        <div class="px-5 py-3 border-t border-surface-line/80 bg-surface-sunken flex items-center justify-between text-[12.5px]">
          <span class="flex items-center gap-1.5 text-ink-muted font-medium">
            <Layers class="w-4 h-4" /><span class="num">{{ p.floors_count }}</span> {{ t('properties.floors') }}
          </span>
          <span class="flex items-center gap-1 font-semibold text-brand-600 opacity-70 group-hover:opacity-100 transition">
            {{ t('common.view') }}<component :is="goIcon" class="w-3.5 h-3.5" />
          </span>
        </div>
      </RouterLink>
    </div>
  </div>
</template>
