// Typed wrapper for the ARCHON backend at /api/v1.

export interface HealthStatus {
  provider: string
  available: boolean
  latency_ms: number | null
  detail: string | null
}

export interface ProviderInfo {
  name: string
  kind: 'local' | 'cloud'
  enabled: boolean
  models: Record<string, string>
  health: HealthStatus | null
}

export interface ProvidersResponse {
  cloud_enabled: boolean
  default_provider: string
  override: string | null
  providers: ProviderInfo[]
  routes: Record<string, { provider: string; model: string }[]>
}

export interface PublicSettings {
  env: string
  cloud_enabled: boolean
  default_provider: string
  provider_override: string | null
  claude_key_set: boolean
}

export interface ChatStart {
  task_id: string
  stream_url: string
}

const BASE = '/api/v1'

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...(init.headers ?? {}) },
  })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new ApiError(res.status, body.detail ?? res.statusText)
  }
  return (res.status === 204 ? undefined : await res.json()) as T
}

export const api = {
  health: () => request<{ status: string }>('/health'),
  providers: () => request<ProvidersResponse>('/providers'),
  testProvider: (name: string) => request<HealthStatus>(`/providers/${name}/test`, { method: 'POST' }),
  settings: () => request<PublicSettings>('/settings'),
  updateSettings: (body: Partial<Pick<PublicSettings, 'cloud_enabled'>>) =>
    request<PublicSettings>('/settings', { method: 'PUT', body: JSON.stringify(body) }),
  setClaudeKey: (apiKey: string) =>
    request<void>('/settings/secrets/claude-key', {
      method: 'PUT',
      body: JSON.stringify({ api_key: apiKey }),
    }),
  startChat: (message: string) =>
    request<ChatStart>('/chat', { method: 'POST', body: JSON.stringify({ message }) }),
}

export interface StreamHandlers {
  onToken: (text: string) => void
  onStep?: (steps: string[]) => void
  onError?: (detail: string) => void
  onDone?: () => void
}

/** Subscribe to a chat task's Server-Sent Events stream. Returns a function that closes it. */
export function streamChat(streamUrl: string, handlers: StreamHandlers): () => void {
  const source = new EventSource(streamUrl)
  source.addEventListener('token', (e) => handlers.onToken(JSON.parse((e as MessageEvent).data).text))
  source.addEventListener('step', (e) => handlers.onStep?.(JSON.parse((e as MessageEvent).data).steps))
  source.addEventListener('error', (e) => {
    const data = (e as MessageEvent).data
    handlers.onError?.(data ? JSON.parse(data).detail : 'connection lost')
    source.close()
  })
  source.addEventListener('done', () => {
    handlers.onDone?.()
    source.close()
  })
  return () => source.close()
}
