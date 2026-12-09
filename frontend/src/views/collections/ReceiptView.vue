<script setup lang="ts">
import { Printer, Paperclip, CheckCircle2, Phone, CalendarDays, Landmark, Hash } from 'lucide-vue-next'
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import { api } from '@/api'
import PageHeader from '@/components/PageHeader.vue'
import BrandMark from '@/components/BrandMark.vue'
import { currency, fmtDate, mediaUrl, money } from '@/utils/format'
import { toastError } from '@/composables/ui'

/* eslint-disable @typescript-eslint/no-explicit-any */
const { t } = useI18n()
const route = useRoute()
const d = ref<any>(null)
onMounted(async () => {
  try { d.value = (await api.get(`/payments/${route.params.id}/receipt/`)).data } catch (e) { toastError(e) }
})
const p = computed(() => d.value?.payment)
const properties = computed(() => [...new Set((p.value?.allocations || []).map((a: any) => a.property))].join('، '))
function printPage() { window.print() }
</script>

<template>
  <div v-if="!d" class="max-w-3xl mx-auto space-y-4 pt-4">
    <div class="skeleton h-10 w-60" />
    <div class="skeleton h-[560px] rounded-3xl" />
  </div>
  <div v-else class="receipt-page">
    <PageHeader class="no-print" :title="t('payments.receipt')" :subtitle="p.receipt_number" :back="`/tenants/${p.tenant}`">
      <a v-if="p.transfer_file" :href="mediaUrl(p.transfer_file) || ''" target="_blank" rel="noopener" class="btn-secondary"><Paperclip class="w-4 h-4" />{{ t('payments.file') }}</a>
      <button class="btn-primary" @click="printPage"><Printer class="w-4 h-4" />{{ t('payments.printReceipt') }}</button>
    </PageHeader>

    <article class="print-area relative max-w-3xl mx-auto bg-white rounded-3xl border border-surface-line shadow-lift overflow-hidden">
      <!-- top band -->
      <div class="h-2 bg-gradient-to-l from-brand-400 via-brand-600 to-brand-800" />

      <div class="p-7 sm:p-10">
        <!-- header -->
        <header class="flex flex-wrap items-start justify-between gap-6 pb-7 border-b border-dashed border-surface-strong">
          <div class="flex items-center gap-3.5">
            <BrandMark :size="48" />
            <div>
              <div class="font-display font-semibold text-[19px] text-ink leading-7">{{ d.settings.owner_name || t('app.name') }}</div>
              <div v-if="d.settings.owner_phone" class="flex items-center gap-1.5 text-[13px] text-ink-muted">
                <Phone class="w-3.5 h-3.5" /><span class="num">{{ d.settings.owner_phone }}</span>
              </div>
              <div v-else class="text-[12.5px] text-ink-muted">{{ t('app.tagline') }}</div>
            </div>
          </div>
          <div class="text-end">
            <div class="eyebrow">{{ t('payments.receipt') }}</div>
            <div class="font-display font-semibold text-[30px] leading-tight text-brand-700 num tracking-tight">{{ p.receipt_number }}</div>
            <div class="mt-1 inline-flex items-center gap-1.5 text-[13px] text-ink-muted">
              <CalendarDays class="w-3.5 h-3.5" /><span class="num text-ink font-medium">{{ fmtDate(p.received_date) }}</span>
            </div>
          </div>
        </header>

        <!-- body -->
        <section class="relative grid sm:grid-cols-[1fr_auto_auto] gap-6 py-7">
          <dl class="space-y-4 text-[14.5px]">
            <div>
              <dt class="eyebrow">{{ t('payments.receivedFrom') }}</dt>
              <dd class="font-display font-semibold text-[18px] text-ink mt-0.5">{{ p.tenant_name }}
                <span v-if="p.tenant_phone" class="block font-sans font-normal text-[12.5px] text-ink-muted"><span class="num">{{ p.tenant_phone }}</span></span>
              </dd>
            </div>
            <div class="flex flex-wrap gap-x-8 gap-y-3">
              <div>
                <dt class="eyebrow">{{ t('payments.method') }}</dt>
                <dd class="font-semibold text-ink mt-0.5 flex items-center gap-1.5"><Landmark class="w-4 h-4 text-ink-faint" />{{ t(`kind.method.${p.method}`) }}</dd>
              </div>
              <div v-if="p.reference">
                <dt class="eyebrow">{{ t('payments.reference') }}</dt>
                <dd class="font-semibold text-ink mt-0.5 flex items-center gap-1.5"><Hash class="w-4 h-4 text-ink-faint" /><span class="num">{{ p.reference }}</span></dd>
              </div>
              <div v-if="properties">
                <dt class="eyebrow">{{ t('common.property') }}</dt>
                <dd class="font-semibold text-ink mt-0.5">{{ properties }}</dd>
              </div>
            </div>
          </dl>

          <!-- stamp -->
          <div class="stamp hidden sm:flex items-center justify-center self-center px-2" aria-hidden="true">
            <div class="w-[108px] h-[108px] rounded-full border-[3px] border-good-text/70 flex items-center justify-center rotate-[-14deg]">
              <div class="w-[92px] h-[92px] rounded-full border border-dashed border-good-text/60 flex flex-col items-center justify-center text-good-text">
                <CheckCircle2 class="w-6 h-6" :stroke-width="2.4" />
                <span class="font-display font-bold text-[16px] mt-0.5 tracking-wide">{{ t('state.paid') }}</span>
              </div>
            </div>
          </div>

          <!-- amount box -->
          <div class="relative self-start rounded-2xl bg-gradient-to-br from-brand-50 to-white border border-brand-100 px-6 py-5 min-w-[230px] text-center">
            <div class="eyebrow text-brand-700">{{ t('payments.sumOf') }}</div>
            <div class="mt-1.5 flex items-baseline justify-center gap-1.5">
              <span class="kpi text-[34px] text-ink num leading-none">{{ money(p.amount, { decimals: true }) }}</span>
            </div>
            <div class="text-[13px] font-semibold text-ink-muted mt-1">{{ currency() }}</div>
          </div>

        </section>

        <!-- allocation table -->
        <div class="rounded-2xl border border-surface-line overflow-hidden">
          <div class="px-5 py-3 bg-surface-sunken border-b border-surface-line text-[13px] font-semibold text-ink-soft">{{ t('payments.forRent') }}</div>
          <table class="table">
            <thead><tr><th>{{ t('common.property') }}</th><th>{{ t('common.unit') }}</th><th>{{ t('common.contract') }}</th><th>{{ t('collections.due') }}</th><th class="num">{{ t('common.amount') }}</th></tr></thead>
            <tbody>
              <tr v-for="a in p.allocations" :key="a.id">
                <td class="text-ink-soft">{{ a.property }}</td>
                <td class="font-semibold">{{ a.units }}</td>
                <td class="num text-ink-muted">{{ a.contract_number }}</td>
                <td class="num">{{ fmtDate(a.due_date) }}</td>
                <td class="num font-semibold">{{ money(a.amount, { decimals: true }) }}</td>
              </tr>
            </tbody>
            <tfoot>
              <tr>
                <td colspan="4">{{ t('common.total') }}</td>
                <td class="num text-end"><span class="kpi text-[15px]">{{ money(p.amount, { decimals: true }) }}</span> <span class="text-[11px] text-ink-muted">{{ currency() }}</span></td>
              </tr>
            </tfoot>
          </table>
        </div>

        <p v-if="p.notes" class="mt-5 text-[13px] text-ink-soft leading-6"><span class="font-semibold text-ink">{{ t('common.notes') }}:</span> {{ p.notes }}</p>

        <!-- footer -->
        <footer class="flex flex-wrap justify-between items-end gap-8 mt-12">
          <div class="text-[12.5px] text-ink-muted max-w-sm leading-6">{{ d.settings.receipt_footer }}</div>
          <div class="text-center">
            <div class="w-52 h-12 border-b-2 border-dotted border-ink-faint mb-2" />
            <span class="text-[12.5px] font-semibold text-ink-soft">{{ t('payments.signature') }}</span>
          </div>
        </footer>
      </div>

      <div class="px-7 sm:px-10 py-3 bg-surface-sunken border-t border-surface-line flex items-center justify-between gap-3 text-[11.5px] text-ink-faint">
        <span class="flex items-center gap-1.5"><BrandMark :size="16" />{{ t('app.name') }}</span>
        <span class="num">{{ p.receipt_number }}</span>
      </div>
    </article>
  </div>
</template>

<style scoped>
@media print {
  .receipt-page { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  .receipt-page article { max-width: none; border-radius: 0; }
  .stamp { display: flex !important; }
}
</style>
