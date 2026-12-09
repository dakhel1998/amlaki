<script setup lang="ts">
import { AlertTriangle, Clock, FileWarning, FileX2 } from 'lucide-vue-next'
import { onMounted, onBeforeUnmount, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import { api } from '@/api'
import { store } from '@/store'
import { fmtDate, money } from '@/utils/format'

interface Notif {
  id: number; kind: string; date: string; is_read: boolean; tenant: number | null; contract: number | null
  data: Record<string, string | number>
}
const emit = defineEmits<{ close: [] }>()
const { t } = useI18n()
const router = useRouter()
const items = ref<Notif[]>([])
const loading = ref(true)
const root = ref<HTMLElement>()

const icons: Record<string, unknown> = {
  payment_overdue: AlertTriangle, payment_due_soon: Clock, lease_ending_soon: FileWarning, lease_ended: FileX2,
}
const tones: Record<string, string> = {
  payment_overdue: 'text-bad-text bg-bad-bg', payment_due_soon: 'text-warn-text bg-warn-bg',
  lease_ending_soon: 'text-brand-700 bg-brand-50', lease_ended: 'text-idle-text bg-idle-bg',
}

function text(n: Notif) {
  const d = n.data
  return t(`notifications.${n.kind}`, {
    ...d,
    amount: money(d.amount as string),
    due_date: fmtDate(d.due_date as string),
    end_date: fmtDate(d.end_date as string),
  })
}

async function load() {
  loading.value = true
  const { data } = await api.get('/notifications/')
  items.value = data.results
  store.unread = data.unread
  loading.value = false
}

async function open(n: Notif) {
  if (!n.is_read) {
    await api.post(`/notifications/${n.id}/read/`)
    store.unread = Math.max(0, store.unread - 1)
  }
  emit('close')
  if (n.kind.startsWith('payment') && n.tenant) router.push(`/tenants/${n.tenant}`)
  else if (n.contract) router.push(`/contracts/${n.contract}`)
}

async function readAll() {
  await api.post('/notifications/read-all/')
  items.value.forEach((n) => (n.is_read = true))
  store.unread = 0
}

function outside(e: MouseEvent) {
  if (root.value && !root.value.contains(e.target as Node)) emit('close')
}
onMounted(() => {
  load()
  setTimeout(() => document.addEventListener('click', outside), 0)
})
onBeforeUnmount(() => document.removeEventListener('click', outside))
</script>

<template>
  <div
    ref="root"
    class="absolute end-0 top-12 w-[min(92vw,410px)] bg-white rounded-2xl border border-surface-line shadow-pop z-50 overflow-hidden animate-rise"
  >
    <div class="flex items-center justify-between px-5 py-3.5 border-b border-surface-line bg-surface-sunken">
      <div class="font-display font-semibold text-[15px] flex items-center gap-2">{{ t('notifications.title') }}
        <span v-if="store.unread" class="chip bg-brand-600 text-white ring-0 h-5 px-2 num">{{ store.unread }}</span></div>
      <button v-if="store.unread" class="text-xs link" @click="readAll">{{ t('notifications.markAll') }}</button>
    </div>
    <div class="max-h-[60vh] overflow-y-auto">
      <div v-if="loading" class="p-6 text-center text-sm text-ink-muted">{{ t('common.loading') }}</div>
      <div v-else-if="!items.length" class="p-6 text-center text-sm text-ink-muted">{{ t('notifications.empty') }}</div>
      <button
        v-for="n in items" v-else :key="n.id"
        class="w-full flex items-start gap-3 px-5 py-3.5 text-start border-b border-surface-line/70 last:border-0 hover:bg-brand-50/40 transition-colors"
        :class="n.is_read ? 'opacity-60' : ''" @click="open(n)"
      >
        <span class="w-9 h-9 rounded-xl flex items-center justify-center shrink-0" :class="tones[n.kind]">
          <component :is="icons[n.kind]" class="w-4 h-4" />
        </span>
        <span class="flex-1 text-[13px] leading-6 text-ink">
          {{ text(n) }}
          <span class="block text-[11.5px] text-ink-muted">{{ n.data.property }}</span>
        </span>
        <span v-if="!n.is_read" class="w-2 h-2 rounded-full bg-brand-500 mt-2 shrink-0" />
      </button>
    </div>
  </div>
</template>
