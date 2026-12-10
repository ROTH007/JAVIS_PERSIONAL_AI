import { describe, expect, it, vi, beforeEach } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import ChatView from '../src/views/ChatView.vue'

// Minimal EventSource stand-in that replays a scripted SSE stream.
class FakeEventSource {
  listeners: Record<string, ((e: MessageEvent) => void)[]> = {}
  constructor(public url: string) {
    setTimeout(() => {
      this.emit('step', { steps: ['intent', 'context'] })
      this.emit('token', { text: 'At ' })
      this.emit('token', { text: 'your service, sir.' })
      this.emit('done', {})
    })
  }
  addEventListener(type: string, fn: (e: MessageEvent) => void) {
    ;(this.listeners[type] ??= []).push(fn)
  }
  emit(type: string, data: unknown) {
    for (const fn of this.listeners[type] ?? []) fn(new MessageEvent(type, { data: JSON.stringify(data) }))
  }
  close() {}
}

describe('ChatView', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.stubGlobal('EventSource', FakeEventSource)
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => new Response(JSON.stringify({ task_id: 't1', stream_url: '/api/v1/chat/t1/stream' }), { status: 202 })),
    )
  })

  it('sends a message and renders the streamed reply', async () => {
    const wrapper = mount(ChatView)
    await wrapper.get('[data-test="chat-input"]').setValue('Hello')
    await wrapper.get('form').trigger('submit')
    await new Promise((r) => setTimeout(r, 0))
    await flushPromises()
    const messages = wrapper.findAll('[data-test="message"]')
    expect(messages).toHaveLength(2)
    expect(messages[0]!.text()).toContain('Hello')
    expect(messages[1]!.text()).toContain('At your service, sir.')
  })
})
