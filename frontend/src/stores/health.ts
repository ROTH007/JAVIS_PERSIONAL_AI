import { defineStore } from 'pinia'
import { ref } from 'vue'

import { api, type HealthReport } from '../services/api'

export interface UsageSample {
  cpu: number | null
  memory: number | null
}

export const MAX_SAMPLES = 24

export const useHealthStore = defineStore('health', () => {
  const report = ref<HealthReport | null>(null)
  const samples = ref<UsageSample[]>([])
  const checking = ref(false)
  const error = ref<string | null>(null)

  async function check() {
    if (checking.value) return
    checking.value = true
    error.value = null
    try {
      const next = await api.systemHealth()
      report.value = next
      samples.value = [
        ...samples.value,
        { cpu: next.readings.cpu_percent, memory: next.readings.memory_percent },
      ].slice(-MAX_SAMPLES)
    } catch (e) {
      error.value = e instanceof Error ? e.message : String(e)
    } finally {
      checking.value = false
    }
  }

  return { report, samples, checking, error, check }
})
