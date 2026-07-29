import type { GameCommand } from '@/game/core/commands/game-command'
import { EngineError } from '@/game/core/engine/engine-error'
import type { GameState } from '@/game/core/model/game-state'
import { drawInteger } from '@/game/core/random/seeded-random'

export type DomainEvent = {
  type: 'FAMILY_FOUNDED'
  familyName: string
  originName: string
  yearLabel: string
}

export type ExecuteResult = {
  state: GameState
  events: DomainEvent[]
}

export function execute(state: Readonly<GameState>, command: GameCommand): ExecuteResult {
  if (state.processedCommandIds.includes(command.commandId)) {
    throw new EngineError('COMMAND_DUPLICATED', `Command ${command.commandId} was already applied`)
  }

  if (command.expectedStateVersion !== state.stateVersion) {
    throw new EngineError(
      'COMMAND_STATE_VERSION_MISMATCH',
      `Expected state version ${command.expectedStateVersion}, received ${state.stateVersion}`,
    )
  }

  return startFamily(state, command)
}

function startFamily(
  state: Readonly<GameState>,
  command: Extract<GameCommand, { type: 'START_FAMILY' }>,
): ExecuteResult {
  if (state.phase !== 'founding') {
    throw new EngineError('COMMAND_PHASE_INVALID', 'A family can only be founded once')
  }

  const familyName = command.familyName.trim()
  const originName = command.originName.trim()
  const yearLabel = command.yearLabel.trim()

  if (!familyName || familyName.length > 12 || !originName || !yearLabel) {
    throw new EngineError('COMMAND_VALUE_INVALID', 'Founding values are incomplete or invalid')
  }

  const silverDraw = drawInteger(state.random, 56, 68)

  const nextState: GameState = {
    ...state,
    stateVersion: state.stateVersion + 1,
    phase: 'planning',
    random: silverDraw.snapshot,
    familyName,
    originName,
    yearLabel,
    generation: 1,
    resources: {
      silver: silverDraw.value,
      standing: 12,
    },
    chronicle: [
      ...state.chronicle,
      {
        id: `chronicle-founding-${state.stateVersion + 1}`,
        yearLabel,
        text: `${yearLabel}，${originName}${familyName}始立家谱。`,
      },
    ],
    processedCommandIds: [...state.processedCommandIds, command.commandId],
  }

  return {
    state: nextState,
    events: [
      {
        type: 'FAMILY_FOUNDED',
        familyName,
        originName,
        yearLabel,
      },
    ],
  }
}
