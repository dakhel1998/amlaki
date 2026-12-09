import { reactive } from 'vue'
import { errorMessage } from '@/api'
import { i18n } from '@/i18n'

export interface Toast { id: number; kind: 'success' | 'error'; text: string }
export const toasts = reactive<Toast[]>([])
let seq = 0

export function toast(text: string, kind: Toast['kind'] = 'success') {
  const id = ++seq
  toasts.push({ id, kind, text })
  setTimeout(() => {
    const i = toasts.findIndex((t) => t.id === id)
    if (i >= 0) toasts.splice(i, 1)
  }, kind === 'error' ? 6000 : 3000)
}

export function toastError(e: unknown) {
  toast(errorMessage(e, i18n.global.locale.value), 'error')
}

export const confirmState = reactive({
  open: false,
  text: '',
  danger: false,
  resolve: null as null | ((v: boolean) => void),
})

export function confirmDialog(text: string, danger = false): Promise<boolean> {
  confirmState.open = true
  confirmState.text = text
  confirmState.danger = danger
  return new Promise((resolve) => { confirmState.resolve = resolve })
}

export function closeConfirm(v: boolean) {
  confirmState.open = false
  confirmState.resolve?.(v)
  confirmState.resolve = null
}
