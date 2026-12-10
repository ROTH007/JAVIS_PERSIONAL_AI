<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { t } from '../i18n'
import { useSettingsStore } from '../stores/settings'

const store = useSettingsStore()
const key = ref('')
onMounted(() => store.load())

async function saveKey(): Promise<void> {
  await store.saveKey(key.value)
  key.value = ''
}
</script>

<template>
  <section class="max-w-xl space-y-8 p-8">
    <h1 class="text-2xl font-semibold text-slate-100">{{ t('nav.settings') }}</h1>
    <label v-if="store.settings" class="flex items-center gap-3">
      <input
        type="checkbox"
        :checked="store.settings.cloud_enabled"
        class="h-4 w-4 accent-cyan-400"
        @change="store.setCloud(($event.target as HTMLInputElement).checked)"
      />
      {{ t('settings.cloud') }}
    </label>
    <form class="space-y-2" @submit.prevent="saveKey">
      <label class="block text-sm text-slate-400">{{ t('settings.key') }}</label>
      <div class="flex gap-2">
        <input
          v-model="key"
          type="password"
          autocomplete="off"
          class="flex-1 rounded-md border border-navy-700 bg-navy-950 px-3 py-2 outline-none focus:border-accent"
        />
        <button :disabled="!key" class="rounded-md bg-accent px-4 py-2 text-navy-950 disabled:opacity-40">
          {{ t('settings.save') }}
        </button>
      </div>
      <p v-if="store.settings?.claude_key_set" class="text-xs text-slate-500">{{ t('settings.keySet') }}</p>
    </form>
  </section>
</template>
