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

export interface ChatTask {
  task_id: string
  conversation_id: string
}

export interface ConversationSummary {
  id: string
  title: string
  updated_at: string
}

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
}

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
  providers: () => request<ProviderList>('GET', '/providers'),
  settings: () => request<AppSettings>('GET', '/settings'),
  setSecret: (id: string, value: string) =>
    request<void>('PUT', `/settings/secrets/${encodeURIComponent(id)}`, { value }),
}

/** Reads the SSE reply stream, calling onToken for each piece. */
export function streamReply(taskId: string, onToken: (token: string) => void): Promise<void> {
  return new Promise((resolve, reject) => {
    const source = new EventSource(`${BASE}/chat/${encodeURIComponent(taskId)}/stream`)
    source.onmessage = (event) => onToken(JSON.parse(event.data).token)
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
