<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import api from '../api'

const router = useRouter()
const route = useRoute()

const token = ref<string>('')
const newPassword = ref<string>('')
const confirmPassword = ref<string>('')

const showPassword = ref<boolean>(false)
const isLoading = ref<boolean>(false)
const showSuccessPopup = ref<boolean>(false)

const passwordError = ref<string>('')
const apiError = ref<string>('')

onMounted(() => {
  // Ambil token dari URL query string (?token=...)
  const urlToken = route.query.token as string
  if (urlToken) {
    token.value = urlToken
  } else {
    apiError.value = 'Invalid or missing reset token. Please request a new password reset link.'
  }
})

const togglePassword = () => {
  showPassword.value = !showPassword.value
}

const handleResetPassword = async () => {
  passwordError.value = ''
  apiError.value = ''

  if (!token.value) {
    apiError.value = 'Missing reset token.'
    return
  }

  if (newPassword.value.length < 8) {
    passwordError.value = 'Password must be at least 8 characters long.'
    return
  } else if (newPassword.value.length > 50) {
    passwordError.value = 'Password cannot exceed 50 characters.'
    return
  } else if (newPassword.value !== confirmPassword.value) {
    passwordError.value = 'Passwords do not match.'
    return
  }

  isLoading.value = true
  try {
    // Memanggil API Backend
    await api.post('/reset-password', {
      token: token.value,
      new_password: newPassword.value,
    })

    showSuccessPopup.value = true

    setTimeout(() => {
      router.push('/login')
    }, 3000)
  } catch (error: any) {
    if (error.response && error.response.data && error.response.data.detail) {
      apiError.value = error.response.data.detail
    } else {
      apiError.value = 'Failed to reset password. The link might have expired.'
    }
  } finally {
    isLoading.value = false
  }
}
</script>

<template>
  <div
    v-if="showSuccessPopup"
    class="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 backdrop-blur-sm transition-opacity"
  >
    <div
      class="bg-white dark:bg-slate-800 rounded-2xl p-8 max-w-sm w-full mx-4 shadow-2xl text-center transform scale-100 animate-bounce-short"
    >
      <div
        class="w-20 h-20 mx-auto bg-green-100 dark:bg-green-900/30 rounded-full flex items-center justify-center mb-6"
      >
        <span class="material-symbols-outlined text-green-500 text-4xl">check_circle</span>
      </div>
      <h3 class="text-2xl font-bold text-slate-900 dark:text-white mb-2">Password Updated!</h3>
      <p class="text-slate-500 dark:text-slate-400 mb-6">
        Your password has been changed successfully. Redirecting you to login...
      </p>
      <div
        class="w-6 h-6 border-4 border-primary border-t-transparent rounded-full animate-spin mx-auto"
      ></div>
    </div>
  </div>

  <div
    class="flex min-h-screen w-full flex-row overflow-hidden bg-background-light dark:bg-background-dark"
  >
    <div class="hidden lg:flex w-1/2 relative bg-background-dark">
      <div
        class="absolute inset-0 w-full h-full bg-cover bg-center opacity-60 mix-blend-overlay"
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
      class="flex w-full lg:w-1/2 flex-col justify-center bg-white dark:bg-slate-900 px-6 py-12 lg:px-20 xl:px-24"
    >
      <div class="w-full max-w-md mx-auto">
        <div class="mb-10 text-center lg:text-left">
          <div class="flex items-center justify-center lg:justify-start gap-3 mb-6">
            <div
              class="flex items-center justify-center w-10 h-10 rounded-lg bg-primary text-white"
            >
              <span class="material-symbols-outlined text-2xl">key</span>
            </div>
            <h1 class="text-slate-900 dark:text-white text-2xl font-bold tracking-tight">
              ArchiFlow
            </h1>
          </div>
          <h2 class="text-slate-900 dark:text-white text-3xl font-bold mb-2">
            Create new password
          </h2>
          <p class="text-slate-500 dark:text-slate-400">Please enter your new password below.</p>
        </div>

        <form class="flex flex-col gap-5" @submit.prevent="handleResetPassword">
          <div
            v-if="apiError"
            class="bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 text-red-600 dark:text-red-400 px-4 py-3 rounded-lg text-sm flex items-start gap-3"
          >
            <span class="material-symbols-outlined text-[20px] shrink-0">error</span>
            <p>{{ apiError }}</p>
          </div>

          <div class="space-y-1.5">
            <label class="text-sm font-semibold text-slate-700 dark:text-slate-300"
              >New Password</label
            >
            <div class="relative">
              <input
                v-model="newPassword"
                :type="showPassword ? 'text' : 'password'"
                required
                maxlength="50"
                placeholder="••••••••"
                :class="[
                  'w-full rounded-lg border bg-white dark:bg-slate-800 px-4 py-3 pl-11 pr-11 text-slate-900 dark:text-white placeholder:text-slate-400 focus:outline-none focus:ring-2 transition-all',
                  passwordError
                    ? 'border-red-500 focus:border-red-500 focus:ring-red-500'
                    : 'border-slate-300 dark:border-slate-700 focus:border-primary focus:ring-primary',
                ]"
              />
              <div
                class="absolute inset-y-0 left-0 flex items-center pl-3 pointer-events-none"
                :class="passwordError ? 'text-red-400' : 'text-slate-400'"
              >
                <span class="material-symbols-outlined text-[20px]">lock</span>
              </div>
              <button
                type="button"
                @click="togglePassword"
                class="absolute inset-y-0 right-0 pr-3 flex items-center text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 transition-colors"
              >
                <span class="material-symbols-outlined text-[20px]">
                  {{ showPassword ? 'visibility_off' : 'visibility' }}
                </span>
              </button>
            </div>
          </div>

          <div class="space-y-1.5">
            <label class="text-sm font-semibold text-slate-700 dark:text-slate-300"
              >Confirm New Password</label
            >
            <div class="relative">
              <input
                v-model="confirmPassword"
                :type="showPassword ? 'text' : 'password'"
                required
                maxlength="50"
                placeholder="••••••••"
                :class="[
                  'w-full rounded-lg border bg-white dark:bg-slate-800 px-4 py-3 pl-11 pr-11 text-slate-900 dark:text-white placeholder:text-slate-400 focus:outline-none focus:ring-2 transition-all',
                  passwordError
                    ? 'border-red-500 focus:border-red-500 focus:ring-red-500'
                    : 'border-slate-300 dark:border-slate-700 focus:border-primary focus:ring-primary',
                ]"
              />
              <div
                class="absolute inset-y-0 left-0 flex items-center pl-3 pointer-events-none"
                :class="passwordError ? 'text-red-400' : 'text-slate-400'"
              >
                <span class="material-symbols-outlined text-[20px]">lock_reset</span>
              </div>
            </div>
            <p v-if="passwordError" class="text-xs text-red-500 mt-1 font-medium">
              {{ passwordError }}
            </p>
          </div>

          <button
            type="submit"
            :disabled="isLoading || !token"
            class="mt-4 w-full bg-primary hover:bg-primary-hover text-white font-semibold py-3.5 px-4 rounded-lg transition-colors flex items-center justify-center gap-2 shadow-sm shadow-primary/30 disabled:opacity-70 disabled:cursor-not-allowed"
          >
            <span v-if="isLoading" class="material-symbols-outlined text-[20px] animate-spin"
              >autorenew</span
            >
            <span>{{ isLoading ? 'Updating...' : 'Reset Password' }}</span>
          </button>
        </form>
      </div>
    </div>
  </div>
</template>

<style scoped>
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
