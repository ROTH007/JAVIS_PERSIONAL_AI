<script setup lang="ts">
import { t } from '../i18n'

defineProps<{ title: string; phase: string; description: string }>()
</script>

<template>
  <section class="p-8">
    <h1 class="text-2xl font-semibold text-slate-100">{{ title }}</h1>
    <p class="mt-2 max-w-2xl text-slate-400">{{ description }}</p>
    <p class="mt-6 inline-block rounded-md border border-navy-700 bg-navy-900 px-3 py-2 text-sm text-accent">
      {{ t('placeholder.soon', { phase }) }}
    </p>
  </section>
</template>
