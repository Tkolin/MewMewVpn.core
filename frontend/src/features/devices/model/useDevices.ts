import { ref } from 'vue'
import { apiClient } from '@/shared/api/client'
import { hapticNotification } from '@/shared/lib/telegram'
import { useUserStore } from '@/entities/user'

export function useDevices() {
  const loading = ref(false)
  const error = ref<string | null>(null)

  async function addDevice(locationId: number) {
    loading.value = true
    error.value = null
    try {
      await apiClient.post('devices/add', { json: { location_id: locationId } }).json()
      hapticNotification('success')
      const userStore = useUserStore()
      await userStore.refresh()
    } catch (e) {
      error.value = 'Не удалось добавить устройство'
      hapticNotification('error')
      throw e
    } finally {
      loading.value = false
    }
  }

  async function removeDevice(locationId: number) {
    loading.value = true
    error.value = null
    try {
      await apiClient.post('devices/remove', { json: { location_id: locationId } }).json()
      hapticNotification('success')
      const userStore = useUserStore()
      await userStore.refresh()
    } catch (e) {
      error.value = 'Не удалось удалить устройство'
      hapticNotification('error')
      throw e
    } finally {
      loading.value = false
    }
  }

  return { loading, error, addDevice, removeDevice }
}
