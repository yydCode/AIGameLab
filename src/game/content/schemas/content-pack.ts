import { z } from 'zod'

export const contentPackSchema = z.object({
  version: z.string().min(1),
  founding: z.object({
    familyName: z.string().min(1).max(12),
    originName: z.string().min(1).max(12),
    yearLabel: z.string().min(1).max(12),
    sceneLabel: z.string().min(1).max(16),
    title: z.string().min(1).max(24),
    description: z.string().min(1).max(72),
    actionLabel: z.string().min(1).max(12),
  }),
  founder: z.object({
    id: z.string().min(1),
    name: z.string().min(1).max(12),
    role: z.string().min(1).max(16),
    age: z.number().int().positive(),
    disposition: z.string().min(1).max(28),
  }),
})

export type ContentPack = z.infer<typeof contentPackSchema>
