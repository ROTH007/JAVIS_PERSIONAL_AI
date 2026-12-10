import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api, type ProvidersResponse } from '../services/api'

export const useProvidersStore = defineStore('providers', () => {
  const data = ref<ProvidersResponse | null>(null)
  const error = ref<string | null>(null)
  const loading = ref(false)

  async function refresh(): Promise<void> {
    loading.value = true
    error.value = null
    try {
      data.value = await api.providers()
    } catch (err) {
      error.value = err instanceof Error ? err.message : String(err)
    } finally {
      loading.value = false
    }
  }

  return { data, error, loading, refresh }
})
