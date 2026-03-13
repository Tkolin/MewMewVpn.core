import { ref } from 'vue'
import { apiClient } from '@/shared/api/client'
import { hapticNotification } from '@/shared/lib/telegram'
import { useUserStore } from '@/entities/user'

export function useDevices() {
  const loading = ref(false)
  const error = ref<string | null>(null)

  async function addIp() {
    loading.value = true
    error.value = null
    try {
      await apiClient.post('user/add-ip').json()
      hapticNotification('success')
      const userStore = useUserStore()
      await userStore.refresh()
    } catch (e) {
      error.value = 'Не удалось добавить IP'
      hapticNotification('error')
      throw e
    } finally {
      loading.value = false
    }
  }

  async function removeIp() {
    loading.value = true
    error.value = null
    try {
      await apiClient.post('user/remove-ip').json()
      hapticNotification('success')
      const userStore = useUserStore()
      await userStore.refresh()
    } catch (e) {
      error.value = 'Не удалось убрать IP'
      hapticNotification('error')
      throw e
    } finally {
      loading.value = false
    }
  }

  async function cancelRemoveIp() {
    loading.value = true
    error.value = null
    try {
      await apiClient.post('user/cancel-remove-ip').json()
      hapticNotification('success')
      const userStore = useUserStore()
      await userStore.refresh()
    } catch (e) {
      error.value = 'Не удалось отменить удаление'
      hapticNotification('error')
      throw e
    } finally {
      loading.value = false
    }
  }

  return { loading, error, addIp, removeIp, cancelRemoveIp }
}
