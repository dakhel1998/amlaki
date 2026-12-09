<script setup lang="ts">
import { CheckCircle2, AlertCircle, AlertTriangle } from 'lucide-vue-next'
import { toasts, confirmState, closeConfirm } from '@/composables/ui'
import Modal from '@/components/Modal.vue'
</script>

<template>
  <RouterView />

  <div class="fixed bottom-4 inset-x-0 mx-auto z-[60] flex flex-col gap-2 w-[min(92vw,420px)] no-print">
    <TransitionGroup name="toast">
      <div
        v-for="t in toasts" :key="t.id" role="status"
        class="flex items-start gap-3 rounded-2xl ps-3 pe-4 py-3 shadow-pop text-[13.5px] text-ink bg-white/95 backdrop-blur border border-surface-line"
      >
        <span class="w-7 h-7 rounded-lg flex items-center justify-center shrink-0"
          :class="t.kind === 'error' ? 'bg-bad-bg text-bad-text' : 'bg-good-bg text-good-text'">
          <AlertCircle v-if="t.kind === 'error'" class="w-4 h-4" />
          <CheckCircle2 v-else class="w-4 h-4" />
        </span>
        <span class="pt-1 leading-5">{{ t.text }}</span>
      </div>
    </TransitionGroup>
  </div>

  <Modal :open="confirmState.open" size="sm" @close="closeConfirm(false)">
    <div class="flex items-start gap-4 pt-1">
      <span class="w-11 h-11 rounded-2xl flex items-center justify-center shrink-0"
        :class="confirmState.danger ? 'bg-bad-bg text-bad-text' : 'bg-brand-50 text-brand-600'">
        <AlertTriangle class="w-5 h-5" />
      </span>
      <p class="text-ink text-[15px] leading-7 pt-1.5">{{ confirmState.text }}</p>
    </div>
    <template #footer>
      <button class="btn-secondary" @click="closeConfirm(false)">{{ $t('common.cancel') }}</button>
      <button :class="confirmState.danger ? 'btn-danger' : 'btn-primary'" @click="closeConfirm(true)">
        {{ $t('common.confirm') }}
      </button>
    </template>
  </Modal>
</template>

<style>
.toast-enter-active, .toast-leave-active { transition: all .2s ease; }
.toast-enter-from, .toast-leave-to { opacity: 0; transform: translateY(8px); }
</style>
