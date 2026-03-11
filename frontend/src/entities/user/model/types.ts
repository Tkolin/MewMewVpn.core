export interface User {
  balance: number
  status: 'active' | 'inactive'
  ip_limit: number
  daily_cost: number
  days_left: number
  referrals_count: number
}

export interface UserConnection {
  vless_link: string
  subscription_url: string
}
