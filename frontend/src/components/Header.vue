<script setup lang="ts">
const props = defineProps<{
  fullName: string
  modelValue: string // Untuk v-model searchQuery
}>()

const emit = defineEmits(['update:modelValue'])
</script>

<template>
  <header
    class="bg-white dark:bg-slate-900 border-b border-slate-200 dark:border-slate-800 px-8 py-5 flex flex-col md:flex-row md:items-center justify-between gap-4 sticky top-0 z-10"
  >
    <div>
      <h2 class="text-slate-900 dark:text-white text-xl font-bold">
        Welcome back, {{ fullName.split(' ')[0] }}.
      </h2>
      <p class="text-slate-500 dark:text-slate-400 text-sm mt-1">
        Manage your enterprise archives efficiently.
      </p>
    </div>
    <div class="flex items-center gap-6">
      <div class="relative w-full max-w-md min-w-[300px]">
        <span
          class="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 material-symbols-outlined text-[20px]"
          >search</span
        >
        <input
          :value="modelValue"
          @input="emit('update:modelValue', ($event.target as HTMLInputElement).value)"
          type="text"
          placeholder="Search documents..."
          class="w-full pl-10 pr-4 py-2.5 rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800 text-sm focus:outline-none focus:ring-2 focus:ring-primary/50 text-slate-900 dark:text-white"
        />
      </div>
    </div>
  </header>
</template>
