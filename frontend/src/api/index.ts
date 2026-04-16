// src/api/index.ts
import axios from 'axios'
import router from '../router' // Kita impor router untuk menendang user jika token expired

// 1. Buat instance Axios
const api = axios.create({
  //   baseURL: 'http://100.80.80.1:8000', // Sesuaikan dengan IP backend Anda
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000',
  timeout: 15000,
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
})

// REQUEST INTERCEPTOR
api.interceptors.request.use(
  (config) => {
    // Cek sessionStorage dulu, kalau kosong baru cek localStorage
    const token = sessionStorage.getItem('access_token') || localStorage.getItem('access_token')

    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`
    }

    return config
  },
  (error) => Promise.reject(error),
)

// 3. RESPONSE INTERCEPTOR (Berjalan SETELAH menerima balasan dari backend)
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config

    // 1. CEK: Jika URL adalah /login, JANGAN lakukan silent refresh.
    // Error 401 di /login berarti password salah, bukan token habis.
    if (originalRequest.url.includes('/login')) {
      return Promise.reject(error)
    }

    // 2. Logika Silent Refresh (hanya untuk selain /login)
    if (error.response && error.response.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true 

      try {
        // Jika error terjadi saat memanggil /refresh itu sendiri, hentikan!
        if (originalRequest.url.includes('/refresh')) {
          throw error
        }

        const res = await api.post('/refresh')
        const { access_token } = res.data

        const storage = localStorage.getItem('user_email') ? localStorage : sessionStorage
        storage.setItem('access_token', access_token)

        originalRequest.headers.Authorization = `Bearer ${access_token}`
        return api(originalRequest)

      } catch (refreshError) {
        // Bersihkan jika refresh gagal total
        sessionStorage.clear()
        localStorage.clear()
        router.push({ name: 'login' })
        return Promise.reject(refreshError)
      }
    }

    return Promise.reject(error)
  },
)

export default api