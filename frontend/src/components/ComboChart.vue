<script setup lang="ts">
/**
 * Bars for one measure + a smooth line with a soft area for a second measure of the SAME unit
 * (one shared axis — never a dual axis). Used for "due vs actually received".
 */
import { computed } from 'vue'
import { Bar } from 'vue-chartjs'
import {
  Chart as ChartJS, BarElement, BarController, LineController, LineElement, PointElement, Filler, CategoryScale,
  LinearScale, Tooltip, type ChartOptions, type ScriptableContext,
} from 'chart.js'
import { useI18n } from 'vue-i18n'
import { compact, money, currency } from '@/utils/format'
import { categoryAxisTheme, swatch, tooltipTheme, valueAxisTheme } from '@/utils/chartTheme'

ChartJS.register(BarElement, BarController, LineController, LineElement, PointElement, Filler, CategoryScale, LinearScale, Tooltip)

interface S { label: string; data: (number | string)[]; color: string }
const props = withDefaults(defineProps<{ labels: string[]; bars: S; line: S; height?: number; highlight?: number }>(), {
  height: 300, highlight: -1,
})
const emit = defineEmits<{ select: [index: number] }>()
const { locale } = useI18n()

function barFill(ctx: ScriptableContext<'bar'>) {
  const { chart, dataIndex } = ctx
  const area = chart.chartArea
  const c = props.bars.color
  if (!area) return c
  const g = chart.ctx.createLinearGradient(0, area.bottom, 0, area.top)
  const dim = props.highlight >= 0 && dataIndex !== props.highlight
  g.addColorStop(0, `${c}${dim ? '59' : 'a6'}`)
  g.addColorStop(1, `${c}${dim ? '99' : 'ff'}`)
  return g
}
function areaFill(ctx: ScriptableContext<'line'>) {
  const { chart } = ctx
  const area = chart.chartArea
  const c = props.line.color
  if (!area) return `${c}22`
  const g = chart.ctx.createLinearGradient(0, area.top, 0, area.bottom)
  g.addColorStop(0, `${c}40`)
  g.addColorStop(1, `${c}00`)
  return g
}

const data = computed(() => ({
  labels: props.labels,
  datasets: [
    {
      type: 'line' as const,
      label: props.line.label,
      data: props.line.data.map(Number),
      borderColor: props.line.color,
      backgroundColor: areaFill,
      fill: 'origin',
      tension: 0.35,
      cubicInterpolationMode: 'monotone' as const,
      borderWidth: 2.5,
      pointRadius: 3.5,
      pointHoverRadius: 6,
      pointBackgroundColor: '#ffffff',
      pointBorderColor: props.line.color,
      pointBorderWidth: 2,
      order: 0,
    },
    {
      type: 'bar' as const,
      label: props.bars.label,
      data: props.bars.data.map(Number),
      backgroundColor: barFill,
      hoverBackgroundColor: props.bars.color,
      borderRadius: 7,
      borderSkipped: 'start' as const,
      maxBarThickness: 26,
      categoryPercentage: 0.62,
      barPercentage: 0.9,
      order: 1,
    },
  ],
}))

const options = computed<ChartOptions<'bar'>>(() => {
  const rtl = locale.value === 'ar'
  const v = valueAxisTheme()
  return {
    responsive: true,
    maintainAspectRatio: false,
    animation: { duration: 650, easing: 'easeOutQuart' },
    interaction: { mode: 'index', intersect: false },
    onClick: (_e, els) => { if (els.length) emit('select', els[0].index) },
    onHover: (e, els) => {
      const target = e.native?.target as HTMLElement | undefined
      if (target) target.style.cursor = els.length ? 'pointer' : 'default'
    },
    scales: {
      x: { ...categoryAxisTheme(), reverse: rtl },
      y: { ...v, position: rtl ? 'right' : 'left', ticks: { ...v.ticks, callback: (x: string | number) => compact(x) } },
    },
    plugins: {
      legend: { display: false },
      tooltip: {
        ...tooltipTheme(rtl),
        itemSort: (a, b) => b.datasetIndex - a.datasetIndex,
        callbacks: {
          label: (c) => ` ${c.dataset.label}:  ${money(c.raw as number)} ${currency()}`,
          labelColor: (c) => swatch(c.datasetIndex === 0 ? props.line.color : props.bars.color),
          labelPointStyle: () => ({ pointStyle: 'rectRounded', rotation: 0 }),
        },
      },
    },
  }
})
</script>

<template>
  <div>
    <div class="flex flex-wrap items-center gap-x-5 gap-y-1.5 mb-4">
      <span class="inline-flex items-center gap-2 text-[12.5px] font-medium text-ink-soft">
        <span class="w-2.5 h-2.5 rounded-[4px]" :style="{ background: bars.color }" />{{ bars.label }}
      </span>
      <span class="inline-flex items-center gap-2 text-[12.5px] font-medium text-ink-soft">
        <span class="relative w-5 h-2.5 flex items-center">
          <span class="absolute inset-x-0 h-[2.5px] rounded-full" :style="{ background: line.color }" />
          <span class="relative mx-auto w-2 h-2 rounded-full bg-white border-2" :style="{ borderColor: line.color }" />
        </span>{{ line.label }}
      </span>
    </div>
    <div :style="{ height: `${height}px` }" class="relative">
      <Bar :data="(data as any)" :options="options" />
    </div>
  </div>
</template>
