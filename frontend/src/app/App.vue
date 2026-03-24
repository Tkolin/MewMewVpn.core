<script setup lang="ts">
import { onMounted, onUnmounted } from 'vue'
import { useUserStore } from '@/entities/user'
import { expandApp, openTelegramLink } from '@/shared/lib/telegram'
import { AppButton } from '@/shared/ui'
import { BOT_USERNAME } from '@/shared/config/constants'
import { isDemo } from '@/shared/lib/demo'
import { MessageCircle } from 'lucide-vue-next'

const userStore = useUserStore()

function onVisibilityChange() {
  if (document.visibilityState === 'visible' && userStore.user) {
    userStore.refresh().catch(() => {})
  }
}

onMounted(async () => {
  expandApp()
  document.addEventListener('visibilitychange', onVisibilityChange)
  try {
    await userStore.fetchUser()
  } catch {
    // handled via store state
  }
})

onUnmounted(() => {
  document.removeEventListener('visibilitychange', onVisibilityChange)
})

function openBot() {
  openTelegramLink(`https://t.me/${BOT_USERNAME}?start=1`)
}
</script>

<template>
  <!-- Demo banner -->
  <div v-if="isDemo" class="demo-banner">
    Демо-режим — данные ненастоящие
  </div>

  <!-- User not registered -->
  <div v-if="!isDemo && userStore.notFound" class="not-registered">
    <div class="not-registered__content">
      <MessageCircle :size="64" class="not-registered__icon" />
      <h1 class="not-registered__title">Добро пожаловать!</h1>
      <p class="not-registered__text">
        Для начала работы напишите <strong>/start</strong> боту в Telegram
      </p>
      <AppButton variant="primary" size="lg" @click="openBot">
        Открыть бота
      </AppButton>
    </div>
  </div>

  <!-- Loading -->
  <div v-else-if="!isDemo && userStore.loading" class="app-loading">
    <span class="app-loading__spinner" />
  </div>

  <!-- Error (non-404) -->
  <div v-else-if="!isDemo && userStore.error && !userStore.user" class="not-registered">
    <div class="not-registered__content">
      <p class="not-registered__text">{{ userStore.error }}</p>
      <AppButton variant="primary" @click="userStore.fetchUser().catch(() => {})">
        Повторить
      </AppButton>
    </div>
  </div>

  <!-- App content -->
  <RouterView v-else v-slot="{ Component, route }">
    <Transition :name="route.meta.transition as string || 'page'" mode="out-in">
      <component :is="Component" :key="route.path" />
    </Transition>
  </RouterView>
</template>

<style>
.page-enter-active,
.page-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}

.page-enter-from {
  opacity: 0;
  transform: translateX(16px);
}

.page-leave-to {
  opacity: 0;
  transform: translateX(-16px);
}

.not-registered {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  padding: 24px;
  box-sizing: border-box;
}

.not-registered__content {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
  text-align: center;
  max-width: 320px;
}

.not-registered__icon {
  color: var(--tg-theme-button-color, #2678b6);
  opacity: 0.8;
}

.not-registered__title {
  font-size: 22px;
  font-weight: 700;
  color: var(--tg-theme-text-color, #000000);
  margin: 0;
}

.not-registered__text {
  font-size: 15px;
  line-height: 1.5;
  color: var(--tg-theme-hint-color, #999999);
  margin: 0;
}

.not-registered__text strong {
  color: var(--tg-theme-text-color, #000000);
}

.app-loading {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
}

.app-loading__spinner {
  width: 32px;
  height: 32px;
  border: 3px solid var(--tg-theme-button-color, #2678b6);
  border-top-color: transparent;
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.demo-banner {
  position: sticky;
  top: 0;
  z-index: 1000;
  padding: 6px 16px;
  background: #ff9500;
  color: #ffffff;
  font-size: 13px;
  font-weight: 600;
  text-align: center;
}
</style>
