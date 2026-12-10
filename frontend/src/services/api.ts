const BASE = '/api/v1'

export interface Health {
  provider: string
  available: boolean
  latency_ms: number | null
  detail: string | null
}

export interface Provider {
  name: string
  kind: 'local' | 'cloud'
  enabled: boolean
  models: Record<string, string>
  health: Health
}

export interface ProviderList {
  cloud_enabled: boolean
  default_provider: string
  providers: Provider[]
}

export type Severity = 'ok' | 'warning' | 'problem'

export interface Finding {
  id: string
  severity: Severity
  title: string
  detail: string
  suggestion: string | null
}

export interface ProcessReading {
  name: string
  cpu_percent: number
  memory_mb: number
}

export interface HealthReport {
  checked_at: string
  overall: Severity
  findings: Finding[]
  readings: {
    cpu_percent: number | null
    memory_percent: number | null
    disks: { mount: string; percent_used: number }[]
    top_cpu: ProcessReading[]
    top_memory: ProcessReading[]
    unavailable: string[]
  }
}

export interface ChatTask {
  task_id: string
  conversation_id: string
}

export interface ConversationSummary {
  id: string
  title: string
  updated_at: string
}

export interface ChatSource {
  item_id: string
  title: string
  trust_status: TrustStatus
}

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  /** Knowledge records the reply was given (only for replies in this session). */
  sources?: ChatSource[]
}

export type TrustStatus =
  | 'Trusted'
  | 'User-provided'
  | 'Pending'
  | 'Outdated'
  | 'Rejected'
  | 'Archived'
export type AccessLevel = 'Normal' | 'Restricted'
export type Category = 'User' | 'Project' | 'Technical' | 'System' | 'Operational'
export type SourceType = 'user' | 'document' | 'project' | 'system' | 'conversation' | 'ai'
export type GovernanceAction = 'approve' | 'reject' | 'archive' | 'revalidate' | 'restore'

export const TRUST_STATUSES: TrustStatus[] = [
  'Trusted',
  'User-provided',
  'Pending',
  'Outdated',
  'Rejected',
  'Archived',
]
export const CATEGORIES: Category[] = ['User', 'Project', 'Technical', 'System', 'Operational']

export interface KnowledgeItem {
  id: string
  source_id: string
  category: Category
  title: string
  trust_status: TrustStatus
  access_level: AccessLevel
  project_id: string | null
  current_version: number
  conflict_with: string | null
  last_verified_at: string | null
  revalidate_after: string | null
  created_at: string
  updated_at: string
}

export interface KnowledgeHit {
  item_id: string
  chunk_id: string
  title: string
  content: string
  category: Category
  source_type: SourceType
  source_uri: string | null
  trust_status: TrustStatus
  access_level: AccessLevel
  score: number
}

export interface KnowledgeDetail {
  item: KnowledgeItem
  content: string
  source: { id: string; type: SourceType; uri: string | null; authoritative: boolean } | null
}

export interface KnowledgeVersion {
  id: string
  version_no: number
  content: string
  changed_by: string
  change_reason: string | null
  created_at: string
}

export interface KnowledgeVerification {
  id: string
  actor: string
  method: string
  old_status: TrustStatus | null
  new_status: TrustStatus
  created_at: string
}

export interface NewKnowledge {
  title: string
  content: string
  category: Category
  access_level?: AccessLevel
  source_type?: SourceType
  source_uri?: string
}

export interface KnowledgeQuery {
  q?: string
  trust?: TrustStatus[]
  category?: Category[]
  includeRestricted?: boolean
  limit?: number
}

export type KnowledgeResult =
  | { mode: 'list'; items: KnowledgeItem[] }
  | { mode: 'search'; results: KnowledgeHit[] }

export interface SecretState {
  id: string
  provider: string
  is_set: boolean
}

export interface AppSettings {
  environment: string
  language: string
  cloud_enabled: boolean
  secrets: SecretState[]
}

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message)
  }
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const response = await fetch(`${BASE}${path}`, {
    method,
    headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (!response.ok) {
    const detail = await response.json().catch(() => null)
    throw new ApiError(response.status, detail?.error ?? response.statusText)
  }
  return (response.status === 204 ? undefined : await response.json()) as T
}

export const api = {
  startChat: (message: string, conversationId: string | null) =>
    request<ChatTask>('POST', '/chat', {
      message,
      stream: true,
      conversation_id: conversationId ?? undefined,
    }),
  conversations: () => request<{ conversations: ConversationSummary[] }>('GET', '/conversations'),
  conversation: (id: string) =>
    request<{ messages: ChatMessage[] }>('GET', `/conversations/${encodeURIComponent(id)}`),
  deleteConversation: (id: string) =>
    request<void>('DELETE', `/conversations/${encodeURIComponent(id)}`),
  speechParts: (text: string) => request<{ parts: string[] }>('POST', '/voice/parts', { text }),
  /** A WAV of the text being spoken, or null if there is nothing to say. */
  async speak(text: string): Promise<Blob | null> {
    const response = await fetch(`${BASE}/voice/speak`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text }),
    })
    if (!response.ok) {
      const detail = await response.json().catch(() => null)
      throw new ApiError(response.status, detail?.error ?? response.statusText)
    }
    return response.status === 204 ? null : response.blob()
  },
  async transcribe(audio: Blob): Promise<{ text: string }> {
    const form = new FormData()
    form.append('audio', audio, 'speech')
    const response = await fetch(`${BASE}/voice/transcribe`, { method: 'POST', body: form })
    if (!response.ok) {
      const detail = await response.json().catch(() => null)
      throw new ApiError(response.status, detail?.error ?? response.statusText)
    }
    return response.json()
  },
  providers: () => request<ProviderList>('GET', '/providers'),
  systemHealth: () => request<HealthReport>('GET', '/system/health'),
  settings: () => request<AppSettings>('GET', '/settings'),
  setSecret: (id: string, value: string) =>
    request<void>('PUT', `/settings/secrets/${encodeURIComponent(id)}`, { value }),
  knowledge: {
    query: (q: KnowledgeQuery) => {
      const params = new URLSearchParams()
      if (q.q) params.set('q', q.q)
      if (q.trust?.length) params.set('trust', q.trust.join(','))
      if (q.category?.length) params.set('category', q.category.join(','))
      if (q.includeRestricted) params.set('include_restricted', 'true')
      if (q.limit) params.set('limit', String(q.limit))
      return request<KnowledgeResult>('GET', `/knowledge?${params}`)
    },
    add: (body: NewKnowledge) => request<KnowledgeItem>('POST', '/knowledge', body),
    detail: (id: string) => request<KnowledgeDetail>('GET', `/knowledge/${encodeURIComponent(id)}`),
    edit: (id: string, body: { content?: string; title?: string; reason?: string }) =>
      request<KnowledgeItem>('PATCH', `/knowledge/${encodeURIComponent(id)}`, body),
    act: (id: string, action: GovernanceAction) =>
      request<KnowledgeItem>('POST', `/knowledge/${encodeURIComponent(id)}/${action}`, {}),
    versions: (id: string) =>
      request<{ versions: KnowledgeVersion[] }>('GET', `/knowledge/${encodeURIComponent(id)}/versions`),
    verifications: (id: string) =>
      request<{ verifications: KnowledgeVerification[] }>(
        'GET',
        `/knowledge/${encodeURIComponent(id)}/verifications`,
      ),
    reviewQueue: () => request<{ items: KnowledgeItem[] }>('GET', '/knowledge/review-queue'),
    async upload(files: File[], category: Category): Promise<{ items: KnowledgeItem[] }> {
      const form = new FormData()
      files.forEach((f) => form.append('file', f))
      form.append('category', category)
      const response = await fetch(`${BASE}/knowledge/upload`, { method: 'POST', body: form })
      if (!response.ok) {
        const detail = await response.json().catch(() => null)
        throw new ApiError(response.status, detail?.error ?? response.statusText)
      }
      return response.json()
    },
  },
}

/** Reads the SSE reply stream, calling onToken for each piece. */
export function streamReply(
  taskId: string,
  onToken: (token: string) => void,
  onSources?: (sources: ChatSource[]) => void,
): Promise<void> {
  return new Promise((resolve, reject) => {
    const source = new EventSource(`${BASE}/chat/${encodeURIComponent(taskId)}/stream`)
    source.onmessage = (event) => onToken(JSON.parse(event.data).token)
    source.addEventListener('sources', (event) =>
      onSources?.(JSON.parse((event as MessageEvent).data).sources),
    )
    source.addEventListener('done', () => {
      source.close()
      resolve()
    })
    source.addEventListener('failed', (event) => {
      source.close()
      reject(new ApiError(503, JSON.parse((event as MessageEvent).data).error))
    })
    source.onerror = () => {
      source.close()
      reject(new ApiError(0, 'stream interrupted'))
    }
  })
}
