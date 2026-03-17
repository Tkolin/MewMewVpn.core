import type { User, UserConnection } from '@/entities/user/model/types'

export const isDemo = window.location.pathname.startsWith('/demo')

export const DEMO_USER: User = {
  balance: 450,
  status: 'active',
  device_limit: 3,
  device_count: 2,
  pending_removals_count: 0,
  daily_cost: 10,
  days_left: 45,
  referrals_count: 3,
}

export const DEMO_CONNECTION: UserConnection = {
  subscription_url: 'https://example.com/sub/demo-subscription-link',
}
