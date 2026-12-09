<script setup lang="ts">
import { User, Store, Building2, IdCard, Phone, Briefcase, StickyNote, Save, Loader2 } from 'lucide-vue-next'
import { computed, onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { api, fieldErrors } from '@/api'
import PageHeader from '@/components/PageHeader.vue'
import { initials, tint } from '@/utils/format'
import { toast, toastError } from '@/composables/ui'

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const id = computed(() => route.params.id as string | undefined)
const form = reactive({ name: '', kind: 'individual', id_number: '', phone: '', activity: '', notes: '' })
const errors = ref<Record<string, string>>({})
const busy = ref(false)
const kinds = [
  { k: 'individual', i: User }, { k: 'establishment', i: Store }, { k: 'company', i: Building2 },
]

onMounted(async () => {
  if (id.value) Object.assign(form, (await api.get(`/tenants/${id.value}/`)).data)
})

async function submit() {
  busy.value = true
  errors.value = {}
  try {
    const { data } = id.value ? await api.put(`/tenants/${id.value}/`, form) : await api.post('/tenants/', form)
    toast(t('common.saved'))
    const back = route.query.back as string | undefined
    router.push(back ? `${back}${back.includes('?') ? '&' : '?'}tenant=${data.id}` : `/tenants/${data.id}`)
  } catch (e) {
    errors.value = fieldErrors(e)
    toastError(e)
  } finally { busy.value = false }
}
</script>

<template>
  <form @submit.prevent="submit">
    <PageHeader :title="id ? t('tenants.edit') : t('tenants.add')" :subtitle="t('tenants.subtitle')" :back="id ? `/tenants/${id}` : '/tenants'">
      <button class="btn-primary" :disabled="busy">
        <Loader2 v-if="busy" class="w-4 h-4 animate-spin" /><Save v-else class="w-4 h-4" />
        {{ busy ? t('common.saving') : t('common.save') }}
      </button>
    </PageHeader>

    <div class="grid grid-cols-1 xl:grid-cols-[1fr_300px] gap-5 items-start">
      <div class="card overflow-hidden">
        <!-- Section 1: identity -->
        <section class="p-6 border-b border-surface-line/80">
          <div class="flex items-center gap-3 mb-5">
            <span class="w-8 h-8 rounded-lg bg-brand-50 text-brand-600 ring-1 ring-inset ring-brand-100 flex items-center justify-center font-display font-semibold text-[13px]">1</span>
            <h2 class="card-title">{{ t('tenants.sectionBasic') }}</h2>
          </div>
          <div class="grid grid-cols-1 md:grid-cols-2 gap-5">
            <div class="md:col-span-2">
              <label class="label">{{ t('tenants.name') }} <span class="text-bad">*</span></label>
              <input v-model="form.name" class="input h-11" required />
              <p v-if="errors.name" class="field-error">{{ errors.name }}</p>
            </div>
            <div class="md:col-span-2">
              <label class="label">{{ t('tenants.kind') }}</label>
              <div class="grid grid-cols-3 gap-2.5">
                <button v-for="k in kinds" :key="k.k" type="button"
                  class="flex items-center gap-2.5 h-12 px-3.5 rounded-xl border text-[13.5px] font-semibold transition-all"
                  :class="form.kind === k.k ? 'border-brand-400 bg-brand-50 text-brand-700 ring-4 ring-brand-100' : 'border-surface-line bg-white text-ink-soft hover:border-surface-strong'"
                  @click="form.kind = k.k">
                  <component :is="k.i" class="w-[18px] h-[18px]" />
                  <span class="truncate">{{ t(`kind.tenant.${k.k}`) }}</span>
                </button>
              </div>
            </div>
            <div class="md:col-span-2">
              <label class="label">{{ t('tenants.idNumber') }}</label>
              <div class="relative">
                <IdCard class="w-4 h-4 text-ink-faint absolute top-1/2 -translate-y-1/2 start-3.5 pointer-events-none" />
                <input v-model="form.id_number" class="input px-10" dir="ltr" />
              </div>
              <p v-if="errors.id_number" class="field-error">{{ errors.id_number }}</p>
            </div>
          </div>
        </section>

        <!-- Section 2: contact & activity -->
        <section class="p-6 border-b border-surface-line/80">
          <div class="flex items-center gap-3 mb-5">
            <span class="w-8 h-8 rounded-lg bg-brand-50 text-brand-600 ring-1 ring-inset ring-brand-100 flex items-center justify-center font-display font-semibold text-[13px]">2</span>
            <h2 class="card-title">{{ t('tenants.sectionContact') }}</h2>
          </div>
          <div class="grid grid-cols-1 md:grid-cols-2 gap-5">
            <div>
              <label class="label">{{ t('tenants.phone') }}</label>
              <div class="relative">
                <Phone class="w-4 h-4 text-ink-faint absolute top-1/2 -translate-y-1/2 start-3.5 pointer-events-none" />
                <input v-model="form.phone" class="input px-10" dir="ltr" placeholder="05xxxxxxxx" />
              </div>
              <p v-if="errors.phone" class="field-error">{{ errors.phone }}</p>
            </div>
            <div>
              <label class="label">{{ t('tenants.activity') }}</label>
              <div class="relative">
                <Briefcase class="w-4 h-4 text-ink-faint absolute top-1/2 -translate-y-1/2 start-3.5 pointer-events-none" />
                <input v-model="form.activity" class="input ps-10" />
              </div>
            </div>
          </div>
        </section>

        <!-- Section 3: notes -->
        <section class="p-6">
          <div class="flex items-center gap-3 mb-5">
            <span class="w-8 h-8 rounded-lg bg-brand-50 text-brand-600 ring-1 ring-inset ring-brand-100 flex items-center justify-center font-display font-semibold text-[13px]">3</span>
            <h2 class="card-title flex items-center gap-2">{{ t('tenants.notes') }} <span class="text-[12px] font-sans font-medium text-ink-faint">({{ t('common.optional') }})</span></h2>
          </div>
          <textarea v-model="form.notes" class="input" rows="4" />
        </section>
      </div>

      <!-- Live preview card -->
      <aside class="card p-5 xl:sticky xl:top-20">
        <div class="eyebrow mb-4">{{ t('tenants.profile') }}</div>
        <div class="flex flex-col items-center text-center">
          <span class="avatar w-16 h-16 text-[22px] mb-3" :class="tint(form.name || 'x')">{{ initials(form.name) }}</span>
          <div class="font-display font-semibold text-[16px] text-ink break-words max-w-full">{{ form.name || '—' }}</div>
          <span class="chip bg-brand-50 text-brand-700 ring-brand-200/70 mt-2">{{ t(`kind.tenant.${form.kind}`) }}</span>
        </div>
        <ul class="mt-5 space-y-2.5 text-[13px]">
          <li class="flex items-center gap-2.5 text-ink-soft"><Phone class="w-4 h-4 text-ink-faint shrink-0" /><span class="num truncate">{{ form.phone || '—' }}</span></li>
          <li class="flex items-center gap-2.5 text-ink-soft"><IdCard class="w-4 h-4 text-ink-faint shrink-0" /><span class="num truncate">{{ form.id_number || '—' }}</span></li>
          <li class="flex items-center gap-2.5 text-ink-soft"><Briefcase class="w-4 h-4 text-ink-faint shrink-0" /><span class="truncate">{{ form.activity || '—' }}</span></li>
          <li v-if="form.notes" class="flex items-start gap-2.5 text-ink-soft"><StickyNote class="w-4 h-4 text-ink-faint shrink-0 mt-0.5" /><span class="line-clamp-3">{{ form.notes }}</span></li>
        </ul>
      </aside>
    </div>
  </form>
</template>
