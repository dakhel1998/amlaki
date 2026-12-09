<script setup lang="ts">
/** Year + property selectors used at the top of dashboard-like pages. */
import { computed } from 'vue'
import { store } from '@/store'

const props = withDefaults(defineProps<{ years?: number[]; showYear?: boolean }>(), { showYear: true })
const year = defineModel<number>('year')
const property = defineModel<number | ''>('property', { default: '' })

const yearOptions = computed(() => {
  const now = new Date().getFullYear()
  const set = new Set<number>(props.years || [])
  for (let y = now - 3; y <= now + 2; y++) set.add(y)
  return [...set].sort((a, b) => b - a)
})
</script>

<template>
  <select v-if="showYear" v-model.number="year" class="input input-sm w-auto min-w-[96px]" :aria-label="$t('common.year')">
    <option v-for="y in yearOptions" :key="y" :value="y">{{ y }}</option>
  </select>
  <select v-model="property" class="input input-sm w-auto min-w-[180px]" :aria-label="$t('common.property')">
    <option value="">{{ $t('common.allProperties') }}</option>
    <option v-for="p in store.properties" :key="p.id" :value="p.id">{{ p.name }}</option>
  </select>
</template>
