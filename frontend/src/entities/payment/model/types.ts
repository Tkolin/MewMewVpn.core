import type { PaymentProvider } from '@/shared/config/constants'

export interface CreatePaymentRequest {
  amount: number
  provider: PaymentProvider
}

export interface CreatePaymentResponse {
  payment_url?: string
  invoice_id?: string
  invoice_url?: string
}
