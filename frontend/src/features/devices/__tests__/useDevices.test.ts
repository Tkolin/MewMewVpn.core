import { describe, it, expect, vi, beforeEach } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'

// Mock telegram SDK
vi.mock('@telegram-apps/sdk-vue', () => {
  const stub = Object.assign(() => {}, { isAvailable: () => false })
  return {
    hapticFeedbackNotificationOccurred: stub,
    hapticFeedbackImpactOccurred: stub,
    hapticFeedbackSelectionChanged: stub,
    expandViewport: stub,
    closeMiniApp: stub,
    openLink: stub,
    openTelegramLink: stub,
    switchInlineQuery: stub,
    showBackButton: stub,
    hideBackButton: stub,
    onBackButtonClick: stub,
    offBackButtonClick: stub,
    setMainButtonParams: stub,
    mountMainButton: () => {},
    unmountMainButton: () => {},
    onMainButtonClick: () => {},
    offMainButtonClick: () => {},
    retrieveRawInitData: () => '',
  }
})

vi.mock('@telegram-apps/sdk', () => ({
  popup: {
    show: Object.assign(() => Promise.resolve(null), { isAvailable: () => false }),
  },
}))

vi.mock('@/shared/api/client', () => ({
  apiClient: {
    post: vi.fn(() => ({ json: vi.fn().mockResolvedValue({ ok: true }) })),
    get: vi.fn(() => ({ json: vi.fn().mockResolvedValue({}) })),
  },
}))

vi.mock('@/shared/lib/telegram', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/shared/lib/telegram')>()
  return {
    ...actual,
    showConfirm: vi.fn().mockResolvedValue(true),
    showAlert: vi.fn().mockResolvedValue(undefined),
    hapticNotification: vi.fn(),
  }
})

import { apiClient } from '@/shared/api/client'
import { useDevices } from '../model/useDevices'
import { useUserStore } from '@/entities/user'
import { showConfirm, showAlert } from '@/shared/lib/telegram'

function makeUser(overrides = {}) {
  return {
    balance: 100,
    status: 'active' as const,
    ip_limit: 2,
    pending_ip_removal: 0,
    daily_cost: 10,
    days_left: 10,
    referrals_count: 0,
    ...overrides,
  }
}

describe('useDevices', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.clearAllMocks()
    vi.mocked(apiClient.post).mockReturnValue({ json: vi.fn().mockResolvedValue({ ok: true }) } as never)
    vi.mocked(apiClient.get).mockReturnValue({ json: vi.fn().mockResolvedValue({}) } as never)
  })

  describe('addIp', () => {
    it('shows insufficient funds alert when balance is too low', async () => {
      const userStore = useUserStore()
      userStore.user = makeUser({ balance: 3 })

      const { addIp } = useDevices()
      await addIp()

      expect(showAlert).toHaveBeenCalledWith(
        expect.stringContaining('Недостаточно средств'),
        'Недостаточно средств',
      )
      expect(apiClient.post).not.toHaveBeenCalled()
    })

    it('shows confirmation dialog with price before adding', async () => {
      const userStore = useUserStore()
      userStore.user = makeUser()
      userStore.fetchUser = vi.fn()

      const { addIp } = useDevices()
      await addIp()

      expect(showConfirm).toHaveBeenCalledWith(
        expect.stringContaining('5 ₽'),
        'Добавить устройство',
      )
      expect(apiClient.post).toHaveBeenCalledWith('user/add-ip')
    })

    it('does not call API if user cancels confirmation', async () => {
      const userStore = useUserStore()
      userStore.user = makeUser()

      vi.mocked(showConfirm).mockResolvedValueOnce(false)

      const { addIp } = useDevices()
      await addIp()

      expect(apiClient.post).not.toHaveBeenCalled()
    })
  })

  describe('removeIp', () => {
    it('shows confirmation dialog with next-day warning', async () => {
      const userStore = useUserStore()
      userStore.user = makeUser()
      userStore.fetchUser = vi.fn()

      const { removeIp } = useDevices()
      await removeIp()

      expect(showConfirm).toHaveBeenCalledWith(
        expect.stringContaining('в конце дня'),
        'Удалить устройство?',
      )
      expect(apiClient.post).toHaveBeenCalledWith('user/remove-ip')
    })

    it('does not call API if user cancels', async () => {
      vi.mocked(showConfirm).mockResolvedValueOnce(false)

      const { removeIp } = useDevices()
      await removeIp()

      expect(apiClient.post).not.toHaveBeenCalled()
    })
  })

  describe('fetchVpnStatus', () => {
    it('fetches and stores VPN status', async () => {
      const mockStatus = {
        status: 'ACTIVE',
        used_traffic_bytes: 1024 * 1024 * 100,
        online_at: '2026-03-14T12:00:00Z',
        hwid_device_limit: 2,
      }
      vi.mocked(apiClient.get).mockReturnValue({
        json: vi.fn().mockResolvedValue(mockStatus),
      } as never)

      const { fetchVpnStatus, vpnStatus } = useDevices()
      await fetchVpnStatus()

      expect(apiClient.get).toHaveBeenCalledWith('user/vpn-status')
      expect(vpnStatus.value).toEqual(mockStatus)
    })

    it('sets vpnStatus to null on error', async () => {
      vi.mocked(apiClient.get).mockReturnValue({
        json: vi.fn().mockRejectedValue(new Error('Network error')),
      } as never)

      const { fetchVpnStatus, vpnStatus } = useDevices()
      await fetchVpnStatus()

      expect(vpnStatus.value).toBeNull()
    })
  })
})
