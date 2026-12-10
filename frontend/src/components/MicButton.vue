<script setup lang="ts">
import { onBeforeUnmount, ref } from 'vue'

import { t, type MessageKey } from '../i18n'
import { api } from '../services/api'
import { useVoiceStore } from '../stores/voice'
import NavIcon from './NavIcon.vue'

/** Push-to-talk: hold to record, release to turn it into text. */
const props = defineProps<{ disabled?: boolean }>()
const emit = defineEmits<{ text: [value: string] }>()

const MAX_MS = 60_000
const MIN_MS = 300

const voice = useVoiceStore()
const state = ref<'idle' | 'starting' | 'recording' | 'busy'>('idle')
const note = ref('')
let held = false
let gone = false
let recorder: MediaRecorder | null = null
let timer: ReturnType<typeof setTimeout> | undefined

function say(key: MessageKey) {
  note.value = t(key)
}

const close = (stream: MediaStream) => stream.getTracks().forEach((track) => track.stop())

async function press() {
  held = true
  if (props.disabled || state.value !== 'idle') return
  state.value = 'starting'
  note.value = ''
  voice.stop() // do not record the assistant talking
  let stream: MediaStream
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true })
  } catch {
    state.value = 'idle'
    say('voice.noMic')
    return
  }
  // Released while the browser was still asking for permission.
  if (!held || gone) {
    close(stream)
    state.value = 'idle'
    say('voice.tooShort')
    return
  }
  const chunks: Blob[] = []
  const started = Date.now()
  recorder = new MediaRecorder(stream)
  recorder.ondataavailable = (event) => chunks.push(event.data)
  recorder.onstop = () => {
    clearTimeout(timer)
    close(stream)
    if (gone) return
    if (Date.now() - started < MIN_MS) {
      state.value = 'idle'
      say('voice.tooShort')
      return
    }
    void transcribe(new Blob(chunks, { type: recorder?.mimeType }))
  }
  recorder.start()
  state.value = 'recording'
  timer = setTimeout(release, MAX_MS)
}

function release() {
  held = false
  if (state.value === 'recording' && recorder?.state === 'recording') recorder.stop()
}

async function transcribe(audio: Blob) {
  state.value = 'busy'
  try {
    const { text } = await api.transcribe(audio)
    if (text.trim()) emit('text', text.trim())
    else say('voice.notHeard')
  } catch (e) {
    note.value = e instanceof Error ? e.message : String(e)
  } finally {
    state.value = 'idle'
  }
}

function pointerDown(event: PointerEvent) {
  if (event.button !== 0) return
  // Keeps the release event coming even if the pointer slides off the button.
  ;(event.currentTarget as HTMLElement).setPointerCapture?.(event.pointerId)
  void press()
}

function keyDown(event: KeyboardEvent) {
  if (!event.repeat) void press()
}

onBeforeUnmount(() => {
  gone = true
  release()
})
</script>

<template>
  <div class="relative flex">
    <button
      type="button"
      :disabled="disabled || state === 'busy'"
      class="touch-none select-none rounded-full border p-2.5 disabled:opacity-40"
      :class="
        state === 'recording'
          ? 'border-red-400 bg-red-500/20 text-red-300'
          : 'border-accent/50 text-accent hover:bg-surface-raised'
      "
      :title="t('voice.hold')"
      :aria-label="t('voice.hold')"
      :aria-pressed="state === 'recording'"
      data-testid="mic"
      @pointerdown="pointerDown"
      @pointerup="release"
      @pointercancel="release"
      @keydown.space.prevent="keyDown"
      @keydown.enter.prevent="keyDown"
      @keyup.space.prevent="release"
      @keyup.enter.prevent="release"
      @blur="release"
      @contextmenu.prevent
    >
      <NavIcon name="mic" />
    </button>
    <p
      v-if="state === 'recording' || state === 'busy' || note"
      role="status"
      class="absolute bottom-full left-0 mb-2 w-max max-w-xs rounded-md border border-surface-line bg-surface-raised px-2 py-1 text-xs text-slate-300"
      data-testid="mic-status"
    >
      {{ state === 'recording' ? t('voice.recording') : state === 'busy' ? t('voice.busy') : note }}
    </p>
  </div>
</template>
