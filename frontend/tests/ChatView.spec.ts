import { describe, expect, it, vi, beforeEach, afterEach } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import ChatView from '../src/views/ChatView.vue'

// Minimal EventSource stand-in that replays a scripted SSE stream.
class FakeEventSource {
  onmessage: ((e: MessageEvent) => void) | null = null
  listeners: Record<string, (() => void)[]> = {}
  constructor(public url: string) {
    setTimeout(() => {
      for (const token of ['At ', 'your service, sir.']) {
        this.onmessage?.(new MessageEvent('message', { data: JSON.stringify({ token }) }))
      }
      for (const fn of this.listeners.done ?? []) fn()
    })
  }
  addEventListener(type: string, fn: () => void) {
    ;(this.listeners[type] ??= []).push(fn)
  }
  close() {}
}

describe('ChatView', () => {
  beforeEach(() => {
    localStorage.clear()
    localStorage.setItem('archon.muted', 'true') // speech is covered in Voice.spec.ts
    setActivePinia(createPinia())
    vi.stubGlobal('EventSource', FakeEventSource)
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string) =>
        url.endsWith('/conversations')
          ? new Response(JSON.stringify({ conversations: [] }))
          : new Response(JSON.stringify({ task_id: 't1', conversation_id: 'c1' })),
      ),
    )
  })
  afterEach(() => vi.unstubAllGlobals())

  it('sends a message and renders the streamed reply', async () => {
    const wrapper = mount(ChatView)
    await wrapper.get('input').setValue('Hello')
    await wrapper.get('form').trigger('submit')
    // The fake stream replays on a timer, so wait for the reply rather than a fixed tick.
    await vi.waitFor(async () => {
      await flushPromises()
      expect(wrapper.findAll('li[data-role]')[1]?.text()).toContain('At your service, sir.')
    })
    const messages = wrapper.findAll('li[data-role]')
    expect(messages).toHaveLength(2)
    expect(messages[0]!.text()).toContain('Hello')
  })
})
