/** Límites compartidos con el backend (config.py) que la interfaz muestra al docente. */
export const MAX_UPLOAD_MB = 100
export const MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024

/** RNF-04: los bundles publicados no deben exceder 400 MB de material multimedia. */
export const MAX_BUNDLE_MEDIA_MB = 400

export const ACCEPTED_REFERENCE_TYPES = '.pdf,.txt,.md'
export const ACCEPTED_FINAL_TYPES = '.pdf,.txt,.md,.png,.jpg,.jpeg,.webp,.mp4,.webm,.mov'

export const GENERATION_TIMEOUT_MS = 120_000
