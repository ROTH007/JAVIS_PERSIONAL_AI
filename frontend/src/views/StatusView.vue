<script setup lang="ts">
import { onMounted } from 'vue'
import { t } from '../i18n'
import { useProvidersStore } from '../stores/providers'

const store = useProvidersStore()
onMounted(() => store.refresh())
</script>

<template>
  <section class="p-8">
    <div class="flex items-center justify-between">
      <h1 class="text-2xl font-semibold text-slate-100">{{ t('status.providers') }}</h1>
      <button class="rounded-md border border-accent px-3 py-1 text-sm text-accent" @click="store.refresh()">
        {{ t('status.refresh') }}
      </button>
    </div>
    <p v-if="store.error" class="mt-4 text-red-400">{{ store.error }}</p>
    <div v-if="store.data" class="mt-6 grid gap-4 md:grid-cols-2">
      <article
        v-for="p in store.data.providers"
        :key="p.name"
        class="rounded-lg border border-navy-700 bg-navy-900 p-5"
      >
        <div class="flex items-center justify-between">
          <h2 class="text-lg font-medium text-slate-100">{{ p.name }}</h2>
          <span class="rounded px-2 py-0.5 text-xs" :class="p.health?.available ? 'bg-accent-dim text-white' : 'bg-navy-700 text-slate-300'">
            {{ p.health?.available ? 'available' : 'unavailable' }}
          </span>
        </div>
        <p class="mt-1 text-xs uppercase tracking-wide text-slate-500">{{ p.kind }}</p>
        <p class="mt-3 text-sm text-slate-400">{{ p.health?.detail }}</p>
        <ul class="mt-3 space-y-1 text-sm">
          <li v-for="(model, role) in p.models" :key="role">
            <span class="text-slate-500">{{ role }}:</span> <code class="text-slate-300">{{ model }}</code>
          </li>
        </ul>
      </article>
    </div>
    <p v-if="store.data" class="mt-6 text-sm text-slate-400">
      Cloud: <span :class="store.data.cloud_enabled ? 'text-accent' : 'text-slate-300'">{{ store.data.cloud_enabled ? 'enabled' : 'disabled' }}</span>
    </p>
  </section>
</template>
