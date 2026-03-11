<script setup lang="ts">
import type { PaymentProvider } from '@/shared/config/constants'
import { PAYMENT_PROVIDERS } from '@/shared/config/constants'
import { hapticSelection } from '@/shared/lib/telegram'
import { AppCard } from '@/shared/ui'
import { Star, CreditCard, Bitcoin, Check } from 'lucide-vue-next'
import { computed } from 'vue'

const props = defineProps<{
  provider: PaymentProvider
  selected: boolean
}>()

const emit = defineEmits<{
  select: [provider: PaymentProvider]
}>()

const config = computed(() => PAYMENT_PROVIDERS[props.provider])

const iconMap = { Star, CreditCard, Bitcoin } as Record<string, typeof Star>
const icon = computed(() => iconMap[config.value.icon])

function handleClick() {
  hapticSelection()
  emit('select', props.provider)
}
</script>

<template>
  <AppCard
    :clickable="true"
    padding="md"
    @click="handleClick"
  >
    <div :class="['payment-method', { 'payment-method--selected': selected }]">
      <div class="payment-method__icon">
        <component :is="icon" :size="22" />
      </div>
      <span class="payment-method__label">{{ config.label }}</span>
      <div v-if="selected" class="payment-method__check">
        <Check :size="18" />
      </div>
    </div>
  </AppCard>
</template>

<style scoped>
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

.payment-method__check {
  color: var(--tg-theme-button-color, #2678b6);
}

.payment-method--selected {
  /* visual feedback handled by check icon */
}
</style>
