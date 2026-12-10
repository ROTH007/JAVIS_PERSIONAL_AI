import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import MicButton from '../src/components/MicButton.vue'
import { useVoiceStore } from '../src/stores/voice'
import { takePieces } from '../src/voice/split'

const stopTrack = vi.fn()
const play = vi.fn(async () => {})
let now = 0

class FakeRecorder {
  state = 'inactive'
  mimeType = 'audio/webm'
  ondataavailable: ((e: { data: Blob }) => void) | null = null
  onstop: (() => void) | null = null
  start() {
    this.state = 'recording'
  }
  stop() {
    this.state = 'inactive'
    this.ondataavailable?.({ data: new Blob(['sound']) })
    this.onstop?.()
  }
}

let autoEnd = true

class FakeAudio {
  onended: (() => void) | null = null
  play = async () => {
    await play()
    if (autoEnd) queueMicrotask(() => this.onended?.())
  }
  pause = vi.fn()
}

const calls: string[] = []

beforeEach(() => {
  localStorage.clear()
  setActivePinia(createPinia())
  calls.length = 0
  now = 1000
  autoEnd = true
  stopTrack.mockClear()
  play.mockClear()
  vi.spyOn(Date, 'now').mockImplementation(() => now)
  vi.stubGlobal('MediaRecorder', FakeRecorder)
  vi.stubGlobal('Audio', FakeAudio)
  URL.createObjectURL = () => 'blob:x'
  URL.revokeObjectURL = () => {}
  Object.defineProperty(navigator, 'mediaDevices', {
    configurable: true,
    value: { getUserMedia: vi.fn(async () => ({ getTracks: () => [{ stop: stopTrack }] })) },
  })
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string) => {
      calls.push(url)
      return url.endsWith('/transcribe')
        ? new Response(JSON.stringify({ text: ' Check my laptop. ' }))
        : new Response('wav')
    }),
  )
})

afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('push to talk', () => {
  it('records while held and emits the transcribed text', async () => {
    const wrapper = mount(MicButton)
    const button = wrapper.get('[data-testid=mic]')
    await button.trigger('keydown', { key: ' ' })
    await flushPromises()
    expect(button.attributes('aria-pressed')).toBe('true')
    now += 1500
    await button.trigger('keyup', { key: ' ' })
    await vi.waitFor(() => expect(wrapper.emitted('text')).toEqual([['Check my laptop.']]))
    expect(stopTrack).toHaveBeenCalled()
  })

  it('sends nothing for a quick tap', async () => {
    const wrapper = mount(MicButton)
    const button = wrapper.get('[data-testid=mic]')
    await button.trigger('keydown', { key: ' ' })
    await flushPromises()
    now += 50
    await button.trigger('keyup', { key: ' ' })
    await flushPromises()
    expect(calls).toEqual([])
    expect(wrapper.emitted('text')).toBeUndefined()
    expect(stopTrack).toHaveBeenCalled()
  })

  it('says so when the microphone is refused', async () => {
    navigator.mediaDevices.getUserMedia = vi.fn(async () => {
      throw new Error('NotAllowedError')
    })
    const wrapper = mount(MicButton)
    await wrapper.get('[data-testid=mic]').trigger('keydown', { key: ' ' })
    await flushPromises()
    expect(wrapper.get('[data-testid=mic-status]').text()).toContain('permission')
  })
})

describe('spoken replies', () => {
  it('stops between parts when muted mid-sentence', async () => {
    autoEnd = false
    const voice = useVoiceStore()
    const speaking = voice.speak('One. Two.')
    await vi.waitFor(() => expect(play).toHaveBeenCalledTimes(1))
    voice.toggleMute()
    await speaking
    expect(play).toHaveBeenCalledTimes(1)
    expect(voice.error).toBeNull()
  })

  it('plays a reply unless muted, and remembers the mute', async () => {
    const voice = useVoiceStore()
    await voice.speak('One. Two.')
    expect(voice.error).toBeNull()
    expect(play).toHaveBeenCalledTimes(2) // one per sentence

    voice.toggleMute()
    await voice.speak('Hello again')
    expect(play).toHaveBeenCalledTimes(2)
    expect(calls).toHaveLength(2) // two clips; nothing while muted

    setActivePinia(createPinia())
    expect(useVoiceStore().muted).toBe(true)
  })
  it('starts speaking before the reply is complete', async () => {
    const reply = useVoiceStore().startReply()
    for (const token of ['Good ', 'evening. ', 'Your lap']) reply.push(token)
    await vi.waitFor(() => expect(play).toHaveBeenCalledTimes(1))
    reply.push('top is fine.')
    await reply.end()
    expect(play).toHaveBeenCalledTimes(2)
  })
})

describe('cutting a reply into pieces', () => {
  const all = (text: string) => takePieces(text, true, true)[0]

  it('cuts at sentences and lines, keeping the unfinished tail', () => {
    expect(takePieces('One. Two! Thr', false)).toEqual([['One.', 'Two!'], ' Thr'])
    expect(all('1. Close tabs\n2. Empty the bin')).toEqual(['1. Close tabs', '2. Empty the bin'])
    expect(all('Use a tool, e.g. a profiler. Done.')).toEqual(['Use a tool, e.g. a profiler.', 'Done.'])
    expect(all('It is 3.5 GB. Fine.')).toEqual(['It is 3.5 GB.', 'Fine.'])
  })

  it('lets only the opening piece stop at a comma', () => {
    const text = 'In Phnom Penh right now: light drizzle, and warm. Later it clears, as usual.'
    expect(all(text)).toEqual([
      'In Phnom Penh right now: light drizzle,',
      'and warm.',
      'Later it clears, as usual.',
    ])
  })

  it('never cuts inside a code block, and breaks very long runs', () => {
    expect(takePieces('Run this:\n```\na. b\n', false)).toEqual([['Run this:'], '```\na. b\n'])
    expect(all('Run:\n```\na. b\n```\nDone.')).toEqual(['Run:', '```\na. b\n```', 'Done.'])
    expect(all('word '.repeat(120)).every((piece) => piece.length <= 220)).toBe(true)
  })
})
