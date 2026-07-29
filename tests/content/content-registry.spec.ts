import { describe, expect, it } from 'vitest'

import { baselineContent } from '@/game/content/packs/baseline'
import { createContentRegistry } from '@/game/content/registry'

describe('content registry', () => {
  it('accepts the baseline content pack', () => {
    expect(createContentRegistry(baselineContent)).toEqual(baselineContent)
  })

  it('rejects incomplete founding content', () => {
    const invalidContent = structuredClone(baselineContent) as Record<string, unknown>
    invalidContent.founding = {
      familyName: '沈氏',
    }

    expect(() => createContentRegistry(invalidContent)).toThrow()
  })

  it('rejects player-facing copy that exceeds the fixed-stage budget', () => {
    const invalidContent = structuredClone(baselineContent) as typeof baselineContent
    invalidContent.founding.description = '过长叙事'.repeat(20)

    expect(() => createContentRegistry(invalidContent)).toThrow()
  })
})
