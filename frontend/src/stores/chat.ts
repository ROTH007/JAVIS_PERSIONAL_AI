import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api, streamChat } from '../services/api'

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  steps?: string[]
  error?: string
}

export const useChatStore = defineStore('chat', () => {
  const messages = ref<ChatMessage[]>([])
  const busy = ref(false)

  async function send(text: string): Promise<void> {
    const content = text.trim()
    if (!content || busy.value) return
    messages.value.push({ role: 'user', content })
    const reply: ChatMessage = { role: 'assistant', content: '', steps: [] }
    messages.value.push(reply)
    const live = messages.value[messages.value.length - 1]!
    busy.value = true
    try {
      const { stream_url } = await api.startChat(content)
      await new Promise<void>((resolve) => {
        streamChat(stream_url, {
          onToken: (t) => (live.content += t),
          onStep: (steps) => (live.steps = steps),
          onError: (detail) => {
            live.error = detail
            resolve()
          },
          onDone: resolve,
        })
      })
    } catch (err) {
      live.error = err instanceof Error ? err.message : String(err)
    } finally {
      busy.value = false
    }
  }

  return { messages, busy, send }
})
