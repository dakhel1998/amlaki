<script setup lang="ts">
/**
 * Amlaki mark — three buildings of rising height that also read as a growth chart,
 * with a cyan trend line above them: property + financial performance in one symbol.
 */
withDefaults(defineProps<{ size?: number }>(), { size: 40 })
const gid = `bm-${Math.random().toString(36).slice(2, 8)}`
</script>

<template>
  <svg :width="size" :height="size" viewBox="0 0 48 48" fill="none" aria-hidden="true" class="shrink-0">
    <defs>
      <linearGradient :id="`${gid}-tile`" x1="4" y1="2" x2="44" y2="48" gradientUnits="userSpaceOnUse">
        <stop stop-color="#5a86f7" />
        <stop offset=".45" stop-color="#2457e6" />
        <stop offset="1" stop-color="#14307f" />
      </linearGradient>
      <linearGradient :id="`${gid}-hl`" x1="24" y1="0" x2="24" y2="24" gradientUnits="userSpaceOnUse">
        <stop stop-color="#fff" stop-opacity=".35" />
        <stop offset="1" stop-color="#fff" stop-opacity="0" />
      </linearGradient>
      <linearGradient :id="`${gid}-line`" x1="11" y1="22" x2="36" y2="7" gradientUnits="userSpaceOnUse">
        <stop stop-color="#a9e9fb" />
        <stop offset="1" stop-color="#2fc6ee" />
      </linearGradient>
    </defs>

    <rect width="48" height="48" rx="13" :fill="`url(#${gid}-tile)`" />
    <rect x=".6" y=".6" width="46.8" height="46.8" rx="12.4" :stroke="`url(#${gid}-hl)`" stroke-width="1.2" />

    <!-- buildings / bars -->
    <rect x="10.5" y="25.5" width="7.6" height="11" rx="2" fill="#fff" fill-opacity=".55" />
    <rect x="20.2" y="19" width="7.6" height="17.5" rx="2" fill="#fff" fill-opacity=".82" />
    <rect x="29.9" y="12.5" width="7.6" height="24" rx="2" fill="#fff" />
    <!-- windows -->
    <g fill="#2457e6">
      <rect x="22.4" y="22.6" width="3.2" height="2" rx=".6" fill-opacity=".35" />
      <rect x="22.4" y="27" width="3.2" height="2" rx=".6" fill-opacity=".35" />
      <rect x="32.1" y="16.2" width="3.2" height="2" rx=".6" fill-opacity=".4" />
      <rect x="32.1" y="20.6" width="3.2" height="2" rx=".6" fill-opacity=".4" />
      <rect x="32.1" y="25" width="3.2" height="2" rx=".6" fill-opacity=".4" />
    </g>
    <!-- ground -->
    <rect x="8.5" y="37.6" width="31" height="1.8" rx=".9" fill="#fff" fill-opacity=".4" />
    <!-- growth line -->
    <path d="M11.5 21.2 21.4 14.6 33.4 7.8" :stroke="`url(#${gid}-line)`" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" />
    <circle cx="33.6" cy="7.7" r="2.4" fill="#d3f4fd" />
  </svg>
</template>
