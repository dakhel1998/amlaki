<script setup lang="ts">
import { Languages, LayoutGrid, CalendarCheck2, LineChart, User, Lock, ArrowLeft, ArrowRight, Loader2 } from 'lucide-vue-next'
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { login } from '@/store'
import { setLanguage } from '@/i18n'
import BrandLogo from '@/components/BrandLogo.vue'
import BrandMark from '@/components/BrandMark.vue'
import Illustration from '@/components/Illustration.vue'

const { t, locale } = useI18n()
const router = useRouter()
const route = useRoute()
const username = ref('')
const password = ref('')
const error = ref('')
const busy = ref(false)

async function submit() {
  error.value = ''
  busy.value = true
  try {
    await login(username.value, password.value)
    router.push(String(route.query.next || '/'))
  } catch {
    error.value = t('login.failed')
  } finally {
    busy.value = false
  }
}
const features = [{ k: 'f1', i: LayoutGrid }, { k: 'f2', i: CalendarCheck2 }, { k: 'f3', i: LineChart }]
</script>

<template>
  <div class="min-h-screen grid lg:grid-cols-[1.08fr_1fr] bg-surface">
    <!-- Brand panel -->
    <section class="relative hidden lg:flex flex-col overflow-hidden bg-hero text-ink border-e border-brand-100">
      <div class="absolute inset-0 pattern-grid opacity-70" />
      <div class="absolute -top-40 -start-32 w-[520px] h-[520px] rounded-full bg-white/80 blur-[120px]" />
      <div class="absolute bottom-24 -end-24 w-[380px] h-[380px] rounded-full bg-accent-200/40 blur-[110px]" />

      <div class="relative p-12 xl:p-14">
        <BrandLogo :size="48" />
      </div>

      <div class="relative flex-1 flex flex-col justify-center px-12 xl:px-14 max-w-[600px]">
        <span class="inline-flex w-fit items-center gap-2 rounded-full border border-brand-200 bg-white/80 px-3 py-1 text-[12px] font-semibold text-brand-700">
          <span class="w-1.5 h-1.5 rounded-full bg-accent-400" />{{ t('app.tagline') }}
        </span>
        <h2 class="mt-5 font-display text-[32px] xl:text-[36px] font-semibold leading-[1.4] text-brand-950">{{ t('login.headline') }}</h2>
        <p class="mt-4 text-[15px] leading-8 text-ink-soft">{{ t('login.lead') }}</p>
        <ul class="mt-8 space-y-3">
          <li v-for="f in features" :key="f.k" class="flex items-center gap-3.5 text-[14px] text-ink">
            <span class="w-10 h-10 rounded-xl bg-white border border-brand-100 shadow-xs flex items-center justify-center">
              <component :is="f.i" class="w-[18px] h-[18px] text-brand-600" />
            </span>
            {{ t(`login.${f.k}`) }}
          </li>
        </ul>
      </div>

      <div class="relative px-10 pt-6">
        <Illustration name="skyline" class="w-full max-w-[560px] h-auto text-brand-400/70" />
      </div>
    </section>

    <!-- Form -->
    <section class="relative flex flex-col min-h-screen">
      <div class="absolute inset-0 pattern-grid-light opacity-60 [mask-image:radial-gradient(70%_60%_at_50%_45%,transparent_40%,black)]" />
      <div class="relative flex items-center justify-between p-6">
        <BrandLogo :size="36" :tagline="false" class="lg:invisible" />
        <button class="btn-secondary btn-sm h-9" @click="setLanguage(locale === 'ar' ? 'en' : 'ar')">
          <Languages class="w-4 h-4" /> {{ t('common.language') }}
        </button>
      </div>

      <div class="relative flex-1 flex items-center justify-center px-6 pb-16">
        <form class="w-full max-w-[400px] card p-8 sm:p-9 shadow-lift" @submit.prevent="submit">
          <BrandMark :size="52" class="mb-6" />
          <h1 class="font-display text-[26px] font-semibold text-ink">{{ t('login.welcome') }}</h1>
          <p class="text-[14px] text-ink-muted mt-1.5 mb-7">{{ t('login.hint') }}</p>

          <div class="space-y-4">
            <div>
              <label class="label" for="u">{{ t('login.username') }}</label>
              <div class="relative">
                <User class="w-[18px] h-[18px] text-ink-faint absolute top-1/2 -translate-y-1/2 start-3.5 pointer-events-none" />
                <input id="u" v-model="username" class="input h-12 ps-11 text-[14px]" autocomplete="username" required autofocus />
              </div>
            </div>
            <div>
              <label class="label" for="p">{{ t('login.password') }}</label>
              <div class="relative">
                <Lock class="w-[18px] h-[18px] text-ink-faint absolute top-1/2 -translate-y-1/2 start-3.5 pointer-events-none" />
                <input id="p" v-model="password" type="password" class="input h-12 ps-11 text-[14px]" autocomplete="current-password" required />
              </div>
            </div>
            <p v-if="error" class="rounded-xl bg-bad-bg border border-bad-line text-bad-text text-[13px] font-medium px-3.5 py-2.5">{{ error }}</p>
            <button class="btn-primary w-full h-12 text-[14.5px] rounded-xl mt-2" :disabled="busy">
              <Loader2 v-if="busy" class="w-4 h-4 animate-spin" />
              {{ t('login.submit') }}
              <component :is="locale === 'ar' ? ArrowLeft : ArrowRight" v-if="!busy" class="w-4 h-4" />
            </button>
          </div>
        </form>
      </div>
    </section>
  </div>
</template>
