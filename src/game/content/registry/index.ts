import { baselineContent } from '@/game/content/packs/baseline'
import { contentPackSchema, type ContentPack } from '@/game/content/schemas/content-pack'

export function createContentRegistry(input: unknown): ContentPack {
  return contentPackSchema.parse(input)
}

export const contentRegistry = createContentRegistry(baselineContent)
