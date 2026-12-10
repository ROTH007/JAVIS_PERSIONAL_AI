import { defineStore } from 'pinia'
import { ref } from 'vue'

import { t } from '../i18n'
import type { ClapMicrophone } from '../wake/microphone'
import { useHealthStore } from './health'
import { useVoiceStore } from './voice'

const HEALTH_TIMEOUT_MS = 20_000
/** The lit ring stays at least this long, so the change reads as a transition. */
const MIN_WELCOME_MS = 1200
/** The app appears by this point even if the voice is slow or silent. */
const MAX_WELCOME_MS = 6000

const pause = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms))

function within<T>(promise: Promise<T>, ms: number): Promise<T | null> {
  return Promise.race([promise.catch(() => null), pause(ms).then(() => null)])
}

/**
 * The start-up greeting. It lives here rather than in the wake screen because it carries
 * on after the dashboard has replaced that screen.
 */
export const useWakeStore = defineStore('wake', () => {
  /** asleep: resting ring. welcoming: ring lit, "Welcome home". awake: the app is shown. */
  const phase = ref<'asleep' | 'welcoming' | 'awake'>('asleep')
  const voice = useVoiceStore()
  const health = useHealthStore()

  /** `microphone` is kept open until JAVIS has finished: it is what allows the voice to
   * play before the page has been clicked. */
  async function wake(microphone: ClapMicrophone | null) {
    if (phase.value !== 'asleep') {
      microphone?.close()
      return
    }
    phase.value = 'welcoming'
    microphone?.stopListening()
    // Through the dashboard's store, so it opens with these readings instead of checking again.
    const checked = within(health.check(), HEALTH_TIMEOUT_MS)
    const speech = voice.startReply()
    speech.push(`${t('wake.welcome')} `)
    await Promise.all([pause(MIN_WELCOME_MS), within(speech.spoken(), MAX_WELCOME_MS)])
    phase.value = 'awake'

    await checked
    const summary = health.report?.summary || t('wake.noReport')
    speech.push(`${summary} ${t('wake.question')}`)
    await speech.end()
    microphone?.close()
  }

  /** Straight to the app, silently. */
  function skip() {
    voice.stop()
    phase.value = 'awake'
  }

  return { phase, wake, skip }
})
