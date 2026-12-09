<script setup lang="ts">
import { X } from 'lucide-vue-next'
import { onBeforeUnmount, watch } from 'vue'

const props = withDefaults(defineProps<{ open: boolean; title?: string; subtitle?: string; size?: 'sm' | 'md' | 'lg' | 'xl' }>(), {
  size: 'md',
})
const emit = defineEmits<{ close: [] }>()

function onKey(e: KeyboardEvent) { if (e.key === 'Escape') emit('close') }
watch(() => props.open, (o) => {
  if (o) window.addEventListener('keydown', onKey)
  else window.removeEventListener('keydown', onKey)
}, { immediate: true })
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))

const widths = { sm: 'sm:max-w-md', md: 'sm:max-w-xl', lg: 'sm:max-w-3xl', xl: 'sm:max-w-5xl' }
</script>

<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="open" class="fixed inset-0 z-50 flex items-end sm:items-center justify-center p-0 sm:p-6 no-print">
        <div class="modal-scrim absolute inset-0 bg-ink/20 backdrop-blur-[3px]" @click="emit('close')" />
        <div
          class="modal-box relative w-full bg-white rounded-t-3xl sm:rounded-3xl shadow-pop max-h-[92vh] flex flex-col overflow-hidden"
          :class="widths[size]" role="dialog" aria-modal="true"
        >
          <div v-if="title" class="flex items-start justify-between gap-3 px-6 pt-5 pb-4 border-b border-surface-line/80">
            <div class="min-w-0">
              <h3 class="font-display font-semibold text-[17px] leading-7 text-ink">{{ title }}</h3>
              <p v-if="subtitle" class="text-[12.5px] text-ink-muted">{{ subtitle }}</p>
              <slot name="header" />
            </div>
            <button class="w-8 h-8 shrink-0 rounded-lg flex items-center justify-center text-ink-muted hover:bg-surface hover:text-ink transition"
              :aria-label="$t('common.close')" @click="emit('close')">
              <X class="w-[18px] h-[18px]" />
            </button>
          </div>
          <div class="px-6 py-5 overflow-y-auto"><slot /></div>
          <div v-if="$slots.footer" class="flex flex-wrap justify-end gap-2 px-6 py-4 border-t border-surface-line/80 bg-surface-sunken">
            <slot name="footer" />
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.modal-enter-active, .modal-leave-active { transition: opacity .2s ease; }
.modal-enter-active .modal-box, .modal-leave-active .modal-box { transition: transform .25s cubic-bezier(.2,.8,.2,1), opacity .2s ease; }
.modal-enter-from, .modal-leave-to { opacity: 0; }
.modal-enter-from .modal-box, .modal-leave-to .modal-box { transform: translateY(14px) scale(.98); opacity: 0; }
</style>
