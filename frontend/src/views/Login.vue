<template>
  <div class="login-container">
    <div class="login-box">
      <div class="login-header">
        <div class="logo-circle">L</div>
        <h1 class="login-title">Labelease</h1>
        <p class="login-subtitle">工业级生产数据管理平台</p>
      </div>
      
      <el-form 
        ref="loginFormRef" 
        :model="loginForm" 
        :rules="rules" 
        label-position="top"
        class="login-form"
        @keyup.enter="handleLogin"
      >
        <el-form-item label="账号 Account" prop="username">
          <el-input 
            v-model="loginForm.username" 
            placeholder="请输入您的账号" 
            size="large" 
            :prefix-icon="User"
          />
        </el-form-item>
        <el-form-item label="密码 Password" prop="password">
          <el-input 
            v-model="loginForm.password" 
            type="password" 
            placeholder="请输入您的密码" 
            size="large" 
            :prefix-icon="Lock" 
            show-password
          />
        </el-form-item>
        <div class="form-actions">
           <el-checkbox>记住我</el-checkbox>
           <el-link type="primary" :underline="false">忘记密码？</el-link>
        </div>
        <el-form-item style="margin-top: 20px;">
          <el-button type="primary" size="large" class="submit-btn" :loading="loading" @click="handleLogin">
            立即登录
          </el-button>
        </el-form-item>
      </el-form>
    </div>
    
    <div class="login-copyright">
      &copy; 2026 Labelease Inc. All Rights Reserved.
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock } from '@element-plus/icons-vue'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const authStore = useAuthStore()

const loginFormRef = ref()
const loading = ref(false)

const loginForm = reactive({
  username: '',
  password: ''
})

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
}

async function handleLogin() {
  await loginFormRef.value.validate(async (valid: boolean) => {
    if (!valid) return
    loading.value = true
    try {
      const result = await authStore.login(loginForm.username, loginForm.password)
      if (result.success) {
        ElMessage.success('登录成功，欢迎回来')
        router.push('/')
      } else {
        ElMessage.error(result.message || '登录失败')
      }
    } catch (e) {
       ElMessage.error('系统繁忙，请稍后再试')
    } finally {
       loading.value = false
    }
  })
}
</script>

<style scoped>
/* Scoped overrides for Login specifics not covered in global CSS */
.login-header {
  text-align: center;
  margin-bottom: 40px;
}

.logo-circle {
  width: 48px;
  height: 48px;
  background: var(--color-primary);
  border-radius: 8px;
  margin: 0 auto 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 24px;
  font-weight: bold;
  box-shadow: 0 4px 12px rgba(22, 93, 255, 0.3);
}

.login-form :deep(.el-form-item__label) {
  font-weight: 500;
  color: var(--color-text-primary);
  padding-bottom: 8px;
}

.form-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.submit-btn {
  width: 100%;
  font-size: 16px;
  padding: 12px 0;
  letter-spacing: 1px;
}

.login-copyright {
  position: absolute;
  bottom: 24px;
  color: var(--color-text-secondary);
  font-size: 12px;
}
</style>
