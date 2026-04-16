import './assets/main.css' // INI SANGAT PENTING
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import { VueQueryPlugin } from '@tanstack/vue-query'
import App from './App.vue'
import router from './router'
import { APP_CONFIG } from './config/app'

const app = createApp(App)

app.config.globalProperties.$appName = APP_CONFIG.name
app.config.globalProperties.$appConfig = APP_CONFIG

app.use(createPinia())
app.use(router)
app.use(VueQueryPlugin)

window.addEventListener('storage', (event) => {
  // Kita hanya peduli jika kunci yang berubah adalah 'access_token'
  if (event.key !== 'access_token') return;

  const newToken = event.newValue;

  if (newToken === null) {
    // SKENARIO 1: Logout (Tab lain menghapus token)
    console.warn('Sesi dihapus oleh tab lain. Mengarahkan ke Login...');
    router.push('/login');
  } else {
    // SKENARIO 2: Refresh (Tab lain memperbarui token)
    console.log('Token baru dideteksi dari tab sebelah. Sesi disinkronkan.');
  }
});

app.mount('#app')
