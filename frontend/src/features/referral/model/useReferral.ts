import { ref } from 'vue'
import type { ReferralStats } from '@/entities/referral'
import { referralApi } from '@/entities/referral'

export function useReferral() {
  const stats = ref<ReferralStats | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)

  async function fetchStats() {
    loading.value = true
    error.value = null
    try {
      stats.value = await referralApi.getStats()
    } catch (e) {
      error.value = 'Не удалось загрузить данные рефералов'
      throw e
    } finally {
      loading.value = false
    }
  }

  return { stats, loading, error, fetchStats }
}
