import { uniformInt } from 'pure-rand/distribution/uniformInt'
import { xoroshiro128plus, xoroshiro128plusFromState } from 'pure-rand/generator/xoroshiro128plus'

export type RandomSnapshot = {
  algorithm: 'xoroshiro128plus-v1'
  state: readonly number[]
}

export function createRandomSnapshot(seed: number): RandomSnapshot {
  return {
    algorithm: 'xoroshiro128plus-v1',
    state: xoroshiro128plus(seed).getState(),
  }
}

export function drawInteger(
  snapshot: RandomSnapshot,
  minimum: number,
  maximum: number,
): { value: number; snapshot: RandomSnapshot } {
  const generator = xoroshiro128plusFromState(snapshot.state)
  const value = uniformInt(generator, minimum, maximum)

  return {
    value,
    snapshot: {
      algorithm: snapshot.algorithm,
      state: generator.getState(),
    },
  }
}
