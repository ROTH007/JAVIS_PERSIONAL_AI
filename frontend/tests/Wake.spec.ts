import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import WakeScreen from '../src/components/WakeScreen.vue'
import { createClapDetector, type Frame, type Heard } from '../src/wake/clapDetector'
import { openClapMicrophone } from '../src/wake/microphone'

vi.mock('../src/wake/microphone', () => ({ openClapMicrophone: vi.fn() }))

const STEP = 512 / 48000

/** Builds a recording as frames: quiet room, then whatever is added. */
function recording() {
  const frames: Frame[] = []
  const add = (seconds: number, rms: number, brightness = 0.1, peak = rms * 3) => {
    for (let i = 0; i < Math.max(1, Math.round(seconds / STEP)); i++) {
      frames.push({ time: frames.length * STEP, rms, peak, brightness })
    }
  }
  const quiet = (seconds: number) => add(seconds, 0.005)
  /** A burst that dies away within a few frames. */
  const clap = (loud = 0.3, brightness = 0.7) => {
    for (const share of [1, 0.55, 0.3, 0.15, 0.06]) add(STEP, loud * share, brightness)
  }
  const heard = () => {
    const detect = createClapDetector()
    return frames.map(detect).filter((h): h is Exclude<Heard, null> => h !== null)
  }
  quiet(0.5)
  return { add, quiet, clap, heard }
}

describe('clap detector', () => {
  it.each([0.2, 0.5, 0.9])('hears two claps %s s apart', (gap) => {
    const r = recording()
    r.clap()
    r.quiet(gap)
    r.clap()
    r.quiet(0.3)
    expect(r.heard()).toEqual(['clap', 'double'])
  })

  it('ignores a single clap, and two that are too far apart', () => {
    const r = recording()
    r.clap()
    r.quiet(1.6)
    r.clap()
    r.quiet(0.3)
    expect(r.heard()).toEqual(['clap', 'clap'])
  })

  it('ignores sounds that carry on, such as talking or music', () => {
    const r = recording()
    for (let i = 0; i < 4; i++) {
      r.add(0.35, 0.25, 0.6)
      r.quiet(0.2)
    }
    expect(r.heard()).toEqual([])
  })

  it('ignores dull thuds and faint clicks', () => {
    const r = recording()
    for (const [loud, brightness] of [[0.3, 0.03], [0.03, 0.9]] as const) {
      r.clap(loud, brightness)
      r.quiet(0.3)
      r.clap(loud, brightness)
      r.quiet(1.5)
    }
    expect(r.heard()).toEqual([])
  })

  it('does not hear claps over loud steady noise', () => {
    const r = recording()
    r.add(3, 0.2, 0.9)
    r.clap(0.35)
    r.add(0.3, 0.2, 0.9)
    r.clap(0.35)
    r.add(0.3, 0.2, 0.9)
    expect(r.heard()).toEqual([])
  })
})

const stopListening = vi.fn()
const close = vi.fn()
let frames: (frame: Frame) => void
let spoken: string[] = []

class FakeAudio {
  onended: (() => void) | null = null
  play = async () => queueMicrotask(() => this.onended?.())
  pause = vi.fn()
}

beforeEach(() => {
  localStorage.clear()
  setActivePinia(createPinia())
  spoken = []
  stopListening.mockClear()
  close.mockClear()
  vi.mocked(openClapMicrophone).mockImplementation(async (onFrame) => {
    frames = onFrame
    return { stopListening, close }
  })
  vi.stubGlobal('Audio', FakeAudio)
  URL.createObjectURL = () => 'blob:x'
  URL.revokeObjectURL = () => {}
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string, init?: RequestInit) => {
      if (url.endsWith('/system/health')) {
        return new Response(JSON.stringify({ summary: 'Disk C is 89% full.' }))
      }
      spoken.push(JSON.parse(init!.body as string).text)
      return new Response('wav')
    }),
  )
})

afterEach(() => vi.unstubAllGlobals())

const find = (wrapper: ReturnType<typeof mount>, id: string) => wrapper.find(`[data-testid=${id}]`)

describe('wake screen', () => {
  it('shows only the ring until two claps, then greets and wakes', async () => {
    const wrapper = mount(WakeScreen)
    await flushPromises()
    expect(find(wrapper, 'wake-name').text()).toBe('JAVIS')
    expect(find(wrapper, 'wake-hint').text()).toContain('Clap twice')
    expect(wrapper.find('input').exists()).toBe(false)
    expect(wrapper.emitted('awake')).toBeUndefined()

    let time = 0
    const feed = (rms: number, count = 1) => {
      for (let i = 0; i < count; i++) frames({ time: (time += STEP), rms, peak: rms * 3, brightness: 0.7 })
    }
    for (let clap = 0; clap < 2; clap++) {
      feed(0.005, 30)
      for (const rms of [0.3, 0.15, 0.05]) feed(rms)
    }
    await vi.waitFor(() => expect(wrapper.emitted('awake')).toHaveLength(1))
    expect(spoken.join(' ')).toBe('Welcome home, sir. Disk C is 89% full. What can I help you with, sir?')
    expect(stopListening).toHaveBeenCalled()
    expect(close).toHaveBeenCalled()
  })

  it('offers a button when the microphone is refused', async () => {
    vi.mocked(openClapMicrophone).mockRejectedValue(new Error('NotAllowedError'))
    const wrapper = mount(WakeScreen)
    await flushPromises()
    expect(find(wrapper, 'wake-hint').text()).toContain("isn't available")
    await find(wrapper, 'tap-to-wake').trigger('click')
    await vi.waitFor(() => expect(wrapper.emitted('awake')).toHaveLength(1))
    expect(spoken[0]).toBe('Welcome home, sir.')
  })

  it('can be skipped', async () => {
    const wrapper = mount(WakeScreen)
    await flushPromises()
    await find(wrapper, 'tap-to-wake').trigger('click')
    await find(wrapper, 'wake-skip').trigger('click')
    await flushPromises()
    expect(wrapper.emitted('awake')).toHaveLength(1)
  })

  it('releases the microphone while the tab is hidden', async () => {
    mount(WakeScreen)
    await flushPromises()
    const hidden = vi.spyOn(document, 'visibilityState', 'get').mockReturnValue('hidden')
    document.dispatchEvent(new Event('visibilitychange'))
    expect(close).toHaveBeenCalledTimes(1)
    hidden.mockReturnValue('visible')
    document.dispatchEvent(new Event('visibilitychange'))
    await flushPromises()
    expect(vi.mocked(openClapMicrophone).mock.calls.length).toBeGreaterThan(1)
    hidden.mockRestore()
  })
})
