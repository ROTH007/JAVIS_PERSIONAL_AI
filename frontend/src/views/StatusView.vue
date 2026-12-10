<script setup lang="ts">
import { onMounted } from 'vue'

import HealthFindings from '../components/HealthFindings.vue'
import ProviderStatusBadge from '../components/ProviderStatusBadge.vue'
import { t } from '../i18n'
import { useProvidersStore } from '../stores/providers'

const store = useProvidersStore()
onMounted(store.load)
</script>

<template>
  <div class="mx-auto max-w-3xl space-y-8">
    <HealthFindings />
    <section class="space-y-4">
      <header class="flex items-center justify-between">
        <h2 class="text-lg font-semibold">{{ t('status.title') }}</h2>
        <button class="text-sm text-accent hover:underline" @click="store.load">
          {{ t('status.refresh') }}
        </button>
      </header>
      <p class="text-sm text-slate-500">
        {{ store.cloudEnabled ? t('status.cloudOn') : t('status.cloudOff') }}
      </p>
      <p v-if="store.error" role="alert" class="text-sm text-red-400">{{ store.error }}</p>
      <ul class="space-y-2">
        <li
          v-for="provider in store.providers"
          :key="provider.name"
          class="flex items-center justify-between rounded-lg border border-surface-line bg-surface-raised p-3"
        >
          <span>
            <span class="font-medium">{{ provider.name }}</span>
            <span class="ml-2 text-xs text-slate-500">{{ provider.kind }}</span>
          </span>
          <ProviderStatusBadge :health="provider.health" />
        </li>
      </ul>
    </section>
  </div>
</template>
