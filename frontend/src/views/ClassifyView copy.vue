<script setup lang="ts">
import { ref, reactive, computed, onMounted, watch, nextTick } from 'vue'
import api from '../api'
import Sidebar from '../components/Sidebar.vue'
import Header from '../components/Header.vue'

// ==========================================
// 1. STATE & DATA PENGGUNA
// ==========================================
const currentUser = reactive({
  full_name: localStorage.getItem('user_name') || 'User',
  email: localStorage.getItem('user_email') || 'user@example.com',
})

// ==========================================
// 2. STATE DIREKTORI & TAB (METODE PARA)
// ==========================================
const searchQuery = ref('')
const viewMode = ref<'grid' | 'list'>('list')
const tabs = [
  'Semua Dokumen',
  'Semester Aktif',
  'Target Kelulusan',
  'Pedoman Kampus',
  'Riwayat Semester Lalu',
]
const activeTab = ref('Semua Dokumen')
const documents = ref<any[]>([])

// Fungsi Penarikan Data Tabel Utama
const fetchDocuments = async () => {
  try {
    const tabMap: Record<string, string> = {
      'Semester Aktif': 'projects',
      'Target Kelulusan': 'areas',
      'Pedoman Kampus': 'resources',
      'Riwayat Semester Lalu': 'archives',
    }

    const tabParam = tabMap[activeTab.value] || ''
    const url = tabParam ? `/dokumen/?tab=${tabParam}` : '/dokumen/'

    const res = await api.get(url)

    documents.value = res.data.map((doc: any) => {
      const ext = doc.nama_file_asli.split('.').pop()?.toUpperCase() || 'FILE'
      const metadata = doc.metadata_ai || {}
      const kategoriNama = doc.kategori?.nama_kategori || 'Uncategorized'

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

// Lifecycle Hooks untuk Tabel
onMounted(() => {
  fetchDocuments()
})
watch(activeTab, () => {
  fetchDocuments()
})

// ==========================================
// 3. STATE UPLOAD & ANTRIAN FILE
// ==========================================
interface UploadedFile {
  id: string
  name: string
  size: string
  status: 'uploading' | 'ready' | 'error'
  progress: number
  type: string
  errorMsg?: string
}
const files = ref<UploadedFile[]>([])
const isInitialLoad = ref(true)
const uploadError = ref<string>('')
const fileInput = ref<HTMLInputElement | null>(null)

const formatSize = (bytes: number) => {
  if (bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

const uploadSingleFile = async (file: File, fileId: string) => {
  const formData = new FormData()
  formData.append('files', file)

  try {
    const response = await api.post('/upload/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (progressEvent) => {
        const percentCompleted = Math.round(
          (progressEvent.loaded * 100) / (progressEvent.total || 1),
        )
        const fileObj = files.value.find((f) => f.id === fileId)
        if (fileObj) fileObj.progress = percentCompleted
      },
    })

    // Gunakan optional chaining agar tidak error jika 'detail' kosong
    const realDbId = response.data?.detail?.[0]?.id_dokumen

    const fileObj = files.value.find((f) => f.id === fileId)
    if (fileObj && realDbId) {
      fileObj.id = realDbId
      fileObj.status = 'ready'
      fileObj.progress = 100

      selectFile(fileObj)
      fetchDocuments()
    }
  } catch (error: any) {
    const fileObj = files.value.find((f) => f.id === fileId)
    if (fileObj) {
      fileObj.status = 'error'
      // KUNCI FIX RE-UPLOAD: Simpan berkas asli di sini
      fileObj.rawFile = file
      fileObj.errorMsg = error.response?.data?.detail || 'Gagal mengunggah.'
      uploadError.value = String(fileObj.errorMsg)
    }
  }
}

const handleFileUpload = async (event: Event) => {
  const target = event.target as HTMLInputElement
  if (!target.files || target.files.length === 0) return

  uploadError.value = ''
  const selectedFiles = Array.from(target.files)
  const allowedExtensions = ['pdf', 'docx', 'jpg', 'jpeg', 'png']

  for (const file of selectedFiles) {
    const nameParts = file.name.split('.')
    const rawExt = nameParts.length > 1 ? nameParts.pop() : ''
    const ext = rawExt ? rawExt.toLowerCase() : ''

    if (!allowedExtensions.includes(ext)) {
      uploadError.value = `File ${file.name} ditolak. Format tidak sesuai.`
      continue
    }
    if (file.size > 5 * 1024 * 1024) {
      uploadError.value = `File ${file.name} terlalu besar (Maks 5 MB).`
      continue
    }

    const fileId = file.name + '-' + Date.now()
    files.value.push({
      id: fileId,
      name: file.name,
      size: formatSize(file.size),
      status: 'uploading',
      progress: 0,
      type: ext.toUpperCase() || 'FILE',
    })

    uploadSingleFile(file, fileId)
  }

  if (fileInput.value) fileInput.value.value = ''
}

const autoSelectTopFile = () => {
  if (files.value.length > 0 && !selectedFile.id) {
    const topFile = files.value[0]
    // Tambahkan pengecekan 'topFile' sebelum mengakses propertinya
    if (topFile && topFile.status === 'ready') {
      selectFile(topFile)
    }
  }
}

const fetchQueuedDocuments = async () => {
  try {
    // Memanggil API untuk mengambil dokumen yang statusnya masih 'Menunggu' atau 'Terklasifikasi'
    const res = await api.get('/dokumen/?status=pending')

    const serverFiles = res.data.map((doc: any) => ({
      id: doc.id,
      name: doc.nama_file_asli,
      size: formatSize(doc.ukuran_byte),
      status: 'ready',
      progress: 100,
      type: doc.nama_file_asli.split('.').pop()?.toUpperCase() || 'PDF',
    }))

    // Masukkan data dari server ke antrean UI
    files.value = serverFiles

    // Otomatis pilih dokumen teratas setelah data dari server masuk
    if (files.value.length > 0) {
      autoSelectTopFile()
    }
  } catch (error) {
    console.error('Gagal sinkronisasi antrean:', error)
  }
}

onMounted(() => {
  fetchDocuments() // Mengambil data tabel repository
  fetchQueuedDocuments() // Mengambil data antrean klasifikasi
})

// --- LIFECYCLE ---
onMounted(() => {
  fetchQueuedFromServers()
  // Jalankan polling kecil jika ingin daftar auto-update saat AI selesai
  setInterval(fetchQueuedFromServers, 10000)
})
watch(
  files,
  (newFiles) => {
    if (newFiles.length > 0 && !selectedFile.id) {
      autoSelectTopFile()
    }
  },
  { deep: true },
)

// ==========================================
// 4. LOGIKA SIDEBAR (METADATA & TAG)
// ==========================================
const selectedFile = reactive({
  id: '',
  originalName: 'Pilih dokumen di antrean',
  name: 'Pilih dokumen di antrean',
  classification: '-',
  confidence: 0,
  title: '',
  description: '',
  tags: [] as string[],
})

const allExistingTags = ref<string[]>([]) // State untuk semua tag dari DB
const filteredSuggestions = computed(() => {
  const query = newTag.value.toLowerCase().trim()
  if (!query) return []
  return allExistingTags.value.filter(
    (tag) => tag.includes(query) && !selectedFile.tags.includes(tag),
  )
})

// Fungsi untuk mengambil daftar semua tag dari DB
const fetchAllTags = async () => {
  try {
    const res = await api.get('/tags/') // Pastikan endpoint ini ada di main.py
    allExistingTags.value = res.data.map((t: any) => t.nama_tag)
  } catch (error) {
    console.error('Gagal mengambil daftar tag:', error)
  }
}

const addTag = (tagVal?: string) => {
  const tagToAdd = (tagVal || newTag.value).trim().toLowerCase()
  if (tagToAdd && !selectedFile.tags.includes(tagToAdd)) {
    selectedFile.tags.push(tagToAdd)
    newTag.value = ''
  }
}

// Panggil fetchAllTags saat halaman dimuat
onMounted(() => {
  fetchDocuments()
  fetchAllTags()
})

const fetchFileDetail = async (dokumenId: string) => {
  try {
    const res = await api.get(`/dokumen/${dokumenId}`)

    selectedFile.id = res.data.id
    selectedFile.originalName = res.data.nama_file_asli
    selectedFile.name = res.data.nama_file_asli
    selectedFile.title = res.data.nama_file_asli
    selectedFile.classification =
      res.data.kategori !== '-' ? res.data.kategori : res.data.status_klasifikasi
    selectedFile.confidence = Math.round((res.data.confidence_score || 0) * 100)
    selectedFile.tags = res.data.tags || []

    if (
      res.data.status_klasifikasi.includes('Processing') ||
      res.data.status_klasifikasi.includes('Queued')
    ) {
      setTimeout(() => fetchFileDetail(dokumenId), 2000)
    } else {
      // Jika AI sudah selesai memproses, perbarui tabel utama
      fetchDocuments()
    }
  } catch (error) {
    console.error('Gagal mengambil detail dokumen:', error)
  }
}

const selectFile = (file: UploadedFile | any) => {
  if (file.status === 'uploading' || file.status === 'error') return

  selectedFile.name = file.name
  selectedFile.originalName = file.name
  selectedFile.title = file.name
  selectedFile.classification = 'Mengambil data AI...'
  selectedFile.confidence = 0

  fetchFileDetail(file.id)
}

const newTag = ref<string>('')
// const addTag = () => {
//   const tagValue = newTag.value.trim().toLowerCase()
//   if (tagValue && !selectedFile.tags.includes(tagValue)) {
//     selectedFile.tags.push(tagValue)
//     newTag.value = ''
//   }
// }

const removeTag = (index: number) => {
  selectedFile.tags.splice(index, 1)
}

const isConfirming = ref<boolean>(false)
const confirmClassification = async () => {
  if (!selectedFile.id) return

  isConfirming.value = true
  try {
    await api.put(`/dokumen/${selectedFile.id}/konfirmasi`, {
      nama_file_asli: selectedFile.title,
      status_klasifikasi: 'Terkonfirmasi (Confirmed)',
      tags: selectedFile.tags,
    })

    // KUNCI: Hapus file dari antrean "Queued Files" setelah sukses konfirmasi
    removeFromFileList(selectedFile.id)

    fetchDocuments() // Refresh tabel utama Repository
    alert(`Sukses! Dokumen telah diarsipkan.`)
  } catch (error: any) {
    alert('Gagal melakukan commit ke server.')
  } finally {
    isConfirming.value = false
  }
}

// Tambahkan properti 'file' pada interface untuk menyimpan objek fisik file
interface UploadedFile {
  id: string
  name: string
  size: string
  status: 'uploading' | 'ready' | 'error'
  progress: number
  type: string
  errorMsg?: string
  rawFile?: File // Simpan objek file asli untuk reupload
}

// --- LOGIKA REUPLOAD ---
const retryUpload = (fileObj: UploadedFile) => {
  if (!fileObj.rawFile) return
  fileObj.status = 'uploading'
  fileObj.progress = 0
  fileObj.errorMsg = ''
  uploadSingleFile(fileObj.rawFile, fileObj.id)
}

// --- LOGIKA HAPUS DARI DAFTAR ---
const removeFromFileList = (id: string) => {
  const index = files.value.findIndex((f) => f.id === id)
  if (index !== -1) files.value.splice(index, 1)

  // Jika file yang dihapus sedang aktif di sidebar, reset sidebar
  if (selectedFile.id === id) {
    resetSidebar()
  }
}

const resetSidebar = () => {
  selectedFile.id = ''
  selectedFile.name = 'Pilih dokumen di antrean'
  selectedFile.classification = '-'
  selectedFile.tags = []
  selectedFile.title = ''
}

const fetchQueuedFromServers = async () => {
  try {
    const res = await api.get('/dokumen/?status=pending') // Sesuaikan endpoint backend Anda
    const serverFiles = res.data.map((doc: any) => ({
      id: doc.id,
      name: doc.nama_file_asli,
      size: formatSize(doc.ukuran_byte),
      status: 'ready',
      progress: 100,
      type: doc.nama_file_asli.split('.').pop()?.toUpperCase() || 'PDF',
    }))

    // Gabungkan dengan file lokal yang mungkin sedang di-upload
    files.value = [...serverFiles, ...files.value.filter((f) => f.status === 'uploading')]

    if (isInitialLoad.value) {
      await nextTick()
      autoSelectTopFile()
      isInitialLoad.value = false
    }
  } catch (error) {
    console.error('Gagal sinkronisasi antrean:', error)
  }
}

// ==========================================
// 5. COMPUTED & VISUAL HELPERS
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
    class="bg-background-light dark:bg-background-dark text-slate-900 dark:text-slate-100 font-display antialiased h-screen overflow-hidden flex"
  >
    <Sidebar />

    <main class="flex-1 flex overflow-hidden">
      <div class="flex-1 flex flex-col h-full overflow-y-auto p-6 lg:p-10 gap-8">
        <div class="flex flex-col gap-1">
          <h2 class="text-2xl font-bold">Upload Documents</h2>
          <p class="text-slate-500 dark:text-slate-400">
            Pilih file untuk klasifikasi otomatis menggunakan AI.
          </p>
        </div>

        <Transition name="fade">
          <div
            v-if="uploadError"
            class="flex items-center gap-2 rounded-lg bg-red-50 p-4 text-red-600 border border-red-200 dark:bg-red-900/20 dark:border-red-800"
          >
            <span class="material-symbols-outlined text-lg">error</span>
            <p class="text-sm font-medium">{{ uploadError }}</p>
          </div>
        </Transition>

        <div
          @click="fileInput?.click()"
          class="w-full bg-surface-light dark:bg-surface-dark border-2 border-dashed border-slate-300 dark:border-slate-600 rounded-xl hover:border-primary/50 hover:bg-slate-50 dark:hover:bg-slate-800 transition-all cursor-pointer group"
        >
          <input
            type="file"
            ref="fileInput"
            @change="handleFileUpload"
            class="hidden"
            multiple
            accept=".pdf,.docx,.jpg,.jpeg,.png"
          />

          <div class="flex flex-col items-center justify-center py-16 px-4">
            <div
              class="w-16 h-16 bg-primary/5 rounded-full flex items-center justify-center mb-4 group-hover:scale-110 transition-transform"
            >
              <span class="material-symbols-outlined text-primary text-4xl">cloud_upload</span>
            </div>
            <p class="text-lg font-semibold mb-2">Drag files here or Click to browse</p>
            <p class="text-sm text-slate-500 mb-6">PDF, DOCX, JPG, PNG up to 5MB per file.</p>
          </div>
        </div>

        <div class="flex flex-col gap-4">
          <h3 class="text-lg font-bold text-slate-900 dark:text-white">Queued Files</h3>

          <div class="flex flex-col gap-3">
            <div
              v-for="file in files"
              :key="file.id"
              @click="selectFile(file)"
              :class="[
                'bg-surface-light dark:bg-surface-dark rounded-xl p-4 border transition-all flex items-center justify-between gap-4 cursor-pointer hover:shadow-md group',
                file.status === 'ready'
                  ? selectedFile.id === file.id
                    ? 'border-primary ring-2 ring-primary/50 bg-primary/5'
                    : 'border-primary'
                  : file.status === 'error'
                    ? 'border-red-500 bg-red-50 dark:bg-red-900/10'
                    : 'border-slate-200 dark:border-slate-700',
              ]"
            >
              <div class="flex items-center gap-4 flex-1 min-w-0">
                <div
                  :class="[
                    'w-10 h-10 rounded-lg flex items-center justify-center shrink-0 shadow-sm',
                    file.status === 'error'
                      ? 'bg-red-100 text-red-600 dark:bg-red-900/30'
                      : 'bg-blue-50 text-blue-600 dark:bg-blue-900/20',
                  ]"
                >
                  <span class="material-symbols-outlined">
                    {{
                      file.status === 'error'
                        ? 'error'
                        : file.type === 'PDF'
                          ? 'picture_as_pdf'
                          : 'description'
                    }}
                  </span>
                </div>

                <div class="flex flex-col min-w-0">
                  <span class="text-sm font-semibold truncate text-slate-900 dark:text-white">{{
                    file.name
                  }}</span>
                  <span
                    v-if="file.status === 'error'"
                    class="text-xs text-red-500 font-medium truncate"
                    >{{ file.errorMsg }}</span
                  >
                  <span v-else class="text-xs text-slate-500"
                    >{{ file.size }} •
                    {{ file.status === 'ready' ? 'Ready' : 'Uploading...' }}</span
                  >
                </div>
              </div>

              <div class="flex items-center gap-4">
                <div
                  v-if="file.status === 'uploading'"
                  class="flex flex-col items-end gap-1 w-24 sm:w-32"
                >
                  <div
                    class="w-full bg-slate-100 dark:bg-slate-700 h-1.5 rounded-full overflow-hidden"
                  >
                    <div
                      class="bg-primary h-full transition-all duration-300 ease-out"
                      :style="{ width: file.progress + '%' }"
                    ></div>
                  </div>
                  <span class="text-[10px] font-bold text-primary">{{ file.progress }}%</span>
                </div>

                <template v-else-if="file.status === 'error'">
                  <button
                    @click.stop="retryUpload(file)"
                    class="p-1.5 text-primary hover:bg-primary/10 rounded-lg transition-colors"
                    title="Coba unggah lagi"
                  >
                    <span class="material-symbols-outlined text-[20px]">refresh</span>
                  </button>
                  <button
                    @click.stop="removeFromFileList(file.id)"
                    class="p-1.5 text-red-500 hover:bg-red-50 rounded-lg transition-colors"
                    title="Hapus dari antrean"
                  >
                    <span class="material-symbols-outlined text-[20px]">delete</span>
                  </button>
                </template>

                <div v-else-if="file.status === 'ready'" class="flex items-center gap-3">
                  <div
                    class="w-7 h-7 rounded-full bg-green-100 dark:bg-green-900/30 text-green-600 dark:text-green-400 flex items-center justify-center"
                  >
                    <span class="material-symbols-outlined text-sm font-bold">check</span>
                  </div>
                  <button
                    @click.stop="removeFromFileList(file.id)"
                    class="text-slate-400 hover:text-red-500 transition-colors opacity-0 group-hover:opacity-100"
                  >
                    <span class="material-symbols-outlined text-[20px]">close</span>
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <aside
        class="w-[400px] bg-surface-light dark:bg-surface-dark border-l border-slate-200 dark:border-slate-800 flex flex-col h-full shrink-0 shadow-xl"
      >
        <div class="p-6 border-b border-slate-200 dark:border-slate-800">
          <div
            class="flex items-center gap-2 text-slate-500 text-xs font-semibold uppercase tracking-wider mb-2"
          >
            <span class="material-symbols-outlined text-sm">auto_awesome</span> AI Analysis
          </div>
          <h3 class="text-xl font-bold truncate" :title="selectedFile.name">
            {{ selectedFile.name }}
          </h3>
          <p
            class="text-xs text-slate-500 mt-1 truncate"
            v-if="selectedFile.originalName !== 'Pilih dokumen di antrean'"
          >
            Original: {{ selectedFile.originalName }}
          </p>
        </div>

        <div class="flex-1 overflow-y-auto p-6 flex flex-col gap-8">
          <div class="flex flex-col gap-3">
            <label class="text-sm font-semibold flex items-center justify-between"
              >Classification</label
            >
            <div class="rounded-xl border border-green-500 bg-green-50/50 dark:bg-green-900/10 p-4">
              <div class="flex justify-between items-start mb-2">
                <input
                  v-model="selectedFile.classification"
                  type="text"
                  class="text-base font-bold text-green-700 dark:text-green-400 bg-transparent border-b border-green-300 dark:border-green-700 outline-none w-2/3"
                />
                <span class="bg-green-100 text-green-700 px-2 py-0.5 rounded-full text-xs font-bold"
                  >{{ selectedFile.confidence }}% Match</span
                >
              </div>
              <p class="text-xs text-slate-600 dark:text-slate-400">
                AI mendeteksi pola laporan keuangan kuartal.
              </p>
            </div>
          </div>

          <div class="flex flex-col gap-5">
            <div class="flex flex-col gap-2">
              <label class="text-sm font-medium">Document Title (Editable)</label>
              <input
                v-model="selectedFile.title"
                type="text"
                class="rounded-lg border-slate-300 dark:bg-slate-800 text-sm w-full focus:ring-primary focus:border-primary"
              />
            </div>

            <div class="flex flex-col gap-2 relative">
              <label class="text-sm font-medium">Tags</label>

              <div class="flex flex-wrap gap-2 mb-1">
                <span
                  v-for="(tag, index) in selectedFile.tags"
                  :key="index"
                  class="inline-flex items-center gap-1 bg-primary/10 text-primary px-2 py-1 rounded text-xs font-semibold"
                >
                  #{{ tag }}
                  <button @click="removeTag(index)" class="hover:text-red-500 flex items-center">
                    <span class="material-symbols-outlined text-[14px]">close</span>
                  </button>
                </span>
              </div>

              <div class="flex gap-2 relative">
                <div class="flex-1 relative">
                  <input
                    v-model="newTag"
                    @keyup.enter="addTag()"
                    type="text"
                    placeholder="Ketik tag baru atau pilih..."
                    class="text-xs rounded-lg border-slate-300 dark:bg-slate-800 w-full focus:ring-primary focus:border-primary"
                  />

                  <Transition name="fade">
                    <div
                      v-if="filteredSuggestions.length > 0"
                      class="absolute z-50 bottom-full mb-2 left-0 w-full bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-lg shadow-xl max-h-32 overflow-y-auto"
                    >
                      <button
                        v-for="suggestion in filteredSuggestions"
                        :key="suggestion"
                        @click="addTag(suggestion)"
                        class="w-full text-left px-3 py-2 text-xs hover:bg-slate-50 dark:hover:bg-slate-700 border-b border-slate-100 dark:border-slate-800 last:border-0"
                      >
                        #{{ suggestion }}
                      </button>
                    </div>
                  </Transition>
                </div>
                <button
                  @click="addTag()"
                  class="bg-slate-200 dark:bg-slate-700 px-3 py-1 rounded-lg text-xs font-bold hover:bg-primary hover:text-white transition-colors"
                >
                  Add
                </button>
              </div>
            </div>
          </div>
        </div>

        <div
          class="p-6 border-t border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/50"
        >
          <button
            @click="confirmClassification"
            :disabled="isConfirming"
            class="w-full py-3 bg-primary hover:bg-primary-hover text-white rounded-lg font-semibold flex items-center justify-center gap-2"
          >
            <span
              v-if="isConfirming"
              class="animate-spin border-2 border-white/30 border-t-white rounded-full w-4 h-4"
            ></span>
            <span v-else class="material-symbols-outlined text-[20px]">check</span>
            {{ isConfirming ? 'Archiving...' : 'Confirm AI Classification' }}
          </button>
        </div>
      </aside>
    </main>
  </div>
</template>
