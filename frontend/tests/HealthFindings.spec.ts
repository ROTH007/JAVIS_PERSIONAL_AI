import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import HealthFindings from '../src/components/HealthFindings.vue'

const report = {
  checked_at: '2026-12-10T05:00:00Z',
  overall: 'warning',
  findings: [
    {
      id: 'disk-c',
      severity: 'warning',
      title: 'Disk C is 93% full',
      detail: '7 GB free of 100 GB.',
      suggestion: 'Empty the Recycle Bin.',
    },
    { id: 'network', severity: 'ok', title: 'Network is connected', detail: '', suggestion: null },
  ],
  readings: {
    cpu_percent: 10,
    memory_percent: 50,
    disks: [],
    top_cpu: [{ name: 'editor.exe', cpu_percent: 4, memory_mb: 100 }],
    top_memory: [{ name: 'browser.exe', cpu_percent: 1, memory_mb: 2048 }],
    unavailable: ['temperature'],
  },
}

describe('HealthFindings', () => {
  beforeEach(() => setActivePinia(createPinia()))
  afterEach(() => vi.unstubAllGlobals())

  it('shows findings as cards and checks again on request', async () => {
    const fetch = vi.fn(async () => new Response(JSON.stringify(report)))
    vi.stubGlobal('fetch', fetch)
    const wrapper = mount(HealthFindings)
    await flushPromises()

    const cards = wrapper.findAll('li[data-severity]')
    expect(cards.map((c) => c.attributes('data-severity'))).toEqual(['warning', 'ok'])
    expect(cards[0]!.text()).toContain('Disk C is 93% full')
    expect(cards[0]!.text()).toContain('Empty the Recycle Bin.')
    expect(wrapper.text()).toContain('browser.exe')
    expect(wrapper.text()).toContain('2.0 GB')
    expect(wrapper.text()).toContain('Could not be read: temperature.')

    await wrapper.get('[data-testid=check-again]').trigger('click')
    await flushPromises()
    expect(fetch).toHaveBeenCalledTimes(2)
    expect(fetch).toHaveBeenLastCalledWith('/api/v1/system/health', expect.anything())
  })

  it('shows an error when the check fails', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => new Response(JSON.stringify({ error: 'nope' }), { status: 500 })),
    )
    const wrapper = mount(HealthFindings)
    await flushPromises()
    expect(wrapper.get('[role=alert]').text()).toBe('nope')
  })
})
