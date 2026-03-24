import { ref, computed } from 'vue'
import type { PaymentProvider } from '@/shared/config/constants'
import { MIN_TOPUP_AMOUNT, MAX_TOPUP_AMOUNT } from '@/shared/config/constants'
import { openLink, openInvoice } from '@/shared/lib/telegram'
import { paymentApi } from '@/entities/payment'
import { useUserStore } from '@/entities/user'

export function useTopUp() {
  const amount = ref<number | null>(null)
  const provider = ref<PaymentProvider | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)

  const isValid = computed(() => {
    if (!amount.value || !provider.value) return false
    return amount.value >= MIN_TOPUP_AMOUNT && amount.value <= MAX_TOPUP_AMOUNT
  })

  function selectAmount(value: number) {
    amount.value = value
  }

  function selectProvider(value: PaymentProvider) {
    provider.value = value
  }

  async function waitForBalanceUpdate(oldBalance: number, maxAttempts = 5) {
    const userStore = useUserStore()
    const delay = (ms: number) => new Promise((r) => setTimeout(r, ms))
    for (let i = 0; i < maxAttempts; i++) {
      await delay(1000)
      await userStore.refresh()
      if ((userStore.user?.balance ?? 0) > oldBalance) return
    }
  }

  async function processPayment() {
    if (!isValid.value || !amount.value || !provider.value) return

    loading.value = true
    error.value = null

    try {
      const userStore = useUserStore()
      const balanceBefore = userStore.user?.balance ?? 0

      const result = await paymentApi.create({
        amount: amount.value,
        provider: provider.value,
      })

      if (result.invoice_url) {
        const status = await openInvoice(result.invoice_url)
        if (status !== 'paid') {
          throw new Error('Payment cancelled')
        }
        await waitForBalanceUpdate(balanceBefore)
        return
      }

      if (result.payment_url) {
        openLink(result.payment_url)
      }
    } catch (e) {
      error.value = 'Ошибка при создании платежа'
      throw e
    } finally {
      loading.value = false
    }
  }

  return {
    amount,
    provider,
    loading,
    error,
    isValid,
    selectAmount,
    selectProvider,
    processPayment,
  }
}
