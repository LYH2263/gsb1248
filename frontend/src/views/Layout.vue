<template>
  <div class="app-container">
    <Sidebar />
    <div class="main-wrapper">
      <Header />
      <div class="main-content">
        <router-view v-slot="{ Component }">
          <transition name="fade-transform" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import Sidebar from '../components/Sidebar.vue'
import Header from '../components/Header.vue'
</script>

<style scoped>
.main-wrapper {
  flex: 1;
  margin-left: 240px; /* Matched Sidebar width */
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  transition: margin-left 0.3s;
}

.main-content {
  flex: 1;
  padding: 24px;
  background-color: var(--color-bg-page);
  overflow-y: auto;
}
</style>
