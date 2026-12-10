import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import MicButton from '../src/components/MicButton.vue'
import { useVoiceStore } from '../src/stores/voice'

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

class FakeAudio {
  play = play
  pause = vi.fn()
}

const calls: string[] = []

beforeEach(() => {
  localStorage.clear()
  setActivePinia(createPinia())
  calls.length = 0
  now = 1000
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
  it('plays a reply unless muted, and remembers the mute', async () => {
    const voice = useVoiceStore()
    await voice.speak('Hello')
    expect(voice.error).toBeNull()
    expect(play).toHaveBeenCalledTimes(1)

    voice.toggleMute()
    await voice.speak('Hello again')
    expect(play).toHaveBeenCalledTimes(1)
    expect(calls).toHaveLength(1)

    setActivePinia(createPinia())
    expect(useVoiceStore().muted).toBe(true)
  })
})
