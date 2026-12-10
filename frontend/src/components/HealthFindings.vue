<script setup lang="ts">
import { onMounted } from 'vue'

import { t, type MessageKey } from '../i18n'
import type { Severity } from '../services/api'
import { useHealthStore } from '../stores/health'

const store = useHealthStore()
onMounted(() => {
  if (!store.report) void store.check()
})

const card: Record<Severity, string> = {
  ok: 'border-surface-line',
  warning: 'border-amber-500/60',
  problem: 'border-red-500/70',
}
const badge: Record<Severity, string> = {
  ok: 'text-accent',
  warning: 'text-amber-400',
  problem: 'text-red-400',
}
const label: Record<Severity, MessageKey> = {
  ok: 'health.ok',
  warning: 'health.warning',
  problem: 'health.problem',
}
</script>

<template>
  <section class="space-y-3" aria-labelledby="health-title">
    <header class="flex items-center justify-between">
      <h2 id="health-title" class="text-lg font-semibold">{{ t('health.title') }}</h2>
      <button
        type="button"
        class="rounded-lg bg-accent px-3 py-1.5 text-sm font-medium text-surface hover:bg-accent-strong disabled:opacity-40"
        :disabled="store.checking"
        data-testid="check-again"
        @click="store.check"
      >
        {{ store.checking ? t('health.checking') : t('health.again') }}
      </button>
    </header>
    <p class="text-sm text-slate-500">
      {{ t('health.readOnly') }}
      <span v-if="store.report">
        {{ t('health.checkedAt', { time: new Date(store.report.checked_at).toLocaleTimeString() }) }}
      </span>
    </p>
    <p v-if="store.error" role="alert" class="text-sm text-red-400">{{ store.error }}</p>
    <ul v-if="store.report" class="grid gap-2 sm:grid-cols-2" aria-live="polite">
      <li
        v-for="finding in store.report.findings"
        :key="finding.id"
        class="rounded-lg border bg-surface-raised p-3"
        :class="card[finding.severity]"
        :data-severity="finding.severity"
      >
        <p class="text-xs font-medium uppercase" :class="badge[finding.severity]">
          {{ t(label[finding.severity]) }}
        </p>
        <p class="font-medium">{{ finding.title }}</p>
        <p class="text-sm text-slate-400">{{ finding.detail }}</p>
        <p v-if="finding.suggestion" class="mt-2 text-sm text-slate-200">
          <span class="text-slate-500">{{ t('health.suggestion') }}</span>
          {{ finding.suggestion }}
        </p>
      </li>
    </ul>
    <p v-if="store.report?.readings.unavailable.length" class="text-xs text-slate-500">
      {{ t('health.unavailable', { items: store.report.readings.unavailable.join(', ') }) }}
    </p>
    <div v-if="store.report" class="grid gap-2 text-sm sm:grid-cols-2">
      <div
        v-for="list in [
          { key: 'cpu' as const, items: store.report.readings.top_cpu },
          { key: 'memory' as const, items: store.report.readings.top_memory },
        ]"
        :key="list.key"
        class="rounded-lg border border-surface-line bg-surface-raised p-3"
      >
        <h3 class="mb-1 font-medium">
          {{ t(list.key === 'cpu' ? 'health.topCpu' : 'health.topMemory') }}
        </h3>
        <p v-for="item in list.items" :key="item.name" class="flex justify-between gap-2">
          <span class="truncate text-slate-400">{{ item.name }}</span>
          <span class="shrink-0">
            {{
              list.key === 'cpu'
                ? `${item.cpu_percent.toFixed(0)}%`
                : `${(item.memory_mb / 1024).toFixed(1)} GB`
            }}
          </span>
        </p>
      </div>
    </div>
  </section>
</template>
