<script setup lang="ts">
import { computed, ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useQuery } from '@tanstack/vue-query'
import api from '../api'
import { APP_CONFIG } from '../config/app'

const route = useRoute()
const router = useRouter() // Tambahkan router untuk redirect ke /login
const isCollapsed = ref(false)


const { data: user, isLoading, isError } = useQuery({
  queryKey: ['user-me'],
  queryFn: async () => {
    const response = await api.get('/users/me')
    return response.data
  },
  staleTime: 1000 * 60 * 5, // Data dianggap segar selama 5 menit
})

const displayName = computed(() => {
  if (!user.value) return 'User'
  if (user.value.nama_lengkap) {
    return user.value.nama_lengkap
  }
  const namePart = user.value.email.split('@')[0]
  return namePart.charAt(0).toUpperCase() + namePart.slice(1)
})

const avatarUrl = computed(() => {
  const name = encodeURIComponent(displayName.value)
  // Pakai ui-avatars agar tetap keren meski tidak ada foto profil
  return `https://ui-avatars.com/api/?name=${name}&background=1152d4&color=fff`
})

const isActive = (path: string) => route.path === path

// // 1. STATE PROFIL
// const currentUser = ref({
//   full_name: localStorage.getItem('user_name') || 'Memuat...',
//   email: localStorage.getItem('user_email') || 'Memuat...',
//   role: 'user',
// })

// const fetchUserProfile = async () => {
//   try {
//     const response = await api.get('/users/me')
//     currentUser.value = response.data
//     localStorage.setItem('user_name', response.data.full_name)
//     localStorage.setItem('user_email', response.data.email)
//   } catch (error) {
//     console.error('Gagal mengambil data profil:', error)
//   }
// }

// onMounted(() => {
//   fetchUserProfile()
// })

// const avatarUrl = computed(() => {
//   const encodedName = encodeURIComponent(currentUser.value.full_name)
//   return `https://ui-avatars.com/api/?name=${encodedName}&background=1152d4&color=fff`
// })

// const isActive = (path: string) => route.path === path

// ==========================================
// 2. LOGIKA LOGOUT MODAL
// ==========================================
const showLogoutModal = ref<boolean>(false)

const cancelLogout = () => {
  showLogoutModal.value = false
}

const confirmLogout = async () => {
  try {
    await api.post('/logout')
  } catch (error) {
    console.error("Logout backend gagal, bersihkan sesi lokal", error)
  } finally {
    showLogoutModal.value = false
    localStorage.removeItem('access_token')
    localStorage.clear()
    sessionStorage.clear()
    router.push('/login')
  }
}
</script>

<template>
  <Teleport to="body">
    <div
      v-if="showLogoutModal"
      class="fixed inset-0 z-[100] flex items-center justify-center bg-slate-900/60 backdrop-blur-sm transition-opacity"
    >
      <div
        class="bg-white dark:bg-slate-800 rounded-2xl p-6 md:p-8 max-w-sm w-full mx-4 shadow-2xl transform scale-100 animate-bounce-short"
      >
        <div
          class="w-16 h-16 mx-auto bg-red-100 dark:bg-red-900/30 rounded-full flex items-center justify-center mb-5"
        >
          <span class="material-symbols-outlined text-red-500 text-3xl">logout</span>
        </div>
        <div class="text-center mb-8">
          <h3 class="text-xl font-bold text-slate-900 dark:text-white mb-2">Ready to leave?</h3>
          <p class="text-slate-500 dark:text-slate-400 text-sm">
            You are about to log out from {{ $appName }}. You will need to enter your credentials to
            access the dashboard again.
          </p>
        </div>
        <div class="flex gap-3">
          <button
            @click="cancelLogout"
            class="flex-1 px-4 py-2.5 rounded-lg border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 font-semibold text-sm hover:bg-slate-50 dark:hover:bg-slate-700 transition-colors"
          >
            Cancel
          </button>
          <button
            @click="confirmLogout"
            class="flex-1 px-4 py-2.5 rounded-lg bg-red-600 hover:bg-red-700 text-white font-semibold text-sm shadow-sm shadow-red-600/30 transition-colors"
          >
            Yes, Log Out
          </button>
        </div>
      </div>
    </div>
  </Teleport>

  <aside
    :class="[
      isCollapsed ? 'w-20' : 'w-64',
      'hidden flex-col bg-slate-900 dark:bg-background-dark text-white lg:flex h-screen sticky top-0 border-r border-slate-800 shrink-0 transition-all duration-300 z-30',
    ]"
  >
    <div class="flex items-center justify-between px-4 py-6 h-24">
      <div v-if="!isCollapsed" class="flex items-center gap-3 px-2 overflow-hidden">
        <div
          class="bg-primary aspect-square rounded-lg size-10 flex items-center justify-center text-white shadow-lg shadow-primary/30 shrink-0"
        >
          <span class="material-symbols-outlined text-2xl">{{ $appConfig.symbol }}</span>
        </div>
        <div class="flex flex-col whitespace-nowrap">
          <h1 class="text-white text-lg font-bold leading-tight">{{ $appName }}</h1>
          <p class="text-slate-400 text-xs font-normal">{{ $appConfig.motto }}</p>
        </div>
      </div>
      <button
        @click="isCollapsed = !isCollapsed"
        class="p-2 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white transition-colors mx-auto shrink-0"
      >
        <span class="material-symbols-outlined">{{ isCollapsed ? 'menu' : 'menu_open' }}</span>
      </button>
    </div>

    <nav class="flex flex-col gap-2 px-4 flex-1 overflow-x-hidden">
      <RouterLink
        to="/"
        :class="[
          'flex items-center gap-3 px-4 py-3 rounded-lg transition-colors relative group',
          isActive('/')
            ? 'bg-primary text-white shadow-md shadow-primary/20'
            : 'text-slate-300 hover:bg-slate-800 hover:text-white',
        ]"
      >
        <span class="material-symbols-outlined shrink-0">dashboard</span>
        <span v-if="!isCollapsed" class="text-sm font-medium whitespace-nowrap">Dashboard</span>
        <div
          v-if="isCollapsed"
          class="absolute left-14 bg-slate-800 text-white text-xs px-2 py-1 rounded opacity-0 group-hover:opacity-100 pointer-events-none whitespace-nowrap z-50"
        >
          Dashboard
        </div>
      </RouterLink>

      <RouterLink
        to="/users"
        :class="[
          'flex items-center gap-3 px-4 py-3 rounded-lg transition-colors relative group',
          isActive('/users')
            ? 'bg-primary text-white shadow-md shadow-primary/20'
            : 'text-slate-300 hover:bg-slate-800 hover:text-white',
        ]"
      >
        <span class="material-symbols-outlined shrink-0">group</span>
        <span v-if="!isCollapsed" class="text-sm font-medium whitespace-nowrap"
          >User Management</span
        >
        <div
          v-if="isCollapsed"
          class="absolute left-14 bg-slate-800 text-white text-xs px-2 py-1 rounded opacity-0 group-hover:opacity-100 pointer-events-none whitespace-nowrap z-50"
        >
          User Management
        </div>
      </RouterLink>

      <RouterLink
        to="/classify"
        :class="[
          'flex items-center gap-3 px-4 py-3 rounded-lg transition-colors relative group',
          isActive('/classify')
            ? 'bg-primary text-white shadow-md shadow-primary/20'
            : 'text-slate-300 hover:bg-slate-800 hover:text-white',
        ]"
      >
        <span class="material-symbols-outlined shrink-0">auto_awesome</span>
        <span v-if="!isCollapsed" class="text-sm font-medium whitespace-nowrap"
          >Classify Documents</span
        >
        <div
          v-if="isCollapsed"
          class="absolute left-14 bg-slate-800 text-white text-xs px-2 py-1 rounded opacity-0 group-hover:opacity-100 pointer-events-none whitespace-nowrap z-50"
        >
          Classify Documents
        </div>
      </RouterLink>

      <RouterLink
        to="/repository"
        :class="[
          'flex items-center gap-3 px-4 py-3 rounded-lg transition-colors relative group',
          isActive('/repository')
            ? 'bg-primary text-white shadow-md shadow-primary/20'
            : 'text-slate-300 hover:bg-slate-800 hover:text-white',
        ]"
      >
        <span class="material-symbols-outlined shrink-0">folder_open</span>
        <span v-if="!isCollapsed" class="text-sm font-medium whitespace-nowrap"
          >Document Repository</span
        >
        <div
          v-if="isCollapsed"
          class="absolute left-14 bg-slate-800 text-white text-xs px-2 py-1 rounded opacity-0 group-hover:opacity-100 pointer-events-none whitespace-nowrap z-50"
        >
          Document Repository
        </div>
      </RouterLink>

      <div class="my-2 border-t border-slate-800"></div>

      <RouterLink
        to="/settings"
        :class="[
          'flex items-center gap-3 px-4 py-3 rounded-lg transition-colors relative group',
          isActive('/settings')
            ? 'bg-primary text-white shadow-md shadow-primary/20'
            : 'text-slate-300 hover:bg-slate-800 hover:text-white',
        ]"
      >
        <span class="material-symbols-outlined shrink-0">settings</span>
        <span v-if="!isCollapsed" class="text-sm font-medium whitespace-nowrap">Settings</span>
        <div
          v-if="isCollapsed"
          class="absolute left-14 bg-slate-800 text-white text-xs px-2 py-1 rounded opacity-0 group-hover:opacity-100 pointer-events-none whitespace-nowrap z-50"
        >
          Settings
        </div>
      </RouterLink>
    </nav>

    <div class="p-4 border-t border-slate-800">
      <div
        @click="showLogoutModal = true"
        :class="[
          'flex items-center gap-3 p-2 rounded-xl hover:bg-slate-800 cursor-pointer transition-all group relative',
          isCollapsed ? 'justify-center' : 'px-2',
        ]"
      >
        <img
          :src="avatarUrl"
          class="size-9 rounded-full bg-slate-700 object-cover shrink-0 border border-slate-700"
        />

        <div v-if="!isCollapsed" class="flex flex-col min-w-0">
          <p v-if="isLoading" class="text-sm text-slate-500 animate-pulse">Memuat...</p>
          <template v-else-if="user">
            <p class="text-sm font-semibold text-white truncate">{{ displayName }}</p>
            <p class="text-xs text-slate-500 truncate">{{ user.email }}</p>
          </template>
          <p v-else-if="isError" class="text-xs text-red-500">Error Load</p>
        </div>

        <div
          v-if="isCollapsed"
          class="absolute left-16 bg-red-600 text-white text-xs px-2 py-1 rounded opacity-0 group-hover:opacity-100 pointer-events-none transition-opacity whitespace-nowrap z-50"
        >
          Logout
        </div>
      </div>
    </div>
  </aside>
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
  animation: bounce-short 0.3s ease-out forwards;
}
</style>
