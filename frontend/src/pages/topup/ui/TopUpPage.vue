<script setup lang="ts">
import { onMounted, onUnmounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/entities/user'
import { AmountSelector, PaymentMethodCard, useTopUp } from '@/features/topup'
import { AppButton, AppCard } from '@/shared/ui'
import { formatMoneyShort } from '@/shared/lib/formatters'
import {
  showBackButton,
  onBackButtonClick,
  offBackButtonClick,
  setMainButton,
  hideMainButton,
  showMainButtonProgress,
  hideMainButtonProgress,
  hapticNotification,
  hapticSelection,
  openTelegramLink,
} from '@/shared/lib/telegram'
import { Send } from 'lucide-vue-next'
import type { PaymentProvider } from '@/shared/config/constants'

const router = useRouter()
const userStore = useUserStore()
const topUp = useTopUp()

const providers: PaymentProvider[] = ['stars', 'yookassa']

function goBack() {
  router.back()
}

function openTransferSupport() {
  hapticSelection()
  openTelegramLink('https://t.me/MewMewVpnHelp')
}

async function handlePay() {
  try {
    showMainButtonProgress()
    await topUp.processPayment()
    hapticNotification('success')
    router.push('/')
  } catch (e) {
    if (e instanceof Error && e.message === 'Payment cancelled') {
      return
    }
    hapticNotification('error')
  } finally {
    hideMainButtonProgress()
  }
}

watch([() => topUp.amount.value, () => topUp.provider.value], () => {
  if (topUp.isValid.value && topUp.amount.value) {
    setMainButton(`Оплатить ${formatMoneyShort(topUp.amount.value)}`, handlePay)
  } else {
    hideMainButton()
  }
})

onMounted(() => {
  showBackButton()
  onBackButtonClick(goBack)
  if (!userStore.user) {
    userStore.fetchUser()
  }
})

onUnmounted(() => {
  offBackButtonClick(goBack)
  hideMainButton()
})
</script>

<template>
  <div class="topup-page">
    <div class="topup-header">
      <h1 class="topup-title">Пополнение</h1>
      <p class="topup-balance">
        Текущий баланс: <strong>{{ formatMoneyShort(userStore.user?.balance ?? 0) }}</strong>
      </p>
    </div>

    <section class="topup-section">
      <h2 class="section-title">Выберите сумму</h2>
      <AmountSelector v-model="topUp.amount.value" />
    </section>

    <section class="topup-section">
      <h2 class="section-title">Способ оплаты</h2>
      <div class="payment-methods">
        <PaymentMethodCard
          v-for="p in providers"
          :key="p"
          :provider="p"
          :selected="topUp.provider.value === p"
          @select="topUp.selectProvider"
        />
        <AppCard :clickable="true" padding="md" @click="openTransferSupport">
          <div class="payment-method">
            <div class="payment-method__icon">
              <Send :size="22" />
            </div>
            <span class="payment-method__label">Переводом (+20% бонус к балансу)</span>
          </div>
        </AppCard>
      </div>
    </section>

    <div class="topup-footer">
      <AppButton
        variant="primary"
        size="lg"
        :disabled="!topUp.isValid.value"
        :loading="topUp.loading.value"
        @click="handlePay"
      >
        Оплатить {{ topUp.amount.value ? formatMoneyShort(topUp.amount.value) : '' }}
      </AppButton>
    </div>
  </div>
</template>

<style scoped>
.topup-page {
  display: flex;
  flex-direction: column;
  gap: 24px;
  padding: 16px;
  min-height: 100vh;
  box-sizing: border-box;
}

.topup-header {
  animation: fadeSlideUp 0.3s ease both;
}

.topup-title {
  font-size: 28px;
  font-weight: 700;
  color: var(--tg-theme-text-color, #000000);
  margin: 0 0 8px;
}

.topup-balance {
  font-size: 15px;
  color: var(--tg-theme-hint-color, #999999);
  margin: 0;
}

.topup-balance strong {
  color: var(--tg-theme-text-color, #000000);
}

.topup-section {
  animation: fadeSlideUp 0.35s ease both;
}

.topup-section:nth-child(3) {
  animation-delay: 0.05s;
}

.section-title {
  font-size: 17px;
  font-weight: 600;
  color: var(--tg-theme-text-color, #000000);
  margin: 0 0 12px;
}

.payment-methods {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.payment-method {
  display: flex;
  align-items: center;
  gap: 12px;
}

.payment-method__icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  background: var(--tg-theme-bg-color, #ffffff);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--tg-theme-button-color, #2678b6);
}

.payment-method__label {
  flex: 1;
  font-size: 15px;
  font-weight: 500;
  color: var(--tg-theme-text-color, #000000);
}

.topup-footer {
  margin-top: auto;
  padding-bottom: 16px;
}

@keyframes fadeSlideUp {
  from { opacity: 0; transform: translateY(12px); }
  to { opacity: 1; transform: translateY(0); }
}
</style>
