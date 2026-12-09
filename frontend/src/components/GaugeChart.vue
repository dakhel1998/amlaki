<script setup lang="ts">
/** Semicircle gauge (pure SVG) — one headline ratio, e.g. collection or occupancy rate. */
import { computed } from 'vue'

const props = withDefaults(defineProps<{
  value: number | string | null | undefined
  label?: string
  caption?: string
  color?: string
  track?: string
  size?: number
  dark?: boolean
}>(), { color: '#2457e6', track: '#e9edf3', size: 220 })

const pct = computed(() => Math.max(0, Math.min(100, Number(props.value) || 0)))
const R = 80
const C = Math.PI * R
const dash = computed(() => `${(pct.value / 100) * C} ${C}`)
/** Needle-tip dot position along the arc (0% = left end, 100% = right end, drawn LTR). */
const tip = computed(() => {
  const a = Math.PI * (1 - pct.value / 100)
  return { x: 100 + R * Math.cos(a), y: 100 - R * Math.sin(a) }
})
const gid = `g-${Math.random().toString(36).slice(2, 8)}`
const ticks = [0, 25, 50, 75, 100].map((p) => {
  const a = Math.PI * (1 - p / 100)
  return { x1: 100 + 92 * Math.cos(a), y1: 100 - 92 * Math.sin(a), x2: 100 + 97 * Math.cos(a), y2: 100 - 97 * Math.sin(a) }
})
</script>

<template>
  <div class="relative mx-auto" :style="{ width: `${size}px` }">
    <!-- the gauge always fills left→right regardless of page direction -->
    <svg viewBox="0 0 200 112" class="w-full overflow-visible" dir="ltr" aria-hidden="true">
      <defs>
        <linearGradient :id="gid" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0" :stop-color="color" stop-opacity=".55" />
          <stop offset="1" :stop-color="color" />
        </linearGradient>
      </defs>
      <line v-for="(tk, i) in ticks" :key="i" :x1="tk.x1" :y1="tk.y1" :x2="tk.x2" :y2="tk.y2"
        :stroke="dark ? 'rgba(255,255,255,.3)' : '#cfd6e2'" stroke-width="1.5" stroke-linecap="round" />
      <path d="M20 100 A80 80 0 0 1 180 100" fill="none" :stroke="dark ? 'rgba(255,255,255,.12)' : track" stroke-width="14" stroke-linecap="round" />
      <path d="M20 100 A80 80 0 0 1 180 100" fill="none" :stroke="`url(#${gid})`" stroke-width="14" stroke-linecap="round"
        :stroke-dasharray="dash" class="transition-[stroke-dasharray] duration-700 ease-out" />
      <circle v-if="pct > 0" :cx="tip.x" :cy="tip.y" r="6.5" :fill="dark ? '#12286b' : '#fff'" :stroke="color" stroke-width="3" />
    </svg>
    <div class="absolute inset-x-0 bottom-0 flex flex-col items-center">
      <span class="kpi num leading-none" :class="dark ? 'text-white' : 'text-ink'" :style="{ fontSize: `${Math.round(size / 7.2)}px` }">{{ pct.toFixed(1).replace(/\.0$/, '') }}%</span>
      <span v-if="label" class="text-[12px] font-semibold mt-1.5" :class="dark ? 'text-white/70' : 'text-ink-muted'">{{ label }}</span>
    </div>
    <div v-if="caption" class="text-center text-[11.5px] mt-2" :class="dark ? 'text-white/55' : 'text-ink-faint'">{{ caption }}</div>
  </div>
</template>
