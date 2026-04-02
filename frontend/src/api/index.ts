// src/api/index.ts
import axios from 'axios'
import router from '../router' // Kita impor router untuk menendang user jika token expired

// 1. Buat instance Axios
const api = axios.create({
  //   baseURL: 'http://100.80.80.1:8000', // Sesuaikan dengan IP backend Anda
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000',
  timeout: 15000,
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
  (error) => {
    if (error.response && error.response.status === 401) {
      console.warn('Sesi Anda telah berakhir. Silakan login kembali.')

      // Hapus data dari KEDUA storage untuk memastikan bersih
      sessionStorage.clear()
      localStorage.clear()

      router.push('/login')
    }
    return Promise.reject(error)
  },
)

export default api
