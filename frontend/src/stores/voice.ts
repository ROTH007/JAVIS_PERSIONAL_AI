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
  let finish: (() => void) | null = null
  let turn = 0

  function stop() {
    turn += 1
    player?.pause()
    player = null
    finish?.() // a paused clip never ends, so release whoever is waiting for it
    finish = null
    if (url) URL.revokeObjectURL(url)
    url = null
  }

  /** Resolves when the clip has finished, or when it is stopped. */
  function play(audio: Blob): Promise<void> {
    return new Promise((resolve, reject) => {
      if (url) URL.revokeObjectURL(url)
      url = URL.createObjectURL(audio)
      player = new Audio(url)
      finish = resolve
      player.onended = () => resolve()
      player.onerror = () => reject(new Error('playback failed'))
      player.play().catch(reject)
    })
  }

  /** Speaks piece by piece, making the next piece while the current one plays. */
  async function speak(text: string) {
    stop()
    if (muted.value || !text.trim()) return
    const mine = turn
    error.value = null
    try {
      const { parts } = await api.speechParts(text)
      const make = (part: string | undefined) => {
        const audio = part && mine === turn ? api.speak(part) : null
        audio?.catch(() => {}) // reported when its turn comes
        return audio
      }
      let next = make(parts[0])
      for (let i = 0; next; i += 1) {
        const audio = await next
        // Muted, or something newer started, while the audio was being made.
        if (mine !== turn) return
        next = make(parts[i + 1])
        if (audio) await play(audio)
        if (mine !== turn) return
      }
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
