export type EngineErrorCode =
  | 'COMMAND_DUPLICATED'
  | 'COMMAND_PHASE_INVALID'
  | 'COMMAND_STATE_VERSION_MISMATCH'
  | 'COMMAND_VALUE_INVALID'

export class EngineError extends Error {
  readonly code: EngineErrorCode

  constructor(code: EngineErrorCode, message: string) {
    super(message)
    this.name = 'EngineError'
    this.code = code
  }
}
