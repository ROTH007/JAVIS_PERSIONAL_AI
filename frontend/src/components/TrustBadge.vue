<script setup lang="ts">
import type { AccessLevel, TrustStatus } from '../services/api'

defineProps<{ status: TrustStatus; access?: AccessLevel }>()

const styles: Record<TrustStatus, string> = {
  Trusted: 'bg-accent-strong text-white',
  'User-provided': 'bg-sky-900 text-sky-200',
  Pending: 'bg-amber-900 text-amber-200',
  Outdated: 'bg-orange-950 text-orange-300',
  Rejected: 'bg-red-950 text-red-300',
  Archived: 'bg-surface-line text-slate-400',
}
</script>

<template>
  <span class="inline-flex items-center gap-1">
    <span class="rounded px-2 py-0.5 text-xs" :class="styles[status]">{{ status }}</span>
    <span v-if="access === 'Restricted'" class="rounded bg-fuchsia-950 px-2 py-0.5 text-xs text-fuchsia-300">
      Restricted
    </span>
  </span>
</template>
