import type { GameState } from '@/game/core/model/game-state'

export interface PersistenceGateway {
  load(): Promise<GameState | null>
  save(state: Readonly<GameState>): Promise<void>
}
