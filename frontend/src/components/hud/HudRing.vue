<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'

import type { HudRing as HudRingScene } from '../../hud/hudRing'

/**
 * Canvas host for the Three.js HUD ring. Three.js is loaded on demand so it stays out of
 * the first page load. Without WebGL, a flat SVG ring is shown instead.
 */
const props = withDefaults(
  defineProps<{
    value: number | null
    color?: string
    accent?: string
    secondary?: { value: number; color: string }[]
    spin?: number
    /** False pauses the animation, e.g. while a pop-up covers the ring. */
    active?: boolean
    tilt?: boolean
    label: string
  }>(),
  { color: '#38bdf8', accent: '#fbbf24', secondary: () => [], spin: 1, tilt: true, active: true },
)

const host = ref<HTMLDivElement>()
const canvas = ref<HTMLCanvasElement>()
const fallback = ref(false)
let scene: HudRingScene | undefined
let observer: ResizeObserver | undefined
let visibility: IntersectionObserver | undefined
let onScreen = true
let unmounted = false

/** Only draw while the ring is wanted, on screen, and the tab is visible. */
function syncPaused() {
  scene?.setPaused(!props.active || !onScreen || document.visibilityState === 'hidden')
}

onMounted(async () => {
  try {
    const { HudRing } = await import('../../hud/hudRing')
    if (unmounted || !canvas.value) return
    scene = new HudRing(canvas.value, {
      value: props.value,
      color: props.color,
      accent: props.accent,
      secondary: props.secondary,
      spin: props.spin,
      tilt: props.tilt,
    })
  } catch {
    fallback.value = true
    return
  }
  const resize = () => {
    const box = host.value?.getBoundingClientRect()
    if (box) scene?.resize(box.width, box.height)
  }
  resize()
  if (typeof ResizeObserver !== 'undefined' && host.value) {
    observer = new ResizeObserver(resize)
    observer.observe(host.value)
  }
  if (typeof IntersectionObserver !== 'undefined' && host.value) {
    visibility = new IntersectionObserver(([entry]) => {
      onScreen = entry?.isIntersecting ?? true
      syncPaused()
    })
    visibility.observe(host.value)
  }
  document.addEventListener('visibilitychange', syncPaused)
  syncPaused()
})

onBeforeUnmount(() => {
  unmounted = true
  observer?.disconnect()
  visibility?.disconnect()
  document.removeEventListener('visibilitychange', syncPaused)
  scene?.dispose()
})

watch(
  () => props.value,
  (v) => scene?.setValue(v),
)
watch(
  () => [props.color, props.accent] as const,
  ([c, a]) => scene?.setColors(c, a),
)
watch(() => props.active, syncPaused)
watch(
  () => props.spin,
  (speed) => scene?.setSpin(speed),
)
watch(
  () => JSON.stringify(props.secondary),
  () => scene?.setSecondary(props.secondary),
)

const R = 44
const CIRC = 2 * Math.PI * R
</script>

<template>
  <div
    ref="host"
    class="hud relative aspect-square w-full"
    role="meter"
    :aria-label="label"
    :aria-valuenow="value ?? undefined"
    aria-valuemin="0"
    aria-valuemax="100"
    :style="{ '--hud': color, containerType: 'inline-size' }"
  >
    <canvas v-show="!fallback" ref="canvas" class="absolute inset-0 size-full" />
    <svg v-if="fallback" viewBox="0 0 100 100" class="absolute inset-0 size-full" data-testid="hud-fallback">
      <circle cx="50" cy="50" r="48" fill="none" :stroke="color" stroke-opacity="0.35" stroke-dasharray="1 2" />
      <circle cx="50" cy="50" :r="R" fill="none" :stroke="color" stroke-opacity="0.15" stroke-width="7" />
      <circle
        v-if="value !== null"
        cx="50"
        cy="50"
        :r="R"
        fill="none"
        :stroke="color"
        stroke-width="7"
        :stroke-dasharray="`${(Math.min(value, 100) / 100) * CIRC} ${CIRC}`"
        transform="rotate(-90 50 50)"
      />
      <circle cx="50" cy="50" r="34" fill="none" :stroke="accent" stroke-opacity="0.6" stroke-dasharray="12 40" />
    </svg>
    <div class="pointer-events-none absolute inset-0 flex flex-col items-center justify-center text-center">
      <slot />
    </div>
  </div>
</template>

<style scoped>
/* A static glow behind the canvas: a CSS filter on the animated canvas itself would be
   recomputed every frame, which was most of the HUD's CPU cost. */
.hud::before {
  content: '';
  position: absolute;
  inset: 8%;
  border-radius: 9999px;
  background: radial-gradient(circle, color-mix(in srgb, var(--hud) 22%, transparent) 0%, transparent 70%);
  pointer-events: none;
}
.hud svg {
  filter: drop-shadow(0 0 6px var(--hud));
}
</style>
