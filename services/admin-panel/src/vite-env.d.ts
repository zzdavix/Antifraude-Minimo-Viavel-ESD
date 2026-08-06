/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_QUARANTINE_API_URL?: string
  readonly VITE_SCORING_API_URL?: string
  readonly VITE_SCORING_API_KEY?: string
  readonly VITE_NOTIFICATION_API_URL?: string
  readonly VITE_PLATFORM_BACKEND_URL?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
