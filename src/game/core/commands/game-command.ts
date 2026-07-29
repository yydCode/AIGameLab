export type StartFamilyCommand = {
  type: 'START_FAMILY'
  commandId: string
  expectedStateVersion: number
  familyName: string
  originName: string
  yearLabel: string
}

export type GameCommand = StartFamilyCommand
