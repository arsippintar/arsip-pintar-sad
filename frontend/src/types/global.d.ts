import { APP_CONFIG } from '../config/app'

declare module '@vue/runtime-core' {
  interface ComponentCustomProperties {
    $appName: string
    $appConfig: typeof APP_CONFIG
  }
}
