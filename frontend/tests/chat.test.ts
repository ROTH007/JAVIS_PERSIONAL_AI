import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { useChatStore } from '../src/stores/chat'
import ChatView from '../src/views/ChatView.vue'

class FakeEventSource {
  onmessage: ((e: { data: string }) => void) | null = null
  onerror: (() => void) | null = null
  addEventListener(name: string, done: () => void) {
    if (name !== 'done') return
    queueMicrotask(() => {
      for (const token of ['Hello', ' there']) this.onmessage?.({ data: JSON.stringify({ token }) })
      done()
    })
  }
  close() {}
}

/** Answers by "METHOD /path"; records chat request bodies. */
function backend(routes: Record<string, [number, unknown]>) {
  const sent: Record<string, unknown>[] = []
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string, init: RequestInit) => {
      if (init.body) sent.push(JSON.parse(init.body as string))
      const [status, body] = routes[`${init.method} ${url.replace('/api/v1', '')}`] ?? [404, {}]
      return new Response(JSON.stringify(body), { status })
    }),
  )
  return sent
}

const list: [number, unknown] = [200, { conversations: [{ id: 'c1', title: 'Earlier chat' }] }]

describe('chat', () => {
  beforeEach(() => {
    localStorage.clear()
    localStorage.setItem('archon.muted', 'true') // speech is covered in Voice.spec.ts
    setActivePinia(createPinia())
    vi.stubGlobal('EventSource', FakeEventSource)
  })
  afterEach(() => vi.unstubAllGlobals())

  it('streams a reply and keeps the conversation for follow-ups', async () => {
    const sent = backend({
      'POST /chat': [200, { task_id: 't1', conversation_id: 'c1' }],
      'GET /conversations': list,
    })
    const wrapper = mount(ChatView, { global: { plugins: [createPinia()] } })
    for (const text of ['hi', 'and again']) {
      await wrapper.find('input').setValue(text)
      await wrapper.find('form').trigger('submit')
      await flushPromises()
    }
    const items = wrapper.findAll('li[data-role]')
    expect(items.map((i) => i.attributes('data-role'))).toEqual([
      'user',
      'assistant',
      'user',
      'assistant',
    ])
    expect(items[1]!.text()).toContain('Hello there')
    expect(sent.map((b) => b.conversation_id)).toEqual([undefined, 'c1'])
    expect(wrapper.find('[data-testid=conversation]').text()).toBe('Earlier chat')
  })

  it('restores the last conversation and can start a new one', async () => {
    localStorage.setItem('archon.conversation', 'c1')
    backend({
      'GET /conversations/c1': [200, { messages: [{ role: 'user', content: 'remember me' }] }],
      'GET /conversations': list,
    })
    const chat = useChatStore()
    await chat.load()
    expect(chat.messages).toHaveLength(1)
    chat.newChat()
    expect(chat.messages).toEqual([])
    expect(localStorage.getItem('archon.conversation')).toBeNull()
  })

  it('forgets a conversation that no longer exists', async () => {
    localStorage.setItem('archon.conversation', 'gone')
    backend({ 'GET /conversations': [200, { conversations: [] }] })
    const chat = useChatStore()
    await chat.load()
    expect(chat.currentId).toBeNull()
    expect(chat.error).toBeNull()
  })

  it('reports a backend error', async () => {
    backend({ 'POST /chat': [503, { error: 'no provider' }] })
    const chat = useChatStore()
    await chat.send('hi')
    expect(chat.error).toBe('no provider')
    expect(chat.busy).toBe(false)
  })
})
