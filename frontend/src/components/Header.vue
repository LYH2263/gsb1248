<template>
  <div class="header">
    <div class="header-left">
      <div class="breadcrumb-container">
        <el-breadcrumb separator="/">
          <el-breadcrumb-item>首页</el-breadcrumb-item>
          <el-breadcrumb-item>{{ currentPage }}</el-breadcrumb-item>
        </el-breadcrumb>
      </div>
    </div>
    <div class="header-right">
      <div class="action-item">
        <el-icon title="消息"><Bell /></el-icon>
      </div>
      <el-dropdown @command="handleCommand" trigger="click">
        <span class="user-info-trigger">
          <div class="avatar-circle">
            <el-icon><User /></el-icon>
          </div>
          <span class="username">{{ authStore.user?.username || 'Admin' }}</span>
          <el-icon class="el-icon--right"><ArrowDown /></el-icon>
        </span>
        <template #dropdown>
          <el-dropdown-menu>
            <el-dropdown-item command="profile">个人中心</el-dropdown-item>
            <el-dropdown-item divided command="logout">退出登录</el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { User, ArrowDown, Bell } from '@element-plus/icons-vue'

const route = useRoute()
const authStore = useAuthStore()

const pageMap: Record<string, string> = {
  '/': '数据看板',
  '/orders': '生产记录',
  '/products': '产品管理',
  '/equipments': '设备管理',
  '/employees': '员工管理',
  '/reports': '统计报表'
}

const currentPage = computed(() => pageMap[route.path] || '')

function handleCommand(command: string) {
  if (command === 'logout') {
    authStore.logout()
  }
}
</script>

<style scoped>
.header {
  height: 64px;
  background: #fff;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  box-shadow: 0 1px 4px rgba(0, 21, 41, 0.08);
  position: sticky;
  top: 0;
  z-index: 100;
}

.breadcrumb-container :deep(.el-breadcrumb__inner) {
  color: var(--color-text-regular);
  font-weight: 400;
}

.breadcrumb-container :deep(.el-breadcrumb__inner.is-link:hover) {
  color: var(--color-primary);
}

.breadcrumb-container :deep(.el-breadcrumb__item:last-child .el-breadcrumb__inner) {
  color: var(--color-text-primary);
  font-weight: 600;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 24px;
}

.action-item {
  color: var(--color-text-secondary);
  cursor: pointer;
  font-size: 20px;
  transition: color 0.3s;
}

.action-item:hover {
  color: var(--color-text-primary);
}

.user-info-trigger {
  display: flex;
  align-items: center;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 4px;
  transition: background 0.3s;
}

.user-info-trigger:hover {
  background: var(--color-bg-hover);
}

.avatar-circle {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: var(--color-primary-light);
  color: var(--color-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 8px;
}

.username {
  font-size: 14px;
  color: var(--color-text-primary);
  margin-right: 4px;
  font-weight: 500;
}
</style>
