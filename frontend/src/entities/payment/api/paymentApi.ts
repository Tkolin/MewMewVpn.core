import { apiClient } from '@/shared/api/client'
import type { CreatePaymentRequest, CreatePaymentResponse } from '../model/types'

export const paymentApi = {
  create(data: CreatePaymentRequest): Promise<CreatePaymentResponse> {
    return apiClient.post('payments/create', { json: data }).json<CreatePaymentResponse>()
  },
}
