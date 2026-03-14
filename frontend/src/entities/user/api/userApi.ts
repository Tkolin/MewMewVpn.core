import { apiClient } from '@/shared/api/client'
import type { User, UserConnection, DevicesListResponse } from '../model/types'

export const userApi = {
  getMe(): Promise<User> {
    return apiClient.get('user/me').json<User>()
  },

  getConnection(): Promise<UserConnection> {
    return apiClient.get('user/connection').json<UserConnection>()
  },

  getDevices(): Promise<DevicesListResponse> {
    return apiClient.get('user/devices').json<DevicesListResponse>()
  },
}
