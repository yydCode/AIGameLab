import { describe, expect, it } from 'vitest'
import fc from 'fast-check'

import { execute } from '@/game/core/engine/execute'
import { EngineError } from '@/game/core/engine/engine-error'
import { createInitialGameState } from '@/game/core/model/game-state'

function startFamily(seed = 42) {
  const state = createInitialGameState(seed, 'test-content-1')
  const command = {
    type: 'START_FAMILY' as const,
    commandId: 'command-start-family',
    expectedStateVersion: 0,
    familyName: '沈氏',
    originName: '河东',
    yearLabel: '永徽三年',
  }

  return { state, command }
}

describe('execute', () => {
  it('founds a family without mutating the input state', () => {
    const { state, command } = startFamily()
    const before = structuredClone(state)

    const result = execute(state, command)

    expect(state).toEqual(before)
    expect(result.state).not.toBe(state)
    expect(result.state).toMatchObject({
      phase: 'planning',
      stateVersion: 1,
      familyName: '沈氏',
      generation: 1,
    })
    expect(result.state.chronicle).toHaveLength(1)
    expect(result.events).toEqual([
      {
        type: 'FAMILY_FOUNDED',
        familyName: '沈氏',
        originName: '河东',
        yearLabel: '永徽三年',
      },
    ])
  })

  it('rejects a duplicated command id', () => {
    const { state, command } = startFamily()
    const first = execute(state, command)

    expect(() => execute(first.state, command)).toThrowError(
      expect.objectContaining<Partial<EngineError>>({ code: 'COMMAND_DUPLICATED' }),
    )
  })

  it('rejects an obsolete expected state version', () => {
    const { state, command } = startFamily()

    expect(() => execute(state, { ...command, expectedStateVersion: 3 })).toThrowError(
      expect.objectContaining<Partial<EngineError>>({ code: 'COMMAND_STATE_VERSION_MISMATCH' }),
    )
  })

  it('produces the same opening resources for the same seed', () => {
    const first = startFamily(20260729)
    const second = startFamily(20260729)

    expect(execute(first.state, first.command).state.resources).toEqual(
      execute(second.state, second.command).state.resources,
    )
  })

  it('keeps generated opening silver inside its declared boundary', () => {
    fc.assert(
      fc.property(fc.integer(), (seed) => {
        const { state, command } = startFamily(seed)
        const silver = execute(state, command).state.resources.silver

        expect(silver).toBeGreaterThanOrEqual(56)
        expect(silver).toBeLessThanOrEqual(68)
      }),
    )
  })
})
