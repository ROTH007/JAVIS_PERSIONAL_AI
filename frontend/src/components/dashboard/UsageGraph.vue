<script setup lang="ts">
import { computed } from 'vue'

import { t } from '../../i18n'
import { MAX_SAMPLES, type UsageSample } from '../../stores/health'

const props = defineProps<{ samples: UsageSample[] }>()

const WIDTH = 240
const HEIGHT = 70

function points(key: 'cpu' | 'memory'): { x: number; y: number }[] {
  // Newest on the right; older samples scroll off to the left.
  const offset = MAX_SAMPLES - props.samples.length
  return props.samples.flatMap((sample, i) => {
    const value = sample[key]
    if (value === null) return []
    return [{ x: ((offset + i) / (MAX_SAMPLES - 1)) * WIDTH, y: HEIGHT - (value / 100) * HEIGHT }]
  })
}

const series = computed(() =>
  [
    { name: 'CPU', colour: '#38bdf8', points: points('cpu') },
    { name: 'RAM', colour: '#a78bfa', points: points('memory') },
  ].map((s) => ({ ...s, line: s.points.map((p) => `${p.x},${p.y}`).join(' ') })),
)
</script>

<template>
  <figure>
    <svg :viewBox="`-3 -3 ${WIDTH + 6} ${HEIGHT + 6}`" class="w-full" role="img" :aria-label="t('dashboard.graph')">
      <line
        v-for="level in [0, 0.5, 1]"
        :key="level"
        x1="0"
        :x2="WIDTH"
        :y1="level * HEIGHT"
        :y2="level * HEIGHT"
        stroke="#1c3560"
        stroke-width="0.7"
      />
      <g v-for="s in series" :key="s.name">
        <polyline :points="s.line" fill="none" :stroke="s.colour" stroke-width="1.6" />
        <circle
          v-if="s.points.length"
          :cx="s.points[s.points.length - 1]!.x"
          :cy="s.points[s.points.length - 1]!.y"
          r="2.5"
          :fill="s.colour"
        />
      </g>
    </svg>
    <figcaption class="flex justify-between text-[10px] text-slate-500">
      <span class="flex gap-3">
        <span v-for="s in series" :key="s.name" :style="{ color: s.colour }">● {{ s.name }}</span>
      </span>
      <span>{{ t('dashboard.graph') }}</span>
    </figcaption>
  </figure>
</template>
