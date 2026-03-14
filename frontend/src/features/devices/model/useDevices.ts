import { ref, computed, onUnmounted } from 'vue'
import { HTTPError } from 'ky'
import { apiClient } from '@/shared/api/client'
import { hapticNotification, showConfirm, showAlert } from '@/shared/lib/telegram'
import { useUserStore } from '@/entities/user'
import type { Device, VpnStatus } from '@/entities/user'
import { DEVICE_PRICE_PER_DAY } from '@/shared/config/constants'

const POLL_INTERVAL = 30_000

export function useDevices() {
  const loading = ref(false)
  const error = ref<string | null>(null)
  const vpnStatus = ref<VpnStatus | null>(null)
  const vpnStatusLoading = ref(false)
  const devices = ref<Device[]>([])
  const deviceLimit = ref(0)
  const devicesLoading = ref(false)

  let pollTimer: ReturnType<typeof setInterval> | null = null

  const pendingSlot = computed(() => deviceLimit.value > devices.value.length)

  async function fetchVpnStatus() {
    vpnStatusLoading.value = true
    try {
      vpnStatus.value = await apiClient.get('user/vpn-status').json<VpnStatus>()
      // Also update devices from vpn-status response
      if (vpnStatus.value) {
        devices.value = vpnStatus.value.devices
        deviceLimit.value = vpnStatus.value.device_limit
      }
    } catch {
      vpnStatus.value = null
    } finally {
      vpnStatusLoading.value = false
    }
  }

  async function fetchDevices() {
    devicesLoading.value = true
    try {
      const data = await apiClient.get('user/devices').json<{ devices: Device[]; device_limit: number }>()
      devices.value = data.devices
      deviceLimit.value = data.device_limit
    } catch {
      // keep existing data
    } finally {
      devicesLoading.value = false
    }
  }

  function startPolling() {
    stopPolling()
    pollTimer = setInterval(async () => {
      await fetchDevices()
      // Stop polling if all slots are filled
      if (!pendingSlot.value) {
        stopPolling()
      }
    }, POLL_INTERVAL)
  }

  function stopPolling() {
    if (pollTimer) {
      clearInterval(pollTimer)
      pollTimer = null
    }
  }

  onUnmounted(stopPolling)

  async function addDevice() {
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
      await apiClient.post('user/add-device').json()
      hapticNotification('success')
      await userStore.refresh()
      await fetchDevices()
      // Start polling for the new unoccupied slot
      if (pendingSlot.value) {
        startPolling()
      }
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

  async function removeDevice(hwid: string) {
    const confirmed = await showConfirm(
      'Устройство будет удалено в конце дня. До этого момента вы можете отменить удаление.',
      'Удалить устройство?',
    )
    if (!confirmed) return

    loading.value = true
    error.value = null
    try {
      await apiClient.post('user/remove-device', { json: { hwid } }).json()
      hapticNotification('success')
      const userStore = useUserStore()
      await userStore.refresh()
      await fetchDevices()
    } catch (e) {
      if (e instanceof HTTPError && e.response.status === 400) {
        const body = await e.response.json<{ detail?: string }>().catch(() => ({ detail: undefined }))
        error.value = body?.detail || 'Не удалось удалить устройство'
      } else {
        error.value = 'Не удалось удалить устройство'
      }
      hapticNotification('error')
    } finally {
      loading.value = false
    }
  }

  async function cancelRemoveDevice(hwid: string) {
    loading.value = true
    error.value = null
    try {
      await apiClient.post('user/cancel-remove-device', { json: { hwid } }).json()
      hapticNotification('success')
      const userStore = useUserStore()
      await userStore.refresh()
      await fetchDevices()
    } catch {
      error.value = 'Не удалось отменить удаление'
      hapticNotification('error')
    } finally {
      loading.value = false
    }
  }

  async function cancelPendingDevice() {
    loading.value = true
    error.value = null
    try {
      await apiClient.post('user/cancel-pending-device').json()
      hapticNotification('success')
      const userStore = useUserStore()
      await userStore.refresh()
      await fetchDevices()
      stopPolling()
    } catch (e) {
      if (e instanceof HTTPError && e.response.status === 400) {
        const body = await e.response.json<{ detail?: string }>().catch(() => ({ detail: undefined }))
        error.value = body?.detail || 'Не удалось отменить слот'
      } else {
        error.value = 'Не удалось отменить слот'
      }
      hapticNotification('error')
    } finally {
      loading.value = false
    }
  }

  async function refreshDevices() {
    await fetchDevices()
    if (pendingSlot.value) {
      startPolling()
    }
  }

  return {
    loading,
    error,
    vpnStatus,
    vpnStatusLoading,
    devices,
    deviceLimit,
    devicesLoading,
    pendingSlot,
    addDevice,
    removeDevice,
    cancelRemoveDevice,
    cancelPendingDevice,
    refreshDevices,
    fetchVpnStatus,
    fetchDevices,
    startPolling,
    stopPolling,
  }
}
