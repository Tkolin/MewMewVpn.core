export interface User {
  balance: number
  status: 'active' | 'inactive'
  devices_count: number
  daily_cost: number
  days_left: number
  referrals_count: number
}

export interface UserConnection {
  vless_link: string
  subscription_url: string
  locations: Location[]
}

export interface Location {
  id: number
  name: string
  flag: string
}
