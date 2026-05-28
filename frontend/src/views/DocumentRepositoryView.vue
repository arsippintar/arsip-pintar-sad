<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import Sidebar from '../components/Sidebar.vue'
import Header from '../components/Header.vue'
import api from '../api' // Pastikan import axios interceptor

// ==========================================
// 1. STATE & DATA
// ==========================================
const fullName = ref(localStorage.getItem('full_name') || 'User')
const searchQuery = ref('')
const viewMode = ref<'grid' | 'list'>('list')

// Sesuaikan dengan Tahap 6 SRS (Metode PARA)
const tabs = [
  'Semua Dokumen',
  'KHS',
  'KRS',
  'Sertifikat',
  'Transkrip',
]
const activeTab = ref('Semua Dokumen')

// State kosong untuk diisi dari Backend
const documents = ref<any[]>([])

const labelFinalMap: Record<number, string> = {
  1: 'KHS',
  2: 'KRS',
  3: 'Sertifikat',
  4: 'Transkrip',
}
const tabMap: Record<string, number | null> = {
  'Semua Dokumen': null,
  'KHS': 1,
  'KRS': 2,
  'Sertifikat': 3,
  'Transkrip': 4,
}
const filteredDocuments = computed(() => {
  const labelId = tabMap[activeTab.value]

  let docs =
    labelId === null
      ? documents.value
      : documents.value.filter((doc) => doc.id_label_final === labelId)

  // SEARCH FIX
  if (searchQuery.value.trim()) {
    const q = searchQuery.value.toLowerCase()

    docs = docs.filter((doc) => {
      return (
        doc.name?.toLowerCase().includes(q) ||
        doc.type?.toLowerCase().includes(q) ||
        doc.label_final?.toLowerCase().includes(q)
      )
    })
  }

  return docs
})


const activeDropdown = ref<string | number | null>(null)
const toggleDropdown = (id: string | number) => {
  activeDropdown.value = activeDropdown.value === id ? null : id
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

    link.remove()
    window.URL.revokeObjectURL(url)
  } catch (error) {
    console.error('Gagal download:', error)
    alert('Gagal download file')
  }
}

const deleteDocument = async (id: string | number) => {
  if (!confirm('Yakin mau hapus file ini?')) return

  try {
    await api.delete(`/dokumen/${id}`)

    // hapus dari UI tanpa refresh
    documents.value = documents.value.filter(doc => doc.id !== id)
  } catch (error) {
    console.error('Gagal hapus:', error)
    alert('Gagal menghapus file')
  }
}
const viewDocument = async (id: string | number) => {
  try {
    const response = await api.get(`/download/${id}`, {
      responseType: 'blob',
    })

    const fileURL = window.URL.createObjectURL(
      new Blob([response.data], { type: 'application/pdf' })
    )

    window.open(fileURL, '_blank')
  } catch (error) {
    console.error(error)
    alert('Gagal membuka file')
  }
}

interface UserProfile {
  full_name: string
  email: string
}

const currentUser = ref<UserProfile>({
  full_name: 'User',
  email: '',
})

const fetchUserProfile = async () => {
  try {
    const response = await api.get('/users/me')

    const email = response.data.email || ''
    const namePart = email.split('@')[0]

    currentUser.value = {
      ...response.data,
      full_name: namePart.charAt(0).toUpperCase() + namePart.slice(1),
    }
  } catch (error) {
    console.error('Gagal ambil user:', error)
  }
}

const showEditModal = ref(false)

const editForm = ref({
  id: null as string | number | null,
  name: '',
  label_final: 1,
})

const openEditModal = (doc: any) => {
  editForm.value = {
    id: doc.id,
    name: doc.name,
    label_final: doc.id_label_final,
  }

  showEditModal.value = true
}

const updateDocument = async () => {
  try {
    const res = await api.put(`/dokumen/${editForm.value.id}`, {
      nama_file_asli: editForm.value.name,
      id_label_final: editForm.value.label_final,
    })

    // 🔥 NOTIF SUKSES
    alert(res.data?.message || 'Dokumen berhasil diperbarui')

    await fetchDocuments()
    showEditModal.value = false

  } catch (err: any) {
    console.error(err)

    // ❌ NOTIF ERROR
    alert(err?.response?.data?.detail || 'Gagal update dokumen')
  }
}

// ==========================================
// 2. LOGIKA PENARIKAN DATA (API)
// ==========================================
const fetchDocuments = async () => {
  try {
    const res = await api.get('/dokumen/')

    documents.value = res.data.map((doc: any) => {
      const ext = doc.nama_file_asli?.split('.').pop()?.toLowerCase() || ''

      let iconName = 'description'
      let iconColor =
        'bg-blue-50 dark:bg-blue-900/20 text-blue-600 dark:text-blue-400'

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
        type: ext.toUpperCase() || '-',
        date: doc.waktu_upload
          ? new Date(doc.waktu_upload).toLocaleDateString('en-GB')
          : '-',

        status:
          doc.status_klasifikasi === 'confirmed'
            ? 'Verified'
            : 'Pending Review',

        id_label_final: doc.id_label_final,
        label_final: labelFinalMap[doc.id_label_final] || '-',

        icon: iconName,
        iconColorClass: iconColor,
      }
    })
  } catch (err) {
    console.error(err)
  }
}

onMounted(() => {
  fetchUserProfile()
  fetchDocuments()
})

// Tarik data saat pertama kali halaman dimuat
onMounted(() => {
  fetchUserProfile()
  fetchDocuments()
})

// Tarik data ulang secara otomatis setiap kali Tab diklik
watch(activeTab, () => {
  fetchDocuments()
})

// ==========================================
// 3. LOGIKA NAVIGASI & FILTER LOKAL
// ==========================================
const displayedDocuments = computed(() => {
  let docs = documents.value
  if (searchQuery.value) {
    const q = searchQuery.value.toLowerCase()
    docs = docs.filter((d) =>
    d.name?.toLowerCase().includes(q) ||
    d.type?.toLowerCase().includes(q) ||
    d.label_final?.toLowerCase().includes(q)
    )
  }
  return docs
})

// Fungsi Bantuan untuk Visualisasi Icon & Status AI
const getFileIcon = (type: string) => {
  if (type === 'PDF')
    return { icon: 'description', color: 'text-blue-600 bg-blue-100 dark:bg-blue-900/30' }
  if (['XLSX', 'CSV'].includes(type))
    return { icon: 'table_chart', color: 'text-amber-600 bg-amber-100 dark:bg-amber-900/30' }
  if (['PNG', 'JPG', 'JPEG'].includes(type))
    return { icon: 'priority_high', color: 'text-red-600 bg-red-100 dark:bg-red-900/30' }
  if (['DOCX', 'DOC'].includes(type))
    return { icon: 'article', color: 'text-blue-600 bg-blue-100 dark:bg-blue-900/30' }
  return { icon: 'draft', color: 'text-slate-500 bg-slate-100 dark:bg-slate-800' }
}

const getAiStatusStyle = (status: string) => {
  if (status === 'Verified')
    return 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400'
  if (status === 'Processing')
    return 'bg-slate-200 text-slate-700 dark:bg-slate-700 dark:text-slate-300'
  if (status === 'Action Required')
    return 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400'
  return 'bg-slate-100 text-slate-600'
}

const getConfidenceColor = (confidence: number | null) => {
  if (confidence === null) return 'bg-slate-300 dark:bg-slate-600'
  if (confidence >= 80) return 'bg-blue-600 dark:bg-blue-400'
  if (confidence >= 50) return 'bg-amber-500'
  return 'bg-red-500'
}
</script>

<template>
  <div
    class="bg-background-light dark:bg-background-dark text-slate-900 dark:text-slate-100 font-body antialiased h-screen overflow-hidden flex"
  >
    <Sidebar />

    <main class="flex-1 flex flex-col h-screen overflow-hidden bg-slate-50 dark:bg-slate-950">
      <Header :full-name="currentUser.full_name" v-model="searchQuery" />

      <div class="flex-1 overflow-y-auto p-6 lg:p-10">
        <div class="max-w-6xl mx-auto w-full">
          <div class="flex items-end justify-between mb-8">
            <div>
              <h1
                class="text-3xl font-extrabold tracking-tight font-headline text-slate-900 dark:text-white mb-2"
              >
                My Academic Documents
              </h1>
              <p class="text-slate-500 dark:text-slate-400">
                <!-- Manage and curate your semester submissions and certifications. -->
              </p>
            </div>
          </div>

          <div
            class="inline-flex p-1.5 bg-slate-200/50 dark:bg-slate-800/50 rounded-full mb-8 overflow-x-auto max-w-full"
          >
            <button
              v-for="tab in tabs"
              :key="tab"
              @click="activeTab = tab"
              :class="[
                'px-6 py-2 rounded-full text-sm font-medium whitespace-nowrap transition-all duration-200',
                activeTab === tab
                  ? 'bg-white dark:bg-slate-700 shadow-sm text-slate-900 dark:text-white'
                  : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-200',
              ]"
            >
              {{ tab }}
            </button>
          </div>

          
          <div
            class="bg-white dark:bg-slate-900 rounded-3xl overflow-hidden shadow-sm border border-slate-100 dark:border-slate-800"
          >
            <div class="overflow-x-auto">
              <table class="w-full text-left text-sm">
                <thead
                  class="bg-slate-50 dark:bg-slate-800/50 border-b border-slate-200 dark:border-slate-800 text-slate-500 dark:text-slate-400"
                >
                  <tr>
                    <th class="px-6 py-4 font-medium">File</th>
                    <th class="px-6 py-4 font-medium">Type</th>
                    <th class="px-6 py-4 font-medium">Date</th>
                    <th class="px-6 py-4 font-medium">Status</th>
                    <th class="px-6 py-4 font-medium">Label</th>
                    <th class="px-6 py-4 font-medium text-right">Action</th>
                  </tr>
                </thead>

                <tbody class="divide-y divide-slate-100 dark:divide-slate-800">
                  <tr
                    v-for="doc in filteredDocuments"
                    :key="doc.id"
                    class="hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors"
                  >
                    <!-- FILE -->
                    <td class="px-6 py-4">
                      <div class="flex items-center gap-3">
                        <div :class="['p-2 rounded', doc.iconColorClass]">
                          <span class="material-symbols-outlined text-[20px]">
                            {{ doc.icon }}
                          </span>
                        </div>

                        <div>
                          <p class="font-medium text-slate-900 dark:text-white">
                            {{ doc.name }}
                          </p>
                        </div>
                      </div>
                    </td>

                    <!-- TYPE -->
                    <td class="px-6 py-4 text-slate-600 dark:text-slate-400">
                      {{ doc.type }}
                    </td>

                    <!-- DATE -->
                    <td class="px-6 py-4 text-slate-600 dark:text-slate-400">
                      {{ doc.date }}
                    </td>

                    <!-- STATUS -->
                    <td class="px-6 py-4">
                      <span
                        v-if="doc.status === 'Verified'"
                        class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-green-50 text-green-700 dark:bg-green-900/30 dark:text-green-400 border border-green-100 dark:border-green-800"
                      >
                        Verified
                      </span>

                      <span
                        v-else
                        class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-yellow-50 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-400 border border-yellow-100 dark:border-yellow-800"
                      >
                        Pending Review
                      </span>
                    </td>

                    <!-- LABEL -->
                    <td class="px-6 py-4">
                      <span
                        class="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300"
                      >
                        {{ doc.label_final }}
                      </span>
                    </td>

                    <!-- ACTION -->
                    <td class="px-6 py-4 text-right relative">
                    <button
                      @click="toggleDropdown(doc.id)"
                      class="p-2 text-slate-400 hover:text-blue-600 transition relative"
                    >
                      <span class="material-symbols-outlined">more_vert</span>
                    </button>

                    <!-- DROPDOWN -->
                    <div
                      v-if="activeDropdown === doc.id"
                      class="absolute right-4 mt-2 w-44 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg shadow-lg z-50"
                    >
                      <button
                        @click="downloadDocument(doc.id, doc.name)"
                        class="w-full text-left px-4 py-2 hover:bg-slate-100 dark:hover:bg-slate-800"
                      >
                        Download
                      </button>

                      <button
                        @click="openEditModal(doc)"
                        class="w-full text-left px-4 py-2 hover:bg-slate-100 dark:hover:bg-slate-800"
                      >
                        Edit
                      </button>

                      <button
                        @click.stop="viewDocument(doc.id)"
                        class="w-full text-left px-4 py-2 hover:bg-slate-100 dark:hover:bg-slate-800"
                      >
                        Detail
                      </button>
                      
                      <button
                        @click="deleteDocument(doc.id)"
                        class="w-full text-left px-4 py-2 text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20"
                      >
                        Hapus
                      </button>
                    </div>
                  </td>
                    <div
                      v-if="activeDropdown"
                      class="fixed inset-0 z-40"
                      @click="activeDropdown = null"
                    ></div>
                  </tr>
                </tbody>
              </table>
            </div>

            <div
              class="px-6 py-5 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between bg-slate-50/50 dark:bg-slate-900"
            >
              <span class="text-sm text-slate-500 dark:text-slate-400">
                Showing
                <span class="font-semibold text-slate-900 dark:text-white"
                  >1-{{ displayedDocuments.length }}</span
                >
                of <span class="font-semibold text-slate-900 dark:text-white">24</span> documents
              </span>

              <div class="flex gap-1">
                <button
                  class="w-10 h-10 flex items-center justify-center rounded-xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700 transition-colors text-slate-400"
                >
                  <span class="material-symbols-outlined">chevron_left</span>
                </button>
                <button
                  class="w-10 h-10 flex items-center justify-center rounded-xl bg-slate-900 dark:bg-white text-white dark:text-slate-900 font-bold"
                >
                  1
                </button>
                <button
                  class="w-10 h-10 flex items-center justify-center rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors text-slate-500 font-medium"
                >
                  2
                </button>
                <button
                  class="w-10 h-10 flex items-center justify-center rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors text-slate-500 font-medium"
                >
                  3
                </button>
                <button
                  class="w-10 h-10 flex items-center justify-center rounded-xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700 transition-colors text-slate-400"
                >
                  <span class="material-symbols-outlined">chevron_right</span>
                </button>
              </div>
            </div>
          </div>

          <div class="mt-12 text-center pb-8">
            <p class="text-xs text-slate-400 font-semibold tracking-widest uppercase">
              The Digital Curator System • Professional Academic Archive
            </p>
          </div>
        </div>
      </div>
    </main>
  </div>
  <div v-if="showEditModal" class="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
  <div class="bg-white dark:bg-slate-900 p-6 rounded-xl w-[400px] space-y-4">

    <h2 class="text-lg font-bold">Edit Metadata</h2>

    <!-- NAME -->
    <input
      v-model="editForm.name"
      class="w-full px-3 py-2 border rounded"
      placeholder="Nama file"
    />

    <!-- LABEL -->
    <select v-model="editForm.label_final" class="w-full px-3 py-2 border rounded">
      <option :value="1">KHS</option>
      <option :value="2">KRS</option>
      <option :value="3">Sertifikat</option>
      <option :value="4">Transkrip</option>
    </select>

    <!-- BUTTON -->
    <div class="flex justify-end gap-2">
      <button @click="showEditModal = false" class="px-3 py-2 border rounded">
        Cancel
      </button>

      <button @click="updateDocument" class="px-3 py-2 bg-blue-600 text-white rounded">
        Save
      </button>
    </div>

  </div>
</div>
</template>
