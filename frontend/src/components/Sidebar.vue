<template>
  <div class="sidebar">
    <div class="logo">
      <div class="logo-icon">L</div>
      <h1>Labelease</h1>
    </div>
    <el-menu
      :default-active="activeMenu"
      router
      class="sidebar-menu"
      background-color="#001529"
      text-color="rgba(255, 255, 255, 0.65)"
      active-text-color="#ffffff"
    >
      <el-menu-item index="/">
        <el-icon><DataAnalysis /></el-icon>
        <span>数据看板</span>
      </el-menu-item>
      <el-menu-item index="/orders">
        <el-icon><Document /></el-icon>
        <span>生产记录</span>
      </el-menu-item>
      <el-menu-item index="/products">
        <el-icon><Box /></el-icon>
        <span>产品管理</span>
      </el-menu-item>
      <el-menu-item index="/equipments">
        <el-icon><Monitor /></el-icon>
        <span>设备管理</span>
      </el-menu-item>
      <el-menu-item index="/inspection">
        <el-icon><Checked /></el-icon>
        <span>设备点检</span>
      </el-menu-item>
      <el-menu-item index="/employees">
        <el-icon><User /></el-icon>
        <span>员工管理</span>
      </el-menu-item>
      <el-menu-item index="/reports">
        <el-icon><TrendCharts /></el-icon>
        <span>统计报表</span>
      </el-menu-item>
    </el-menu>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { DataAnalysis, Document, Box, Monitor, User, TrendCharts, Checked } from '@element-plus/icons-vue'

const route = useRoute()
const activeMenu = computed(() => route.path)
</script>

<style scoped>
.sidebar {
  width: 240px;
  height: 100vh;
  background: #001529;
  position: fixed;
  left: 0;
  top: 0;
  box-shadow: 2px 0 8px rgba(0, 0, 0, 0.15);
  z-index: 1000;
  display: flex;
  flex-direction: column;
  transition: width 0.3s;
}

.logo {
  height: 64px;
  display: flex;
  align-items: center;
  padding-left: 24px;
  background: #002140;
  overflow: hidden;
}

.logo-icon {
  width: 32px;
  height: 32px;
  background: var(--color-primary);
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-weight: bold;
  font-size: 18px;
  margin-right: 12px;
}

.logo h1 {
  font-size: 20px;
  font-weight: 600;
  color: #fff;
  white-space: nowrap;
  letter-spacing: 0.5px;
}

.sidebar-menu {
  border-right: none;
  flex: 1;
  padding-top: 10px;
}

.el-menu-item {
  height: 50px;
  line-height: 50px;
  margin: 4px 0;
}

.el-menu-item.is-active {
  background-color: var(--color-primary) !important;
  font-weight: 500;
}

.el-menu-item:hover {
  color: #fff !important;
}

:deep(.el-menu-item .el-icon) {
  font-size: 18px;
  margin-right: 10px;
  vertical-align: middle;
}
</style>
