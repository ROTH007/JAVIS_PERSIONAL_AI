import { defineStore } from 'pinia'
import { ref } from 'vue'

import { api } from '../services/api'
import { takePieces } from '../voice/split'

const MUTED_KEY = 'archon.muted'
/** Longer replies are cut off aloud: the rest is there to read. */
const MAX_SPOKEN_CHARS = 2000

/** Spoken replies. One at a time: starting or muting cuts off whatever is playing. */
export const useVoiceStore = defineStore('voice', () => {
  const muted = ref(localStorage.getItem(MUTED_KEY) === 'true')
  const error = ref<string | null>(null)
  let player: HTMLAudioElement | null = null
  let url: string | null = null
  let finish: (() => void) | null = null
  let turn = 0
  const ready = new Map<string, Promise<Blob | null>>()

  function stop() {
    turn += 1
    player?.pause()
    player = null
    finish?.() // a paused clip never ends, so release whoever is waiting for it
    finish = null
    if (url) URL.revokeObjectURL(url)
    url = null
  }

  /** Make a line's audio ahead of time, so it can start the moment it is needed. */
  function prepare(line: string) {
    if (muted.value) return
    const audio = api.speak(line)
    ready.set(line, audio)
    audio.catch(() => ready.delete(line)) // try again when it is actually wanted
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

  /**
   * Speaks a reply while it is still being written: `push` each token, then `end`.
   * Audio is made one piece at a time, ahead of what is playing.
   */
  function startReply() {
    stop()
    const mine = turn
    error.value = null
    let buffer = ''
    let said = 0
    let started = false
    let over = muted.value
    let making: Promise<unknown> = Promise.resolve()
    let playing: Promise<void> = Promise.resolve()

    function say(piece: string) {
      if (over) return
      said += piece.length
      if (said > MAX_SPOKEN_CHARS) {
        piece = 'The rest is on screen.'
        over = true
      }
      const audio = making.then(() =>
        mine === turn ? (ready.get(piece) ?? api.speak(piece)) : null,
      )
      making = audio.catch(() => null)
      playing = playing
        .then(async () => {
          const clip = await audio
          // Muted, or something newer started, while the audio was being made.
          if (clip && mine === turn) await play(clip)
        })
        .catch((e) => {
          over = true
          if (mine === turn) error.value = e instanceof Error ? e.message : String(e)
        })
    }

    function take(final: boolean) {
      if (mine !== turn) return
      const [pieces, rest] = takePieces(buffer, !started, final)
      buffer = rest
      started ||= pieces.length > 0
      pieces.forEach(say)
    }

    return {
      push(token: string) {
        buffer += token
        take(false)
      },
      /** Resolves once what has been cut off so far is spoken, or the speech was stopped. */
      spoken(): Promise<void> {
        return playing
      },
      /** Resolves when everything has been spoken, or the speech was stopped. */
      end(): Promise<void> {
        take(true)
        return playing
      },
    }
  }

  function speak(text: string): Promise<void> {
    const reply = startReply()
    reply.push(text)
    return reply.end()
  }

  function toggleMute() {
    muted.value = !muted.value
    localStorage.setItem(MUTED_KEY, String(muted.value))
    if (muted.value) stop()
  }

  return { muted, error, prepare, startReply, speak, stop, toggleMute }
})
