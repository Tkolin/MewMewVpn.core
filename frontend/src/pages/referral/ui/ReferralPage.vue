<script setup lang="ts">
import { onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { AppButton, AppSkeleton } from '@/shared/ui'
import {
  showBackButton,
  onBackButtonClick,
  offBackButtonClick,
  hapticImpact,
} from '@/shared/lib/telegram'
import {
  ReferralStatsView,
  ReferralLink,
  WithdrawButton,
  useReferral,
} from '@/features/referral'
import { Share2 } from 'lucide-vue-next'

const router = useRouter()
const { stats, loading, fetchStats } = useReferral()

function goBack() {
  router.back()
}

function shareLink() {
  if (!stats.value) return
  hapticImpact('medium')
  const text = `Подключайся к VPN по моей ссылке и получи бонус! ${stats.value.referral_link}`
  window.Telegram?.WebApp?.switchInlineQuery?.(text, ['users', 'groups', 'channels'])
}

onMounted(() => {
  showBackButton()
  onBackButtonClick(goBack)
  fetchStats()
})

onUnmounted(() => {
  offBackButtonClick(goBack)
})
</script>

<template>
  <div class="referral-page">
    <h1 class="referral-title">Рефералы</h1>

    <div v-if="loading" class="referral-skeleton">
      <AppSkeleton width="100%" height="100px" />
      <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px">
        <AppSkeleton width="100%" height="70px" />
        <AppSkeleton width="100%" height="70px" />
      </div>
      <AppSkeleton width="100%" height="60px" />
    </div>

    <template v-else-if="stats">
      <ReferralStatsView
        :total-earned="stats.total_earned"
        :referrals-count="stats.referrals_count"
        :percent="stats.percent"
        class="referral-section"
      />

      <div class="referral-section">
        <h2 class="section-title">Ваша ссылка</h2>
        <ReferralLink :link="stats.referral_link" />
      </div>

      <AppButton variant="primary" size="lg" class="referral-section" @click="shareLink">
        <Share2 :size="18" />
        Поделиться ссылкой
      </AppButton>

      <WithdrawButton class="referral-section" />

      <p class="referral-hint referral-section">
        Вы получаете {{ stats.percent }}% от каждого пополнения вашего реферала.
        Приглашайте друзей и зарабатывайте!
      </p>
    </template>
  </div>
</template>

<style scoped>
.referral-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 16px;
  min-height: 100vh;
  box-sizing: border-box;
}

.referral-title {
  font-size: 28px;
  font-weight: 700;
  color: var(--tg-theme-text-color, #000000);
  margin: 0;
  animation: fadeSlideUp 0.3s ease both;
}

.referral-skeleton {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.referral-section {
  animation: fadeSlideUp 0.35s ease both;
}

.referral-section:nth-child(3) { animation-delay: 0.05s; }
.referral-section:nth-child(4) { animation-delay: 0.1s; }
.referral-section:nth-child(5) { animation-delay: 0.15s; }
.referral-section:nth-child(6) { animation-delay: 0.2s; }

.section-title {
  font-size: 17px;
  font-weight: 600;
  color: var(--tg-theme-text-color, #000000);
  margin: 0 0 10px;
}

.referral-hint {
  font-size: 14px;
  line-height: 1.5;
  color: var(--tg-theme-hint-color, #999999);
  margin: 0;
  text-align: center;
}

@keyframes fadeSlideUp {
  from { opacity: 0; transform: translateY(12px); }
  to { opacity: 1; transform: translateY(0); }
}
</style>
