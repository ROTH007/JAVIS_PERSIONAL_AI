import { defineStore } from 'pinia'
import { ref } from 'vue'

import { api, type AppSettings } from '../services/api'

export const useSettingsStore = defineStore('settings', () => {
  const settings = ref<AppSettings | null>(null)
  const error = ref<string | null>(null)

  async function run(action: () => Promise<void>) {
    error.value = null
    try {
      await action()
    } catch (e) {
      error.value = e instanceof Error ? e.message : String(e)
    }
  }

  const load = () =>
    run(async () => {
      settings.value = await api.settings()
    })

  const saveSecret = (id: string, value: string) =>
    run(async () => {
      await api.setSecret(id, value)
      settings.value = await api.settings()
    })

  return { settings, error, load, saveSecret }
})
