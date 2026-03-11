import { apiClient } from '@/shared/api/client'
import type { ReferralStats } from '../model/types'

export const referralApi = {
  getStats(): Promise<ReferralStats> {
    return apiClient.get('referral/stats').json<ReferralStats>()
  },
}
