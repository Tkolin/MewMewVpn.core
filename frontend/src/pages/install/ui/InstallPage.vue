<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import type { Platform } from '@/shared/config/constants'
import { AppButton } from '@/shared/ui'
import { showBackButton, onBackButtonClick, offBackButtonClick } from '@/shared/lib/telegram'
import { DeviceSelector } from '@/features/install'
import { detectPlatform } from '../model/useDeviceDetect'

const router = useRouter()
const detected = detectPlatform()
const selectedPlatform = ref<Platform>(detected)

function goBack() {
  router.back()
}

onMounted(() => {
  showBackButton()
  onBackButtonClick(goBack)
})

onUnmounted(() => {
  offBackButtonClick(goBack)
})

function goNext() {
  router.push({
    path: '/install/steps',
    query: { platform: selectedPlatform.value },
  })
}
</script>

<template>
  <div class="install-page">
    <div class="install-page__header">
      <h1 class="install-page__title">Установка VPN</h1>
      <p class="install-page__subtitle">Мы определили ваше устройство:</p>
    </div>

    <DeviceSelector
      v-model="selectedPlatform"
      :detected="detected"
    />

    <div class="install-page__footer">
      <AppButton variant="primary" size="lg" @click="goNext">
        Далее
      </AppButton>
    </div>
  </div>
</template>

<style scoped>
.install-page {
  display: flex;
  flex-direction: column;
  gap: 24px;
  padding: 16px;
  min-height: 100vh;
  box-sizing: border-box;
}

.install-page__header {
  animation: fadeSlideUp 0.3s ease both;
}

.install-page__title {
  font-size: 28px;
  font-weight: 700;
  color: var(--tg-theme-text-color, #000000);
  margin: 0 0 8px;
}

.install-page__subtitle {
  font-size: 15px;
  color: var(--tg-theme-hint-color, #999999);
  margin: 0;
}

.install-page__footer {
  margin-top: auto;
  padding-bottom: 16px;
}

@keyframes fadeSlideUp {
  from { opacity: 0; transform: translateY(12px); }
  to { opacity: 1; transform: translateY(0); }
}
</style>
