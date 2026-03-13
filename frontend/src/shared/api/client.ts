import ky from 'ky'
import { API_BASE_URL } from '@/shared/config/constants'
import { getInitData } from '@/shared/lib/telegram'

export const apiClient = ky.create({
  prefixUrl: API_BASE_URL,
  hooks: {
    beforeRequest: [
      (request) => {
        const initData = getInitData()
        if (initData) {
          request.headers.set('Authorization', `tma ${initData}`)
        }
      },
    ],
  },
  timeout: 15_000,
  retry: {
    limit: 2,
    methods: ['get'],
  },
})
