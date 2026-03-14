import { ref } from 'vue'
import { HTTPError } from 'ky'
import { apiClient } from '@/shared/api/client'
import { hapticNotification, showConfirm, showAlert } from '@/shared/lib/telegram'
import { useUserStore } from '@/entities/user'
import { DEVICE_PRICE_PER_DAY } from '@/shared/config/constants'

export interface VpnStatus {
  status: string
  used_traffic_bytes: number
  online_at: string | null
  hwid_device_limit: number
}

export function useDevices() {
  const loading = ref(false)
  const error = ref<string | null>(null)
  const vpnStatus = ref<VpnStatus | null>(null)
  const vpnStatusLoading = ref(false)

  async function fetchVpnStatus() {
    vpnStatusLoading.value = true
    try {
      vpnStatus.value = await apiClient.get('user/vpn-status').json<VpnStatus>()
    } catch {
      vpnStatus.value = null
    } finally {
      vpnStatusLoading.value = false
    }
  }

  async function addIp() {
    const userStore = useUserStore()
    const balance = userStore.user?.balance ?? 0

    if (balance < DEVICE_PRICE_PER_DAY) {
      hapticNotification('error')
      await showAlert(
        `Недостаточно средств. Нужно минимум ${DEVICE_PRICE_PER_DAY} ₽, ваш баланс: ${Math.floor(balance)} ₽.`,
        'Недостаточно средств',
      )
      return
    }

    const confirmed = await showConfirm(
      `С баланса будет списано ${DEVICE_PRICE_PER_DAY} ₽ за сегодня. Далее ${DEVICE_PRICE_PER_DAY} ₽/день. Добавить устройство?`,
      'Добавить устройство',
    )
    if (!confirmed) return

    loading.value = true
    error.value = null
    try {
      await apiClient.post('user/add-ip').json()
      hapticNotification('success')
      await userStore.refresh()
    } catch (e) {
      if (e instanceof HTTPError && e.response.status === 400) {
        const body = await e.response.json<{ detail?: string }>().catch(() => ({ detail: undefined }))
        const detail = body?.detail || 'Не удалось добавить устройство'
        error.value = detail
        hapticNotification('error')
        await showAlert(detail)
      } else {
        error.value = 'Не удалось добавить устройство'
        hapticNotification('error')
      }
    } finally {
      loading.value = false
    }
  }

  async function removeIp() {
    const confirmed = await showConfirm(
      'Устройство будет удалено в конце дня. До этого момента вы можете отменить удаление.',
      'Удалить устройство?',
    )
    if (!confirmed) return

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

  return { loading, error, vpnStatus, vpnStatusLoading, addIp, removeIp, cancelRemoveIp, fetchVpnStatus }
}
