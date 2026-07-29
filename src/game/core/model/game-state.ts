import { createRandomSnapshot, type RandomSnapshot } from '@/game/core/random/seeded-random'

export const GAME_SCHEMA_VERSION = 1

export type ChronicleEntry = {
  id: string
  yearLabel: string
  text: string
}

export type GameState = {
  schemaVersion: typeof GAME_SCHEMA_VERSION
  contentVersion: string
  stateVersion: number
  phase: 'founding' | 'planning'
  seed: number
  random: RandomSnapshot
  familyName?: string
  originName?: string
  yearLabel?: string
  generation: number
  resources: {
    silver: number
    standing: number
  }
  chronicle: ChronicleEntry[]
  processedCommandIds: string[]
}

export function createInitialGameState(seed: number, contentVersion: string): GameState {
  return {
    schemaVersion: GAME_SCHEMA_VERSION,
    contentVersion,
    stateVersion: 0,
    phase: 'founding',
    seed,
    random: createRandomSnapshot(seed),
    generation: 0,
    resources: {
      silver: 0,
      standing: 0,
    },
    chronicle: [],
    processedCommandIds: [],
  }
}
