<script setup lang="ts">
import { ArrowRight, ArrowLeft } from 'lucide-vue-next'
import { useI18n } from 'vue-i18n'
defineProps<{ title: string; subtitle?: string; back?: string }>()
const { locale } = useI18n()
</script>

<template>
  <div class="flex flex-wrap items-end justify-between gap-x-4 gap-y-3 mb-6 pt-2">
    <div class="flex items-start gap-3 min-w-0">
      <RouterLink v-if="back" :to="back"
        class="mt-1 w-9 h-9 shrink-0 rounded-xl bg-white border border-surface-line shadow-xs flex items-center justify-center text-ink-soft hover:text-ink hover:border-surface-strong transition no-print"
        :aria-label="$t('common.back')">
        <ArrowRight v-if="locale === 'ar'" class="w-4 h-4" /><ArrowLeft v-else class="w-4 h-4" />
      </RouterLink>
      <div class="min-w-0">
        <h1 class="font-display text-[24px] sm:text-[26px] font-semibold text-ink leading-tight truncate">{{ title }}</h1>
        <p v-if="subtitle" class="text-[13.5px] text-ink-muted mt-1">{{ subtitle }}</p>
        <slot name="meta" />
      </div>
    </div>
    <div class="flex flex-wrap items-center gap-2 no-print"><slot /></div>
  </div>
</template>
