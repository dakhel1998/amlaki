<script setup lang="ts">
import { CheckCircle2, AlertTriangle, Clock, CircleDashed, CircleDot, FileClock, RefreshCw, Ban, CalendarClock } from 'lucide-vue-next'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

/** Status is always shown as icon + label (never colour alone). */
const props = defineProps<{ state: string | null | undefined }>()
const { t } = useI18n()

const G = 'bg-good-bg text-good-text ring-good-line/70'
const B = 'bg-bad-bg text-bad-text ring-bad-line/70'
const W = 'bg-warn-bg text-warn-text ring-warn-line/70'
const I = 'bg-idle-bg text-idle-text ring-idle-line/70'
const P = 'bg-brand-50 text-brand-700 ring-brand-200/70'
const map: Record<string, { cls: string; icon: unknown }> = {
  paid: { cls: G, icon: CheckCircle2 },
  good: { cls: G, icon: CheckCircle2 },
  active: { cls: G, icon: CheckCircle2 },
  occupied: { cls: P, icon: CircleDot },
  overdue: { cls: B, icon: AlertTriangle },
  late: { cls: B, icon: AlertTriangle },
  partial: { cls: W, icon: CircleDashed },
  due_today: { cls: W, icon: Clock },
  due_soon: { cls: W, icon: Clock },
  upcoming: { cls: P, icon: CalendarClock },
  draft: { cls: I, icon: FileClock },
  vacant: { cls: I, icon: CircleDashed },
  expired: { cls: I, icon: Ban },
  terminated: { cls: I, icon: Ban },
  renewed: { cls: P, icon: RefreshCw },
}
const m = computed(() => map[props.state || ''] || { cls: I, icon: CircleDashed })
</script>

<template>
  <span v-if="state" class="chip" :class="m.cls">
    <component :is="m.icon" class="w-3.5 h-3.5" :stroke-width="2.2" />
    {{ t(`state.${state}`) }}
  </span>
</template>
