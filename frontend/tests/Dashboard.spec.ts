import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import DashboardView from '../src/views/DashboardView.vue'

const health = {
  checked_at: '2026-12-10T05:00:00Z',
  overall: 'warning',
  findings: [{ id: 'disk-c', severity: 'warning', title: 'Disk C is 94% full', detail: '' }],
  readings: {
    cpu_percent: 12,
    memory_percent: 84,
    disks: [
      { mount: 'D:', percent_used: 50 },
      { mount: 'C:', percent_used: 94 },
    ],
    top_cpu: [],
    top_memory: [],
    unavailable: [],
  },
}
const providers = {
  cloud_enabled: false,
  default_provider: 'ollama',
  providers: [
    {
      name: 'ollama',
      kind: 'local',
      enabled: true,
      models: { main: 'small:4b' },
      health: { available: true, detail: null },
    },
    {
      name: 'fake',
      kind: 'local',
      enabled: false,
      models: {},
      health: { available: false, detail: 'disabled' },
    },
  ],
}
const record = (id: string, trust: string) => ({
  id,
  title: `Record ${id}`,
  trust_status: trust,
  updated_at: '2026-12-09T00:00:00Z',
})
const routes: Record<string, unknown> = {
  '/system/health': health,
  '/providers': providers,
  '/knowledge?limit=200': { mode: 'list', items: [record('a', 'Trusted'), record('b', 'Pending')] },
  '/knowledge/review-queue': { items: [record('b', 'Pending')] },
  '/conversations': {
    conversations: [{ id: 'c1', title: 'Earlier chat', updated_at: '2026-12-10T00:00:00Z' }],
  },
}

async function render() {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: ['/', '/chat', '/status', '/knowledge', '/approvals', '/settings'].map((path) => ({
      path,
      component: DashboardView,
    })),
  })
  await router.push('/')
  const wrapper = mount(DashboardView, { global: { plugins: [router] } })
  await flushPromises()
  return { wrapper, router }
}

describe('Dashboard', () => {
  beforeEach(() => {
    localStorage.clear()
    setActivePinia(createPinia())
  })
  afterEach(() => vi.unstubAllGlobals())

  function backend(missing: string[] = []) {
    const fetch = vi.fn(async (url: string) => {
      const path = url.replace('/api/v1', '')
      if (missing.includes(path) || !(path in routes)) {
        return new Response(JSON.stringify({ error: 'down' }), { status: 503 })
      }
      return new Response(JSON.stringify(routes[path]))
    })
    vi.stubGlobal('fetch', fetch)
    return fetch
  }

  it('shows real readings, and says so where there is no data', async () => {
    backend()
    const { wrapper } = await render()
    expect(wrapper.get('[data-gauge=CPU]').text()).toContain('12%')
    expect(wrapper.get('[data-gauge=RAM]').text()).toContain('84%')
    expect(wrapper.get('[data-gauge="Disk C:"]').text()).toContain('94%')
    expect(wrapper.get('[data-gauge=GPU]').text()).toContain('N/A')
    expect(wrapper.text()).toContain('Disk C is 94% full')
    expect(wrapper.get('[data-testid=core-state]').text()).toBe('Online')
    expect(wrapper.findAll('[data-provider]').map((p) => p.attributes('data-provider'))).toEqual([
      'ollama',
    ])
    expect(wrapper.get('[data-stat="dashboard.records"]').text()).toBe('2')
    expect(wrapper.get('[data-stat="dashboard.trusted"]').text()).toBe('1')
    expect(wrapper.get('[data-stat="dashboard.review"]').text()).toBe('1')
    expect(wrapper.findAll('[data-testid=activity]')[0]!.text()).toContain('Earlier chat')
  })

  it('does not show zeros when something cannot be loaded', async () => {
    backend(['/knowledge?limit=200', '/knowledge/review-queue', '/providers'])
    const { wrapper } = await render()
    expect(wrapper.get('[data-stat="dashboard.records"]').text()).toBe('—')
    expect(wrapper.get('[data-stat="dashboard.review"]').text()).toBe('—')
    expect(wrapper.get('[data-testid=core-state]').text()).toBe('Backend unreachable')
  })

  it('sends a command as a new chat', async () => {
    const fetch = backend()
    const { wrapper, router } = await render()
    await wrapper.get('[data-testid=command]').setValue('check my laptop')
    await wrapper.get('form').trigger('submit')
    await flushPromises()
    expect(router.currentRoute.value.path).toBe('/chat')
    expect(fetch.mock.calls.map((c) => c[0])).toContain('/api/v1/chat')
  })
})
