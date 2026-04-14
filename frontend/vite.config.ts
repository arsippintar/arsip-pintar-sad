import { fileURLToPath, URL } from 'node:url'

import { defineConfig } from 'vitest/config'
import vue from '@vitejs/plugin-vue'
import vueDevTools from 'vite-plugin-vue-devtools'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    // vue(),
    vue({
      template: {
        compilerOptions: {
          // Memberitahu Vue bahwa semua tag yang diawali 'likec4-' adalah custom element
          isCustomElement: (tag) => tag.startsWith('likec4-')
        }
      }
    }),
    vueDevTools(),
  ],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url))
    },
  },
  test: {
    environment: 'jsdom',
    setupFiles: ['./vitest.setup.ts'],
  },
  // Tambahkan bagian server di bawah ini
  server: {
    host: true, // Mengizinkan akses dari jaringan (Network)
    allowedHosts: true // Mengizinkan semua domain/host (termasuk domain Tailscale Anda)
  }
})