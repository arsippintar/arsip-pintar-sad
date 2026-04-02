import './assets/main.css' // INI SANGAT PENTING
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import { APP_CONFIG } from './config/app'

const app = createApp(App)

app.config.globalProperties.$appName = APP_CONFIG.name
app.config.globalProperties.$appConfig = APP_CONFIG

app.use(createPinia())
app.use(router)

app.mount('#app')
