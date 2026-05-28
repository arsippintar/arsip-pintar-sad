<script setup lang="ts">
import { ref, onMounted, computed, watch } from 'vue'
import api from '../api'
import Sidebar from '../components/Sidebar.vue'
import Header from '../components/Header.vue'

// ==========================================
// 1. STATE & LOGIKA PROFIL USER (Hanya untuk Header)
// ==========================================
interface UserProfile {
  id?: string
  full_name: string
  email: string
  role?: string
}

const currentUser = ref<UserProfile>({
  full_name: 'User',
  email: '',
  role: 'user',
})

const fetchUserProfile = async () => {
  try {
    const response = await api.get('/users/me')

    const email = response.data.email || ''

    const namePart = email.split('@')[0]

    currentUser.value = {
      ...response.data,
      full_name:
        namePart.charAt(0).toUpperCase() + namePart.slice(1),
    }
  } catch (error) {
    console.error('Gagal mengambil data profil:', error)
  }
}

const labelFinalMap: Record<number, string> = {
  1: 'KHS',
  2: 'KRS',
  3: 'Sertifikat',
  4: 'Transkrip',
}

const selectedLabel = ref<number | null>(null)
const showFilter = ref(false)
const filteredFiles = computed(() => {
  if (!selectedLabel.value) return recentFiles.value

  return recentFiles.value.filter(f =>
    Number(f.id_label_final) === Number(selectedLabel.value)
  )
})

// ==========================================
// 2. STATE & LOGIKA DASHBOARD STATS
// ==========================================
const stats = ref({
  total_documents: 0,
  pending_classification: 0,
  storage_used_bytes: 0,
  storage_used_formatted: '0 MB',
})

// Asumsi batas maksimal storage adalah 5 GB
const MAX_STORAGE_BYTES = 5368709120

const storagePercentage = computed(() => {
  if (stats.value.storage_used_bytes === 0) return 0
  const percentage = (stats.value.storage_used_bytes / MAX_STORAGE_BYTES) * 100
  return Math.min(Math.round(percentage), 100) // Maksimal 100%
})

const fetchDashboardStats = async () => {
  try {
    const response = await api.get('/dashboard/stats')
    stats.value = response.data
  } catch (error) {
    console.error('Gagal mengambil statistik:', error)
  }
}

// ==========================================
// 3. STATE & LOGIKA TABEL DOKUMEN (PAGINATION & SEARCH)
// ==========================================
const searchQuery = ref<string>('')
const isUploading = ref<boolean>(false)
const fileInputRef = ref<HTMLInputElement | null>(null)


// Pagination State
const currentPage = ref<number>(1)
const itemsPerPage = ref<number>(10)
const totalDocumentsData = ref<number>(0)
const recentFiles = ref<any[]>([])


    const fetchDocuments = async () => {
  try {
    const skip = (currentPage.value - 1) * itemsPerPage.value

    const endpoint = searchQuery.value
    ? '/dokumen/search'
    : '/dokumen/'

    const response = await api.get(endpoint, {
      params: searchQuery.value
        ? {
            q: searchQuery.value,
          }
        : {
            skip: skip,
            limit: itemsPerPage.value,
          },
    })
    console.log(response.data)

    totalDocumentsData.value = response.data.length
    recentFiles.value = response.data.map((doc: any) => {
      const fileName = doc.nama_file_asli || ''
      const ext = fileName.split('.').pop()?.toLowerCase() || ''

      let iconName = 'description'
      let iconColor = 'bg-blue-50 dark:bg-blue-900/20 text-blue-600 dark:text-blue-400'
      if (ext === 'pdf') {
        iconName = 'picture_as_pdf'
        iconColor = 'bg-red-50 text-red-600'
      } else if (['png', 'jpg', 'jpeg'].includes(ext)) {
        iconName = 'image'
        iconColor = 'bg-purple-50 text-purple-600'
      }

          return {
      id: doc.id,
      name: doc.nama_file_asli || '-',
      size: doc.ukuran_byte
        ? `${(doc.ukuran_byte / 1024 / 1024).toFixed(2)} MB`
        : 'Unknown',
      type: ext ? ext.toUpperCase() : '-',


      date: doc.waktu_upload
        ? new Date(doc.waktu_upload).toLocaleDateString('en-GB')
        : '-',

      status:
        doc.status_klasifikasi === 'confirmed'
          ? 'Verified'
          : 'Pending Review',
      
      id_label_final: doc.id_label_final, // WAJIB ADA
      label_final: labelFinalMap[doc.id_label_final] || '-',
      icon: iconName,
      iconColorClass: iconColor,
    }
    })
    console.log(recentFiles.value)
  } catch (error) {
    console.error('Gagal mengambil data dokumen:', error)
  }
}

// Watcher untuk Search
watch(searchQuery, async () => {
  currentPage.value = 1
  await fetchDocuments()
})

const nextPage = () => {
  if (currentPage.value * itemsPerPage.value < totalDocumentsData.value) {
    currentPage.value++
    fetchDocuments()
  }
}

const prevPage = () => {
  if (currentPage.value > 1) {
    currentPage.value--
    fetchDocuments()
  }
}

// ==========================================
// 4. LOGIKA UPLOAD DOKUMEN
// ==========================================
const triggerFileInput = () => {
  fileInputRef.value?.click()
}

const handleFileUpload = async (event: Event) => {
  const target = event.target as HTMLInputElement
  if (!target.files?.length) return

  const formData = new FormData()
  Array.from(target.files).forEach((file) => {
    formData.append('files', file)
  })

  isUploading.value = true
  try {
    const response = await api.post('/upload/', formData, {
      // Trik ini wajib ada agar upload file fisik tidak menyebabkan Error 422
      transformRequest: [
        (data, headers) => {
          if (headers && headers['Content-Type']) {
            delete headers['Content-Type']
          }
          return data
        },
      ],
    })

    if (response.data?.total_gagal > 0) {
      console.warn('File Gagal:', response.data.gagal)
      alert(`Gagal mengunggah ${response.data.total_gagal} file. Cek console untuk detail.`)
    }

    searchQuery.value = ''
    currentPage.value = 1
    await Promise.all([fetchDocuments(), fetchDashboardStats()])
  } catch (error: any) {
    console.error('API Error:', error.response?.data || error)
    alert('Terjadi kesalahan sistem saat menghubungi server.')
  } finally {
    isUploading.value = false
    if (fileInputRef.value) fileInputRef.value.value = ''
  }
}

// ==========================================
// 5. LOGIKA MENU DROPDOWN & DOWNLOAD
// ==========================================
const activeDropdown = ref<string | number | null>(null)

const toggleDropdown = (id: string | number) => {
  if (activeDropdown.value === id) {
    activeDropdown.value = null
  } else {
    activeDropdown.value = id
  }
}

const downloadDocument = async (id: string | number, filename: string) => {
  try {
    const response = await api.get(`/download/${id}`, {
      responseType: 'blob',
    })

    const url = window.URL.createObjectURL(new Blob([response.data]))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', filename)
    document.body.appendChild(link)
    link.click()

    link.parentNode?.removeChild(link)
    window.URL.revokeObjectURL(url)
    activeDropdown.value = null
  } catch (error) {
    console.error('Gagal mendownload dokumen:', error)
    alert('Terjadi kesalahan saat mengunduh dokumen. File mungkin tidak ditemukan di server.')
  }
}

const deleteDocument = async (id: string | number) => {
  if (!confirm('Yakin mau hapus dokumen ini permanen?')) return

  try {
    await api.delete(`/dokumen/${id}`)

    // hapus dari UI tabel
    recentFiles.value = recentFiles.value.filter(f => f.id !== id)

    // optional: refresh stats biar update
    await fetchDocuments()
    await fetchDashboardStats()

    activeDropdown.value = null
  } catch (error) {
    console.error('Gagal hapus dokumen:', error)
    alert('Gagal menghapus dokumen')
  }
}


onMounted(() => {
  fetchUserProfile()
  fetchDashboardStats()
  fetchDocuments()
})
</script>

<template>
  <div
    class="bg-background-light dark:bg-background-dark font-display text-slate-900 dark:text-slate-100 min-h-screen flex overflow-hidden"
  >
    <Sidebar />

    <main class="flex-1 flex flex-col h-screen overflow-y-auto custom-scrollbar">
      <Header :full-name="currentUser.full_name" v-model="searchQuery" />
      <div class="p-8 space-y-8 max-w-[1600px] mx-auto w-full">
        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <div
            class="bg-white dark:bg-slate-900 rounded-xl p-6 border border-slate-200 dark:border-slate-800 shadow-sm flex flex-col justify-between h-40 group hover:border-primary/50 transition-colors"
          >
            <div class="flex justify-between items-start">
              <div class="p-2 bg-blue-50 dark:bg-blue-900/20 rounded-lg text-primary">
                <span class="material-symbols-outlined">description</span>
              </div>
            </div>
            <div>
              <p class="text-slate-500 dark:text-slate-400 text-sm font-medium">Total Documents</p>
              <h3 class="text-3xl font-bold text-slate-900 dark:text-white mt-1">
                {{ stats.total_documents }}
              </h3>
            </div>
          </div>

          <div
            class="bg-white dark:bg-slate-900 rounded-xl p-6 border border-slate-200 dark:border-slate-800 shadow-sm flex flex-col justify-between h-40 group hover:border-yellow-500/50 transition-colors"
          >
            <div class="flex justify-between items-start">
              <div class="p-2 bg-yellow-50 dark:bg-yellow-900/20 rounded-lg text-yellow-600">
                <span class="material-symbols-outlined">pending_actions</span>
              </div>
              <span
                class="text-xs font-medium text-yellow-600 bg-yellow-50 dark:bg-yellow-900/20 px-2 py-1 rounded-full"
                >Action Required</span
              >
            </div>
            <div>
              <p class="text-slate-500 dark:text-slate-400 text-sm font-medium">
                Pending Classification
              </p>
              <h3 class="text-3xl font-bold text-slate-900 dark:text-white mt-1">
                {{ stats.pending_classification }}
              </h3>
            </div>
          </div>

          <div
            class="bg-white dark:bg-slate-900 rounded-xl p-6 border border-slate-200 dark:border-slate-800 shadow-sm flex flex-col justify-between h-40"
          >
            <div class="flex justify-between items-start mb-2">
              <div class="p-2 bg-purple-50 dark:bg-purple-900/20 rounded-lg text-purple-600">
                <span class="material-symbols-outlined">database</span>
              </div>
            </div>
            <div class="flex flex-col gap-3">
              <div class="flex justify-between items-end">
                <div>
                  <p class="text-slate-500 dark:text-slate-400 text-sm font-medium">Storage Used</p>
                  <h3 class="text-2xl font-bold text-slate-900 dark:text-white mt-1">
                    {{ stats.storage_used_formatted }}
                    <span class="text-sm font-normal text-slate-400">/ 5 GB</span>
                  </h3>
                </div>
                <span class="text-sm font-medium text-slate-600 dark:text-slate-400"
                  >{{ storagePercentage }}%</span
                >
              </div>
              <div class="w-full bg-slate-100 dark:bg-slate-800 rounded-full h-2 overflow-hidden">
                <div
                  class="bg-primary h-2 rounded-full transition-all duration-1000"
                  :style="{ width: `${storagePercentage}%` }"
                ></div>
              </div>
            </div>
          </div>

          <div
            class="bg-white dark:bg-slate-900 rounded-xl p-6 border border-slate-200 dark:border-slate-800 shadow-sm flex flex-col h-40"
          >
            <div class="flex items-center gap-2 mb-4">
              <div
                class="p-1.5 bg-slate-50 dark:bg-slate-800 rounded-md text-slate-600 dark:text-slate-400"
              >
                <span class="material-symbols-outlined text-[20px]">history</span>
              </div>
              <p class="text-slate-500 dark:text-slate-400 text-sm font-medium">Recent Activity</p>
            </div>
            <div class="flex items-start gap-3 mt-auto" v-if="recentFiles.length > 0">
              <div :class="['p-1 rounded text-white', recentFiles[0]?.iconColorClass]">
                <span class="material-symbols-outlined text-[18px]">{{
                  recentFiles[0]?.icon
                }}</span>
              </div>
              <div>
                <p class="text-sm font-medium text-slate-900 dark:text-white line-clamp-1">
                  {{ recentFiles[0]?.name }}
                </p>
                <p class="text-xs text-slate-500 mt-0.5">Uploaded recently</p>
              </div>
            </div>
          </div>
        </div>

        <div class="flex flex-col gap-4">
          <div class="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
            <h3 class="text-lg font-bold text-slate-900 dark:text-white">
              Recently Uploaded Files
            </h3>
            <div class="flex gap-3">
              <button
                @click="showFilter = !showFilter"
                class="flex items-center gap-2 px-4 py-2 text-sm font-medium text-slate-600 bg-white border border-slate-200 rounded-lg hover:bg-slate-50 dark:bg-slate-900 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800 transition-colors"
              >
                <span class="material-symbols-outlined text-[18px]">filter_list</span>
                Filter
              </button>
              
              <div v-if="showFilter" class="absolute mt-2 bg-white dark:bg-slate-900 border rounded-lg shadow-md p-2 z-50">
  
                <button
                  class="block w-full text-left px-3 py-2 hover:bg-slate-100 dark:hover:bg-slate-800 rounded"
                  @click="selectedLabel = null; showFilter = false"
                >
                  All
                </button>

                <button
                  class="block w-full text-left px-3 py-2 hover:bg-slate-100 dark:hover:bg-slate-800 rounded"
                  @click="selectedLabel = 1; showFilter = false"
                >
                  KHS
                </button>

                <button
                  class="block w-full text-left px-3 py-2 hover:bg-slate-100 dark:hover:bg-slate-800 rounded"
                  @click="selectedLabel = 2; showFilter = false"
                >
                  KRS
                </button>

                <button
                  class="block w-full text-left px-3 py-2 hover:bg-slate-100 dark:hover:bg-slate-800 rounded"
                  @click="selectedLabel = 3; showFilter = false"
                >
                  Sertifikat
                </button>

                <button
                  class="block w-full text-left px-3 py-2 hover:bg-slate-100 dark:hover:bg-slate-800 rounded"
                  @click="selectedLabel = 4; showFilter = false"
                >
                  Transkrip
                </button>

              </div>

              <input
                type="file"
                ref="fileInputRef"
                class="hidden"
                multiple
                @change="handleFileUpload"
              />
              <button
                @click="triggerFileInput"
                :disabled="isUploading"
                class="flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-primary rounded-lg hover:bg-primary-hover transition-colors shadow-sm shadow-primary/30 disabled:opacity-70 disabled:cursor-not-allowed"
              >
                <span v-if="isUploading" class="material-symbols-outlined text-[18px] animate-spin"
                  >autorenew</span
                >
                <span v-else class="material-symbols-outlined text-[18px]">add</span>
                {{ isUploading ? 'Uploading...' : 'Upload New' }}
              </button>
            </div>
          </div>

          <div
            class="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl overflow-hidden shadow-sm"
          >
            <div class="overflow-x-auto">
              <table class="w-full text-left text-sm">
                <thead
                  class="bg-slate-50 dark:bg-slate-800/50 border-b border-slate-200 dark:border-slate-800 text-slate-500 dark:text-slate-400 font-medium"
                >
                  <tr>
                    <th class="px-6 py-4 font-medium">File Name</th>
                    <th class="px-6 py-4 font-medium w-32">Type</th>
                    <th class="px-6 py-4 font-medium">Date</th>
                    <th class="px-6 py-4 font-medium">Status</th>
                    <th class="px-6 py-4 font-medium">Label</th>
                    <th class="px-6 py-4 font-medium w-20 text-right">Action</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-slate-100 dark:divide-slate-800">
                  <tr v-if="recentFiles.length === 0">
                    <td colspan="6" class="px-6 py-8 text-center text-slate-500">
                      No documents found. Start by uploading a new document.
                    </td>
                  </tr>

                  <tr
                    v-for="file in filteredFiles"
                    :key="file.id"
                    class="hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors group"
                  >
                    <td class="px-6 py-4">
                      <div class="flex items-center gap-3">
                        <div :class="['p-2 rounded', file.iconColorClass]">
                          <span class="material-symbols-outlined text-[20px]">{{ file.icon }}</span>
                        </div>
                        <div>
                          <p class="font-medium text-slate-900 dark:text-white">{{ file.name }}</p>
                          <p class="text-xs text-slate-400">{{ file.size }}</p>
                        </div>
                      </div>
                    </td>
                    <td class="px-6 py-4 text-slate-600 dark:text-slate-400">{{ file.type }}</td>
                    <td class="px-6 py-4 text-slate-600 dark:text-slate-400">{{ file.date }}</td>
                    <td class="px-6 py-4">
                      <span
                        v-if="file.status === 'Verified'"
                        class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-green-50 text-green-700 dark:bg-green-900/30 dark:text-green-400 border border-green-100 dark:border-green-800"
                      >
                        <span class="size-1.5 rounded-full bg-green-600 dark:bg-green-400"></span>
                        Verified
                      </span>
                      <span
                        v-else
                        class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-yellow-50 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-400 border border-yellow-100 dark:border-yellow-800"
                      >
                        <span
                          class="size-1.5 rounded-full bg-yellow-600 dark:bg-yellow-400 animate-pulse"
                        ></span>
                        Pending Review
                      </span>
                    </td>
                    <td class="px-6 py-4">
                      <span
                        class="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300"
                      >
                        {{ file.label_final }}
                      </span>
                    </td>
                    <td class="px-6 py-4 text-right relative">
                      <button
                        @click="toggleDropdown(file.id)"
                        class="p-1 rounded-md text-slate-400 hover:text-primary hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
                      >
                        <span class="material-symbols-outlined">more_vert</span>
                      </button>

                      <div
                        v-if="activeDropdown === file.id"
                        @click="activeDropdown = null"
                        class="fixed inset-0 z-40 cursor-default"
                      ></div>

                      <div
                        v-if="activeDropdown === file.id"
                        class="absolute right-8 top-10 w-48 bg-white dark:bg-slate-800 rounded-lg shadow-xl border border-slate-200 dark:border-slate-700 z-50 overflow-hidden text-left animate-bounce-short"
                      >
                        <button
                          @click="downloadDocument(file.id, file.name)"
                          class="w-full flex items-center gap-3 px-4 py-2.5 text-sm font-medium text-slate-700 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-700 transition-colors"
                        >
                          <span class="material-symbols-outlined text-[18px]">download</span>
                          Download
                        </button>

                        <!-- <button
                          class="w-full flex items-center gap-3 px-4 py-2.5 text-sm font-medium text-slate-700 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-700 transition-colors"
                        >
                          <span class="material-symbols-outlined text-[18px]">edit</span>
                          Edit Metadata
                        </button> -->

                        <div class="border-t border-slate-100 dark:border-slate-700 my-1"></div>

                        <button
                          @click="deleteDocument(file.id)"
                          class="w-full flex items-center gap-3 px-4 py-2.5 text-sm font-medium text-red-600 hover:bg-red-50 dark:hover:bg-red-900/20 transition-colors"
                        >
                          <span class="material-symbols-outlined text-[18px]">delete</span>
                          Delete File
                        </button>
                      </div>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            <div
              class="flex items-center justify-between px-6 py-4 border-t border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900"
            >
              <p class="text-sm text-slate-500 dark:text-slate-400">
                Showing
                <span class="font-medium text-slate-900 dark:text-white">
                  {{ recentFiles.length > 0 ? (currentPage - 1) * itemsPerPage + 1 : 0 }}-{{
                    (currentPage - 1) * itemsPerPage + recentFiles.length
                  }}
                </span>
                of
                <span class="font-medium text-slate-900 dark:text-white">{{
                  totalDocumentsData
                }}</span>
                results
              </p>
              <div class="flex gap-2">
                <button
                  @click="prevPage"
                  :disabled="currentPage === 1"
                  class="px-3 py-1 text-sm border border-slate-300 dark:border-slate-700 rounded hover:bg-white dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                >
                  Previous
                </button>
                <button
                  @click="nextPage"
                  :disabled="currentPage * itemsPerPage >= totalDocumentsData"
                  class="px-3 py-1 text-sm border border-slate-300 dark:border-slate-700 rounded hover:bg-white dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                >
                  Next
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </main>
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
  animation: bounce-short 0.3s ease-out forwards;
}
</style>
