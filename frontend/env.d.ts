/// <reference types="vite/client" />

interface ImportMetaEnv {
  // Tambahkan semua variabel .env kamu di sini agar ada Autocomplete
  readonly VITE_API_BASE_URL: string
  readonly VITE_APP_NAME: string
  readonly VITE_APP_MOTTO: string
  readonly VITE_APP_DESCRIPTION: string
  readonly VITE_MINIO_CONSOLE: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}

declare module '*.vue' {
  import type { DefineComponent } from 'vue'
  const component: DefineComponent<{}, {}, any>
  export default component
}