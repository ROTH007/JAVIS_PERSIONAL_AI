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
    top_cpu: [{ name: 'chrome.exe', cpu_percent: 7.5, memory_mb: 900 }],
    top_memory: [{ name: 'ollama.exe', cpu_percent: 1, memory_mb: 3200 }],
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

async function render(attach = false) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: ['/', '/chat', '/status', '/knowledge', '/approvals', '/settings'].map((path) => ({
      path,
      component: DashboardView,
    })),
  })
  await router.push('/')
  const wrapper = mount(DashboardView, {
    global: { plugins: [router] },
    ...(attach ? { attachTo: document.body } : {}),
  })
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

  it('names the core after the assistant', async () => {
    backend()
    const { wrapper } = await render()
    expect(wrapper.get('[data-testid=callsign]').text()).toBe('A.R.C.H.O.N.')
  })

  it('opens a HUD pop-up for the clicked stat and closes it with Escape', async () => {
    backend()
    const { wrapper } = await render()
    await wrapper.get('[data-gauge=CPU]').trigger('click')
    await flushPromises()
    const cpu = wrapper.get('[data-stat-detail=cpu]')
    expect(cpu.attributes('role')).toBe('dialog')
    expect(cpu.get('[data-testid=detail-value]').text()).toBe('12%')
    expect(cpu.get('[data-testid=detail-processes]').text()).toContain('chrome.exe')
    expect(cpu.find('[data-testid=hud-fallback]').exists()).toBe(true) // no WebGL in tests
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await flushPromises()
    expect(wrapper.find('[data-stat-detail]').exists()).toBe(false)

    await wrapper.get('[data-gauge=RAM]').trigger('click')
    expect(wrapper.get('[data-testid=detail-processes]').text()).toContain('3.1 GB')
    await wrapper.get('[data-testid=close-detail]').trigger('click')

    await wrapper.get('[data-gauge="Disk C:"]').trigger('click')
    const disk = wrapper.get('[data-stat-detail=disk]')
    expect(disk.get('[data-testid=detail-value]').text()).toBe('94%')
    expect(disk.get('[data-testid=detail-disks]').text()).toMatch(/C:.*94%.*D:.*50%/s)
    await wrapper.get('[data-testid=close-detail]').trigger('click')

    await wrapper.get('[data-gauge=GPU]').trigger('click')
    expect(wrapper.get('[data-stat-detail=gpu]').text()).toContain('N/A')
  })

  it('labels the core ring with CPU load and keeps Tab inside a pop-up', async () => {
    backend()
    const { wrapper } = await render(true)
    expect(wrapper.get('[data-testid=core-load]').text()).toBe('CPU load 12%')
    await wrapper.get('[data-gauge=CPU]').trigger('click')
    await flushPromises()
    const close = wrapper.get('[data-testid=close-detail]').element as HTMLElement
    close.focus()
    const tab = new KeyboardEvent('keydown', { key: 'Tab', cancelable: true })
    document.dispatchEvent(tab)
    expect(tab.defaultPrevented).toBe(true)
    expect(document.activeElement).toBe(close)
    wrapper.unmount()
  })
})
