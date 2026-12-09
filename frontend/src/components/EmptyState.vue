<script setup lang="ts">
import Illustration from './Illustration.vue'
defineProps<{ title: string; hint?: string; icon?: unknown }>()
</script>

<template>
  <div class="flex flex-col items-center justify-center text-center py-12 px-4">
    <div class="relative mb-3">
      <Illustration name="empty" class="w-[132px] h-auto" />
      <span v-if="icon" class="absolute -bottom-1 end-2 w-9 h-9 rounded-xl bg-white border border-surface-line shadow-card flex items-center justify-center text-brand-600">
        <component :is="icon" class="w-[18px] h-[18px]" />
      </span>
    </div>
    <div class="font-display font-semibold text-ink text-[15px]">{{ title }}</div>
    <div v-if="hint" class="text-[13px] text-ink-muted mt-1.5 max-w-sm leading-6">{{ hint }}</div>
    <div v-if="$slots.default" class="mt-5"><slot /></div>
  </div>
</template>
