<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { AppCard, AppBadge, AppSkeleton } from '@/shared/ui'
import { formatMoneyShort, daysText } from '@/shared/lib/formatters'
import type { User } from '@/entities/user'
import { Smartphone, Zap, Calendar, Users } from 'lucide-vue-next'

const props = defineProps<{
  user: User | null
  loading: boolean
}>()

const displayBalance = ref(0)

watch(() => props.user?.balance, (newVal) => {
  if (newVal == null) return
  animateCount(displayBalance.value, newVal, 600)
})

onMounted(() => {
  if (props.user) {
    animateCount(0, props.user.balance, 600)
  }
})

function animateCount(from: number, to: number, duration: number) {
  const start = performance.now()
  function step(now: number) {
    const progress = Math.min((now - start) / duration, 1)
    const eased = 1 - Math.pow(1 - progress, 3)
    displayBalance.value = Math.round(from + (to - from) * eased)
    if (progress < 1) requestAnimationFrame(step)
  }
  requestAnimationFrame(step)
}

const LOW_BALANCE_DAYS = 3

const isLowBalance = computed(() => {
  if (!props.user || props.user.status !== 'active') return false
  return props.user.days_left <= LOW_BALANCE_DAYS
})

const statusVariant = computed(() => {
  if (props.user?.status !== 'active') return 'danger'
  return isLowBalance.value ? 'warning' : 'success'
})

const statusText = computed(() => {
  if (props.user?.status !== 'active') return 'Отключён'
  if (isLowBalance.value) {
    return props.user!.days_left <= 0
      ? 'Баланс закончился'
      : `Осталось ${daysText(props.user!.days_left)}`
  }
  return 'Активен'
})
</script>

<template>
  <AppCard padding="lg">
    <div v-if="loading" class="status-skeleton">
      <AppSkeleton width="140px" height="40px" />
      <AppSkeleton width="80px" height="20px" />
      <AppSkeleton width="200px" height="16px" />
      <AppSkeleton width="180px" height="16px" />
    </div>

    <div v-else-if="user" class="status-content">
      <div class="status-balance">{{ formatMoneyShort(displayBalance) }}</div>
      <div class="status-label">Баланс</div>

      <div v-if="isLowBalance" class="status-warning">
        <span v-if="user.days_left <= 0">
          VPN будет отключён. Пополните баланс.
        </span>
        <span v-else>
          Баланс закончится через {{ daysText(user.days_left) }}. Пополните баланс.
        </span>
      </div>

      <div class="status-info">
        <div class="status-row">
          <AppBadge :variant="statusVariant">{{ statusText }}</AppBadge>
        </div>
        <div class="status-row">
          <Smartphone :size="16" class="status-icon" />
          <span>Устройств: {{ user.device_limit - user.pending_removals_count }}</span>
        </div>
        <div class="status-row">
          <Zap :size="16" class="status-icon" />
          <span>{{ formatMoneyShort(user.daily_cost) }}/день</span>
        </div>
        <div class="status-row">
          <Calendar :size="16" class="status-icon" />
          <span>Хватит на {{ daysText(user.days_left) }}</span>
        </div>
        <div class="status-row">
          <Users :size="16" class="status-icon" />
          <span>{{ user.referrals_count }} {{ user.referrals_count === 1 ? 'реферал' : 'рефералов' }}</span>
        </div>
      </div>
    </div>
  </AppCard>
</template>

<style scoped>
.status-skeleton {
  display: flex;
  flex-direction: column;
  gap: 12px;
  align-items: center;
  padding: 8px 0;
}

.status-content {
  text-align: center;
}

.status-balance {
  font-size: 36px;
  font-weight: 700;
  color: var(--tg-theme-text-color, #000000);
  line-height: 1.1;
}

.status-label {
  font-size: 14px;
  color: var(--tg-theme-hint-color, #999999);
  margin-top: 4px;
  margin-bottom: 16px;
}

.status-warning {
  background: #ff950015;
  border: 1px solid #ff950040;
  border-radius: 10px;
  padding: 10px 14px;
  font-size: 13px;
  color: #FF9500;
  font-weight: 500;
  margin-bottom: 16px;
  text-align: center;
}

.status-info {
  display: flex;
  flex-direction: column;
  gap: 10px;
  align-items: flex-start;
  text-align: left;
}

.status-row {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  color: var(--tg-theme-text-color, #000000);
}

.status-icon {
  color: var(--tg-theme-hint-color, #999999);
  flex-shrink: 0;
}
</style>
