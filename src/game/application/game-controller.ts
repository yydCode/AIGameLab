import {
  computed,
  inject,
  readonly,
  ref,
  type DeepReadonly,
  type InjectionKey,
  type Ref,
} from 'vue'

import { execute } from '@/game/core/engine/execute'
import { EngineError, type EngineErrorCode } from '@/game/core/engine/engine-error'
import { createInitialGameState, type GameState } from '@/game/core/model/game-state'
import { contentRegistry } from '@/game/content/registry'

export type CommandState =
  { status: 'idle' } | { status: 'submitting' } | { status: 'failed'; code: EngineErrorCode }

export type GameController = {
  state: Readonly<Ref<DeepReadonly<GameState>>>
  commandState: Readonly<Ref<CommandState>>
  isFounded: Readonly<Ref<boolean>>
  startFamily: () => Promise<void>
}

export const gameControllerKey: InjectionKey<GameController> = Symbol('game-controller')

export function createGameController(): GameController {
  const state = ref(createInitialGameState(20260729, contentRegistry.version))
  const commandState = ref<CommandState>({ status: 'idle' })
  const isFounded = computed(() => state.value.phase === 'planning')

  async function startFamily(): Promise<void> {
    commandState.value = { status: 'submitting' }

    try {
      const result = execute(state.value, {
        type: 'START_FAMILY',
        commandId: `start-family-${state.value.stateVersion}`,
        expectedStateVersion: state.value.stateVersion,
        familyName: contentRegistry.founding.familyName,
        originName: contentRegistry.founding.originName,
        yearLabel: contentRegistry.founding.yearLabel,
      })

      state.value = result.state
      commandState.value = { status: 'idle' }
    } catch (error) {
      if (error instanceof EngineError) {
        commandState.value = { status: 'failed', code: error.code }
        return
      }

      throw error
    }
  }

  return {
    state: readonly(state),
    commandState: readonly(commandState),
    isFounded: readonly(isFounded),
    startFamily,
  }
}

export function useGameController(): GameController {
  const controller = inject(gameControllerKey)

  if (!controller) {
    throw new Error('Game controller was not provided')
  }

  return controller
}
