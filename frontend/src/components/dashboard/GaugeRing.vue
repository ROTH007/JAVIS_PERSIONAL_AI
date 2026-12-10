<script setup lang="ts">
import { computed } from 'vue'

import { t } from '../../i18n'

const props = defineProps<{ label: string; value: number | null; note?: string }>()
defineEmits<{ open: [] }>()

const CIRCUMFERENCE = 2 * Math.PI * 34
const colour = computed(() => {
  if (props.value === null) return '#334155'
  if (props.value >= 92) return '#f87171'
  return props.value >= 80 ? '#fbbf24' : '#38bdf8'
})
</script>

<template>
  <button
    type="button"
    class="group flex flex-col items-center rounded-lg p-1 transition hover:bg-sky-400/5 focus-visible:outline focus-visible:outline-accent"
    :data-gauge="label"
    :title="t('hud.open', { name: label })"
    @click="$emit('open')"
  >
    <svg
      viewBox="0 0 80 80"
      class="size-20 transition group-hover:drop-shadow-[0_0_8px_rgb(56_189_248_/_0.7)]"
      role="meter"
      :aria-label="label"
      :aria-valuenow="value ?? undefined"
      aria-valuemin="0"
      aria-valuemax="100"
    >
      <circle cx="40" cy="40" r="34" fill="none" stroke="#16294d" stroke-width="7" />
      <circle
        v-if="value !== null"
        cx="40"
        cy="40"
        r="34"
        fill="none"
        :stroke="colour"
        stroke-width="7"
        stroke-linecap="round"
        :stroke-dasharray="`${(Math.min(value, 100) / 100) * CIRCUMFERENCE} ${CIRCUMFERENCE}`"
        transform="rotate(-90 40 40)"
      />
      <text x="40" y="45" text-anchor="middle" class="fill-slate-100 text-[15px] font-semibold">
        {{ value === null ? t('dashboard.na') : `${Math.round(value)}%` }}
      </text>
    </svg>
    <span class="text-xs font-medium text-slate-300">{{ label }}</span>
    <span v-if="note" class="text-[10px] text-slate-500">{{ note }}</span>
  </button>
</template>
