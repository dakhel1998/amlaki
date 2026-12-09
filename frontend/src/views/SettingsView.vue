<script setup lang="ts">
import {
  Download, Upload, CheckCircle2, AlertTriangle, Building, BellRing, FileUp, KeyRound, History, FileSpreadsheet,
  X, Lock, MessageCircle, Plus, Pencil, Trash2, CircleDot, Loader2,
} from 'lucide-vue-next'
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, download, setToken } from '@/api'
import PageHeader from '@/components/PageHeader.vue'
import EmptyState from '@/components/EmptyState.vue'
import { loadProperties } from '@/store'
import { initials, tint } from '@/utils/format'
import { toast, toastError } from '@/composables/ui'

/* eslint-disable @typescript-eslint/no-explicit-any */
const { t, te } = useI18n()
type Tab = 'general' | 'alerts' | 'import' | 'account' | 'audit'
const tab = ref<Tab>('general')
const s = reactive<any>({})
const loaded = ref(false)
const busy = ref(false)
const importFile = ref<File | null>(null)
const dragging = ref(false)
const dryRun = ref(true)
const importResult = ref<any>(null)
const pw = reactive({ current_password: '', new_password: '' })
const logs = ref<any[] | null>(null)
const templateEl = ref<HTMLTextAreaElement | null>(null)

const tabs: { k: Tab; icon: unknown; hint: string }[] = [
  { k: 'general', icon: Building, hint: 'generalHint' },
  { k: 'alerts', icon: BellRing, hint: 'alertsHint' },
  { k: 'import', icon: FileUp, hint: 'importSub' },
  { k: 'account', icon: KeyRound, hint: 'accountHint' },
  { k: 'audit', icon: History, hint: 'auditHint' },
]
const active = computed(() => tabs.find((x) => x.k === tab.value)!)

onMounted(async () => {
  try { Object.assign(s, (await api.get('/settings/')).data) } catch (e) { toastError(e) } finally { loaded.value = true }
})
watch(tab, async (v) => {
  if (v === 'audit' && logs.value === null) {
    try { logs.value = (await api.get('/audit-logs/')).data } catch (e) { toastError(e); logs.value = [] }
  }
})

async function save() {
  busy.value = true
  try {
    Object.assign(s, (await api.put('/settings/', s)).data)
    toast(t('common.saved'))
  } catch (e) { toastError(e) } finally { busy.value = false }
}

function pickFile(f: File | null | undefined) {
  importResult.value = null
  importFile.value = f && f.name.toLowerCase().endsWith('.xlsx') ? f : null
}
function onDrop(e: DragEvent) {
  dragging.value = false
  pickFile(e.dataTransfer?.files?.[0])
}
async function runImport() {
  if (!importFile.value) return
  busy.value = true
  importResult.value = null
  const fd = new FormData()
  fd.append('file', importFile.value)
  fd.append('dry_run', dryRun.value ? '1' : '0')
  try {
    importResult.value = (await api.post('/import/', fd)).data
    if (!dryRun.value) { toast(t('settings.importOk')); loadProperties() }
  } catch (e: any) {
    if (e?.response?.data?.errors) importResult.value = e.response.data
    else toastError(e)
  } finally { busy.value = false }
}
async function changePassword() {
  try {
    const { data } = await api.post('/auth/password/', pw)
    setToken(data.token)
    pw.current_password = ''
    pw.new_password = ''
    toast(t('settings.passwordChanged'))
  } catch (e) { toastError(e) }
}

const vars = ['{tenant}', '{amount}', '{due_date}', '{units}', '{property}']
function insertVar(v: string) {
  const el = templateEl.value
  const cur = String(s.whatsapp_template || '')
  if (!el) { s.whatsapp_template = cur + v; return }
  const a = el.selectionStart ?? cur.length
  const b = el.selectionEnd ?? cur.length
  s.whatsapp_template = cur.slice(0, a) + v + cur.slice(b)
  requestAnimationFrame(() => { el.focus(); el.setSelectionRange(a + v.length, a + v.length) })
}

const actionTone: Record<string, { cls: string; icon: unknown }> = {
  create: { cls: 'bg-good-bg text-good-text ring-good-line/70', icon: Plus },
  delete: { cls: 'bg-bad-bg text-bad-text ring-bad-line/70', icon: Trash2 },
  terminate: { cls: 'bg-bad-bg text-bad-text ring-bad-line/70', icon: X },
  update: { cls: 'bg-brand-50 text-brand-700 ring-brand-200/70', icon: Pencil },
  activate: { cls: 'bg-good-bg text-good-text ring-good-line/70', icon: CheckCircle2 },
  import: { cls: 'bg-brand-50 text-brand-700 ring-brand-200/70', icon: FileUp },
  upload: { cls: 'bg-brand-50 text-brand-700 ring-brand-200/70', icon: Upload },
}
const toneOf = (a: string) => actionTone[a] || { cls: 'bg-idle-bg text-idle-text ring-idle-line/70', icon: CircleDot }
const actionLabel = (a: string) => (te(`settings.actions.${a}`) ? t(`settings.actions.${a}`) : a)
const when = (iso: string) => new Date(iso).toLocaleString('en-GB', {
  timeZone: 'Asia/Riyadh', day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit',
})
const fileSize = (n: number) => (n > 1024 * 1024 ? `${(n / 1024 / 1024).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1024))} KB`)
</script>

<template>
  <div>
    <PageHeader :title="t('settings.title')" />

    <div class="grid grid-cols-1 lg:grid-cols-[248px_1fr] gap-5 items-start">
      <!-- Settings navigation: vertical on desktop, segmented on mobile -->
      <nav class="hidden lg:block card p-2 lg:sticky lg:top-20">
        <button v-for="x in tabs" :key="x.k"
          class="group w-full flex items-center gap-3 px-2.5 py-2.5 rounded-xl text-start transition-all"
          :class="tab === x.k ? 'bg-brand-50 ring-1 ring-inset ring-brand-200/80' : 'hover:bg-surface-sunken'"
          @click="tab = x.k">
          <span class="w-8 h-8 rounded-lg flex items-center justify-center shrink-0 ring-1 ring-inset transition-all"
            :class="tab === x.k ? 'bg-gradient-to-br from-brand-400 to-brand-600 text-white ring-transparent shadow-[0_4px_12px_-4px_rgba(91,87,224,.7)]' : 'bg-surface-sunken text-ink-soft ring-surface-line'">
            <component :is="x.icon" class="w-4 h-4" />
          </span>
          <span class="text-[13.5px] font-semibold" :class="tab === x.k ? 'text-brand-800' : 'text-ink-soft group-hover:text-ink'">{{ t(`settings.${x.k}`) }}</span>
        </button>
      </nav>
      <div class="lg:hidden tabs">
        <button v-for="x in tabs" :key="x.k" class="tab" :class="tab === x.k ? 'tab-active' : ''" @click="tab = x.k">
          <component :is="x.icon" class="w-4 h-4" />{{ t(`settings.${x.k}`) }}
        </button>
      </div>

      <section class="card overflow-hidden min-w-0">
        <header class="flex items-center gap-3 px-6 py-4 border-b border-surface-line/80">
          <span class="w-11 h-11 rounded-2xl bg-brand-50 text-brand-600 ring-1 ring-inset ring-brand-100 flex items-center justify-center shrink-0">
            <component :is="active.icon" class="w-5 h-5" />
          </span>
          <div class="min-w-0">
            <h2 class="font-display text-[17px] font-semibold text-ink leading-7">{{ tab === 'import' ? t('settings.importTitle') : tab === 'account' ? t('settings.changePassword') : t(`settings.${tab}`) }}</h2>
            <p class="text-[12.5px] text-ink-muted">{{ t(`settings.${active.hint}`) }}</p>
          </div>
        </header>

        <!-- General -->
        <form v-if="tab === 'general'" @submit.prevent="save">
          <div v-if="!loaded" class="p-6 grid md:grid-cols-2 gap-4"><div v-for="i in 3" :key="i" class="skeleton h-16" :class="i === 3 ? 'md:col-span-2' : ''" /></div>
          <div v-else class="p-6 grid grid-cols-1 md:grid-cols-2 gap-5 max-w-3xl">
            <div><label class="label">{{ t('settings.ownerName') }}</label><input v-model="s.owner_name" class="input" /></div>
            <div><label class="label">{{ t('settings.ownerPhone') }}</label><input v-model="s.owner_phone" class="input text-end" dir="ltr" /></div>
            <div class="md:col-span-2"><label class="label">{{ t('settings.receiptFooter') }}</label><input v-model="s.receipt_footer" class="input" /></div>
          </div>
          <div class="flex justify-end px-6 py-4 border-t border-surface-line/80 bg-surface-sunken">
            <button class="btn-primary" :disabled="busy || !loaded"><Loader2 v-if="busy" class="w-4 h-4 animate-spin" />{{ t('common.save') }}</button>
          </div>
        </form>

        <!-- Alerts -->
        <form v-else-if="tab === 'alerts'" @submit.prevent="save">
          <div class="p-6 grid grid-cols-1 md:grid-cols-2 gap-5 max-w-3xl">
            <div>
              <label class="label">{{ t('settings.reminderDays') }}</label>
              <div class="relative">
                <input v-model.number="s.payment_reminder_days" type="text" inputmode="numeric" pattern="[0-9]*" class="input pe-14 tabular-nums" />
                <span class="absolute inset-y-0 end-3.5 flex items-center text-[12px] font-semibold text-ink-faint pointer-events-none">{{ t('common.days') }}</span>
              </div>
            </div>
            <div>
              <label class="label">{{ t('settings.expiryDays') }}</label>
              <div class="relative">
                <input v-model.number="s.lease_expiry_days" type="text" inputmode="numeric" pattern="[0-9]*" class="input pe-14 tabular-nums" />
                <span class="absolute inset-y-0 end-3.5 flex items-center text-[12px] font-semibold text-ink-faint pointer-events-none">{{ t('common.days') }}</span>
              </div>
            </div>
            <div class="md:col-span-2">
              <label class="label flex items-center gap-1.5"><MessageCircle class="w-3.5 h-3.5 text-good-text" />{{ t('settings.whatsappTemplate') }}</label>
              <textarea ref="templateEl" v-model="s.whatsapp_template" class="input" rows="5" />
              <div class="mt-2.5 flex flex-wrap items-center gap-1.5">
                <span class="text-[12px] text-ink-muted me-1">{{ t('settings.templateVars') }}</span>
                <button v-for="v in vars" :key="v" type="button"
                  class="kbd hover:bg-brand-50 hover:border-brand-200 hover:text-brand-700 transition-colors" @click="insertVar(v)">{{ v }}</button>
              </div>
            </div>
          </div>
          <div class="flex justify-end px-6 py-4 border-t border-surface-line/80 bg-surface-sunken">
            <button class="btn-primary" :disabled="busy"><Loader2 v-if="busy" class="w-4 h-4 animate-spin" />{{ t('common.save') }}</button>
          </div>
        </form>

        <!-- Import -->
        <div v-else-if="tab === 'import'" class="p-6 space-y-6 max-w-4xl">
          <p class="text-[13.5px] text-ink-soft leading-7">{{ t('settings.importHint') }}</p>

          <ol class="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <li v-for="(st, i) in ['step1', 'step2', 'step3']" :key="st" class="well flex items-center gap-3 px-4 py-3">
              <span class="w-7 h-7 rounded-full bg-white ring-1 ring-inset ring-brand-200 text-brand-700 kpi text-[13px] flex items-center justify-center num">{{ i + 1 }}</span>
              <span class="text-[13px] font-semibold text-ink-soft">{{ t(`settings.${st}`) }}</span>
            </li>
          </ol>

          <button class="btn-secondary" @click="download('/import/template/', {}, 'import-template.xlsx').catch(toastError)">
            <Download class="w-4 h-4" />{{ t('settings.template') }}
          </button>

          <label
            class="relative flex flex-col items-center justify-center text-center gap-3 rounded-2xl border-2 border-dashed px-6 py-10 cursor-pointer transition-all"
            :class="dragging ? 'border-brand-400 bg-brand-50/70' : importFile ? 'border-good-line bg-good-bg/40' : 'border-surface-strong bg-surface-sunken hover:border-brand-300 hover:bg-brand-50/30'"
            @dragover.prevent="dragging = true" @dragleave.prevent="dragging = false" @drop.prevent="onDrop"
          >
            <input type="file" accept=".xlsx" class="sr-only" @change="pickFile(($event.target as HTMLInputElement).files?.[0]); ($event.target as HTMLInputElement).value = ''" />
            <template v-if="!importFile">
              <span class="w-14 h-14 rounded-2xl bg-white border border-surface-line shadow-card flex items-center justify-center">
                <FileUp class="w-6 h-6 text-brand-500" />
              </span>
              <span class="font-display font-semibold text-[14.5px] text-ink">{{ t('settings.dropFile') }}</span>
              <span class="text-[12px] text-ink-muted">{{ t('settings.fileTypes') }}</span>
            </template>
            <template v-else>
              <span class="flex items-center gap-3 rounded-xl bg-white border border-surface-line shadow-card ps-3 pe-2 py-2.5">
                <span class="w-10 h-10 rounded-xl bg-good-bg text-good-text ring-1 ring-inset ring-good-line flex items-center justify-center"><FileSpreadsheet class="w-5 h-5" /></span>
                <span class="text-start min-w-0">
                  <span class="block text-[13.5px] font-semibold text-ink truncate max-w-[260px]" dir="ltr">{{ importFile.name }}</span>
                  <span class="block text-[11.5px] text-ink-muted num">{{ fileSize(importFile.size) }}</span>
                </span>
                <button type="button" class="w-8 h-8 rounded-lg flex items-center justify-center text-ink-muted hover:bg-bad-bg hover:text-bad-text transition"
                  :title="t('settings.removeFile')" :aria-label="t('settings.removeFile')" @click.prevent="pickFile(null)">
                  <X class="w-4 h-4" />
                </button>
              </span>
            </template>
          </label>

          <div class="flex flex-wrap items-center justify-between gap-4">
            <label class="flex items-center gap-3 cursor-pointer select-none">
              <span class="relative inline-flex w-10 h-6 rounded-full transition-colors" :class="dryRun ? 'bg-brand-600' : 'bg-surface-strong'">
                <input v-model="dryRun" type="checkbox" class="sr-only" />
                <span class="absolute top-0.5 w-5 h-5 rounded-full bg-white shadow transition-all" :class="dryRun ? 'start-[18px]' : 'start-0.5'" />
              </span>
              <span>
                <span class="block text-[13.5px] font-semibold text-ink">{{ t('settings.dryRun') }}</span>
                <span class="block text-[12px] text-ink-muted">{{ t('settings.dryRunHint') }}</span>
              </span>
            </label>
            <button class="btn-primary" :disabled="!importFile || busy" @click="runImport">
              <Loader2 v-if="busy" class="w-4 h-4 animate-spin" /><Upload v-else class="w-4 h-4" />{{ t('settings.runImport') }}
            </button>
          </div>

          <div v-if="importResult" class="rounded-2xl ring-1 ring-inset overflow-hidden animate-rise"
            :class="importResult.ok ? 'bg-good-bg/60 ring-good-line/70' : 'bg-bad-bg/60 ring-bad-line/70'">
            <div class="flex items-center gap-3 px-5 py-4">
              <span class="w-10 h-10 rounded-xl bg-white ring-1 ring-inset flex items-center justify-center"
                :class="importResult.ok ? 'text-good-text ring-good-line/60' : 'text-bad-text ring-bad-line/60'">
                <CheckCircle2 v-if="importResult.ok" class="w-5 h-5" /><AlertTriangle v-else class="w-5 h-5" />
              </span>
              <div class="font-display font-semibold text-[15px]" :class="importResult.ok ? 'text-good-text' : 'text-bad-text'">
                {{ importResult.ok ? (importResult.dry_run ? t('settings.dryRunOk') : t('settings.importOk')) : t('settings.importErrors') }}
              </div>
            </div>
            <div v-if="importResult.stats" class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2 px-5 pb-4">
              <div v-for="(v, k) in importResult.stats" :key="k" class="rounded-xl bg-white/80 ring-1 ring-inset ring-black/[.04] px-3 py-2.5">
                <div class="kpi text-[20px] text-ink num leading-7">{{ v }}</div>
                <div class="text-[11.5px] text-ink-muted font-medium">{{ t(`settings.stats.${k}`) }}</div>
              </div>
            </div>
            <div v-if="importResult.errors?.length" class="bg-white border-t border-bad-line/50 table-wrap">
              <table class="table">
                <thead><tr><th>{{ t('settings.sheet') }}</th><th>{{ t('settings.row') }}</th><th>{{ t('common.error') }}</th></tr></thead>
                <tbody>
                  <tr v-for="(e, i) in importResult.errors" :key="i">
                    <td class="font-semibold whitespace-nowrap">{{ e.sheet }}</td>
                    <td><span class="kbd">{{ e.row }}</span></td>
                    <td class="text-bad-text">{{ e.error }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>

        <!-- Account -->
        <form v-else-if="tab === 'account'" @submit.prevent="changePassword">
          <div class="p-6 space-y-5 max-w-md">
            <div>
              <label class="label">{{ t('settings.currentPassword') }}</label>
              <div class="relative">
                <Lock class="w-4 h-4 text-ink-faint absolute top-1/2 -translate-y-1/2 start-3.5 pointer-events-none" />
                <input v-model="pw.current_password" type="password" class="input ps-10" autocomplete="current-password" required />
              </div>
            </div>
            <div>
              <label class="label">{{ t('settings.newPassword') }}</label>
              <div class="relative">
                <KeyRound class="w-4 h-4 text-ink-faint absolute top-1/2 -translate-y-1/2 start-3.5 pointer-events-none" />
                <input v-model="pw.new_password" type="password" minlength="8" class="input ps-10" autocomplete="new-password" required />
              </div>
            </div>
          </div>
          <div class="flex justify-end px-6 py-4 border-t border-surface-line/80 bg-surface-sunken">
            <button class="btn-primary">{{ t('settings.changePassword') }}</button>
          </div>
        </form>

        <!-- Audit -->
        <div v-else>
          <div v-if="logs === null" class="p-5 space-y-2.5"><div v-for="i in 7" :key="i" class="skeleton h-12 rounded-lg" /></div>
          <EmptyState v-else-if="!logs.length" :title="t('common.noData')" :icon="History" />
          <ul v-else class="divide-y divide-surface-line/70">
            <li v-for="l in logs" :key="l.id" class="flex items-center gap-3 px-6 py-3 hover:bg-brand-50/30 transition-colors">
              <span class="avatar" :class="tint(l.user_name)">{{ initials(l.user_name || '—') }}</span>
              <div class="flex-1 min-w-0">
                <div class="flex flex-wrap items-center gap-2">
                  <span class="font-semibold text-[13.5px] text-ink">{{ l.user_name || '—' }}</span>
                  <span class="chip" :class="toneOf(l.action).cls">
                    <component :is="toneOf(l.action).icon" class="w-3 h-3" :stroke-width="2.4" />{{ actionLabel(l.action) }}
                  </span>
                  <span class="kbd">{{ l.model }}</span>
                </div>
                <div class="text-[12.5px] text-ink-muted mt-0.5 truncate">{{ l.object_repr }}</div>
              </div>
              <span class="text-[12px] text-ink-muted num shrink-0">{{ when(l.created_at) }}</span>
            </li>
          </ul>
        </div>
      </section>
    </div>
  </div>
</template>
