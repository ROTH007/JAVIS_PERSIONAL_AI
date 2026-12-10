import { defineStore } from 'pinia'
import { ref } from 'vue'

import { api } from '../services/api'

const MUTED_KEY = 'archon.muted'

/** Spoken replies. One at a time: starting or muting cuts off whatever is playing. */
export const useVoiceStore = defineStore('voice', () => {
  const muted = ref(localStorage.getItem(MUTED_KEY) === 'true')
  const error = ref<string | null>(null)
  let player: HTMLAudioElement | null = null
  let url: string | null = null
  let turn = 0

  function stop() {
    turn += 1
    player?.pause()
    player = null
    if (url) URL.revokeObjectURL(url)
    url = null
  }

  async function speak(text: string) {
    stop()
    if (muted.value || !text.trim()) return
    const mine = turn
    error.value = null
    try {
      const audio = await api.speak(text)
      // Muted, or something newer started, while the audio was being made.
      if (!audio || mine !== turn) return
      url = URL.createObjectURL(audio)
      player = new Audio(url)
      await player.play()
    } catch (e) {
      if (mine === turn) error.value = e instanceof Error ? e.message : String(e)
    }
  }

  function toggleMute() {
    muted.value = !muted.value
    localStorage.setItem(MUTED_KEY, String(muted.value))
    if (muted.value) stop()
  }

  return { muted, error, speak, stop, toggleMute }
})
