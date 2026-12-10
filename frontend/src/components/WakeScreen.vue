<script setup lang="ts">
/**
 * What the page shows when it loads: the resting ring. Two claps (or the button) wake it,
 * JAVIS greets with a short health summary, and then the app appears.
 */
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

import { t } from '../i18n'
import { api, type HealthReport } from '../services/api'
import { useVoiceStore } from '../stores/voice'
import { createClapDetector } from '../wake/clapDetector'
import { openClapMicrophone, type ClapMicrophone } from '../wake/microphone'
import HudRing from './hud/HudRing.vue'

const emit = defineEmits<{ awake: [] }>()

const HEALTH_TIMEOUT_MS = 20_000
/** How long the words stay up when they could not be (or were not to be) heard. */
const READING_MS = 6000

const voice = useVoiceStore()
const phase = ref<'idle' | 'greeting'>('idle')
const mic = ref<'starting' | 'listening' | 'unavailable'>('starting')
const heardOne = ref(false)
const caption = ref('')

let microphone: ClapMicrophone | null = null
let opening = false
let over = false
let forget: ReturnType<typeof setTimeout> | undefined

const hint = computed(() => {
  if (mic.value === 'unavailable') return t('wake.noMic')
  if (mic.value === 'starting') return t('wake.starting')
  return heardOne.value ? t('wake.again') : t('wake.clap')
})

/** Listening happens only while this screen is idle and the tab is in front. */
const wanted = () => !over && phase.value === 'idle' && document.visibilityState !== 'hidden'

async function listen() {
  if (opening || microphone || !wanted()) return
  opening = true
  mic.value = 'starting'
  const detect = createClapDetector()
  try {
    const opened = await openClapMicrophone((frame) => {
      if (phase.value !== 'idle') return
      const heard = detect(frame)
      if (heard === 'double') void wake()
      else if (heard === 'clap') {
        heardOne.value = true
        clearTimeout(forget)
        forget = setTimeout(() => (heardOne.value = false), 1000)
      }
    })
    // Things may have moved on while the browser was asking for permission.
    if (wanted()) {
      microphone = opened
      mic.value = 'listening'
    } else opened.close()
  } catch {
    mic.value = 'unavailable'
  } finally {
    opening = false
  }
}

function release() {
  microphone?.close()
  microphone = null
}

function onVisibility() {
  if (phase.value !== 'idle') return
  if (document.visibilityState === 'hidden') release()
  else void listen()
}

function within<T>(promise: Promise<T>, ms: number): Promise<T | null> {
  return Promise.race([
    promise.catch(() => null),
    new Promise<null>((resolve) => setTimeout(() => resolve(null), ms)),
  ])
}

async function wake() {
  if (phase.value !== 'idle' || over) return
  phase.value = 'greeting'
  microphone?.stopListening()
  const health = within<HealthReport>(api.systemHealth(), HEALTH_TIMEOUT_MS)
  const speech = voice.startReply()
  caption.value = t('wake.welcome')
  speech.push(`${caption.value} `)

  const rest = `${(await health)?.summary || t('wake.noReport')} ${t('wake.question')}`
  if (over) return
  caption.value = `${caption.value} ${rest}`
  speech.push(rest)
  await speech.end()
  if (!over && (voice.muted || voice.error)) {
    await new Promise((resolve) => setTimeout(resolve, READING_MS))
  }
  finish()
}

function finish() {
  if (over) return
  over = true
  release()
  emit('awake')
}

function skip() {
  voice.stop()
  finish()
}

onMounted(() => {
  document.addEventListener('visibilitychange', onVisibility)
  voice.prepare(t('wake.welcome')) // ready in advance, so the greeting starts at once
  void listen()
})

onBeforeUnmount(() => {
  over = true
  clearTimeout(forget)
  document.removeEventListener('visibilitychange', onVisibility)
  release()
})
</script>

<template>
  <main class="flex h-full flex-col items-center justify-center gap-4 p-6 text-center">
    <h1 class="sr-only">{{ t('app.name') }}</h1>
    <div class="w-full max-w-[min(34rem,68vh)]">
      <HudRing
        :value="phase === 'idle' ? null : 100"
        :color="phase === 'idle' ? '#2a7fb8' : '#38bdf8'"
        :spin="phase === 'idle' ? 0.3 : 3"
        :label="t('app.name')"
      >
        <p class="name font-bold tracking-[0.35em] text-sky-50" data-testid="wake-name">
          {{ t('app.name') }}
        </p>
      </HudRing>
    </div>

    <template v-if="phase === 'idle'">
      <p class="text-sm text-slate-400" role="status" data-testid="wake-hint">{{ hint }}</p>
      <button
        type="button"
        class="rounded-full border border-accent/40 px-4 py-1.5 text-xs text-accent hover:bg-surface-raised"
        data-testid="tap-to-wake"
        @click="wake"
      >
        {{ t('wake.tap') }}
      </button>
    </template>
    <template v-else>
      <p class="max-w-xl text-sm text-slate-300" aria-live="polite" data-testid="wake-caption">
        {{ caption }}
      </p>
      <button
        type="button"
        class="text-xs text-slate-500 underline hover:text-accent"
        data-testid="wake-skip"
        @click="skip"
      >
        {{ t('wake.skip') }}
      </button>
    </template>
  </main>
</template>

<style scoped>
.name {
  font-size: 5.5cqw;
  /* The letter spacing also trails the last letter: balance it to stay centred. */
  padding-left: 0.35em;
}
</style>
