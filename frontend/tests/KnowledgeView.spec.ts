import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import KnowledgeView from '../src/views/KnowledgeView.vue'

const item = (over: Record<string, unknown> = {}) => ({
  id: 'k1', source_id: 's1', category: 'Project', title: 'Main project', trust_status: 'Pending',
  access_level: 'Normal', project_id: null, current_version: 1, conflict_with: null,
  last_verified_at: null, revalidate_after: null, created_at: '2026-12-10T00:00:00Z',
  updated_at: '2026-12-10T00:00:00Z', ...over,
})

function reply(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), { status })
}

describe('KnowledgeView', () => {
  let calls: string[]
  beforeEach(() => {
    setActivePinia(createPinia())
    calls = []
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string, init?: RequestInit) => {
        calls.push(`${init?.method ?? 'GET'} ${url}`)
        if (url.includes('/review-queue')) return reply({ items: [item()] })
        if (url.endsWith('/approve')) return reply(item({ trust_status: 'Trusted' }))
        if (url.includes('?q=')) return reply({ mode: 'search', results: [] })
        return reply({ mode: 'list', items: [item()] })
      }),
    )
  })

  afterEach(() => vi.unstubAllGlobals())

  it('lists records and approves from the review queue', async () => {
    const wrapper = mount(KnowledgeView)
    await flushPromises()
    expect(wrapper.get('[data-test="kb-table"]').text()).toContain('Main project')
    expect(wrapper.get('[data-test="tab-review"]').text()).toContain('(1)')

    await wrapper.get('[data-test="tab-review"]').trigger('click')
    await wrapper.get('[data-test="kb-queue"] button').trigger('click')
    await flushPromises()
    expect(calls).toContain('POST /api/v1/knowledge/k1/approve')
  })

  it('switches to search results when a query is given', async () => {
    const wrapper = mount(KnowledgeView)
    await flushPromises()
    await wrapper.get('[data-test="kb-search"]').setValue('flask')
    await wrapper.get('form').trigger('submit')
    await flushPromises()
    expect(calls.some((c) => c.includes('q=flask'))).toBe(true)
    expect(wrapper.get('[data-test="kb-hits"]').text()).toContain('No trusted knowledge')
  })
})
