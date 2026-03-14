export interface User {
  balance: number
  status: 'active' | 'inactive'
  device_limit: number
  device_count: number
  pending_removals_count: number
  daily_cost: number
  days_left: number
  referrals_count: number
}

export interface UserConnection {
  subscription_url: string
}

export interface Device {
  hwid: string
  platform: string
  os_version: string
  device_model: string
  user_agent: string
  created_at: string
  updated_at: string
  pending_removal: boolean
}

export interface DevicesListResponse {
  devices: Device[]
  device_limit: number
}

export interface VpnStatus {
  status: string
  used_traffic_bytes: number
  online_at: string | null
  device_limit: number
  devices: Device[]
}
