import { defineStore } from 'pinia'
import { ref } from 'vue'

import { api, type Provider } from '../services/api'

export const useProvidersStore = defineStore('providers', () => {
  const providers = ref<Provider[]>([])
  const cloudEnabled = ref(false)
  const error = ref<string | null>(null)

  async function load() {
    error.value = null
    try {
      const list = await api.providers()
      providers.value = list.providers
      cloudEnabled.value = list.cloud_enabled
    } catch (e) {
      error.value = e instanceof Error ? e.message : String(e)
    }
  }

  return { providers, cloudEnabled, error, load }
})
