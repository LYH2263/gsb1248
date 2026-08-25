import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'

interface User {
  id: number
  username: string
  role: string
  created_at: string
}

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string | null>(localStorage.getItem('token'))
  const user = ref<User | null>(null)
  const router = useRouter()

  const isLoggedIn = computed(() => !!token.value)

  async function login(username: string, password: string): Promise<{ success: boolean; message?: string }> {
    try {
      const response = await api.post('/auth/login', { username, password })
      if (response.data.code === 200) {
        token.value = response.data.data.token
        user.value = response.data.data.user
        localStorage.setItem('token', token.value)
        return { success: true }
      } else {
        return { success: false, message: response.data.message }
      }
    } catch (error: unknown) {
      const axiosError = error as { response?: { data?: { message?: string } } }
      return { success: false, message: axiosError.response?.data?.message || '登录失败' }
    }
  }

  async function fetchUser(): Promise<void> {
    if (!token.value) return
    try {
      const response = await api.get('/auth/me')
      if (response.data.code === 200) {
        user.value = response.data.data
      }
    } catch {
      logout()
    }
  }

  function logout(): void {
    token.value = null
    user.value = null
    localStorage.removeItem('token')
    router.push('/login')
  }

  if (token.value) {
    fetchUser()
  }

  return { token, user, isLoggedIn, login, logout, fetchUser }
})
