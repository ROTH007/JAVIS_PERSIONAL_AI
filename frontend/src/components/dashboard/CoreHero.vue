<script setup lang="ts">
import { computed } from 'vue'

import { t } from '../../i18n'
import HudRing from '../hud/HudRing.vue'

const props = defineProps<{
  state: 'online' | 'limited' | 'offline'
  model: string | null
  /** System load shown on the core's band (CPU %), or null to idle. */
  load?: number | null
}>()

/** The assistant's name, spelled out HUD style: ARCHON -> A.R.C.H.O.N. */
const callsign = computed(() => `${t('app.name').toUpperCase().split('').join('.')}.`)

const COLORS = { online: '#38bdf8', limited: '#fbbf24', offline: '#f87171' } as const
const color = computed(() => COLORS[props.state])
</script>

<template>
  <section class="panel relative flex h-full min-h-72 flex-col items-center overflow-hidden p-4">
    <h1 class="sr-only">{{ t('dashboard.core') }}</h1>
    <div class="grid-bg pointer-events-none absolute inset-0" aria-hidden="true" />
    <div class="relative w-full max-w-md flex-1">
      <HudRing :value="load ?? null" :color="color" :label="t('dashboard.core')">
        <p class="callsign text-2xl font-bold tracking-[0.3em] text-sky-50 sm:text-3xl" data-testid="callsign">
          {{ callsign }}
        </p>
        <p class="mt-1 text-[10px] uppercase tracking-[0.3em] text-sky-300/80">{{ t('dashboard.core') }}</p>
      </HudRing>
    </div>
    <p class="relative flex items-center gap-2 text-sm uppercase tracking-widest" data-testid="core-state">
      <span
        class="size-2 rounded-full"
        :class="{
          'bg-emerald-400 shadow-[0_0_10px_#34d399]': state === 'online',
          'bg-amber-400': state === 'limited',
          'bg-red-500': state === 'offline',
        }"
      />
      {{ t(`dashboard.state.${state}`) }}
    </p>
    <p class="relative text-xs text-slate-500">{{ model ?? t('dashboard.noModel') }}</p>
  </section>
</template>

<style scoped>
.callsign {
  text-shadow:
    0 0 8px rgb(125 211 252 / 0.9),
    0 0 22px rgb(56 189 248 / 0.6);
}
/* Faint blueprint grid behind the ring. */
.grid-bg {
  background-image:
    linear-gradient(rgb(56 189 248 / 0.06) 1px, transparent 1px),
    linear-gradient(90deg, rgb(56 189 248 / 0.06) 1px, transparent 1px);
  background-size: 28px 28px;
  mask-image: radial-gradient(circle at center, black 30%, transparent 75%);
}
</style>
