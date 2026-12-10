<script setup lang="ts">
import { onMounted, ref } from 'vue'

import { t } from '../i18n'
import { useSettingsStore } from '../stores/settings'

const store = useSettingsStore()
const value = ref('')
onMounted(store.load)

async function save(id: string) {
  const secret = value.value
  value.value = ''
  await store.saveSecret(id, secret)
}
</script>

<template>
  <section class="mx-auto max-w-3xl space-y-4">
    <h2 class="text-lg font-semibold">{{ t('settings.title') }}</h2>
    <p v-if="store.error" role="alert" class="text-sm text-red-400">{{ store.error }}</p>
    <form
      v-for="secret in store.settings?.secrets ?? []"
      :key="secret.id"
      class="space-y-2 rounded-lg border border-surface-line bg-surface-raised p-4"
      @submit.prevent="save(secret.id)"
    >
      <label :for="secret.id" class="block font-medium">{{ t('settings.apiKey') }}</label>
      <p class="text-xs text-slate-500">{{ t('settings.apiKeyHint') }}</p>
      <p class="text-sm text-accent">
        {{ secret.is_set ? t('settings.keySet') : t('settings.keyUnset') }}
      </p>
      <div class="flex gap-2">
        <input
          :id="secret.id"
          v-model="value"
          type="password"
          autocomplete="off"
          class="flex-1 rounded border border-surface-line bg-surface px-3 py-2 outline-none focus:border-accent"
        />
        <button
          type="submit"
          :disabled="!value.trim()"
          class="rounded bg-accent px-4 py-2 text-surface disabled:opacity-40"
        >
          {{ t('settings.save') }}
        </button>
      </div>
    </form>
  </section>
</template>
