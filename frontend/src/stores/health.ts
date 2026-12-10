import { defineStore } from 'pinia'
import { ref } from 'vue'

import { api, type HealthReport } from '../services/api'

export const useHealthStore = defineStore('health', () => {
  const report = ref<HealthReport | null>(null)
  const checking = ref(false)
  const error = ref<string | null>(null)

  async function check() {
    if (checking.value) return
    checking.value = true
    error.value = null
    try {
      report.value = await api.systemHealth()
    } catch (e) {
      error.value = e instanceof Error ? e.message : String(e)
    } finally {
      checking.value = false
    }
  }

  return { report, checking, error, check }
})
