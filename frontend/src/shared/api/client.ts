import ky from 'ky'
import { API_BASE_URL } from '@/shared/config/constants'

function getInitData(): string {
  try {
    return window.Telegram?.WebApp?.initData || ''
  } catch {
    return ''
  }
}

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
