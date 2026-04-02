<!-- User Management View -->
<script setup lang="ts">
import { ref, onMounted } from 'vue'
import api from '../api'
import Sidebar from '../components/Sidebar.vue'
import Header from '../components/Header.vue'

interface UserData {
  id: string
  full_name: string
  email: string
  role: string
  is_active: boolean
  can_create: boolean
  can_read: boolean
  can_update: boolean
  can_delete: boolean
}

const users = ref<UserData[]>([])
const searchQuery = ref('')
const currentUserProfile = ref({
  full_name: localStorage.getItem('user_name') || 'Admin',
  email: '',
  avatarUrl: `https://ui-avatars.com/api/?name=${localStorage.getItem('user_name')}&background=1152d4&color=fff`,
})

const fetchUsers = async () => {
  try {
    const response = await api.get('/users/')
    users.value = response.data.data
  } catch (error) {
    console.error('Error fetching users:', error)
  }
}

const updatePermission = async (userId: string, key: string, value: boolean) => {
  try {
    await api.patch(`/users/${userId}/permissions`, { [key]: value })
  } catch (error) {
    alert('Gagal memperbarui izin. Anda memerlukan akses Super Admin.')
    fetchUsers() // Revert UI
  }
}

const changeRole = async (userId: string, newRole: string) => {
  try {
    await api.patch(`/users/${userId}/role`, { role: newRole })
  } catch (error) {
    alert('Gagal mengubah role.')
    fetchUsers()
  }
}

onMounted(fetchUsers)
</script>

<template>
  <div class="bg-background-light dark:bg-background-dark min-h-screen flex overflow-hidden">
    <Sidebar
      :current-user="{ full_name: currentUserProfile.full_name, email: currentUserProfile.email }"
      @onLogout-trigger="() => {}"
    />

    <main class="flex-1 flex flex-col h-screen overflow-y-auto">
      <Header
        :full-name="'Access Control'"
        :model-value="searchQuery"
        @update:model-value="searchQuery = $event"
        placeholder="Search users by name or email..."
      />

      <div class="p-8 w-full max-w-[1600px] mx-auto">
        <div
          class="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl shadow-sm overflow-hidden"
        >
          <div class="overflow-x-auto">
            <table class="w-full text-left text-sm">
              <thead class="bg-slate-50 dark:bg-slate-800 text-slate-500 font-medium">
                <tr>
                  <th class="px-6 py-4">Identity</th>
                  <th class="px-6 py-4">Role</th>
                  <th class="px-6 py-4 text-center">C</th>
                  <th class="px-6 py-4 text-center">R</th>
                  <th class="px-6 py-4 text-center">U</th>
                  <th class="px-6 py-4 text-center">D</th>
                  <th class="px-6 py-4 text-right">Status</th>
                </tr>
              </thead>
              <tbody
                class="divide-y divide-slate-100 dark:divide-slate-800 text-slate-700 dark:text-slate-300"
              >
                <tr
                  v-for="user in users"
                  :key="user.id"
                  class="hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors"
                >
                  <td class="px-6 py-4">
                    <p class="font-bold text-slate-900 dark:text-white">{{ user.full_name }}</p>
                    <p class="text-xs text-slate-500">{{ user.email }}</p>
                  </td>
                  <td class="px-6 py-4">
                    <select
                      v-model="user.role"
                      @change="changeRole(user.id, user.role)"
                      class="bg-transparent border border-slate-300 dark:border-slate-700 rounded px-2 py-1 text-xs"
                    >
                      <option value="user">User</option>
                      <option value="admin">Admin</option>
                      <option value="super_admin">Super Admin</option>
                    </select>
                  </td>

                  <td class="px-6 py-4 text-center">
                    <input
                      type="checkbox"
                      v-model="user.can_create"
                      @change="updatePermission(user.id, 'can_create', user.can_create)"
                      class="accent-primary"
                    />
                  </td>
                  <td class="px-6 py-4 text-center">
                    <input
                      type="checkbox"
                      v-model="user.can_read"
                      @change="updatePermission(user.id, 'can_read', user.can_read)"
                      class="accent-primary"
                    />
                  </td>
                  <td class="px-6 py-4 text-center">
                    <input
                      type="checkbox"
                      v-model="user.can_update"
                      @change="updatePermission(user.id, 'can_update', user.can_update)"
                      class="accent-primary"
                    />
                  </td>
                  <td class="px-6 py-4 text-center">
                    <input
                      type="checkbox"
                      v-model="user.can_delete"
                      @change="updatePermission(user.id, 'can_delete', user.can_delete)"
                      class="accent-red-500"
                    />
                  </td>

                  <td class="px-6 py-4 text-right">
                    <span
                      :class="user.is_active ? 'text-green-600' : 'text-red-600'"
                      class="text-xs font-bold uppercase"
                    >
                      {{ user.is_active ? 'Active' : 'Inactive' }}
                    </span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <div class="mt-4 flex gap-6 text-xs text-slate-500">
          <p><strong>C</strong>: Create/Upload</p>
          <p><strong>R</strong>: Read/Download</p>
          <p><strong>U</strong>: Update/Replace</p>
          <p><strong>D</strong>: Delete</p>
        </div>
      </div>

      <div class="p-8 pt-0 w-full max-w-[1600px] mx-auto">
        <div
          class="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl shadow-sm p-6"
        >
          <h3 class="text-lg font-bold text-slate-900 dark:text-white mb-4">
            System Architecture Layout
          </h3>

          <div
            class="w-full h-[600px] rounded-lg overflow-hidden border border-slate-100 dark:border-slate-800"
          >
            <likec4-view view-id="index" browser="true" dynamic-variant="sequence"> </likec4-view>
          </div>
        </div>
      </div>
    </main>
  </div>
</template>
