<script setup lang="ts">
/**
 * What the page shows when it loads: the resting ring. Two claps (or the button) wake it;
 * the greeting itself is run by the wake store.
 */
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

import { t } from '../i18n'
import { useVoiceStore } from '../stores/voice'
import { useWakeStore } from '../stores/wake'
import { createClapDetector } from '../wake/clapDetector'
import { openClapMicrophone, type ClapMicrophone } from '../wake/microphone'
import HudRing from './hud/HudRing.vue'

const voice = useVoiceStore()
const wake = useWakeStore()
const mic = ref<'starting' | 'listening' | 'unavailable'>('starting')
const heardOne = ref(false)

let microphone: ClapMicrophone | null = null
let opening = false
let gone = false
let forget: ReturnType<typeof setTimeout> | undefined

const asleep = computed(() => wake.phase === 'asleep')
const hint = computed(() => {
  if (mic.value === 'unavailable') return t('wake.noMic')
  if (mic.value === 'starting') return t('wake.starting')
  return heardOne.value ? t('wake.again') : t('wake.clap')
})

/** Listening happens only while the ring is resting and the tab is in front. */
const wanted = () => !gone && asleep.value && document.visibilityState !== 'hidden'

async function listen() {
  if (opening || microphone || !wanted()) return
  opening = true
  mic.value = 'starting'
  const detect = createClapDetector()
  try {
    const opened = await openClapMicrophone((frame) => {
      if (!asleep.value) return
      const heard = detect(frame)
      if (heard === 'double') start()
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
  if (!asleep.value) return
  if (document.visibilityState === 'hidden') release()
  else void listen()
}

/** Hands the microphone over: the greeting outlives this screen. */
function start() {
  if (!asleep.value) return
  const handed = microphone
  microphone = null
  void wake.wake(handed)
}

onMounted(() => {
  document.addEventListener('visibilitychange', onVisibility)
  voice.prepare(t('wake.welcome')) // ready in advance, so the greeting starts at once
  void listen()
})

onBeforeUnmount(() => {
  gone = true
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
        :value="asleep ? null : 100"
        :color="asleep ? '#2a7fb8' : '#38bdf8'"
        :spin="asleep ? 0.3 : 3"
        :label="t('app.name')"
      >
        <p class="name font-bold tracking-[0.35em] text-sky-50" data-testid="wake-name">
          {{ t('app.name') }}
        </p>
      </HudRing>
    </div>

    <template v-if="asleep">
      <p class="text-sm text-slate-400" role="status" data-testid="wake-hint">{{ hint }}</p>
      <button
        type="button"
        class="rounded-full border border-accent/40 px-4 py-1.5 text-xs text-accent hover:bg-surface-raised"
        data-testid="tap-to-wake"
        @click="start"
      >
        {{ t('wake.tap') }}
      </button>
    </template>
    <template v-else>
      <p class="text-sm text-slate-300" aria-live="polite" data-testid="wake-caption">
        {{ t('wake.welcome') }}
      </p>
      <button
        type="button"
        class="text-xs text-slate-500 underline hover:text-accent"
        data-testid="wake-skip"
        @click="wake.skip"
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
