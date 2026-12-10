import { defineStore } from 'pinia'
import { ref } from 'vue'

import {
  api,
  ApiError,
  streamReply,
  type ChatMessage,
  type ConversationSummary,
} from '../services/api'
import { useVoiceStore } from './voice'

/** Only the id is kept in the browser; the transcript lives in the backend. */
const CURRENT_KEY = 'archon.conversation'

export const useChatStore = defineStore('chat', () => {
  const messages = ref<ChatMessage[]>([])
  const conversations = ref<ConversationSummary[]>([])
  const currentId = ref<string | null>(localStorage.getItem(CURRENT_KEY))
  const busy = ref(false)
  const error = ref<string | null>(null)
  const voice = useVoiceStore()

  const describe = (e: unknown) => (e instanceof Error ? e.message : String(e))

  function select(id: string | null) {
    currentId.value = id
    if (id) localStorage.setItem(CURRENT_KEY, id)
    else localStorage.removeItem(CURRENT_KEY)
  }

  function newChat() {
    if (busy.value) return
    select(null)
    messages.value = []
    error.value = null
  }

  async function refresh() {
    try {
      conversations.value = (await api.conversations()).conversations
    } catch (e) {
      error.value = describe(e)
    }
  }

  async function open(id: string) {
    if (busy.value) return
    busy.value = true
    error.value = null
    try {
      messages.value = (await api.conversation(id)).messages
      select(id)
    } catch (e) {
      if (e instanceof ApiError && e.status === 404) {
        select(null)
        messages.value = []
      } else {
        error.value = describe(e)
      }
    } finally {
      busy.value = false
    }
  }

  /** Called when the chat view appears: restore where the user left off. */
  async function load() {
    if (currentId.value && !messages.value.length) await open(currentId.value)
    await refresh()
  }

  async function remove(id: string) {
    if (busy.value) return
    error.value = null
    try {
      await api.deleteConversation(id)
      if (id === currentId.value) newChat()
    } catch (e) {
      error.value = describe(e)
    }
    await refresh()
  }

  async function send(text: string) {
    const content = text.trim()
    if (!content || busy.value) return
    busy.value = true
    error.value = null
    voice.stop()
    messages.value.push({ role: 'user', content })
    try {
      const task = await api.startChat(content, currentId.value)
      select(task.conversation_id)
      const index = messages.value.push({ role: 'assistant', content: '' }) - 1
      const speech = voice.startReply()
      try {
        await streamReply(
          task.task_id,
          (token) => {
            messages.value[index]!.content += token
            speech.push(token)
          },
          (sources) => {
            messages.value[index]!.sources = sources
          },
        )
        void speech.end()
      } finally {
        if (!messages.value[index]!.content) messages.value.splice(index, 1)
      }
    } catch (e) {
      // Deleted elsewhere: the next message starts a new conversation.
      if (e instanceof ApiError && e.status === 404) select(null)
      error.value = describe(e)
    } finally {
      busy.value = false
    }
    if (!error.value) await refresh()
  }

  return { messages, conversations, currentId, busy, error, send, load, open, newChat, remove }
})
