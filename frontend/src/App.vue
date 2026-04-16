<script setup lang="ts">
import { RouterView } from 'vue-router'
// import Sidebar from './components/Sidebar.vue'
</script>

<template>
  <div class="flex min-h-screen bg-slate-950">
    
    <!-- <Sidebar v-if="!$route.meta.hideSidebar" /> -->

    <main class="flex-1 min-w-0 overflow-auto">
      <RouterView />
    </main>

  </div>
</template>