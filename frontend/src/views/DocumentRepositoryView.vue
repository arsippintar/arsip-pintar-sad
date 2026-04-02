<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import Sidebar from '../components/Sidebar.vue'
import Header from '../components/Header.vue'
import api from '../api' // Pastikan import axios interceptor

// ==========================================
// 1. STATE & DATA
// ==========================================
const searchQuery = ref('')
const viewMode = ref<'grid' | 'list'>('list')

// Sesuaikan dengan Tahap 6 SRS (Metode PARA)
const tabs = [
  'Semua Dokumen',
  'Semester Aktif',
  'Target Kelulusan',
  'Pedoman Kampus',
  'Riwayat Semester Lalu',
]
const activeTab = ref('Semua Dokumen')

// State kosong untuk diisi dari Backend
const documents = ref<any[]>([])

// ==========================================
// 2. LOGIKA PENARIKAN DATA (API)
// ==========================================
const fetchDocuments = async () => {
  try {
    // Memetakan nama Tab UI ke parameter backend sesuai main.py
    const tabMap: Record<string, string> = {
      'Semester Aktif': 'projects',
      'Target Kelulusan': 'areas',
      'Pedoman Kampus': 'resources',
      'Riwayat Semester Lalu': 'archives',
    }

    const tabParam = tabMap[activeTab.value] || ''
    const url = tabParam ? `/dokumen/?tab=${tabParam}` : '/dokumen/'

    const res = await api.get(url)

    // Memetakan respon FastAPI ke format yang dipahami UI
    documents.value = res.data.map((doc: any) => {
      // Ambil ekstensi dari nama file
      const ext = doc.nama_file_asli.split('.').pop()?.toUpperCase() || 'FILE'

      // Keamanan jika relasi belum ter-load sempurna
      const metadata = doc.metadata_ai || {}
      const kategoriNama = doc.kategori?.nama_kategori || 'Uncategorized'

      // Normalisasi status AI dari Backend ke UI Pill
      let aiStatusUI = 'Processing'
      const statusAsli = metadata.status_klasifikasi || ''
      if (statusAsli.includes('Terklasifikasi') || statusAsli.includes('Confirmed'))
        aiStatusUI = 'Verified'
      else if (statusAsli.includes('Tinjauan')) aiStatusUI = 'Action Required'
      else if (statusAsli.includes('Menunggu') || statusAsli.includes('Diproses'))
        aiStatusUI = 'Processing'
      else aiStatusUI = statusAsli || 'Processing'

      return {
        id: doc.id,
        name: doc.nama_file_asli,
        category: kategoriNama,
        type: ext,
        aiStatus: aiStatusUI,
        confidence: metadata.confidence_score ? Math.round(metadata.confidence_score * 100) : null,
        // Format tanggal (contoh: Oct 24, 2023)
        date: new Date(doc.waktu_upload).toLocaleDateString('en-US', {
          month: 'short',
          day: 'numeric',
          year: 'numeric',
        }),
      }
    })
  } catch (error) {
    console.error('Gagal mengambil data dokumen:', error)
  }
}

// Tarik data saat pertama kali halaman dimuat
onMounted(() => {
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
    docs = docs.filter(
      (d) => d.name.toLowerCase().includes(q) || d.category.toLowerCase().includes(q),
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
      <Header full-name="Repository" v-model="searchQuery" />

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
                Manage and curate your semester submissions and certifications.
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

          <div class="flex flex-wrap items-center gap-4 mb-10">
            <div class="relative">
              <select
                class="appearance-none bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-xl pl-4 pr-10 py-2.5 text-sm font-medium focus:ring-2 focus:ring-primary/20 outline-none cursor-pointer"
              >
                <option>Date Range: Last 30 Days</option>
                <option>Last 6 Months</option>
                <option>All Time</option>
              </select>
              <span
                class="material-symbols-outlined absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none text-slate-400 text-[20px]"
                >expand_more</span
              >
            </div>

            <div class="relative">
              <select
                class="appearance-none bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-xl pl-4 pr-10 py-2.5 text-sm font-medium focus:ring-2 focus:ring-primary/20 outline-none cursor-pointer"
              >
                <option>File Type: All Files</option>
                <option>PDF Documents</option>
                <option>Spreadsheets</option>
                <option>Presentations</option>
              </select>
              <span
                class="material-symbols-outlined absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none text-slate-400 text-[20px]"
                >filter_list</span
              >
            </div>

            <button
              class="text-blue-600 dark:text-blue-400 text-sm font-semibold hover:underline decoration-2 underline-offset-4 ml-2"
            >
              Reset Filters
            </button>

            <div class="ml-auto flex gap-2">
              <button
                @click="viewMode = 'grid'"
                :class="[
                  'p-2 rounded-lg transition-colors',
                  viewMode === 'grid'
                    ? 'bg-white dark:bg-slate-800 shadow-sm text-slate-900 dark:text-white border border-slate-200 dark:border-slate-700'
                    : 'text-slate-400 hover:bg-slate-200/50 dark:hover:bg-slate-800/50',
                ]"
              >
                <span class="material-symbols-outlined">grid_view</span>
              </button>
              <button
                @click="viewMode = 'list'"
                :class="[
                  'p-2 rounded-lg transition-colors',
                  viewMode === 'list'
                    ? 'bg-white dark:bg-slate-800 shadow-sm text-slate-900 dark:text-white border border-slate-200 dark:border-slate-700'
                    : 'text-slate-400 hover:bg-slate-200/50 dark:hover:bg-slate-800/50',
                ]"
              >
                <span class="material-symbols-outlined">list</span>
              </button>
            </div>
          </div>

          <div
            class="bg-white dark:bg-slate-900 rounded-3xl overflow-hidden shadow-sm border border-slate-100 dark:border-slate-800"
          >
            <div class="overflow-x-auto">
              <table class="w-full text-left border-collapse min-w-[800px]">
                <thead>
                  <tr
                    class="bg-slate-50 dark:bg-slate-800/50 border-b border-slate-100 dark:border-slate-800"
                  >
                    <th
                      class="px-6 py-4 text-xs font-bold text-slate-500 uppercase tracking-widest"
                    >
                      Type
                    </th>
                    <th
                      class="px-6 py-4 text-xs font-bold text-slate-500 uppercase tracking-widest"
                    >
                      Name
                    </th>
                    <th
                      class="px-6 py-4 text-xs font-bold text-slate-500 uppercase tracking-widest"
                    >
                      AI Status
                    </th>
                    <th
                      class="px-6 py-4 text-xs font-bold text-slate-500 uppercase tracking-widest"
                    >
                      Confidence
                    </th>
                    <th
                      class="px-6 py-4 text-xs font-bold text-slate-500 uppercase tracking-widest"
                    >
                      Modified
                    </th>
                    <th
                      class="px-6 py-4 text-xs font-bold text-slate-500 uppercase tracking-widest text-right"
                    >
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-slate-100 dark:divide-slate-800">
                  <tr
                    v-for="doc in displayedDocuments"
                    :key="doc.id"
                    class="hover:bg-slate-50 dark:hover:bg-slate-800/30 transition-colors group"
                  >
                    <td class="px-6 py-5">
                      <span
                        class="material-symbols-outlined p-2 rounded-lg"
                        :class="getFileIcon(doc.type).color"
                        style="font-variation-settings: 'FILL' 1"
                      >
                        {{ getFileIcon(doc.type).icon }}
                      </span>
                    </td>

                    <td class="px-6 py-5">
                      <div class="flex flex-col">
                        <span class="font-semibold text-slate-900 dark:text-white">{{
                          doc.name
                        }}</span>
                        <span class="text-xs text-slate-500 dark:text-slate-400 mt-0.5">{{
                          doc.category
                        }}</span>
                      </div>
                    </td>

                    <td class="px-6 py-5">
                      <span
                        class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-bold"
                        :class="getAiStatusStyle(doc.aiStatus)"
                      >
                        {{ doc.aiStatus }}
                      </span>
                    </td>

                    <td class="px-6 py-5">
                      <div class="flex items-center gap-2">
                        <div
                          class="w-2 h-2 rounded-full"
                          :class="getConfidenceColor(doc.confidence)"
                        ></div>
                        <span
                          class="text-sm font-medium text-slate-700 dark:text-slate-300"
                          :class="{
                            'text-red-600 dark:text-red-400': doc.confidence && doc.confidence < 50,
                          }"
                        >
                          {{ doc.confidence !== null ? doc.confidence + '%' : '--' }}
                        </span>
                      </div>
                    </td>

                    <td class="px-6 py-5 text-sm text-slate-500 dark:text-slate-400">
                      {{ doc.date }}
                    </td>

                    <td class="px-6 py-5 text-right">
                      <button
                        class="opacity-0 group-hover:opacity-100 transition-opacity p-2 text-slate-400 hover:text-blue-600 dark:hover:text-blue-400"
                      >
                        <span class="material-symbols-outlined">more_vert</span>
                      </button>
                    </td>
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
</template>
