import { describe, expect, it } from 'vitest'
import { t } from '../src/i18n'

describe('i18n', () => {
  it('translates and fills params', () => {
    expect(t('nav.chat')).toBe('Chat')
    expect(t('placeholder.soon', { phase: 'Phase 3' })).toBe('Arrives in Phase 3.')
  })
})
