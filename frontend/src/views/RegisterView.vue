<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api' // Memanggil axios interceptor yang sudah dibuat
import { APP_CONFIG } from '../config/app'

const router = useRouter()

// Form state
const fullName = ref<string>('')
const email = ref<string>('')
const password = ref<string>('')
const confirmPassword = ref<string>('')
const agreeTerms = ref<boolean>(false)

// UI state
const showPassword = ref<boolean>(false)
const isLoading = ref<boolean>(false)
const showSuccessPopup = ref<boolean>(false)

// Error state (Flag)
const emailError = ref<string>('')
const passwordError = ref<string>('')
const apiError = ref<string>('')

const togglePassword = () => {
  showPassword.value = !showPassword.value
}
const termsError = ref<string>('')
// Fungsi Validasi Lokal
const validateForm = (): boolean => {
  let isValid = true

  // Reset semua error
  emailError.value = ''
  passwordError.value = ''
  termsError.value = ''
  apiError.value = ''

  // Validasi Format Email menggunakan Regex
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
  if (!emailRegex.test(email.value)) {
    emailError.value = 'Please enter a valid email address (e.g., name@company.com).'
    isValid = false
  }

  // Validasi Panjang Password (Cari bagian ini dan ubah)
  if (password.value.length < 8) {
    passwordError.value = 'Password must be at least 8 characters long.'
    isValid = false
  } else if (password.value.length > 50) {
    passwordError.value = 'Password cannot exceed 50 characters.'
    isValid = false
  }
  // Validasi Konfirmasi Password
  else if (password.value !== confirmPassword.value) {
    passwordError.value = 'Passwords do not match.'
    isValid = false
  }

  // Validasi Checkbox Terms
  if (!agreeTerms.value) {
    apiError.value = 'You must agree to the Terms of Service and Privacy Policy.'
    isValid = false
  }

  return isValid
}

// Fungsi Hit API Register
const handleRegister = async () => {
  // Jalankan validasi lokal sebelum memanggil API
  if (!validateForm()) return

  isLoading.value = true
  apiError.value = '' // Reset error sebelum mencoba lagi

  try {
    // Memanggil API Backend FastAPI
    // Pastikan property menggunakan full_name (snake_case) sesuai skema UserRegister di main.py
    const response = await api.post('/register', {
      nama_lengkap: fullName.value.trim(), // Pastikan pakai underscore agar sesuai dengan Pydantic di backend
      email: email.value.trim().toLowerCase(),
      password: password.value.trim(),
    })

    // Jika berhasil, tampilkan popup sukses
    showSuccessPopup.value = true

    // Tunggu 2.5 detik, lalu arahkan otomatis ke halaman Login
    setTimeout(() => {
      router.push('/login')
    }, 2500)
  } catch (error: any) {
    // Tangkap error dari FastAPI (misal: "Email sudah digunakan")
    if (error.response && error.response.data && error.response.data.detail) {
      apiError.value = error.response.data.detail
    } else {
      apiError.value = 'Failed to connect to the server. Please check your connection.'
    }
    console.error('Register Error:', error)
  } finally {
    isLoading.value = false
  }
}
</script>

<template>
  <!-- Success Popup -->
  <div
    v-if="showSuccessPopup"
    class="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 backdrop-blur-sm transition-opacity"
  >
    <div
      class="bg-white dark:bg-slate-800 rounded-2xl p-8 max-w-sm w-full mx-4 shadow-2xl text-center animate-bounce-short"
    >
      <div
        class="w-20 h-20 mx-auto bg-green-100 dark:bg-green-900/30 rounded-full flex items-center justify-center mb-6"
      >
        <span class="material-symbols-outlined text-green-500 text-4xl">check_circle</span>
      </div>
      <h3 class="text-2xl font-bold text-slate-900 dark:text-white mb-2">
        Registration Successful!
      </h3>
      <p class="text-slate-500 dark:text-slate-400 mb-6">
        Your account has been created. Redirecting you to login...
      </p>
      <div
        class="w-6 h-6 border-4 border-primary border-t-transparent rounded-full animate-spin mx-auto"
      ></div>
    </div>
  </div>

  <!-- Main Layout -->
  <div
    class="bg-background-light dark:bg-background-dark text-slate-900 dark:text-slate-100 h-screen w-full overflow-hidden flex flex-col md:flex-row"
  >
    <!-- Panel Kiri (Hero) -->
    <div
      class="hidden md:flex md:w-1/2 h-full bg-slate-900 relative overflow-hidden flex-col justify-between p-12 text-white"
    >
      <div class="absolute inset-0 z-0">
        <img
          src="https://images.unsplash.com/photo-1550751827-4bd374c3f58b?q=80&w=2070&auto=format&fit=crop"
          alt="Abstract blue data flow"
          class="w-full h-full object-cover opacity-60 mix-blend-overlay"
        />
        <div
          class="absolute inset-0 bg-gradient-to-t from-slate-900 via-primary/30 to-slate-900/80 mix-blend-multiply"
        ></div>
      </div>

      <div class="relative z-10 flex items-center gap-2">
        <div
          class="w-8 h-8 bg-primary rounded-lg flex items-center justify-center shadow-lg shadow-primary/50"
        >
          <span class="material-symbols-outlined text-2xl">folder_managed</span>
        </div>
        <span class="text-xl font-bold tracking-tight">{{ $appName }}</span>
      </div>

      <div class="relative z-10 max-w-lg">
        <h1 class="text-4xl lg:text-5xl font-bold leading-tight mb-6 tracking-tight">
          Organize with <br />
          <span class="text-blue-400">AI Precision</span>
        </h1>
        <p class="text-slate-300 text-lg leading-relaxed mb-8">
          Transform your chaotic enterprise archives into a streamlined, intelligent knowledge base.
        </p>
        <div class="flex flex-wrap gap-3">
          <div
            class="flex items-center gap-2 bg-white/10 backdrop-blur-sm border border-white/10 px-4 py-2 rounded-full text-sm"
          >
            <span class="material-symbols-outlined text-blue-400 text-lg">auto_awesome</span>
            <span>Automated Tagging</span>
          </div>
          <div
            class="flex items-center gap-2 bg-white/10 backdrop-blur-sm border border-white/10 px-4 py-2 rounded-full text-sm"
          >
            <span class="material-symbols-outlined text-blue-400 text-lg">shield_lock</span>
            <span>Enterprise Security</span>
          </div>
        </div>
      </div>

      <div class="relative z-10 border-t border-white/10 pt-8">
        <p class="text-slate-400 text-sm font-medium">Trusted by leading enterprises worldwide.</p>
      </div>
    </div>

    <!-- Panel Kanan (Form) -->
    <div
      class="w-full md:w-1/2 h-full bg-white dark:bg-slate-900 flex flex-col overflow-y-auto custom-scrollbar"
    >
      <!-- Mobile Header -->
      <div
        class="md:hidden p-6 flex items-center gap-2 bg-slate-50 dark:bg-slate-800 border-b border-slate-200 dark:border-slate-700 shrink-0"
      >
        <div class="w-8 h-8 bg-primary rounded-lg flex items-center justify-center">
          <span class="material-symbols-outlined text-white text-xl">folder_data</span>
        </div>
        <span class="text-xl font-bold tracking-tight text-slate-900 dark:text-white">{{
          $appName
        }}</span>
      </div>

      <!-- Form Area -->
      <div class="flex-1 flex items-center justify-center p-6 sm:p-12 lg:p-20">
        <div class="w-full max-w-md space-y-8">
          <!-- Heading -->
          <div class="text-left space-y-2">
            <h2 class="text-3xl font-bold text-slate-900 dark:text-white tracking-tight">
              Get started with {{ $appName }}
            </h2>
            <p class="text-slate-500 dark:text-slate-400">
              Create your account to start managing your documents efficiently.
            </p>
          </div>

          <!-- API Error Banner -->
          <div
            v-if="apiError"
            class="bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 text-red-600 dark:text-red-400 px-4 py-3 rounded-lg text-sm flex items-start gap-3"
          >
            <span class="material-symbols-outlined text-[20px] shrink-0">error</span>
            <p>{{ apiError }}</p>
          </div>

          <!-- ✅ SATU form, dibuka di sini -->
          <form class="space-y-6" @submit.prevent="handleRegister" novalidate>
            <!-- Full Name -->
            <div class="space-y-1.5">
              <label class="block text-sm font-medium text-slate-700 dark:text-slate-300"
                >Full Name</label
              >
              <div class="relative">
                <div
                  class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-400"
                >
                  <span class="material-symbols-outlined text-[20px]">person</span>
                </div>
                <input
                  v-model="fullName"
                  type="text"
                  placeholder="John Doe"
                  class="block w-full pl-10 pr-3 py-3 border border-slate-200 dark:border-slate-700 rounded-lg leading-5 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-primary focus:border-primary sm:text-sm transition duration-150 ease-in-out"
                />
              </div>
            </div>

            <!-- Email -->
            <div class="space-y-1.5">
              <label class="block text-sm font-medium text-slate-700 dark:text-slate-300"
                >Enterprise Email</label
              >
              <div class="relative">
                <div
                  class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none"
                  :class="emailError ? 'text-red-400' : 'text-slate-400'"
                >
                  <span class="material-symbols-outlined text-[20px]">domain</span>
                </div>
                <input
                  v-model="email"
                  type="email"
                  placeholder="name@company.com"
                  :class="[
                    'block w-full pl-10 pr-3 py-3 border rounded-lg leading-5 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:ring-2 sm:text-sm transition duration-150 ease-in-out',
                    emailError
                      ? 'border-red-500 focus:border-red-500 focus:ring-red-500'
                      : 'border-slate-200 dark:border-slate-700 focus:border-primary focus:ring-primary',
                  ]"
                />
              </div>
              <p
                v-if="emailError"
                class="text-xs text-red-500 mt-1 font-medium flex items-center gap-1"
              >
                <span class="material-symbols-outlined text-sm">error</span> {{ emailError }}
              </p>
              <p v-else class="text-xs text-slate-500 dark:text-slate-400">
                Please use your work email address.
              </p>
            </div>

            <!-- Password + Confirm Password -->
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div class="space-y-1.5">
                <label class="block text-sm font-medium text-slate-700 dark:text-slate-300"
                  >Password</label
                >
                <div class="relative">
                  <div
                    class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none"
                    :class="passwordError ? 'text-red-400' : 'text-slate-400'"
                  >
                    <span class="material-symbols-outlined text-[20px]">lock</span>
                  </div>
                  <input
                    v-model="password"
                    :type="showPassword ? 'text' : 'password'"
                    placeholder="••••••••"
                    :class="[
                      'block w-full pl-10 pr-10 py-3 border rounded-lg leading-5 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white focus:outline-none focus:ring-2 sm:text-sm transition',
                      passwordError
                        ? 'border-red-500 focus:ring-red-500'
                        : 'border-slate-200 dark:border-slate-700 focus:ring-primary',
                    ]"
                  />
                </div>
              </div>

              <div class="space-y-1.5">
                <label class="block text-sm font-medium text-slate-700 dark:text-slate-300"
                  >Confirm Password</label
                >
                <div class="relative">
                  <div
                    class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none"
                    :class="passwordError ? 'text-red-400' : 'text-slate-400'"
                  >
                    <span class="material-symbols-outlined text-[20px]">lock_reset</span>
                  </div>
                  <input
                    v-model="confirmPassword"
                    :type="showPassword ? 'text' : 'password'"
                    placeholder="••••••••"
                    :class="[
                      'block w-full pl-10 pr-3 py-3 border rounded-lg leading-5 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white focus:outline-none focus:ring-2 sm:text-sm transition',
                      passwordError
                        ? 'border-red-500 focus:ring-red-500'
                        : 'border-slate-200 dark:border-slate-700 focus:ring-primary',
                    ]"
                  />
                </div>
              </div>
            </div>
            <p
              v-if="passwordError"
              class="text-xs text-red-500 -mt-2 font-medium flex items-center gap-1"
            >
              <span class="material-symbols-outlined text-sm">warning</span> {{ passwordError }}
            </p>

            <!-- Checkbox Terms -->
            <div class="space-y-2">
              <div class="flex items-start">
                <div class="flex items-center h-5">
                  <input
                    v-model="agreeTerms"
                    id="terms"
                    type="checkbox"
                    class="h-4 w-4 text-primary focus:ring-primary border-slate-300 rounded cursor-pointer"
                  />
                </div>
                <div class="ml-3 text-sm">
                  <label
                    for="terms"
                    class="font-medium text-slate-700 dark:text-slate-300 cursor-pointer"
                  >
                    I agree to the <a href="#" class="text-primary underline">Terms of Service</a>
                  </label>
                </div>
              </div>
              <p
                v-if="!agreeTerms && apiError.includes('Terms')"
                class="text-xs text-red-500 font-medium flex items-center gap-1"
              >
                <span class="material-symbols-outlined text-sm">info</span> Please accept the terms
                to continue.
              </p>
            </div>

            <!-- Submit Button -->
            <button
              type="submit"
              :disabled="isLoading"
              class="w-full flex items-center justify-center gap-2 py-3 px-4 border border-transparent rounded-lg shadow-sm text-sm font-bold text-white bg-primary hover:bg-primary-hover focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary transition-colors duration-200 disabled:opacity-70 disabled:cursor-not-allowed"
            >
              <span v-if="isLoading" class="material-symbols-outlined text-[20px] animate-spin"
                >autorenew</span
              >
              {{ isLoading ? 'Creating Account...' : 'Create Account' }}
            </button>
          </form>
          <!-- ✅ form ditutup di sini, SATU kali -->

          <!-- Login Link -->
          <div class="text-center pt-4">
            <p class="text-sm text-slate-600 dark:text-slate-400">
              Already have an account?
              <RouterLink
                to="/login"
                class="font-semibold text-primary hover:text-primary-hover transition-colors duration-200"
              >
                Log in
              </RouterLink>
            </p>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* Animasi kecil untuk pop-up success */
@keyframes bounce-short {
  0% {
    transform: scale(0.9);
    opacity: 0;
  }
  60% {
    transform: scale(1.05);
    opacity: 1;
  }
  100% {
    transform: scale(1);
    opacity: 1;
  }
}
.animate-bounce-short {
  animation: bounce-short 0.4s ease-out forwards;
}
</style>
