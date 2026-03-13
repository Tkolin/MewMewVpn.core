<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import type { Platform } from '@/shared/config/constants'
import { AppButton } from '@/shared/ui'
import { showBackButton, onBackButtonClick, offBackButtonClick } from '@/shared/lib/telegram'
import { useUserStore } from '@/entities/user'
import { StepCard, useInstallSteps } from '@/features/install'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const platform = computed(() => (route.query.platform as Platform) || 'android')
const vlessLink = computed(() => userStore.connection?.subscription_url || '')

const currentStep = ref(0)

const { steps, totalSteps } = useInstallSteps(
  () => platform.value,
  () => vlessLink.value,
)

const progress = computed(() => ((currentStep.value + 1) / totalSteps.value) * 100)
const isFinal = computed(() => currentStep.value === totalSteps.value - 1)
const currentStepData = computed(() => steps.value[currentStep.value])

const platformNames: Record<Platform, string> = {
  ios: 'iPhone',
  android: 'Android',
  windows: 'Windows',
  macos: 'macOS',
  linux: 'Linux',
}

function goBack() {
  if (currentStep.value > 0) {
    currentStep.value--
  } else {
    router.back()
  }
}

function nextStep() {
  if (currentStep.value < totalSteps.value - 1) {
    currentStep.value++
  }
}

function goHome() {
  router.push('/')
}

onMounted(() => {
  showBackButton()
  onBackButtonClick(goBack)
  if (!userStore.connection) {
    userStore.fetchConnection()
  }
})

onUnmounted(() => {
  offBackButtonClick(goBack)
})
</script>

<template>
  <div class="steps-page">
    <div class="steps-page__header">
      <h1 class="steps-page__title">Установка на {{ platformNames[platform] }}</h1>
      <div class="steps-page__progress-info">
        Шаг {{ currentStep + 1 }} из {{ totalSteps }}
      </div>
      <div class="steps-page__progress-bar">
        <div class="steps-page__progress-fill" :style="{ width: progress + '%' }" />
      </div>
    </div>

    <Transition name="step" mode="out-in">
      <StepCard
        :key="currentStep"
        :step="currentStepData"
        :is-final="isFinal"
        @done="goHome"
      />
    </Transition>

    <div v-if="!isFinal" class="steps-page__footer">
      <AppButton variant="primary" size="lg" @click="nextStep">
        Далее
      </AppButton>
    </div>
  </div>
</template>

<style scoped>
.steps-page {
  display: flex;
  flex-direction: column;
  gap: 24px;
  padding: 16px;
  min-height: 100vh;
  box-sizing: border-box;
}

.steps-page__header {
  animation: fadeSlideUp 0.3s ease both;
}

.steps-page__title {
  font-size: 22px;
  font-weight: 700;
  color: var(--tg-theme-text-color, #000000);
  margin: 0 0 12px;
}

.steps-page__progress-info {
  font-size: 13px;
  color: var(--tg-theme-hint-color, #999999);
  margin-bottom: 8px;
}

.steps-page__progress-bar {
  height: 4px;
  background: var(--tg-theme-secondary-bg-color, #e0e0e0);
  border-radius: 2px;
  overflow: hidden;
}

.steps-page__progress-fill {
  height: 100%;
  background: var(--tg-theme-button-color, #2678b6);
  border-radius: 2px;
  transition: width 0.3s ease;
}

.steps-page__footer {
  margin-top: auto;
  padding-bottom: 16px;
}

.step-enter-active,
.step-leave-active {
  transition: all 0.25s ease;
}

.step-enter-from {
  opacity: 0;
  transform: translateX(24px);
}

.step-leave-to {
  opacity: 0;
  transform: translateX(-24px);
}

@keyframes fadeSlideUp {
  from { opacity: 0; transform: translateY(12px); }
  to { opacity: 1; transform: translateY(0); }
}
</style>
