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
    secondary?: number[]
    spin?: number
    tilt?: boolean
    label: string
  }>(),
  { color: '#38bdf8', accent: '#fbbf24', secondary: () => [], spin: 1, tilt: true },
)

const host = ref<HTMLDivElement>()
const canvas = ref<HTMLCanvasElement>()
const fallback = ref(false)
let scene: HudRingScene | undefined
let observer: ResizeObserver | undefined
let unmounted = false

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
})

onBeforeUnmount(() => {
  unmounted = true
  observer?.disconnect()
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
watch(
  () => props.secondary.join(','),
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
    :style="{ '--hud': color }"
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
.hud canvas,
.hud svg {
  filter: drop-shadow(0 0 6px var(--hud)) drop-shadow(0 0 18px color-mix(in srgb, var(--hud) 45%, transparent));
}
</style>
