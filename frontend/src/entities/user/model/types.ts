export interface User {
  balance: number
  status: 'active' | 'inactive'
  ip_limit: number
  pending_ip_removal: number
  daily_cost: number
  days_left: number
  referrals_count: number
}

export interface UserConnection {
  subscription_url: string
}
