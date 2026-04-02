<script setup lang="ts">
import { ref } from 'vue'
import api from '../api'

const email = ref<string>('')
const isLoading = ref<boolean>(false)
const isSuccess = ref<boolean>(false)
const apiError = ref<string>('')
const emailError = ref<string>('')

const handleForgotPassword = async () => {
  // Reset state
  apiError.value = ''
  emailError.value = ''

  // Validasi email
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
  if (!emailRegex.test(email.value)) {
    emailError.value = 'Please enter a valid email address.'
    return
  }

  isLoading.value = true
  try {
    // Memanggil API Backend
    await api.post('/forgot-password', {
      email: email.value,
    })

    // Tampilkan pesan sukses
    isSuccess.value = true
  } catch (error: any) {
    apiError.value = 'Failed to send reset link. Please try again later.'
  } finally {
    isLoading.value = false
  }
}
</script>

<template>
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
            AI-driven classification and archival for the modern enterprise. Trust ArchiFlow to
            protect and organize your most critical assets.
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
              <span class="material-symbols-outlined text-2xl">lock_reset</span>
            </div>
            <h1 class="text-slate-900 dark:text-white text-2xl font-bold tracking-tight">
              ArchiFlow
            </h1>
          </div>
          <h2 class="text-slate-900 dark:text-white text-3xl font-bold mb-2">Reset Password</h2>
          <p class="text-slate-500 dark:text-slate-400">
            Enter your email address and we'll send you a link to reset your password.
          </p>
        </div>

        <div
          v-if="isSuccess"
          class="bg-green-50 dark:bg-green-900/30 border border-green-200 dark:border-green-800 p-6 rounded-xl text-center mb-6"
        >
          <div
            class="w-12 h-12 bg-green-100 dark:bg-green-800 rounded-full flex items-center justify-center mx-auto mb-4 text-green-600 dark:text-green-400"
          >
            <span class="material-symbols-outlined text-2xl">mark_email_read</span>
          </div>
          <h3 class="text-lg font-bold text-slate-900 dark:text-white mb-2">Check your email</h3>
          <p class="text-sm text-slate-600 dark:text-slate-400 mb-4">
            We have sent a password reset link to <span class="font-semibold">{{ email }}</span
            >.
          </p>
          <RouterLink
            to="/login"
            class="text-primary hover:text-primary-hover font-semibold text-sm transition-colors"
          >
            Return to log in
          </RouterLink>
        </div>

        <form v-else class="flex flex-col gap-5" @submit.prevent="handleForgotPassword">
          <div
            v-if="apiError"
            class="bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 text-red-600 dark:text-red-400 px-4 py-3 rounded-lg text-sm flex items-start gap-3"
          >
            <span class="material-symbols-outlined text-[20px] shrink-0">error</span>
            <p>{{ apiError }}</p>
          </div>

          <div class="space-y-1.5">
            <label class="text-sm font-semibold text-slate-700 dark:text-slate-300"
              >Email Address</label
            >
            <div class="relative">
              <input
                v-model="email"
                type="email"
                required
                placeholder="name@company.com"
                :class="[
                  'w-full rounded-lg border bg-white dark:bg-slate-800 px-4 py-3 pl-11 text-slate-900 dark:text-white placeholder:text-slate-400 focus:outline-none focus:ring-2 transition-all',
                  emailError
                    ? 'border-red-500 focus:border-red-500 focus:ring-red-500'
                    : 'border-slate-300 dark:border-slate-700 focus:border-primary focus:ring-primary',
                ]"
              />
              <div
                class="absolute inset-y-0 left-0 flex items-center pl-3 pointer-events-none"
                :class="emailError ? 'text-red-400' : 'text-slate-400'"
              >
                <span class="material-symbols-outlined text-[20px]">mail</span>
              </div>
            </div>
            <p v-if="emailError" class="text-xs text-red-500 mt-1 font-medium">{{ emailError }}</p>
          </div>

          <button
            type="submit"
            :disabled="isLoading"
            class="mt-2 w-full bg-primary hover:bg-primary-hover text-white font-semibold py-3.5 px-4 rounded-lg transition-colors flex items-center justify-center gap-2 shadow-sm shadow-primary/30 disabled:opacity-70 disabled:cursor-not-allowed"
          >
            <span v-if="isLoading" class="material-symbols-outlined text-[20px] animate-spin"
              >autorenew</span
            >
            <span>{{ isLoading ? 'Sending...' : 'Send Reset Link' }}</span>
          </button>

          <div class="text-center mt-4">
            <RouterLink
              to="/login"
              class="text-sm font-semibold text-slate-500 hover:text-slate-800 dark:hover:text-slate-300 transition-colors flex items-center justify-center gap-1"
            >
              <span class="material-symbols-outlined text-[18px]">arrow_back</span>
              Back to log in
            </RouterLink>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>
