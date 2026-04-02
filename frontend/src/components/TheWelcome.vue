<script setup lang="ts">
import { ref } from 'vue'

// State management menggunakan TypeScript
const isExpanded = ref<boolean>(true)
const showDetail = ref<boolean>(false)

const toggleSidebar = () => {
  isExpanded.value = !isExpanded.value
}

const toggleDetail = () => {
  showDetail.value = !showDetail.value
}
</script>

<template>
  <div
    class="flex h-screen overflow-hidden bg-[#f6f6f8] dark:bg-[#101622] font-display text-slate-900 dark:text-white antialiased"
  >
    <aside
      :class="[
        'bg-white dark:bg-[#111318] border-r border-slate-200 dark:border-slate-800 transition-all duration-300 ease-in-out flex flex-col shrink-0 z-20',
        isExpanded ? 'w-64' : 'w-20',
      ]"
    >
      <div class="flex items-center gap-3 p-4 border-b border-transparent">
        <div
          class="bg-blue-600 text-white flex items-center justify-center rounded-lg h-10 w-10 shrink-0 cursor-pointer"
          @click="toggleSidebar"
        >
          <span class="font-bold text-xl">A</span>
        </div>
        <div
          class="flex flex-col whitespace-nowrap overflow-hidden transition-all duration-300 ease-in-out"
          :class="isExpanded ? 'w-auto opacity-100' : 'w-0 opacity-0'"
        >
          <h1 class="text-sm font-bold leading-none">ArchiFlow</h1>
          <p class="text-slate-400 text-xs mt-1">Enterprise Archive</p>
        </div>
      </div>

      <nav class="flex flex-col gap-2 p-3 mt-2 flex-1 overflow-y-auto">
        <a
          href="#"
          class="flex items-center gap-3 px-3 py-2.5 rounded-lg text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
        >
          <span class="shrink-0">🏠</span>
          <span
            class="text-sm font-medium whitespace-nowrap transition-all duration-300"
            :class="isExpanded ? 'opacity-100' : 'opacity-0 hidden'"
            >Dashboard</span
          >
        </a>
        <a
          href="#"
          class="flex items-center gap-3 px-3 py-2.5 rounded-lg bg-blue-50 text-blue-600 dark:bg-blue-900/20 dark:text-blue-400 transition-colors"
        >
          <span class="shrink-0">📂</span>
          <span
            class="text-sm font-medium whitespace-nowrap transition-all duration-300"
            :class="isExpanded ? 'opacity-100' : 'opacity-0 hidden'"
            >Upload & Classify</span
          >
        </a>
      </nav>
    </aside>

    <div class="flex-1 flex flex-col min-w-0 relative">
      <header
        class="h-16 bg-white dark:bg-[#111318] border-b border-slate-200 dark:border-slate-800 flex items-center justify-between px-6 shrink-0 z-10"
      >
        <h2 class="font-semibold text-lg">Upload Documents</h2>
        <div class="flex items-center gap-4">
          <span class="text-sm">Admin User</span>
          <div class="w-8 h-8 rounded-full bg-slate-300"></div>
        </div>
      </header>

      <main class="flex-1 flex overflow-hidden relative bg-slate-50 dark:bg-slate-900">
        <section class="flex-1 overflow-y-auto p-6 md:p-10 transition-all duration-300">
          <div class="max-w-4xl mx-auto">
            <h3 class="text-xl font-bold mb-4">Queued Files</h3>

            <div
              @click="toggleDetail"
              class="bg-white dark:bg-[#1c222e] rounded-xl p-4 border border-slate-200 dark:border-slate-700 shadow-sm cursor-pointer hover:border-blue-500 transition-colors flex items-center justify-between"
            >
              <div class="flex items-center gap-4">
                <div
                  class="w-10 h-10 rounded-lg bg-red-100 text-red-600 flex justify-center items-center"
                >
                  📄
                </div>
                <div>
                  <p class="font-semibold text-sm">Financial_Report.pdf</p>
                  <p class="text-xs text-slate-500">Click to review AI suggestions</p>
                </div>
              </div>
              <button class="text-sm text-blue-600 font-medium">Review</button>
            </div>
          </div>
        </section>

        <Transition
          enter-active-class="transform transition ease-in-out duration-300 sm:duration-500"
          enter-from-class="translate-x-full"
          enter-to-class="translate-x-0"
          leave-active-class="transform transition ease-in-out duration-300 sm:duration-500"
          leave-from-class="translate-x-0"
          leave-to-class="translate-x-full"
        >
          <aside
            v-if="showDetail"
            class="absolute right-0 top-0 bottom-0 w-full sm:w-[400px] bg-white dark:bg-[#1c222e] border-l border-slate-200 dark:border-slate-800 shadow-2xl flex flex-col z-30"
          >
            <div
              class="p-6 border-b border-slate-200 dark:border-slate-800 flex justify-between items-start"
            >
              <div>
                <p class="text-xs font-semibold text-blue-600 uppercase tracking-wider mb-1">
                  ✨ AI Analysis
                </p>
                <h3 class="text-lg font-bold leading-tight">Financial_Report.pdf</h3>
              </div>
              <button
                @click="toggleDetail"
                class="p-1 rounded-md text-slate-400 hover:text-slate-900 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
              >
                ✖
              </button>
            </div>

            <div class="flex-1 overflow-y-auto p-6 flex flex-col gap-6">
              <div
                class="bg-green-50 dark:bg-green-900/20 p-4 rounded-xl border border-green-200 dark:border-green-900/50"
              >
                <h4 class="font-bold text-green-800 dark:text-green-400 text-sm mb-2">
                  Suggested: Financial Report (95%)
                </h4>
                <p class="text-xs text-green-700 dark:text-green-500">
                  AI detected balance sheets and profit loss statements.
                </p>
              </div>

              <div class="flex flex-col gap-2">
                <label class="text-sm font-medium">Document Title</label>
                <input
                  type="text"
                  value="Q3 2023 Financial Report"
                  class="rounded-lg border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
                />
              </div>
            </div>

            <div
              class="p-6 border-t border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/50 mt-auto"
            >
              <button
                class="w-full py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-semibold text-sm transition-colors"
              >
                Confirm Classification
              </button>
            </div>
          </aside>
        </Transition>
      </main>
    </div>
  </div>
</template>
