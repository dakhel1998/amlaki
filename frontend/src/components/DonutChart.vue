<script setup lang="ts">
import { computed } from 'vue'
import { Doughnut } from 'vue-chartjs'
import { Chart as ChartJS, ArcElement, Tooltip, type ChartOptions } from 'chart.js'
import { useI18n } from 'vue-i18n'
import { money, currency } from '@/utils/format'
import { tooltipTheme } from '@/utils/chartTheme'

ChartJS.register(ArcElement, Tooltip)

const props = withDefaults(defineProps<{
  items: { label: string; value: number | string; color: string }[]
  center?: string
  centerLabel?: string
  isMoney?: boolean
  size?: number
  vertical?: boolean
}>(), { size: 176, isMoney: true })
const { locale } = useI18n()

const total = computed(() => props.items.reduce((s, i) => s + Number(i.value), 0))
const data = computed(() => ({
  labels: props.items.map((i) => i.label),
  datasets: [{
    data: props.items.map((i) => Number(i.value)),
    backgroundColor: props.items.map((i) => i.color),
    hoverBackgroundColor: props.items.map((i) => i.color),
    borderColor: '#ffffff',
    borderWidth: 3,
    borderRadius: 6,
    spacing: 1,
    hoverOffset: 5,
  }],
}))
const options = computed<ChartOptions<'doughnut'>>(() => ({
  responsive: true,
  maintainAspectRatio: false,
  cutout: '78%',
  animation: { duration: 600 },
  plugins: {
    legend: { display: false },
    tooltip: {
      ...tooltipTheme(locale.value === 'ar'),
      callbacks: {
        label: (c) => ` ${c.label}:  ${props.isMoney ? `${money(c.raw as number)} ${currency()}` : c.raw}`,
      },
    },
  },
}))
function share(v: number | string) {
  return total.value ? `${((Number(v) / total.value) * 100).toFixed(0)}%` : '0%'
}
</script>

<template>
  <div class="flex items-center gap-6" :class="vertical ? 'flex-col' : 'flex-col sm:flex-row'">
    <div class="relative shrink-0" :style="{ width: `${size}px`, height: `${size}px` }">
      <div class="absolute inset-[14%] rounded-full bg-surface-sunken" />
      <Doughnut :data="data" :options="options" />
      <div v-if="center" class="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
        <span class="kpi text-[26px] text-ink num leading-none">{{ center }}</span>
        <span v-if="centerLabel" class="text-[11.5px] text-ink-muted mt-1.5 font-medium">{{ centerLabel }}</span>
      </div>
    </div>
    <ul class="flex-1 w-full space-y-1">
      <li v-for="i in items" :key="i.label" class="flex items-center gap-2.5 text-[13px] rounded-lg px-2 py-1.5 hover:bg-surface-sunken">
        <span class="w-2.5 h-2.5 rounded-[4px] shrink-0" :style="{ background: i.color }" />
        <span class="text-ink-soft flex-1 font-medium">{{ i.label }}</span>
        <span class="num font-semibold text-ink">{{ isMoney ? money(i.value) : i.value }}</span>
        <span class="num text-[11.5px] text-ink-muted w-10 text-end">{{ share(i.value) }}</span>
      </li>
    </ul>
  </div>
</template>
