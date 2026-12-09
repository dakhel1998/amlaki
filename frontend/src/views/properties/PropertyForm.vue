<script setup lang="ts">
import { Building2, MapPin, ImagePlus, Layers, Save, Loader2 } from 'lucide-vue-next'
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { api, fieldErrors } from '@/api'
import PageHeader from '@/components/PageHeader.vue'
import Panel from '@/components/Panel.vue'
import FloorRowsEditor from './FloorRowsEditor.vue'
import { defaultFloor, type FloorRow } from './floors'
import { loadProperties } from '@/store'
import { toast, toastError } from '@/composables/ui'
import { mediaUrl } from '@/utils/format'

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const id = computed(() => route.params.id as string | undefined)
const form = reactive({ name: '', code: '', city: '', district: '', address: '', kind: 'mixed', notes: '' })
const image = ref<File | null>(null)
const currentImage = ref<string | null>(null)
const floors = ref<FloorRow[]>([defaultFloor(0, t), defaultFloor(1, t)])
const errors = ref<Record<string, string>>({})
const busy = ref(false)
const previewUrl = ref<string | null>(null)

onMounted(async () => {
  if (!id.value) return
  const { data } = await api.get(`/properties/${id.value}/`)
  Object.assign(form, {
    name: data.name, code: data.code, city: data.city, district: data.district, address: data.address,
    kind: data.kind, notes: data.notes,
  })
  currentImage.value = data.image
})
onBeforeUnmount(() => { if (previewUrl.value) URL.revokeObjectURL(previewUrl.value) })

function pickImage(e: Event) {
  image.value = (e.target as HTMLInputElement).files?.[0] || null
  if (previewUrl.value) URL.revokeObjectURL(previewUrl.value)
  previewUrl.value = image.value ? URL.createObjectURL(image.value) : null
}
const shownImage = computed(() => previewUrl.value || mediaUrl(currentImage.value))

async function submit() {
  busy.value = true
  errors.value = {}
  try {
    const fd = new FormData()
    Object.entries(form).forEach(([k, v]) => fd.append(k, v))
    if (image.value) fd.append('image', image.value)
    let pid = id.value
    if (pid) {
      await api.patch(`/properties/${pid}/`, fd)
    } else {
      const { data } = await api.post('/properties/', fd)
      pid = String(data.id)
      const valid = floors.value.filter((f) => f.name.trim())
      if (valid.length) await api.post(`/properties/${pid}/setup-floors/`, { floors: valid })
    }
    await loadProperties()
    toast(t('common.saved'))
    router.push(`/properties/${pid}`)
  } catch (e) {
    errors.value = fieldErrors(e)
    toastError(e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <form @submit.prevent="submit">
    <PageHeader :title="id ? t('properties.edit') : t('properties.add')" :subtitle="t('properties.subtitle')" :back="id ? `/properties/${id}` : '/properties'">
      <RouterLink :to="id ? `/properties/${id}` : '/properties'" class="btn-secondary">{{ t('common.cancel') }}</RouterLink>
      <button class="btn-primary" :disabled="busy">
        <Loader2 v-if="busy" class="w-4 h-4 animate-spin" /><Save v-else class="w-4 h-4" />
        {{ busy ? t('common.saving') : t('common.save') }}
      </button>
    </PageHeader>

    <div class="grid grid-cols-1 xl:grid-cols-3 gap-5">
      <div class="xl:col-span-2 space-y-5">
        <Panel :title="t('properties.basics')" :icon="Building2">
          <div class="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div class="md:col-span-2">
              <label class="label">{{ t('properties.name') }} <span class="text-bad">*</span></label>
              <input v-model="form.name" class="input" required />
              <p v-if="errors.name" class="field-error">{{ errors.name }}</p>
            </div>
            <div>
              <label class="label">{{ t('properties.code') }}</label>
              <input v-model="form.code" class="input" />
            </div>
            <div>
              <label class="label">{{ t('properties.kind') }}</label>
              <select v-model="form.kind" class="input">
                <option v-for="k in ['mixed', 'commercial', 'residential', 'office', 'warehouse', 'other']" :key="k" :value="k">
                  {{ t(`kind.property.${k}`) }}
                </option>
              </select>
            </div>
          </div>
        </Panel>

        <Panel :title="t('properties.location')" :icon="MapPin">
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label class="label">{{ t('properties.city') }}</label>
              <input v-model="form.city" class="input" />
            </div>
            <div>
              <label class="label">{{ t('properties.district') }}</label>
              <input v-model="form.district" class="input" />
            </div>
            <div class="md:col-span-2">
              <label class="label">{{ t('properties.address') }}</label>
              <input v-model="form.address" class="input" />
            </div>
          </div>
        </Panel>
      </div>

      <Panel :title="t('properties.media')" :icon="ImagePlus">
        <label class="group relative block rounded-2xl border-2 border-dashed border-surface-strong hover:border-brand-300 transition cursor-pointer overflow-hidden">
          <input type="file" accept="image/*" class="sr-only" @change="pickImage" />
          <div v-if="shownImage" class="relative h-44">
            <img :src="shownImage" :alt="form.name" class="absolute inset-0 w-full h-full object-cover" />
            <div class="absolute inset-0 bg-ink/0 group-hover:bg-ink/30 transition flex items-center justify-center">
              <span class="chip bg-white text-ink ring-0 opacity-0 group-hover:opacity-100 transition"><ImagePlus class="w-3.5 h-3.5" />{{ t('common.change') }}</span>
            </div>
          </div>
          <div v-else class="h-44 flex flex-col items-center justify-center gap-2 bg-surface-sunken text-center px-4">
            <span class="w-11 h-11 rounded-2xl bg-white border border-surface-line shadow-xs flex items-center justify-center text-brand-500 group-hover:scale-105 transition"><ImagePlus class="w-5 h-5" /></span>
            <span class="text-[13px] font-semibold text-ink-soft">{{ t('properties.chooseImage') }}</span>
            <span class="text-[11.5px] text-ink-muted">{{ t('properties.imageHint') }}</span>
          </div>
        </label>
        <div class="mt-4">
          <label class="label">{{ t('properties.notes') }}</label>
          <textarea v-model="form.notes" class="input" rows="4" />
        </div>
      </Panel>

      <Panel v-if="!id" :title="t('properties.setupFloors')" :subtitle="t('properties.setupHint')" :icon="Layers" class="xl:col-span-3">
        <FloorRowsEditor v-model="floors" />
      </Panel>
    </div>
  </form>
</template>
