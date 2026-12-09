<script setup lang="ts">
import { computed } from 'vue'
import { ArrowUpLeft, ArrowUpRight } from 'lucide-vue-next'
import { useI18n } from 'vue-i18n'
import { money, currency } from '@/utils/format'

const props = withDefaults(defineProps<{
  label: string
  value: string | number | null | undefined
  kind?: 'money' | 'count' | 'pct'
  hint?: string
  icon?: unknown
  tone?: 'brand' | 'good' | 'bad' | 'warn' | 'idle' | 'aqua' | 'cash' | 'due'
  to?: string
  compact?: boolean
}>(), { kind: 'money', tone: 'brand' })
const { locale } = useI18n()

const display = computed(() => {
  if (props.kind === 'pct') return `${Number(props.value ?? 0).toFixed(1).replace(/\.0$/, '')}%`
  if (props.kind === 'count') return String(props.value ?? 0)
  return money(props.value)
})
const toneCls = {
  brand: 'bg-brand-50 text-brand-700 ring-brand-100',
  good: 'bg-good-bg text-good-text ring-good-line/70',
  bad: 'bg-bad-bg text-bad-text ring-bad-line/70',
  warn: 'bg-warn-bg text-warn-text ring-warn-line/70',
  idle: 'bg-idle-bg text-idle-text ring-idle-line/70',
  aqua: 'bg-collected-bg text-collected-text ring-collected-line/70',
  cash: 'bg-cash-bg text-cash-text ring-cash-line/70',
  due: 'bg-due-bg text-due-text ring-due-line/70',
}
const barCls = {
  brand: 'from-brand-300 to-brand-600', good: 'from-good/50 to-good', bad: 'from-bad/50 to-bad',
  warn: 'from-warn/50 to-warn', idle: 'from-idle/50 to-idle', aqua: 'from-collected/50 to-collected',
  cash: 'from-cash/50 to-cash', due: 'from-due/50 to-due',
}
</script>

<template>
  <component :is="to ? 'RouterLink' : 'div'" :to="to"
    class="card group relative overflow-hidden flex flex-col min-w-0 transition-all duration-200"
    :class="[compact ? 'p-4 gap-2' : 'p-5 gap-3', to ? 'hover:shadow-lift hover:-translate-y-0.5 hover:border-surface-strong' : '']">
    <span class="absolute top-0 inset-x-5 h-[3px] rounded-b-full bg-gradient-to-r opacity-0 transition-opacity group-hover:opacity-100" :class="barCls[tone]" />
    <div class="flex items-center gap-2.5">
      <span v-if="icon" class="w-9 h-9 rounded-xl flex items-center justify-center shrink-0 ring-1 ring-inset" :class="toneCls[tone]">
        <component :is="icon" class="w-[18px] h-[18px]" :stroke-width="2" />
      </span>
      <span class="text-[12.5px] text-ink-muted font-semibold leading-5 flex-1 min-w-0">{{ label }}</span>
      <component :is="locale === 'ar' ? ArrowUpLeft : ArrowUpRight" v-if="to"
        class="w-4 h-4 text-ink-faint opacity-0 -translate-y-0.5 transition-all group-hover:opacity-100 group-hover:translate-y-0" />
    </div>
    <div class="flex items-baseline gap-1.5 min-w-0">
      <span class="kpi text-ink num leading-none truncate" :class="compact ? 'text-[21px]' : 'text-[26px]'">{{ display }}</span>
      <span v-if="kind === 'money'" class="text-[12px] font-semibold text-ink-faint">{{ currency() }}</span>
    </div>
    <div v-if="hint || $slots.default" class="text-[12px] text-ink-muted leading-5"><slot>{{ hint }}</slot></div>
  </component>
</template>
