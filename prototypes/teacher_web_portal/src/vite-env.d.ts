/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_SKELETON_FIRST?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
