import { config } from '@vue/test-utils'
import { APP_CONFIG } from './src/config/app'

config.global.mocks = {
  $appConfig: APP_CONFIG,
}