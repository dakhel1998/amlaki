<script setup lang="ts">
/** Full lockup: mark + wordmark (+ optional tagline). `tone` adapts the text to dark/light grounds. */
import { useI18n } from 'vue-i18n'
import BrandMark from './BrandMark.vue'

withDefaults(defineProps<{ size?: number; tone?: 'dark' | 'light'; tagline?: boolean }>(), {
  size: 40, tone: 'light', tagline: true,
})
const { t } = useI18n()
</script>

<template>
  <div class="flex items-center gap-3 min-w-0">
    <BrandMark :size="size" />
    <div class="leading-tight min-w-0">
      <div class="font-display font-bold tracking-tight flex items-center gap-1.5"
        :class="tone === 'dark' ? 'text-white' : 'text-ink'" :style="{ fontSize: `${Math.round(size * 0.48)}px` }">
        {{ t('app.name') }}
        <span class="w-1.5 h-1.5 rounded-full bg-accent-400 shadow-[0_0_0_3px_rgba(47,198,238,.18)]" />
      </div>
      <div v-if="tagline" class="text-[11.5px] truncate mt-0.5" :class="tone === 'dark' ? 'text-night-text' : 'text-ink-muted'">
        {{ t('app.tagline') }}
      </div>
    </div>
  </div>
</template>
