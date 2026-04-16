<script setup lang="ts">
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import api from '../api'
import { APP_CONFIG } from '../config/app'

const router = useRouter()
const route = useRoute()

// State untuk form login
const email = ref<string>('')
const password = ref<string>('')
const rememberMe = ref<boolean>(false)
const emailError = ref<string>('')

// State untuk toggle visibilitas password
const showPassword = ref<boolean>(false)

const togglePassword = () => {
  showPassword.value = !showPassword.value
}

const validateEmail = () => {
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
  if (!email.value) {
    emailError.value = ''
  } else if (!emailRegex.test(email.value)) {
    emailError.value = "Format email tidak valid. Pastikan menggunakan '@'."
  } else {
    emailError.value = ''
  }
}

const apiError = ref<string>('')
const isLoading = ref<boolean>(false)

const handleLogin = async () => {
  if (!email.value.includes('@')) {
    apiError.value = "Format email tidak valid. Pastikan menggunakan '@'."
    return
  }

  isLoading.value = true
  apiError.value = ''

  try {
    const response = await api.post('/login', {
      email: email.value.trim().toLowerCase(),
      password: password.value.trim(),
    })

    // LOGIKA REMEMBER ME: Pilih tempat penyimpanan
    const storage = rememberMe.value ? localStorage : sessionStorage
    storage.setItem('access_token', response.data.access_token)
    storage.setItem('user_name', response.data.full_name || 'Admin User')
    storage.setItem('user_email', email.value.trim().toLowerCase())
    
    const targetPath = route.query.redirect as string || '/'
    router.push(targetPath)
    // Arahkan ke Dashboard
    // router.push('/')
  } catch (error: any) {
    // Menangkap error validasi Pydantic (seperti yang Anda alami)
    if (error.response?.status === 422) {
      apiError.value = 'Format input tidak valid. Mohon periksa kembali email Anda.'
    } else if (error.response?.data?.detail) {
      apiError.value = error.response.data.detail
    } else {
      apiError.value = 'Email atau password salah.'
    }
  } finally {
    isLoading.value = false
  }
}
</script>

<template>
  <div
    class="flex min-h-screen w-full flex-row overflow-hidden bg-background-light dark:bg-background-dark items-stretch"
  >
    <div
      class="hidden lg:flex basis-1/2 shrink-0 max-w-[50%] sticky top-0 h-screen bg-background-dark overflow-hidden"
    >
      <div
        class="absolute inset-0 w-full h-full bg-cover bg-center"
        style="
          background-image: url('https://images.unsplash.com/photo-1451187580459-43490279c0fa?q=80&w=2072&auto=format&fit=crop');
        "
      ></div>
      <div class="absolute inset-0 bg-primary/40 mix-blend-multiply"></div>
      <div
        class="absolute inset-0 bg-gradient-to-t from-background-dark/90 via-transparent to-transparent"
      ></div>

      <div class="relative z-10 flex flex-col justify-end p-12 lg:p-16 w-full h-full">
        <div class="max-w-lg">
          <h2 class="text-white text-4xl lg:text-5xl font-bold leading-tight mb-4 tracking-tight">
            Secure Your Digital History
          </h2>
          <p class="text-white/80 text-lg font-medium leading-relaxed">
            AI-driven classification and archival for the modern enterprise.
          </p>
        </div>
      </div>
    </div>

    <div
      class="flex-1 flex flex-col justify-center bg-white dark:bg-slate-900 px-6 py-12 lg:px-20 xl:px-24 overflow-y-auto"
    >
      <div class="w-full max-w-md mx-auto">
        <div class="mb-10 text-center lg:text-left">
          <div class="flex items-center justify-center lg:justify-start gap-3 mb-6">
            <div
              class="flex items-center justify-center w-10 h-10 rounded-lg bg-primary text-white shadow-lg shadow-primary/20"
            >
              <!-- <span class="material-symbols-outlined text-2xl">folder_managed</span> -->
              <span class="material-symbols-outlined text-2xl">{{ $appConfig.symbol }}</span>
            </div>
            <h1 class="text-slate-900 dark:text-white text-2xl font-bold tracking-tight">
              {{ $appName }}
            </h1>
          </div>
          <h2 class="text-slate-900 dark:text-white text-3xl font-bold mb-2">Welcome back</h2>
          <p class="text-slate-500 dark:text-slate-400">Please enter your details to sign in.</p>
        </div>

        <div
          class="mb-6 p-4 rounded-lg bg-blue-50 border border-blue-100 dark:bg-blue-900/20 dark:border-blue-800/30 flex gap-3 items-center"
        >
          <span class="material-symbols-outlined text-blue-500">info</span>
          <p class="text-xs text-blue-700 dark:text-blue-300 leading-relaxed">
            Gunakan format email enterprise yang valid: <br />
            <span class="font-mono font-bold">nama@gmail.com</span> atau
            <span class="font-mono font-bold">nim@uinsa.ac.id</span>
          </p>
        </div>

        <Transition name="fade">
          <div
            v-if="apiError"
            class="mb-6 flex items-start gap-3 rounded-lg border border-red-200 bg-red-50 p-4 dark:border-red-900/50 dark:bg-red-900/20"
          >
            <span class="material-symbols-outlined text-[20px] text-red-600 dark:text-red-400"
              >error</span
            >
            <div class="flex-1">
              <p class="text-sm font-medium text-red-800 dark:text-red-300">{{ apiError }}</p>
            </div>
            <button
              @click="apiError = ''"
              class="text-red-400 hover:text-red-600 transition-colors"
            >
              <span class="material-symbols-outlined text-[18px]">close</span>
            </button>
          </div>
        </Transition>

        <form class="flex flex-col gap-5" @submit.prevent="handleLogin" novalidate>
          <label class="flex flex-col gap-1.5">
            <span class="text-slate-700 dark:text-slate-300 text-sm font-semibold"
              >Email Address</span
            >
            <div class="relative">
              <input
                v-model="email"
                type="email"
                @blur="validateEmail"
                @input="email = email.toLowerCase()"
                required
                placeholder="name@company.com"
                :class="[
                  'w-full rounded-lg border px-4 py-3 pl-11 bg-white dark:bg-slate-800 text-slate-900 dark:text-white placeholder:text-slate-400 outline-none transition-all',
                  emailError
                    ? 'border-red-400 focus:border-red-500 focus:ring-1 focus:ring-red-500'
                    : 'border-slate-300 dark:border-slate-700 focus:border-primary focus:ring-1 focus:ring-primary',
                ]"
              />

              <div
                class="absolute inset-y-0 left-0 flex items-center pl-3 pointer-events-none text-slate-400"
              >
                <span class="material-symbols-outlined text-[20px]">mail</span>
              </div>
            </div>
            <p v-if="emailError" class="text-xs text-red-500 mt-1.5 flex items-center gap-1">
              <span class="material-symbols-outlined text-sm">error</span>
              {{ emailError }}
            </p>
          </label>

          <label class="flex flex-col gap-1.5">
            <span class="text-slate-700 dark:text-slate-300 text-sm font-semibold">Password</span>
            <div class="relative group">
              <input
                v-model="password"
                :type="showPassword ? 'text' : 'password'"
                required
                placeholder="Enter your password"
                class="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-4 py-3 pl-11 pr-11 text-slate-900 dark:text-white placeholder:text-slate-400 focus:border-primary focus:ring-1 focus:ring-primary outline-none transition-all"
              />
              <div
                class="absolute inset-y-0 left-0 flex items-center pl-3 pointer-events-none text-slate-400"
              >
                <span class="material-symbols-outlined text-[20px]">lock</span>
              </div>
              <button
                type="button"
                @click="togglePassword"
                class="absolute inset-y-0 right-0 flex items-center pr-3 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 transition-colors cursor-pointer"
              >
                <span class="material-symbols-outlined text-[20px]">
                  {{ showPassword ? 'visibility_off' : 'visibility' }}
                </span>
              </button>
            </div>
          </label>

          <div class="flex items-center justify-between">
            <label class="flex items-center gap-2 cursor-pointer group">
              <input
                v-model="rememberMe"
                type="checkbox"
                class="w-4 h-4 rounded border-slate-300 text-primary focus:ring-primary/20 dark:bg-slate-800 dark:border-slate-600 cursor-pointer"
              />
              <span
                class="text-sm text-slate-600 dark:text-slate-400 group-hover:text-slate-900 dark:group-hover:text-slate-200 transition-colors"
              >
                Remember me
              </span>
            </label>
            <RouterLink
              to="/forgot-password"
              class="text-sm font-semibold text-primary hover:text-primary/80 transition-colors"
              >Forgot Password?</RouterLink
            >
          </div>

          <button
            type="submit"
            :disabled="isLoading"
            class="mt-2 w-full bg-primary hover:bg-primary/90 text-white font-semibold py-3.5 px-4 rounded-lg transition-all flex items-center justify-center gap-2 shadow-sm shadow-primary/30 disabled:opacity-70 disabled:cursor-not-allowed"
          >
            <template v-if="isLoading">
              <div
                class="h-5 w-5 animate-spin rounded-full border-2 border-white/30 border-t-white"
              ></div>
              <span>Authenticating...</span>
            </template>
            <template v-else>
              <span>Sign In</span>
              <span class="material-symbols-outlined text-sm font-bold">arrow_forward</span>
            </template>
          </button>
        </form>

        <div class="mt-8 pt-6 border-t border-slate-100 dark:border-slate-800 text-center">
          <p class="text-slate-500 dark:text-slate-400 text-sm">
            Don't have an account?
            <RouterLink
              to="/register"
              class="font-semibold text-primary hover:text-primary/80 ml-1 transition-colors"
            >
              Register here
            </RouterLink>
          </p>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.fade-enter-active,
.fade-leave-active {
  transition: all 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
  transform: translateY(-10px);
}
</style>
