<script setup lang="ts">
import { t } from '../../i18n'

defineProps<{ state: 'online' | 'limited' | 'offline'; model: string | null }>()

// A fixed constellation inside a brain outline: [x, y].
const nodes: [number, number][] = [
  [112, 118], [128, 88], [152, 66], [184, 52], [218, 50], [250, 62], [276, 84], [290, 112],
  [286, 142], [264, 164], [234, 170], [214, 192], [196, 168], [164, 166], [134, 154], [116, 140],
  [146, 106], [172, 86], [204, 80], [236, 90], [258, 114], [252, 140], [224, 134], [196, 114],
  [168, 128], [150, 146], [198, 144], [228, 112],
]
const links = nodes.flatMap(([x1, y1], i) =>
  nodes
    .slice(i + 1)
    .filter(([x2, y2]) => Math.hypot(x2 - x1, y2 - y1) < 42)
    .map(([x2, y2]) => ({ x1, y1, x2, y2 })),
)
</script>

<template>
  <section class="panel relative flex h-full min-h-72 flex-col items-center overflow-hidden p-4">
    <h1 class="text-2xl font-bold uppercase tracking-[0.35em] text-sky-100">
      {{ t('dashboard.core') }}
    </h1>
    <svg viewBox="0 0 400 260" class="core w-full max-w-xl flex-1" role="img" :aria-label="t('dashboard.core')">
      <defs>
        <radialGradient id="halo">
          <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.45" />
          <stop offset="70%" stop-color="#4f46e5" stop-opacity="0.08" />
          <stop offset="100%" stop-color="#4f46e5" stop-opacity="0" />
        </radialGradient>
      </defs>
      <ellipse cx="200" cy="115" rx="150" ry="115" fill="url(#halo)" />
      <g fill="none" stroke="#38bdf8">
        <ellipse class="ring" cx="200" cy="228" rx="130" ry="20" stroke-opacity="0.55" stroke-dasharray="14 8" />
        <ellipse class="ring reverse" cx="200" cy="228" rx="96" ry="14" stroke-opacity="0.8" stroke-dasharray="4 6" />
        <ellipse cx="200" cy="228" rx="52" ry="7" stroke-width="2" />
      </g>
      <g class="brain">
        <path
          d="M104 122C98 92 128 60 160 58C176 36 232 32 256 54C292 60 308 98 298 122C310 150 282 178 250 174C240 196 214 204 204 196L194 178C168 184 136 176 130 160C108 158 100 140 104 122Z"
          fill="#1d4ed8"
          fill-opacity="0.12"
          stroke="#7dd3fc"
          stroke-width="1.8"
        />
        <path
          d="M200 46C186 70 214 84 198 108S214 142 196 178M130 160C152 140 178 150 186 128M256 54C238 74 262 94 284 90M250 174C240 154 258 140 288 138M160 58C158 80 134 84 128 104"
          fill="none"
          stroke="#38bdf8"
          stroke-opacity="0.55"
        />
        <line v-for="(l, i) in links" :key="i" v-bind="l" stroke="#818cf8" stroke-opacity="0.35" />
        <circle
          v-for="([x, y], i) in nodes"
          :key="i"
          :cx="x"
          :cy="y"
          r="2.4"
          fill="#bae6fd"
          class="node"
          :style="{ animationDelay: `${(i % 9) * 0.35}s` }"
        />
      </g>
    </svg>
    <p class="flex items-center gap-2 text-sm uppercase tracking-widest" data-testid="core-state">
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
    <p class="text-xs text-slate-500">{{ model ?? t('dashboard.noModel') }}</p>
  </section>
</template>

<style scoped>
.core {
  filter: drop-shadow(0 0 10px rgb(56 189 248 / 0.45));
}
.node {
  animation: pulse 3s ease-in-out infinite;
}
.ring {
  animation: spin 12s linear infinite;
}
.ring.reverse {
  animation-direction: reverse;
}
.brain {
  animation: float 6s ease-in-out infinite;
}
@keyframes pulse {
  50% {
    opacity: 0.25;
  }
}
@keyframes spin {
  to {
    stroke-dashoffset: -220;
  }
}
@keyframes float {
  50% {
    transform: translateY(-5px);
  }
}
@media (prefers-reduced-motion: reduce) {
  .node,
  .ring,
  .brain {
    animation: none;
  }
}
</style>
