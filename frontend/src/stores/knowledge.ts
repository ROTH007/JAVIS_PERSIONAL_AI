import { defineStore } from 'pinia'
import { ref } from 'vue'
import {
  api,
  type Category,
  type GovernanceAction,
  type KnowledgeDetail,
  type KnowledgeHit,
  type KnowledgeItem,
  type KnowledgeVerification,
  type KnowledgeVersion,
  type NewKnowledge,
  type TrustStatus,
} from '../services/api'

export const useKnowledgeStore = defineStore('knowledge', () => {
  const items = ref<KnowledgeItem[]>([])
  const hits = ref<KnowledgeHit[] | null>(null)
  const queue = ref<KnowledgeItem[]>([])
  const selected = ref<KnowledgeDetail | null>(null)
  const versions = ref<KnowledgeVersion[]>([])
  const history = ref<KnowledgeVerification[]>([])
  const error = ref<string | null>(null)
  const loading = ref(false)

  const filters = ref<{ q: string; trust: TrustStatus[]; category: Category[]; includeRestricted: boolean }>({
    q: '',
    trust: [],
    category: [],
    includeRestricted: false,
  })

  async function guard<T>(fn: () => Promise<T>): Promise<T | undefined> {
    loading.value = true
    error.value = null
    try {
      return await fn()
    } catch (err) {
      error.value = err instanceof Error ? err.message : String(err)
      return undefined
    } finally {
      loading.value = false
    }
  }

  async function refresh(): Promise<void> {
    const f = filters.value
    await guard(async () => {
      const res = await api.knowledge.query({
        q: f.q || undefined,
        trust: f.trust,
        category: f.category,
        includeRestricted: f.includeRestricted,
      })
      if (res.mode === 'search') {
        hits.value = res.results
      } else {
        hits.value = null
        items.value = res.items
      }
    })
  }

  async function loadQueue(): Promise<void> {
    await guard(async () => (queue.value = (await api.knowledge.reviewQueue()).items))
  }

  async function open(id: string): Promise<void> {
    await guard(async () => {
      const [detail, v, h] = await Promise.all([
        api.knowledge.detail(id),
        api.knowledge.versions(id),
        api.knowledge.verifications(id),
      ])
      selected.value = detail
      versions.value = v.versions
      history.value = h.verifications
    })
  }

  function close(): void {
    selected.value = null
  }

  async function afterChange(id: string): Promise<void> {
    await Promise.all([refresh(), loadQueue()])
    if (selected.value?.item.id === id) await open(id)
  }

  async function add(body: NewKnowledge): Promise<KnowledgeItem | undefined> {
    const item = await guard(() => api.knowledge.add(body))
    if (item) await afterChange(item.id)
    return item
  }

  async function upload(files: File[], category: Category): Promise<number> {
    const res = await guard(() => api.knowledge.upload(files, category))
    await Promise.all([refresh(), loadQueue()])
    return res?.items.length ?? 0
  }

  async function act(id: string, action: GovernanceAction): Promise<void> {
    const ok = await guard(() => api.knowledge.act(id, action))
    if (ok) await afterChange(id)
  }

  async function edit(id: string, body: { content?: string; title?: string; reason?: string }): Promise<void> {
    const ok = await guard(() => api.knowledge.edit(id, body))
    if (ok) await afterChange(id)
  }

  return {
    items, hits, queue, selected, versions, history, error, loading, filters,
    refresh, loadQueue, open, close, add, upload, act, edit,
  }
})
