<script setup lang="ts">
import { computed } from 'vue'

import { t } from '../../i18n'
import HudRing from '../hud/HudRing.vue'

const props = defineProps<{
  state: 'online' | 'limited' | 'offline'
  model: string | null
  /** System load shown on the core's band (CPU %), or null to idle. */
  load?: number | null
  /** False pauses the ring's animation (a pop-up covers it). */
  active?: boolean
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
      <HudRing
        :value="load ?? null"
        :color="color"
        :active="active !== false"
        :label="t('dashboard.coreLoad', { n: load === null || load === undefined ? '—' : String(Math.round(load)) })"
      >
        <!-- Sized to the ring (cqw) so the name always fits inside the inner circle. -->
        <p class="callsign font-bold tracking-[0.12em] text-sky-50" data-testid="callsign">
          {{ callsign }}
        </p>
        <p class="sub mt-1 uppercase tracking-[0.25em] text-sky-300/80">{{ t('dashboard.core') }}</p>
        <p class="sub mt-0.5 text-sky-200/70" data-testid="core-load">
          {{
            load === null || load === undefined
              ? t('dashboard.coreLoadNone')
              : t('dashboard.coreLoad', { n: String(Math.round(load)) })
          }}
        </p>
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
  font-size: 3.7cqw;
  text-shadow:
    0 0 8px rgb(125 211 252 / 0.9),
    0 0 22px rgb(56 189 248 / 0.6);
}
.sub {
  font-size: max(9px, 1.8cqw);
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
