<script setup lang="ts">
import { t } from '../i18n'
import type { Health } from '../services/api'

defineProps<{ health: Health }>()
</script>

<template>
  <span
    class="inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs"
    :class="
      health.available ? 'border-accent/50 text-accent' : 'border-surface-line text-slate-400'
    "
  >
    <span class="size-2 rounded-full" :class="health.available ? 'bg-accent' : 'bg-slate-600'" />
    {{ health.available ? t('provider.available') : t('provider.unavailable') }}
    <span v-if="health.detail" class="text-slate-500">· {{ health.detail }}</span>
  </span>
</template>
