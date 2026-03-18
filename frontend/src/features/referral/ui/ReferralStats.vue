<script setup lang="ts">
import { AppCard } from '@/shared/ui'
import { formatMoneyShort } from '@/shared/lib/formatters'

defineProps<{
  totalEarned: number
  referralsCount: number
  reward: number
}>()
</script>

<template>
  <div class="referral-stats">
    <AppCard padding="lg">
      <div class="stat-main">
        <span class="stat-main__value">{{ formatMoneyShort(totalEarned) }}</span>
        <span class="stat-main__label">Начислено на баланс</span>
      </div>
    </AppCard>

    <div class="stat-row">
      <AppCard padding="md">
        <div class="stat-small">
          <span class="stat-small__value">{{ referralsCount }}</span>
          <span class="stat-small__label">Рефералов</span>
        </div>
      </AppCard>
      <AppCard padding="md">
        <div class="stat-small">
          <span class="stat-small__value">{{ reward }}₽</span>
          <span class="stat-small__label">Бонус</span>
        </div>
      </AppCard>
    </div>
  </div>
</template>

<style scoped>
.referral-stats {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.stat-main {
  text-align: center;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.stat-main__value {
  font-size: 36px;
  font-weight: 700;
  color: var(--tg-theme-text-color, #000000);
}

.stat-main__label {
  font-size: 14px;
  color: var(--tg-theme-hint-color, #999999);
}

.stat-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}

.stat-small {
  text-align: center;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.stat-small__value {
  font-size: 24px;
  font-weight: 700;
  color: var(--tg-theme-text-color, #000000);
}

.stat-small__label {
  font-size: 13px;
  color: var(--tg-theme-hint-color, #999999);
}
</style>
