<script setup lang="ts">
defineProps<{ title?: string; subtitle?: string; icon?: unknown; flush?: boolean }>()
</script>

<template>
  <section class="card min-w-0 flex flex-col">
    <header v-if="title || $slots.actions" class="card-header">
      <div class="flex items-center gap-2.5 min-w-0">
        <span v-if="icon" class="w-8 h-8 rounded-lg bg-surface-sunken border border-surface-line flex items-center justify-center text-ink-soft shrink-0">
          <component :is="icon" class="w-4 h-4" />
        </span>
        <div class="min-w-0">
          <h2 class="card-title truncate">{{ title }}</h2>
          <p v-if="subtitle" class="text-[12px] text-ink-muted leading-5 truncate">{{ subtitle }}</p>
        </div>
      </div>
      <div class="flex items-center gap-2 shrink-0"><slot name="actions" /></div>
    </header>
    <div class="flex-1" :class="flush ? '' : 'card-body'"><slot /></div>
  </section>
</template>
