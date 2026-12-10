import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api, type PublicSettings } from '../services/api'

export const useSettingsStore = defineStore('settings', () => {
  const settings = ref<PublicSettings | null>(null)

  async function load(): Promise<void> {
    settings.value = await api.settings()
  }

  async function setCloud(enabled: boolean): Promise<void> {
    settings.value = await api.updateSettings({ cloud_enabled: enabled })
  }

  async function saveKey(key: string): Promise<void> {
    await api.setClaudeKey(key) // write-only: the key is never read back
    await load()
  }

  return { settings, load, setCloud, saveKey }
})
