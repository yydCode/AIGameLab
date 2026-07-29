import type { ContentPack } from '@/game/content/schemas/content-pack'

export const baselineContent = {
  version: 'baseline-1',
  founding: {
    familyName: '沈氏',
    originName: '河东',
    yearLabel: '永徽三年',
    sceneLabel: '第一代 · 开谱之年',
    title: '一纸田契，尚未成家业',
    description: '沈砚把新得的田契压在谱纸旁。今日落笔之后，这一家人的得失便有了来处。',
    actionLabel: '立下家谱',
  },
  founder: {
    id: 'character-shen-yan',
    name: '沈砚',
    role: '初代家主',
    age: 31,
    disposition: '谨慎持重，重诺而少言',
  },
} satisfies ContentPack
