<script setup lang="ts">
import { computed } from 'vue'
import { Bar } from 'vue-chartjs'
import {
  Chart as ChartJS, BarElement, CategoryScale, LinearScale, Tooltip, type ChartOptions, type ChartData,
  type ScriptableContext,
} from 'chart.js'
import { useI18n } from 'vue-i18n'
import { compact, money, currency } from '@/utils/format'
import { categoryAxisTheme, swatch, tooltipTheme, valueAxisTheme } from '@/utils/chartTheme'

ChartJS.register(BarElement, CategoryScale, LinearScale, Tooltip)

export interface Series { label: string; data: (number | string)[]; color: string }
const props = withDefaults(defineProps<{
  labels: string[]
  series: Series[]
  height?: number
  horizontal?: boolean
  stacked?: boolean
  legend?: boolean
}>(), { height: 280, legend: true })
const emit = defineEmits<{ select: [index: number] }>()
const { locale } = useI18n()

/** Soft gradient: full colour at the bar end, lighter towards the baseline. */
function fill(color: string) {
  return (ctx: ScriptableContext<'bar'>) => {
    const { chart } = ctx
    const area = chart.chartArea
    if (!area) return color
    const rtl = props.horizontal && locale.value === 'ar'
    const g = props.horizontal
      ? chart.ctx.createLinearGradient(rtl ? area.right : area.left, 0, rtl ? area.left : area.right, 0)
      : chart.ctx.createLinearGradient(0, area.bottom, 0, area.top)
    g.addColorStop(0, `${color}c7`)
    g.addColorStop(1, color)
    return g
  }
}

const data = computed<ChartData<'bar'>>(() => ({
  labels: props.labels,
  datasets: props.series.map((s) => ({
    label: s.label,
    data: s.data.map(Number),
    backgroundColor: fill(s.color),
    hoverBackgroundColor: s.color,
    borderRadius: props.stacked ? 4 : 7,
    borderSkipped: 'start',
    maxBarThickness: props.horizontal ? 14 : 16,
    categoryPercentage: props.horizontal ? 0.7 : 0.6,
    barPercentage: 0.84,
    borderColor: '#ffffff',
    borderWidth: props.stacked ? { top: 2 } : 0,
  })),
}))

const options = computed<ChartOptions<'bar'>>(() => {
  const rtl = locale.value === 'ar'
  const v = valueAxisTheme()
  const valueAxis = { ...v, stacked: props.stacked, ticks: { ...v.ticks, callback: (x: string | number) => compact(x) } }
  const catAxis = { ...categoryAxisTheme(), stacked: props.stacked, reverse: rtl && !props.horizontal }
  return {
    responsive: true,
    maintainAspectRatio: false,
    animation: { duration: 600, easing: 'easeOutQuart' },
    indexAxis: props.horizontal ? 'y' : 'x',
    interaction: { mode: 'index', intersect: false },
    onClick: (_e, els) => { if (els.length) emit('select', els[0].index) },
    onHover: (e, els) => {
      const target = e.native?.target as HTMLElement | undefined
      if (target) target.style.cursor = els.length ? 'pointer' : 'default'
    },
    scales: props.horizontal
      ? { x: { ...valueAxis, reverse: rtl }, y: { ...catAxis, position: rtl ? 'right' : 'left' } }
      : { x: catAxis, y: { ...valueAxis, position: rtl ? 'right' : 'left' } },
    plugins: {
      legend: { display: false },
      tooltip: {
        ...tooltipTheme(rtl),
        callbacks: {
          label: (c) => ` ${c.dataset.label}:  ${money(c.raw as number)} ${currency()}`,
          labelPointStyle: () => ({ pointStyle: 'rectRounded', rotation: 0 }),
          labelColor: (c) => swatch(props.series[c.datasetIndex]?.color || '#999'),
        },
      },
    },
  }
})
</script>

<template>
  <div>
    <div v-if="legend && series.length > 1" class="flex flex-wrap items-center gap-x-4 gap-y-1.5 mb-4">
      <span v-for="s in series" :key="s.label" class="inline-flex items-center gap-2 text-[12.5px] font-medium text-ink-soft">
        <span class="w-2.5 h-2.5 rounded-[4px]" :style="{ background: s.color }" />{{ s.label }}
      </span>
    </div>
    <div :style="{ height: `${height}px` }" class="relative">
      <Bar :data="data" :options="options" />
    </div>
  </div>
</template>
