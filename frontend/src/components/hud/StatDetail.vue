<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'

import { levelColor } from '../../hud/colors'
import { t } from '../../i18n'
import type { HealthReport } from '../../services/api'
import type { UsageSample } from '../../stores/health'
import HudRing from './HudRing.vue'

export type StatKind = 'cpu' | 'ram' | 'disk' | 'gpu'

const props = defineProps<{
  stat: StatKind
  report: HealthReport | null
  samples: UsageSample[]
}>()
const emit = defineEmits<{ close: [] }>()

const readings = computed(() => props.report?.readings ?? null)
const disks = computed(() =>
  [...(readings.value?.disks ?? [])].sort((a, b) => b.percent_used - a.percent_used),
)

const value = computed<number | null>(() => {
  switch (props.stat) {
    case 'cpu':
      return readings.value?.cpu_percent ?? null
    case 'ram':
      return readings.value?.memory_percent ?? null
    case 'disk':
      return disks.value[0]?.percent_used ?? null
    default:
      return null
  }
})
const title = computed(() => t(`hud.title.${props.stat}`))
const color = computed(() => levelColor(value.value))
// Every other disk gets its own thin inner arc.
const secondary = computed(() =>
  props.stat === 'disk'
    ? disks.value.slice(1).map((d) => ({ value: d.percent_used, color: levelColor(d.percent_used) }))
    : [],
)

const processes = computed(() => {
  if (props.stat === 'cpu') {
    return (readings.value?.top_cpu ?? []).map((p) => ({
      name: p.name,
      amount: `${p.cpu_percent.toFixed(1)}%`,
      share: p.cpu_percent,
    }))
  }
  if (props.stat === 'ram') {
    const top = readings.value?.top_memory ?? []
    const most = Math.max(1, ...top.map((p) => p.memory_mb))
    return top.map((p) => ({
      name: p.name,
      amount: p.memory_mb >= 1024 ? `${(p.memory_mb / 1024).toFixed(1)} GB` : `${Math.round(p.memory_mb)} MB`,
      share: (p.memory_mb / most) * 100,
    }))
  }
  return []
})

/** Recent samples for CPU and RAM, drawn as a small trace under the ring. */
const trace = computed(() => {
  if (props.stat !== 'cpu' && props.stat !== 'ram') return null
  const points = props.samples
    .map((s) => (props.stat === 'cpu' ? s.cpu : s.memory))
    .filter((v): v is number => v !== null)
  if (points.length < 2) return null
  const step = 200 / (points.length - 1)
  return points.map((v, i) => `${(i * step).toFixed(1)},${(40 - (v / 100) * 38).toFixed(1)}`).join(' ')
})

const dialog = ref<HTMLElement>()
let previous: Element | null = null
const FOCUSABLE = 'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
function onKey(e: KeyboardEvent) {
  if (e.key === 'Escape') emit('close')
  if (e.key !== 'Tab' || !dialog.value) return
  // Keep keyboard focus inside the pop-up.
  const items = [...dialog.value.querySelectorAll<HTMLElement>(FOCUSABLE)]
  const first = items[0]
  const last = items[items.length - 1]
  if (!first || !last) {
    e.preventDefault()
    dialog.value.focus()
  } else if (e.shiftKey && (document.activeElement === first || document.activeElement === dialog.value)) {
    e.preventDefault()
    last.focus()
  } else if (!e.shiftKey && (document.activeElement === last || !dialog.value.contains(document.activeElement))) {
    e.preventDefault()
    first.focus()
  }
}
onMounted(() => {
  previous = document.activeElement
  document.addEventListener('keydown', onKey)
  void nextTick(() => dialog.value?.focus())
})
onBeforeUnmount(() => {
  document.removeEventListener('keydown', onKey)
  if (previous instanceof HTMLElement) previous.focus()
})
</script>

<template>
  <!-- The overlay scrolls, and the dialog centres with m-auto, so short windows can reach every part. -->
  <div
    class="fixed inset-0 z-50 flex overflow-y-auto bg-[#020617]/90 p-4"
    data-testid="detail-overlay"
    @click.self="emit('close')"
  >
    <section
      ref="dialog"
      role="dialog"
      aria-modal="true"
      :aria-label="title"
      tabindex="-1"
      class="panel hud-pop relative m-auto grid w-full max-w-3xl gap-6 p-6 outline-none md:grid-cols-[1.1fr_1fr]"
      :data-stat-detail="stat"
    >
      <button
        type="button"
        class="sticky top-0 z-10 col-span-full -mb-6 justify-self-end rounded-full px-2 text-lg text-slate-400 hover:text-accent md:absolute md:right-3 md:top-3 md:mb-0"
        :aria-label="t('hud.close')"
        data-testid="close-detail"
        @click="emit('close')"
      >
        ×
      </button>

      <!-- Never taller than most of the window, so the details stay in view. -->
      <div class="relative mx-auto w-full max-w-[min(100%,60vh)]">
        <HudRing :value="value" :color="color" :secondary="secondary" :label="title">
          <p class="hud-glow text-4xl font-bold text-sky-50" data-testid="detail-value">
            {{ value === null ? t('dashboard.na') : `${Math.round(value)}%` }}
          </p>
          <p class="mt-1 text-xs uppercase tracking-[0.3em]" :style="{ color }">{{ title }}</p>
        </HudRing>
      </div>

      <div class="flex min-w-0 flex-col gap-4">
        <header>
          <h2 class="page-title">{{ title }}</h2>
          <p class="text-xs text-slate-400">{{ t(`hud.about.${stat}`) }}</p>
        </header>

        <svg v-if="trace" viewBox="0 0 200 42" class="h-14 w-full" :aria-label="t('hud.recent')" role="img">
          <polyline :points="trace" fill="none" :stroke="color" stroke-width="1.5" />
          <line x1="0" y1="41" x2="200" y2="41" stroke="#1e3a5f" />
        </svg>

        <div v-if="processes.length">
          <h3 class="panel-title mb-2">{{ t(stat === 'cpu' ? 'hud.topCpu' : 'hud.topRam') }}</h3>
          <ul class="space-y-1.5" data-testid="detail-processes">
            <li v-for="p in processes" :key="p.name" class="text-xs">
              <p class="flex justify-between gap-2">
                <span class="truncate text-slate-300">{{ p.name }}</span>
                <span class="font-mono text-sky-200">{{ p.amount }}</span>
              </p>
              <div class="h-1 rounded bg-sky-950">
                <div class="h-1 rounded" :style="{ width: `${Math.min(100, p.share)}%`, background: color }" />
              </div>
            </li>
          </ul>
        </div>

        <ul v-if="stat === 'disk'" class="space-y-2" data-testid="detail-disks">
          <li v-for="d in disks" :key="d.mount" class="text-xs">
            <p class="flex justify-between">
              <span class="font-mono text-slate-300">{{ d.mount }}</span>
              <span class="font-mono" :style="{ color: levelColor(d.percent_used) }">{{ Math.round(d.percent_used) }}%</span>
            </p>
            <div class="h-1.5 rounded bg-sky-950">
              <div class="h-1.5 rounded" :style="{ width: `${d.percent_used}%`, background: levelColor(d.percent_used) }" />
            </div>
          </li>
        </ul>

        <p v-if="value === null" class="text-xs text-slate-500">
          {{ stat === 'gpu' ? t('dashboard.noGpu') : t('hud.noReading') }}
        </p>
      </div>
    </section>
  </div>
</template>

<style scoped>
.hud-pop {
  animation: hud-in 0.35s cubic-bezier(0.2, 0.8, 0.2, 1);
  box-shadow:
    0 0 0 1px rgb(56 189 248 / 0.25),
    0 0 60px rgb(14 165 233 / 0.25);
}
.hud-glow {
  text-shadow: 0 0 12px rgb(125 211 252 / 0.9);
}
@keyframes hud-in {
  from {
    opacity: 0;
    transform: scale(0.92);
  }
}
@media (prefers-reduced-motion: reduce) {
  .hud-pop {
    animation: none;
  }
}
</style>
