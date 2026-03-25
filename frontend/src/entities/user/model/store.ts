import { defineStore } from 'pinia'
import { ref } from 'vue'
import { HTTPError } from 'ky'
import type { User, UserConnection } from './types'
import { userApi } from '../api/userApi'
import { isDemo, DEMO_USER, DEMO_CONNECTION } from '@/shared/lib/demo'

export const useUserStore = defineStore('user', () => {
  const user = ref<User | null>(null)
  const connection = ref<UserConnection | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)
  const notFound = ref(false)

  async function fetchUser() {
    if (isDemo) {
      user.value = { ...DEMO_USER }
      return
    }
    loading.value = true
    error.value = null
    notFound.value = false
    try {
      user.value = await userApi.getMe()
    } catch (e) {
      if (e instanceof HTTPError && e.response.status === 404) {
        notFound.value = true
      } else {
        error.value = 'Не удалось загрузить данные'
      }
      throw e
    } finally {
      loading.value = false
    }
  }

  async function fetchConnection() {
    if (isDemo) {
      connection.value = { ...DEMO_CONNECTION }
      return
    }
    try {
      connection.value = await userApi.getConnection()
    } catch {
      // silent — connection is non-critical, don't overwrite main error state
    }
  }

  async function refresh() {
    if (isDemo) {
      user.value = { ...DEMO_USER }
      return
    }
    try {
      user.value = await userApi.getMe()
      error.value = null
      notFound.value = false
    } catch {
      // silent — keep existing data on refresh failure
    }
  }

  return { user, connection, loading, error, notFound, fetchUser, fetchConnection, refresh }
})
