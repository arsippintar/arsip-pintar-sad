<script setup lang="ts">
import { ref, reactive, computed, onMounted, watch, nextTick, onUnmounted } from 'vue'
import api from '../api'
import Sidebar from '../components/Sidebar.vue'
import Header from '../components/Header.vue'

// ==========================================
// 1. DEFINISI INTERFACE & STATE UTAMA
// ==========================================
interface UploadedFile {
  id: string
  name: string
  size: string
  status: 'uploading' | 'ready' | 'error'
  progress: number
  type: string
  errorMsg?: string
  rawFile?: File // KUNCI: Simpan berkas fisik untuk re-upload
  label?: string // ← TAMBAH
  namaFileSistem?: string // ← TAMBAH
}

const currentUser = reactive({
  full_name: localStorage.getItem('user_name') || 'User',
  email: localStorage.getItem('user_email') || 'user@example.com',
})

const documents = ref<any[]>([]) // Data untuk tabel repository
const files = ref<UploadedFile[]>([]) // Data untuk antrean klasifikasi
const isInitialLoad = ref(true)
const uploadError = ref<string>('')
const fileInput = ref<HTMLInputElement | null>(null)

const activeTab = ref('Semua Dokumen')
const tabs = [
  'Semua Dokumen',
  'Semester Aktif',
  'Target Kelulusan',
  'Pedoman Kampus',
  'Riwayat Semester Lalu',
]
const searchQuery = ref('')
const viewMode = ref<'grid' | 'list'>('list')
const isTableLoading = ref(false)
const isDragging = ref(false)
const isQueueError = ref(false)
const isQueueLoading = ref(false)
const queueErrorMessage = ref('')
let pollingInterval: any = null

// ==========================================
// 2. LOGIKA PENARIKAN DATA (API)
// ==========================================

// Fungsi penarikan data tabel utama (Repository)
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

    documents.value = res.data.map((doc: any) => ({
      id: doc.id,
      name: doc.nama_file_asli,
      category: doc.kategori?.nama_kategori || 'Uncategorized',
      type: doc.nama_file_asli.split('.').pop()?.toUpperCase() || 'FILE',
      aiStatus: doc.metadata_ai?.status_klasifikasi || 'Processing',
      confidence: doc.metadata_ai?.confidence_score
        ? Math.round(doc.metadata_ai.confidence_score * 100)
        : null,
      date: new Date(doc.waktu_upload).toLocaleDateString('en-US', {
        month: 'short',
        day: 'numeric',
        year: 'numeric',
      }),
    }))
  } catch (error) {
    console.error(error)
  }
}

// Fungsi penarikan antrean (Queued Files) dari server (Persistensi)
// PERBAIKAN 3: Pertahankan file Error dan filter ketat file yang sudah Confirm
// const fetchQueuedFromServers = async () => {
//   const token = localStorage.getItem('access_token');
//   if (!token) return;

//   try {
//     const res = await api.get('/dokumen/?status=pending')

//     // Saring data dari backend: Pastikan statusnya BENAR-BENAR bukan "Confirmed"
//     const pendingDocs = res.data.filter((doc: any) => {
//       const statusAI = doc.metadata_ai?.status_klasifikasi || "";
//       return !statusAI.includes("Confirmed") && !statusAI.includes("Terkonfirmasi");
//     });

//     const serverFiles = pendingDocs.map((doc: any) => ({
//       id: doc.id,
//       name: doc.nama_file_asli,
//       size: formatSize(doc.ukuran_byte),
//       status: 'ready' as const,
//       progress: 100,
//       type: doc.nama_file_asli.split('.').pop()?.toUpperCase() || 'PDF'
//     }))

//     // GABUNGKAN SECARA AMAN: Jangan hapus file yang sedang 'uploading' ATAU 'error'
//     const localActiveFiles = files.value.filter(f => f.status === 'uploading' || f.status === 'error')
//     files.value = [...serverFiles, ...localActiveFiles]

//     if (isInitialLoad.value && files.value.length > 0) {
//       await nextTick()
//       autoSelectTopFile()
//       isInitialLoad.value = false
//     }
//   } catch (error) {
//     console.error("Gagal sinkronisasi antrean:", error)
//   }
// }

// // --- PERBAIKAN: fetchQueuedFromServers ---
// const fetchQueuedFromServers = async () => {
//   const token = localStorage.getItem('access_token');
//   if (!token) return;

//   if (isInitialLoad.value) isQueueLoading.value = true
//   isQueueError.value = false

//   try {
//     const res = await api.get('/dokumen/?status=pending')

//     // 1. Saring HANYA yang belum Confirmed
//     const pendingDocs = res.data.filter((doc: any) => {
//       const statusAI = doc.metadata_ai?.status_klasifikasi || "";
//       // Pastikan HANYA menyembunyikan yang Confirmed/Terkonfirmasi
//       return !statusAI.includes("Confirmed") && !statusAI.includes("Terkonfirmasi");
//     });

//     // 2. Format data dari server
//     // 2. Format data dari server (Tambahkan tipe UploadedFile[])
//     const serverFiles: UploadedFile[] = pendingDocs.map((doc: any) => ({
//       id: doc.id,
//       name: doc.nama_file_asli,
//       size: formatSize(doc.ukuran_byte),
//       status: 'ready',
//       progress: 100,
//       type: doc.nama_file_asli.split('.').pop()?.toUpperCase() || 'PDF'
//     }));

//     // 3. Simpan file lokal yang sedang UPLOAD atau ERROR (Deklarasikan tipe 'f')
//     const localActiveFiles = files.value.filter((f: UploadedFile) => f.status === 'uploading' || f.status === 'error');

//     // 4. KUNCI PERBAIKAN: Gunakan Map dengan deklarasi tipe eksplisit <string, UploadedFile>
//     const fileMap = new Map<string, UploadedFile>();

//     // Masukkan file lokal dulu
//     localActiveFiles.forEach((f: UploadedFile) => fileMap.set(f.id, f));

//     // Masukkan file server dengan pengecekan yang aman untuk TypeScript
//     serverFiles.forEach((f: UploadedFile) => {
//       const existingFile = fileMap.get(f.id);
//       if (!existingFile || existingFile.status === 'ready') {
//          fileMap.set(f.id, f);
//       }
//     });

//     // 5. Kembalikan ke state array Vue
//     files.value = Array.from(fileMap.values());

//     if (isInitialLoad.value && files.value.length > 0) {
//       await nextTick()
//       autoSelectTopFile()
//       isInitialLoad.value = false
//     }
//   } catch (error) {
//     console.error("Gagal sinkronisasi antrean:", error)
//     isQueueError.value = true
//     queueErrorMessage.value = "Koneksi ke server terputus. Gagal memuat antrean."
//   } finally {
//     isQueueLoading.value = false
//   }
// }

// const fetchQueuedFromServers = async () => {
//   const token = localStorage.getItem('access_token');
//   if (!token) return;

//   if (isInitialLoad.value) isQueueLoading.value = true
//   isQueueError.value = false
//   const res = await api.get('/dokumen/?status=pending')
//   try {
//     // KUNCI PERBAIKAN: Hapus "?status=pending" agar backend merespons dengan benar
//     const res = await api.get('/dokumen/')

//     // 1. Saring HANYA yang belum Confirmed (Filter ini akan otomatis mengambil status "Terklasifikasi")
//     const pendingDocs = res.data.filter((doc: any) => {
//       const statusAI = doc.metadata_ai?.status_klasifikasi || "";
//       return !statusAI.includes("Confirmed") && !statusAI.includes("Terkonfirmasi");
//     });

//     // 2. Format data dari server
//     const serverFiles: UploadedFile[] = pendingDocs.map((doc: any) => ({
//       id: doc.id,
//       name: doc.nama_file_asli,
//       size: formatSize(doc.ukuran_byte),
//       status: 'ready',
//       progress: 100,
//       type: doc.nama_file_asli.split('.').pop()?.toUpperCase() || 'PDF'
//     }));

//     // 3. Simpan file lokal yang sedang UPLOAD atau ERROR
//     const localActiveFiles = files.value.filter((f: UploadedFile) => f.status === 'uploading' || f.status === 'error');

//     // 4. Gunakan Map untuk mencegah duplikasi
//     const fileMap = new Map<string, UploadedFile>();

//     localActiveFiles.forEach((f: UploadedFile) => fileMap.set(f.id, f));

//     serverFiles.forEach((f: UploadedFile) => {
//       const existingFile = fileMap.get(f.id);
//       if (!existingFile || existingFile.status === 'ready') {
//          fileMap.set(f.id, f);
//       }
//     });

//     // 5. Kembalikan ke state array Vue
//     files.value = Array.from(fileMap.values());

//     if (isInitialLoad.value && files.value.length > 0) {
//       await nextTick()
//       autoSelectTopFile()
//       isInitialLoad.value = false
//     }
//   } catch (error) {
//     console.error("Gagal sinkronisasi antrean:", error)
//     isQueueError.value = true
//     queueErrorMessage.value = "Koneksi ke server terputus. Gagal memuat antrean."
//   } finally {
//     isQueueLoading.value = false
//   }
// }

// const fetchQueuedFromServers = async () => {
//   const token = localStorage.getItem('access_token');
//   if (!token) return;

//   if (isInitialLoad.value) isQueueLoading.value = true;
//   isQueueError.value = false;

//   try {
//     // Gunakan endpoint utama. Biarkan Vue yang menyaring dengan ketat.
//     const res = await api.get('/dokumen/');

//     // 1. FILTER SANGAT KETAT: Hindari masalah huruf besar/kecil (Case Insensitive)
//     const pendingDocs = res.data.filter((doc: any) => {
//       const statusAI = (doc.metadata_ai?.status_klasifikasi || "").toLowerCase();

//       // Jika statusnya mengandung kata 'confirmed' atau 'terkonfirmasi', BUANG!
//       const isConfirmed = statusAI.includes("confirmed") || statusAI.includes("terkonfirmasi");

//       // Hanya loloskan dokumen yang BELUM dikonfirmasi
//       return !isConfirmed;
//     });

//     // 2. Format data dari server
//     const serverFiles: UploadedFile[] = pendingDocs.map((doc: any) => ({
//       id: doc.id,
//       name: doc.nama_file_asli,
//       size: formatSize(doc.ukuran_byte),
//       status: 'ready',
//       progress: 100,
//       type: doc.nama_file_asli.split('.').pop()?.toUpperCase() || 'PDF'
//     }));

//     // 3. Simpan file lokal yang sedang UPLOAD atau ERROR
//     const localActiveFiles = files.value.filter((f: UploadedFile) => f.status === 'uploading' || f.status === 'error');

//     // 4. Gunakan Map untuk mencegah duplikasi
//     const fileMap = new Map<string, UploadedFile>();

//     localActiveFiles.forEach((f: UploadedFile) => fileMap.set(f.id, f));

//     serverFiles.forEach((f: UploadedFile) => {
//       const existingFile = fileMap.get(f.id);
//       if (!existingFile || existingFile.status === 'ready') {
//          fileMap.set(f.id, f);
//       }
//     });

//     // 5. Kembalikan ke state array Vue
//     files.value = Array.from(fileMap.values());

//     if (isInitialLoad.value && files.value.length > 0) {
//       await nextTick();
//       autoSelectTopFile();
//       isInitialLoad.value = false;
//     }
//   } catch (error) {
//     console.error("Gagal sinkronisasi antrean:", error);
//     isQueueError.value = true;
//     queueErrorMessage.value = "Koneksi ke server terputus. Gagal memuat antrean.";
//   } finally {
//     isQueueLoading.value = false;
//   }
// }

// const fetchQueuedFromServers = async () => {
//   const token = localStorage.getItem('access_token');
//   if (!token) return;

//   if (isInitialLoad.value) isQueueLoading.value = true;
//   isQueueError.value = false;

//   try {
//     // 1. Tembak langsung ke Endpoint Antrean yang baru dibuat
//     const res = await api.get('/dokumen/antrean/');

//     // 2. Format data dari server
//     const serverFiles: UploadedFile[] = res.data.map((doc: any) => ({
//       id: doc.id,
//       name: doc.nama_file_asli,
//       size: formatSize(doc.ukuran_byte),
//       status: 'ready',
//       progress: 100,
//       type: doc.nama_file_asli.split('.').pop()?.toUpperCase() || 'PDF'
//     }));

//     // 3. Simpan file lokal yang sedang dalam proses (Upload/Error)
//     const localActiveFiles = files.value.filter((f: UploadedFile) =>
//         f.status === 'uploading' || f.status === 'error'
//     );

//     // 4. Gunakan Map untuk menggabungkan tanpa duplikasi
//     const fileMap = new Map<string, UploadedFile>();
//     localActiveFiles.forEach((f: UploadedFile) => fileMap.set(f.id, f));

//     serverFiles.forEach((f: UploadedFile) => {
//       // Jika file belum ada di map lokal, atau jika ada tapi statusnya ready (timpa dengan yang baru dari server)
//       if (!fileMap.has(f.id) || fileMap.get(f.id)?.status === 'ready') {
//          fileMap.set(f.id, f);
//       }
//     });

//     // 5. Update state antrean di UI
//     files.value = Array.from(fileMap.values());

//     if (isInitialLoad.value && files.value.length > 0) {
//       await nextTick();
//       autoSelectTopFile();
//       isInitialLoad.value = false;
//     }
//   } catch (error) {
//     console.error("Gagal sinkronisasi antrean:", error);
//     isQueueError.value = true;
//     queueErrorMessage.value = "Koneksi ke server terputus. Gagal memuat antrean.";
//   } finally {
//     isQueueLoading.value = false;
//   }
// }

// const fetchQueuedFromServers = async () => {
//   const token = localStorage.getItem('access_token');
//   if (!token) return;

//   if (isInitialLoad.value) isQueueLoading.value = true;
//   isQueueError.value = false;

//   try {
//     // 1. Tembak langsung ke Endpoint Antrean khusus yang kita buat di backend
//     const res = await api.get('/dokumen/antrean/');

//     // 2. Format data dari server
//     const serverFiles: UploadedFile[] = res.data.map((doc: any) => ({
//       id: doc.id,
//       name: doc.nama_file_asli,
//       size: formatSize(doc.ukuran_byte),
//       status: 'ready',
//       progress: 100,
//       type: doc.nama_file_asli.split('.').pop()?.toUpperCase() || 'PDF'
//     }));

//     // 3. Simpan file lokal yang sedang dalam proses (Upload/Error)
//     const localActiveFiles = files.value.filter((f: UploadedFile) =>
//         f.status === 'uploading' || f.status === 'error'
//     );

//     // 4. Gunakan Map untuk menggabungkan tanpa duplikasi
//     const fileMap = new Map<string, UploadedFile>();
//     localActiveFiles.forEach((f: UploadedFile) => fileMap.set(f.id, f));

//     serverFiles.forEach((f: UploadedFile) => {
//       // Jika file belum ada di map lokal, atau jika ada tapi statusnya ready (timpa dengan yang baru dari server)
//       if (!fileMap.has(f.id) || fileMap.get(f.id)?.status === 'ready') {
//          fileMap.set(f.id, f);
//       }
//     });

//     // 5. Update state antrean di UI
//     files.value = Array.from(fileMap.values());

//     if (isInitialLoad.value && files.value.length > 0) {
//       await nextTick();
//       autoSelectTopFile();
//       isInitialLoad.value = false;
//     }
//   } catch (error) {
//     console.error("Gagal sinkronisasi antrean:", error);
//     isQueueError.value = true;
//     queueErrorMessage.value = "Koneksi ke server terputus. Gagal memuat antrean.";
//   } finally {
//     isQueueLoading.value = false;
//   }
// }

// --- PERBAIKAN: Adaptasi Endpoint Sukses Anda dengan Pengaman Vue ---
// const fetchQueuedFromServers = async () => {
//   // const token = localStorage.getItem('access_token');
//   // if (!token) return;
//   console.log("Mencoba mengambil antrean dari: /dokumen/?status=pending");

//   if (isInitialLoad.value) isQueueLoading.value = true;
//   isQueueError.value = false;

//   try {
//     // 1. Panggil API persis seperti kode lama Anda yang sukses
//     const res = await api.get('/dokumen/?status=pending');

//     // 2. Format langsung data dari server (tanpa perlu filter JS rumit lagi)
//     const serverFiles: UploadedFile[] = res.data.map((doc: any) => ({
//       id: doc.id,
//       name: doc.nama_file_asli,
//       size: formatSize(doc.ukuran_byte),
//       status: 'ready',
//       progress: 100,
//       type: doc.nama_file_asli.split('.').pop()?.toUpperCase() || 'PDF'
//     }));

//     // 3. AMANKAN file lokal yang sedang UPLOAD atau ERROR agar tidak terhapus
//     const localActiveFiles = files.value.filter((f: UploadedFile) => f.status === 'uploading' || f.status === 'error');

//     // 4. Gabungkan dengan aman menggunakan Map
//     const fileMap = new Map<string, UploadedFile>();

//     // Simpan yang lokal dulu
//     localActiveFiles.forEach((f: UploadedFile) => fileMap.set(f.id, f));

//     // Masukkan dari server. Jika file dari server sudah ada di lokal dan statusnya 'ready', perbarui datanya.
//     serverFiles.forEach((f: UploadedFile) => {
//       const existingFile = fileMap.get(f.id);
//       if (!existingFile || existingFile.status === 'ready') {
//          fileMap.set(f.id, f);
//       }
//     });

//     // 5. Kembalikan ke UI Vue
//     files.value = Array.from(fileMap.values());

//     if (isInitialLoad.value && files.value.length > 0) {
//       await nextTick();
//       autoSelectTopFile();
//       isInitialLoad.value = false;
//     }
//   } catch (error) {
//     console.error("Gagal sinkronisasi antrean:", error);
//     isQueueError.value = true;
//     queueErrorMessage.value = "Koneksi ke server terputus. Gagal memuat antrean.";
//   } finally {
//     isQueueLoading.value = false;
//   }
// }

const fetchQueuedFromServers = async () => {
  console.log('Mencoba mengambil antrean dari: /dokumen/?status=pending')

  if (isInitialLoad.value) isQueueLoading.value = true
  isQueueError.value = false

  try {
    const res = await api.get('/dokumen/?status=pending')

    // --- KUNCI PERBAIKAN: GERBANG GANDA FRONTEND ---
    // Saring ulang data dari backend. Buang yang sudah "Confirmed" atau "Terkonfirmasi"
    const pendingDocs = res.data.filter((doc: any) => {
      const statusAI = (doc.metadata_ai?.status_klasifikasi || '').toLowerCase()
      return !statusAI.includes('confirmed') && !statusAI.includes('terkonfirmasi')
    })

    // 2. Format menggunakan data yang sudah disaring (pendingDocs), BUKAN res.data
    const serverFiles: UploadedFile[] = pendingDocs.map((doc: any) => ({
      id: doc.id,
      name: doc.nama_file_asli,
      size: formatSize(doc.ukuran_byte),
      status: 'ready',
      progress: 100,
      type: doc.nama_file_asli.split('.').pop()?.toUpperCase() || 'PDF',
      label: doc.hasil_klasifikasi || doc.status_klasifikasi || 'pending', namaFileSistem: doc.nama_file_sistem || null, // ← "Transkrip", "KRS", dll
      // label:
      //   doc.status_klasifikasi === 'classified' ? doc.hasil_klasifikasi : doc.status_klasifikasi,
      // namaFileSistem: doc.nama_file_sistem || null,
    }))

    // 3. AMANKAN file lokal yang sedang UPLOAD atau ERROR agar tidak terhapus
    const localActiveFiles = files.value.filter(
      (f: UploadedFile) => f.status === 'uploading' || f.status === 'error',
    )

    // 4. Gabungkan dengan aman menggunakan Map
    const fileMap = new Map<string, UploadedFile>()

    // Simpan yang lokal dulu
    localActiveFiles.forEach((f: UploadedFile) => fileMap.set(f.id, f))

    // Masukkan dari server
    serverFiles.forEach((f: UploadedFile) => {
      const existingFile = fileMap.get(f.id)
      if (!existingFile || existingFile.status === 'ready') {
        fileMap.set(f.id, f)
      }
    })

    // 5. Kembalikan ke UI Vue
    files.value = Array.from(fileMap.values())

    if (isInitialLoad.value && files.value.length > 0) {
      await nextTick()
      autoSelectTopFile()
      isInitialLoad.value = false
    }
  } catch (error) {
    console.error('Gagal sinkronisasi antrean:', error)
    isQueueError.value = true
    queueErrorMessage.value = 'Koneksi ke server terputus. Gagal memuat antrean.'
  } finally {
    isQueueLoading.value = false
  }
}

// ==========================================
// 3. LOGIKA SELEKSI & UPLOAD
// ==========================================

const autoSelectTopFile = () => {
  if (files.value.length > 0 && !selectedFile.id) {
    const topFile = files.value[0]
    // Pengecekan aman untuk menghilangkan error TypeScript 'undefined'
    if (topFile && topFile.status === 'ready') {
      selectFile(topFile)
    }
  }
}

// 1. FUNGSI PUSAT PEMROSESAN FILE (Untuk klik dan drag)
const processFiles = (selectedFiles: File[]) => {
  uploadError.value = ''
  const allowedExtensions = ['pdf', 'docx']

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

    // KUNCI PERBAIKAN: Gunakan UUID agar unggahan bersamaan memiliki ID unik
    const fileId = crypto.randomUUID()

    files.value.push({
      id: fileId,
      name: file.name,
      size: formatSize(file.size),
      status: 'uploading',
      progress: 0,
      type: ext.toUpperCase() || 'FILE',
      rawFile: file, // KUNCI: Simpan berkas fisik di sini agar Retry bisa berfungsi
    })

    uploadSingleFile(file, fileId)
  }
}

// 2. HANDLER DRAG AND DROP
const handleFileDrop = (event: DragEvent) => {
  isDragging.value = false
  if (!event.dataTransfer || event.dataTransfer.files.length === 0) return

  // Lempar data ke pemroses pusat
  processFiles(Array.from(event.dataTransfer.files))
}

// 3. HANDLER KLIK UPLOAD (Input Type File)
const handleFileUpload = async (event: Event) => {
  const target = event.target as HTMLInputElement
  if (!target.files || target.files.length === 0) return

  // Lempar data ke pemroses pusat
  processFiles(Array.from(target.files))

  if (fileInput.value) fileInput.value.value = '' // Reset input
}

// const uploadSingleFile = async (file: File, fileId: string) => {
//   const formData = new FormData()
//   formData.append('files', file)
//   try {
//     const response = await api.post('/upload/', formData, {
//       headers: { 'Content-Type': 'multipart/form-data' },
//       onUploadProgress: (p) => {
//         const fileObj = files.value.find(f => f.id === fileId)
//         if (fileObj) fileObj.progress = Math.round((p.loaded * 100) / (p.total || 1))
//       }
//     })
//     const realId = response.data?.detail?.[0]?.id_dokumen
//     const fileObj = files.value.find(f => f.id === fileId)
//     if (fileObj && realId) {
//       fileObj.id = realId; fileObj.status = 'ready'; fileObj.progress = 100
//       selectFile(fileObj)
//       fetchDocuments()
//     }
//   } catch (error: any) {
//     const fileObj = files.value.find(f => f.id === fileId)
//     if (fileObj) {
//       fileObj.status = 'error';
//       fileObj.rawFile = file; // Pastikan tersimpan jika gagal di tengah jalan
//       fileObj.errorMsg = error.response?.data?.detail || 'Gagal mengunggah.'
//     }
//   }
// }

// const retryUpload = (fileObj: UploadedFile) => {
//   if (!fileObj.rawFile) return
//   fileObj.status = 'uploading'; fileObj.progress = 0; fileObj.errorMsg = ''
//   uploadSingleFile(fileObj.rawFile, fileObj.id)
// }

// --- PERBAIKAN: uploadSingleFile ---
// --- PERBAIKAN: uploadSingleFile (Tanpa Error TypeScript) ---
const uploadSingleFile = async (file: File, fileId: string) => {
  const formData = new FormData()
  formData.append('files', file)

  try {
    const response = await api.post('/upload/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (p) => {
        const fileObj = files.value.find((f) => f.id === fileId)
        if (fileObj) fileObj.progress = Math.round((p.loaded * 100) / (p.total || 1))
      },
    })

    // Ambil ID asli dari database
    const realId = response.data?.detail?.[0]?.id_dokumen

    // Gunakan .find() yang lebih aman untuk TypeScript
    const fileObj = files.value.find((f) => f.id === fileId)

    if (fileObj && realId) {
      // Perbarui objek (Reaktif Vue akan otomatis merender ulang)
      fileObj.id = realId
      fileObj.status = 'ready'
      fileObj.progress = 100
      fileObj.errorMsg = ''

      // Pilih otomatis jika ini dokumen pertama yang sukses
      if (!selectedFile.id) {
        selectFile(fileObj)
      }

      fetchDocuments() // Refresh tabel bawah
    }
  } catch (error: any) {
    // Jika Gagal, tandai sebagai error dengan aman
    const fileObj = files.value.find((f) => f.id === fileId)
    if (fileObj) {
      fileObj.status = 'error'
      fileObj.rawFile = file
      fileObj.errorMsg = error.response?.data?.detail || 'Gagal mengunggah.'
    }
  }
}

// --- PERBAIKAN: retryUpload ---
const retryUpload = (fileObj: UploadedFile) => {
  if (!fileObj.rawFile) return

  // Ubah status UI kembali ke uploading
  fileObj.status = 'uploading'
  fileObj.progress = 0
  fileObj.errorMsg = ''

  // Kirim ulang menggunakan fileId yang melekat pada objek tersebut
  uploadSingleFile(fileObj.rawFile, fileObj.id)
}

// ==========================================
// 4. LOGIKA SIDEBAR (METADATA & TAG)
// ==========================================
const selectedFile = reactive({
  id: '',
  originalName: 'Belum ada file', // Default diperbarui
  name: 'Pilih dokumen di antrean',
  classification: '-',
  confidence: 0,
  title: '',
  classificationDescription: '', // TAMBAHAN: Untuk menampung minio_object_name
  tags: [] as string[],
})

const fetchFileDetail = async (id: string) => {
  try {
    const res = await api.get(`/dokumen/${id}`)
    selectedFile.id = res.data.id
    selectedFile.originalName = res.data.nama_file_asli
    selectedFile.name = res.data.nama_file_sistem || res.data.nama_file_asli
    selectedFile.title = res.data.nama_file_sistem || res.data.nama_file_asli

    // AMANKAN UNDEFINED: Gunakan fallback jika backend belum mengirim minio_object_name
    const minioName = res.data.minio_object_name || res.data.nama_file_sistem || res.data.id
    selectedFile.classificationDescription = `MinIO Object: ${minioName}`

    selectedFile.tags = res.data.tags || []
    selectedFile.classification =
      res.data.kategori !== '-' ? res.data.kategori : res.data.status_klasifikasi
    selectedFile.confidence = Math.round((res.data.confidence_score || 0) * 100)

    if (
      res.data.status_klasifikasi.includes('Processing') ||
      res.data.status_klasifikasi.includes('Queued')
    ) {
      setTimeout(() => fetchFileDetail(id), 2000)
    } else {
      fetchDocuments()
    }
  } catch (e) {
    console.error(e)
  }
}

const selectFile = (file: any) => {
  if (file.status === 'uploading' || file.status === 'error') return
  selectedFile.id = file.id
  selectedFile.name = file.name
  fetchFileDetail(file.id)
}

// Logika Tags
const newTag = ref('')
const allExistingTags = ref<string[]>([])
const addTag = (val?: string) => {
  const t = (val || newTag.value).trim().toLowerCase()
  if (t && !selectedFile.tags.includes(t)) {
    selectedFile.tags.push(t)
    newTag.value = ''
  }
}
const fetchAllTags = async () => {
  const res = await api.get('/tags/')
  allExistingTags.value = res.data.map((t: any) => t.nama_tag)
}

const isConfirming = ref(false)

const toast = reactive({
  show: false,
  message: '',
  type: 'success', // 'success' atau 'error'
})

const showToast = (message: string, type: 'success' | 'error' = 'success') => {
  toast.message = message
  toast.type = type
  toast.show = true
  setTimeout(() => {
    toast.show = false
  }, 3000) // Hilang otomatis dalam 3 detik
}
const removeTag = (index: number) => {
  selectedFile.tags.splice(index, 1)
}
const filteredSuggestions = computed(() => {
  const query = newTag.value.toLowerCase().trim()
  if (!query) return []
  return allExistingTags.value.filter(
    (tag) => tag.includes(query) && !selectedFile.tags.includes(tag),
  )
})

const removeFromFileList = (id: string) => {
  const index = files.value.findIndex((f) => f.id === id)
  if (index !== -1) files.value.splice(index, 1)

  // Jika file yang dihapus sedang aktif di sidebar, reset sidebar
  if (selectedFile.id === id) {
    resetSidebar()
  }
}

const confirmClassification = async () => {
  if (!selectedFile.id) return

  isConfirming.value = true
  try {
    await api.put(`/dokumen/${selectedFile.id}/konfirmasi`, {
      // KEMBALIKAN KE nama_file_asli AGAR COCOK DENGAN PYDANTIC BACKEND ANDA
      nama_file_asli: selectedFile.title,
      status_klasifikasi: 'Terkonfirmasi (Confirmed)',
      tags: selectedFile.tags,
    })

    removeFromFileList(selectedFile.id)
    fetchDocuments()

    // GANTI ALERT DENGAN TOAST CUSTOM
    showToast(`Sukses! Dokumen telah diarsipkan.`, 'success')
  } catch (error: any) {
    showToast('Gagal mengonfirmasi dokumen. Cek koneksi server.', 'error')
  } finally {
    isConfirming.value = false
  }
}

const resetSidebar = () => {
  selectedFile.id = ''
  selectedFile.name = 'Pilih dokumen'
  selectedFile.tags = []
  selectedFile.classification = '-'
}

// ==========================================
// 5. HELPERS & LIFECYCLE
// ==========================================
const formatSize = (bytes: number) => {
  if (bytes === 0) return '0 B'
  const i = Math.floor(Math.log(bytes) / Math.log(1024))
  return (bytes / Math.pow(1024, i)).toFixed(2) + ' ' + ['B', 'KB', 'MB', 'GB'][i]
}

// onMounted(() => {
//   fetchDocuments()
//   fetchQueuedFromServers()
//   fetchAllTags()
//   setInterval(fetchQueuedFromServers, 15000) // Polling antrean setiap 15 detik
// })
onMounted(() => {
  fetchDocuments() // Tabel repository
  fetchQueuedFromServers() // Antrean klasifikasi
  fetchAllTags() // Daftar tag

  // Polling setiap 10 detik sesuai preferensi Anda
  pollingInterval = setInterval(fetchQueuedFromServers, 10000)
})

onUnmounted(() => {
  if (pollingInterval) clearInterval(pollingInterval)
})

// watch(activeTab, () => fetchDocuments())
// watch(files, () => autoSelectTopFile(), { deep: true })
watch(activeTab, () => fetchDocuments())
watch(
  files,
  (newFiles) => {
    if (newFiles.length > 0 && !selectedFile.id) {
      autoSelectTopFile()
    }
  },
  { deep: true },
)

const displayedDocuments = computed(() => {
  if (!searchQuery.value) return documents.value
  return documents.value.filter((d) =>
    d.name.toLowerCase().includes(searchQuery.value.toLowerCase()),
  )
})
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
          @dragover.prevent="isDragging = true"
          @dragenter.prevent="isDragging = true"
          @dragleave.prevent="isDragging = false"
          @drop.prevent="handleFileDrop"
          :class="[
            'w-full border-2 border-dashed rounded-xl transition-all cursor-pointer group',
            isDragging
              ? 'border-primary bg-primary/5 ring-4 ring-primary/10'
              : 'border-slate-300 dark:border-slate-600 bg-surface-light dark:bg-surface-dark hover:border-primary/50 hover:bg-slate-50 dark:hover:bg-slate-800',
          ]"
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
              <span class="material-symbols-outlined text-primary text-4xl">
                {{ isDragging ? 'download_for_offline' : 'cloud_upload' }}
              </span>
            </div>
            <p class="text-lg font-semibold mb-2">
              {{ isDragging ? 'Lepaskan file di sini' : 'Drag files here or Click to browse' }}
            </p>
            <p class="text-sm text-slate-500 mb-6">PDF, DOCX, JPG, PNG up to 5MB per file.</p>
          </div>
        </div>

        <div class="flex flex-col gap-4">
          <h3 class="text-lg font-bold text-slate-900 dark:text-white">Queued Files</h3>

          <div class="mb-2">
            <div
              v-if="isQueueLoading"
              class="flex items-center gap-2 text-sm text-blue-600 bg-blue-50 dark:bg-blue-900/20 dark:text-blue-400 p-3 rounded-lg border border-blue-100 dark:border-blue-800"
            >
              <span class="material-symbols-outlined animate-spin text-[18px]">sync</span>
              <span>Sedang mencari dokumen yang belum dikonfirmasi...</span>
            </div>

            <div
              v-else-if="isQueueError"
              class="flex items-center justify-between gap-2 text-sm text-red-600 bg-red-50 dark:bg-red-900/20 dark:text-red-400 p-3 rounded-lg border border-red-200 dark:border-red-800"
            >
              <div class="flex items-center gap-2">
                <span class="material-symbols-outlined text-[18px]">cloud_off</span>
                <span>{{ queueErrorMessage }}</span>
              </div>
              <button @click="fetchQueuedFromServers" class="text-xs font-bold hover:underline">
                Coba Lagi
              </button>
            </div>

            <div
              v-else-if="files.length === 0"
              class="flex flex-col items-center justify-center py-8 px-4 text-center border-2 border-dashed border-slate-200 dark:border-slate-800 rounded-xl bg-slate-50 dark:bg-surface-dark/50"
            >
              <span
                class="material-symbols-outlined text-slate-300 dark:text-slate-600 text-5xl mb-3"
                >inventory_2</span
              >
              <p class="text-slate-600 dark:text-slate-400 font-medium">Antrean Kosong</p>
              <p class="text-xs text-slate-500 mt-1">
                Semua dokumen telah berhasil diklasifikasi dan diarsipkan.
              </p>
            </div>

            <div v-else class="flex items-center justify-between">
              <p class="text-sm text-slate-500 dark:text-slate-400 flex items-center gap-1.5">
                <span class="w-2 h-2 rounded-full bg-amber-500 animate-pulse"></span>
                Menunggu konfirmasi:
                <span class="font-bold text-slate-700 dark:text-slate-300"
                  >{{ files.length }} dokumen</span
                >
              </p>
              <button
                @click="fetchQueuedFromServers"
                class="text-slate-400 hover:text-primary transition-colors"
                title="Segarkan Antrean"
              >
                <span class="material-symbols-outlined text-[18px]">refresh</span>
              </button>
            </div>
          </div>

          <div v-if="files.length > 0" class="flex flex-col gap-3">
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
                  <span class="text-sm font-semibold truncate text-slate-900 dark:text-white"
                    >{{ file.name }}
                  </span>
                  <div class="flex items-center gap-2 mt-0.5">
                    <span
                      v-if="file.label && file.status === 'ready'"
                      class="inline-flex items-center gap-1 text-[10px] font-bold px-2 py-0.5 rounded-full"
                      :class="
                        file.label === 'classified'
                          ? 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400'
                          : file.label === 'needs_review'
                            ? 'bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-400'
                            : 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400'
                      "
                    >
                      <span class="material-symbols-outlined text-[10px]">auto_awesome</span>
                      {{ file.label }}
                    </span>

                    <!-- Nama file sistem (hasil rename) -->
                    <span
                      v-if="file.namaFileSistem && file.status === 'ready'"
                      class="text-[10px] text-slate-400 font-mono truncate"
                    >
                      → {{ file.namaFileSistem }}
                    </span>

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
            class="text-[11px] text-slate-500 mt-1 flex items-center gap-1 truncate"
            v-if="selectedFile.id"
          >
            <span class="material-symbols-outlined text-[14px]">upload_file</span>
            Source File: <span class="font-mono">{{ selectedFile.originalName }}</span>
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
                {{ selectedFile.classificationDescription }}
              </p>
            </div>
          </div>

          <div class="flex flex-col gap-5 mt-2">
            <div class="flex flex-col gap-2">
              <label class="text-sm font-semibold text-slate-700 dark:text-slate-300"
                >Document Title (Editable)</label
              >
              <input
                v-model="selectedFile.title"
                type="text"
                class="bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-600 shadow-sm px-3 py-2.5 rounded-lg text-sm w-full font-medium focus:ring-2 focus:ring-primary focus:border-primary outline-none transition-all"
              />
            </div>

            <div class="flex flex-col gap-2 relative">
              <label class="text-sm font-semibold text-slate-700 dark:text-slate-300">Tags</label>

              <div class="flex flex-wrap gap-2 mb-1">
                <span
                  v-for="(tag, index) in selectedFile.tags"
                  :key="index"
                  class="inline-flex items-center gap-1 bg-primary/10 text-primary px-2.5 py-1 rounded-md text-xs font-bold"
                >
                  #{{ tag }}
                  <button
                    @click="removeTag(index)"
                    class="hover:text-red-500 flex items-center ml-1"
                  >
                    <span class="material-symbols-outlined text-[14px]">close</span>
                  </button>
                </span>
              </div>

              <div class="flex gap-2 relative mt-1">
                <div class="flex-1 relative">
                  <input
                    v-model="newTag"
                    @keyup.enter="addTag()"
                    type="text"
                    placeholder="Ketik tag baru..."
                    class="bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-600 shadow-sm px-3 py-2 rounded-lg text-sm w-full focus:ring-2 focus:ring-primary focus:border-primary outline-none transition-all"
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
                  class="bg-slate-800 text-white dark:bg-slate-700 px-4 py-2 rounded-lg text-xs font-bold hover:bg-primary transition-colors shadow-sm"
                >
                  Add
                </button>
              </div>
            </div>
          </div>
        </div>

        <!-- <div class="p-6 border-t border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/50">
          <button @click="confirmClassification" :disabled="isConfirming"
                  class="w-full py-3 bg-primary hover:bg-primary-hover text-white rounded-lg font-semibold flex items-center justify-center gap-2">
            <span v-if="isConfirming" class="animate-spin border-2 border-white/30 border-t-white rounded-full w-4 h-4"></span>
            <span v-else class="material-symbols-outlined text-[20px]">check</span>
            {{ isConfirming ? 'Archiving...' : 'Confirm AI Classification' }}
          </button>
        </div> -->
        <div
          class="p-6 border-t border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/50"
        >
          <div class="relative w-full">
            <Transition
              enter-active-class="transition duration-300 ease-out"
              enter-from-class="transform translate-y-4 opacity-0"
              enter-to-class="transform translate-y-0 opacity-100"
              leave-active-class="transition duration-200 ease-in"
              leave-from-class="transform translate-y-0 opacity-100"
              leave-to-class="transform translate-y-4 opacity-0"
            >
              <div
                v-if="toast.show"
                class="absolute bottom-full mb-3 left-0 right-0 z-50 flex items-center gap-3 px-4 py-3 rounded-xl shadow-lg border"
                :class="
                  toast.type === 'success'
                    ? 'bg-green-50 border-green-200 text-green-800 dark:bg-green-900/90 dark:border-green-800 dark:text-green-100'
                    : 'bg-red-50 border-red-200 text-red-800 dark:bg-red-900/90 dark:border-red-800 dark:text-red-100'
                "
              >
                <span class="material-symbols-outlined text-xl">
                  {{ toast.type === 'success' ? 'check_circle' : 'error' }}
                </span>
                <p class="font-semibold text-xs flex-1">{{ toast.message }}</p>
                <button
                  @click="toast.show = false"
                  class="opacity-70 hover:opacity-100 transition-opacity flex items-center"
                >
                  <span class="material-symbols-outlined text-[18px]">close</span>
                </button>
              </div>
            </Transition>

            <button
              @click="confirmClassification"
              :disabled="isConfirming"
              class="w-full py-3 bg-primary hover:bg-primary-hover text-white rounded-lg font-semibold flex items-center justify-center gap-2 relative z-10 shadow-sm"
            >
              <span
                v-if="isConfirming"
                class="animate-spin border-2 border-white/30 border-t-white rounded-full w-4 h-4"
              ></span>
              <span v-else class="material-symbols-outlined text-[20px]">check</span>
              {{ isConfirming ? 'Archiving...' : 'Confirm AI Classification' }}
            </button>
          </div>
        </div>
      </aside>
    </main>
  </div>
  <!-- <Transition 
      enter-active-class="transition duration-300 ease-out"
      enter-from-class="transform translate-y-10 opacity-0"
      enter-to-class="transform translate-y-0 opacity-100"
      leave-active-class="transition duration-200 ease-in"
      leave-from-class="transform translate-y-0 opacity-100"
      leave-to-class="transform translate-y-10 opacity-0"
    >
      <div v-if="toast.show" 
           class="fixed bottom-8 right-8 z-50 flex items-center gap-3 px-5 py-4 rounded-xl shadow-2xl border"
           :class="toast.type === 'success' ? 'bg-green-50 border-green-200 text-green-800 dark:bg-green-900/90 dark:border-green-800 dark:text-green-100' : 'bg-red-50 border-red-200 text-red-800 dark:bg-red-900/90 dark:border-red-800 dark:text-red-100'"
      >
        <span class="material-symbols-outlined text-2xl">
          {{ toast.type === 'success' ? 'check_circle' : 'error' }}
        </span>
        <p class="font-semibold text-sm">{{ toast.message }}</p>
        <button @click="toast.show = false" class="ml-4 opacity-70 hover:opacity-100 transition-opacity">
          <span class="material-symbols-outlined text-[20px]">close</span>
        </button>
      </div>
    </Transition> -->
</template>
