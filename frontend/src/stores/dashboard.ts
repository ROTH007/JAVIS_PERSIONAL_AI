import { defineStore } from 'pinia'
import { ref } from 'vue'

import { api, type ConversationSummary, type KnowledgeItem } from '../services/api'

/** The most records the knowledge list returns at once. */
export const KNOWLEDGE_LIMIT = 200

export const useDashboardStore = defineStore('dashboard', () => {
  // null = could not be loaded, which is different from "there is nothing".
  const knowledge = ref<KnowledgeItem[] | null>(null)
  const pending = ref<number | null>(null)
  const conversations = ref<ConversationSummary[] | null>(null)

  async function attempt<T>(load: () => Promise<T>): Promise<T | null> {
    try {
      return await load()
    } catch {
      return null
    }
  }

  async function load() {
    const [items, queue, chats] = await Promise.all([
      attempt(async () => {
        const result = await api.knowledge.query({ limit: KNOWLEDGE_LIMIT })
        return result.mode === 'list' ? result.items : null
      }),
      attempt(async () => (await api.knowledge.reviewQueue()).items.length),
      attempt(async () => (await api.conversations()).conversations),
    ])
    knowledge.value = items
    pending.value = queue
    conversations.value = chats
  }

  return { knowledge, pending, conversations, load }
})
