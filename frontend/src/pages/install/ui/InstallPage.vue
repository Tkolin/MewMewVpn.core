<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import type { Platform } from '@/shared/config/constants'
import { PLATFORM_CONFIGS, buildDeepLink } from '@/shared/config/constants'
import { AppButton, AppSheet, QrModal } from '@/shared/ui'
import { showBackButton, onBackButtonClick, offBackButtonClick, hapticImpact, hapticNotification, openLink } from '@/shared/lib/telegram'
import { copyToClipboard } from '@/shared/lib/clipboard'
import { DeviceSelector } from '@/features/install'
import { useUserStore } from '@/entities/user'
import { detectPlatform } from '../model/useDeviceDetect'
import { Copy, Check, QrCode, ExternalLink, Download, Zap, Wifi } from 'lucide-vue-next'

const router = useRouter()
const userStore = useUserStore()
const detected = detectPlatform()
const selectedPlatform = ref<Platform>(detected)
const copied = ref(false)
const showQrModal = ref(false)
const showKeyModal = ref(false)
const copyAttempts = ref(0)

const config = computed(() => PLATFORM_CONFIGS[selectedPlatform.value])
const subscriptionUrl = computed(() => userStore.connection?.subscription_url || '')
const deepLink = computed(() => buildDeepLink(selectedPlatform.value, subscriptionUrl.value))

function goBack() {
  router.back()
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

function openAppLink(url: string) {
  hapticImpact('light')
  openLink(url)
}

function openDeepLink() {
  if (!deepLink.value) return
  hapticImpact('medium')
  openLink(deepLink.value)
}

function openKeyModal() {
  hapticNotification('warning')
  showKeyModal.value = true
}

async function copyLink() {
  if (!subscriptionUrl.value) return
  hapticImpact('medium')
  copyAttempts.value++

  if (copyAttempts.value >= 3) {
    copyAttempts.value = 0
    openKeyModal()
    return
  }

  const ok = await copyToClipboard(subscriptionUrl.value)
  if (ok) {
    copied.value = true
    copyAttempts.value = 0
    hapticNotification('success')
    setTimeout(() => { copied.value = false }, 2000)
  } else {
    openKeyModal()
  }
}

function selectAll(event: Event) {
  const el = event.target as HTMLTextAreaElement
  el.select()
}
</script>

<template>
  <div class="install-page">
    <div class="install-page__header">
      <h1 class="install-page__title">Установка VPN</h1>
      <p class="install-page__subtitle">Выберите устройство:</p>
    </div>

    <DeviceSelector
      v-model="selectedPlatform"
      :detected="detected"
    />

    <!-- Section 1: Install App -->
    <div class="install-section">
      <div class="install-section__header">
        <span class="install-section__number">
          <Download :size="16" />
        </span>
        <h2 class="install-section__title">Установка {{ config.app }}</h2>
      </div>
      <p class="install-section__desc">{{ config.install.description }}</p>
      <div class="install-section__links">
        <AppButton
          v-for="link in config.install.links"
          :key="link.url"
          :variant="link.secondary ? 'secondary' : 'primary'"
          size="md"
          @click="openAppLink(link.url)"
        >
          <ExternalLink :size="16" />
          {{ link.label }}
        </AppButton>
      </div>
    </div>

    <!-- Section 2: Add Subscription -->
    <div v-if="subscriptionUrl" class="install-section">
      <div class="install-section__header">
        <span class="install-section__number">
          <Zap :size="16" />
        </span>
        <h2 class="install-section__title">Добавление подписки</h2>
      </div>
      <p class="install-section__desc">{{ config.subscription.description }}</p>

      <AppButton
        v-if="deepLink"
        variant="primary"
        size="lg"
        @click="openDeepLink"
      >
        Добавить подписку в {{ config.app }}
      </AppButton>

      <p v-if="config.subscription.fallbackDescription" class="install-section__fallback">
        {{ config.subscription.fallbackDescription }}
      </p>

      <div class="install-section__copy-row">
        <button class="copy-btn" @click="copyLink">
          <component :is="copied ? Check : Copy" :size="16" />
          {{ copied ? 'Скопировано!' : 'Скопировать ссылку' }}
        </button>
        <button class="qr-btn" @click="showQrModal = true">
          <QrCode :size="18" />
        </button>
      </div>
    </div>

    <!-- Section 3: Connection -->
    <div class="install-section">
      <div class="install-section__header">
        <span class="install-section__number">
          <Wifi :size="16" />
        </span>
        <h2 class="install-section__title">Подключение</h2>
      </div>
      <p class="install-section__desc">{{ config.connection }}</p>
    </div>

    <QrModal
      :open="showQrModal"
      :value="subscriptionUrl"
      title="QR-код подписки"
      @close="showQrModal = false"
    />

    <AppSheet :open="showKeyModal" title="Ссылка подписки" @close="showKeyModal = false">
      <p class="key-modal-hint">Выделите и скопируйте ссылку вручную:</p>
      <textarea
        class="key-modal-textarea"
        readonly
        :value="subscriptionUrl"
        @focus="selectAll"
        @click="selectAll"
      />
    </AppSheet>
  </div>
</template>

<style scoped>
.install-page {
  display: flex;
  flex-direction: column;
  gap: 20px;
  padding: 16px;
  padding-bottom: 32px;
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

.install-section {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 16px;
  background: var(--tg-theme-secondary-bg-color, #f0f0f0);
  border-radius: 14px;
}

.install-section__header {
  display: flex;
  align-items: center;
  gap: 10px;
}

.install-section__number {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border-radius: 8px;
  background: var(--tg-theme-button-color, #2678b6);
  color: var(--tg-theme-button-text-color, #ffffff);
  flex-shrink: 0;
}

.install-section__title {
  font-size: 17px;
  font-weight: 600;
  color: var(--tg-theme-text-color, #000000);
  margin: 0;
}

.install-section__desc {
  font-size: 14px;
  line-height: 1.5;
  color: var(--tg-theme-hint-color, #999999);
  margin: 0;
}

.install-section__links {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.install-section__fallback {
  font-size: 13px;
  line-height: 1.4;
  color: var(--tg-theme-hint-color, #999999);
  margin: 0;
  padding: 10px 12px;
  background: var(--tg-theme-bg-color, #ffffff);
  border-radius: 10px;
}

.install-section__copy-row {
  display: flex;
  gap: 8px;
}

.copy-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  flex: 1;
  padding: 10px 16px;
  border: 1.5px solid var(--tg-theme-button-color, #2678b6);
  border-radius: 10px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  background: transparent;
  color: var(--tg-theme-button-color, #2678b6);
  transition: transform 0.1s ease;
  -webkit-tap-highlight-color: transparent;
}

.copy-btn:active {
  transform: scale(0.97);
}

.qr-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 42px;
  flex-shrink: 0;
  border: 1.5px solid var(--tg-theme-button-color, #2678b6);
  border-radius: 10px;
  background: transparent;
  color: var(--tg-theme-button-color, #2678b6);
  cursor: pointer;
  transition: transform 0.1s ease;
  -webkit-tap-highlight-color: transparent;
}

.qr-btn:active {
  transform: scale(0.95);
}

.key-modal-hint {
  font-size: 14px;
  color: var(--tg-theme-hint-color, #999999);
  margin-bottom: 12px;
}

.key-modal-textarea {
  width: 100%;
  min-height: 80px;
  padding: 12px;
  font-size: 13px;
  font-family: monospace;
  color: var(--tg-theme-text-color, #000000);
  background: var(--tg-theme-secondary-bg-color, #f0f0f0);
  border: 1px solid var(--tg-theme-hint-color, #cccccc);
  border-radius: 10px;
  resize: none;
  word-break: break-all;
  box-sizing: border-box;
}

@keyframes fadeSlideUp {
  from { opacity: 0; transform: translateY(12px); }
  to { opacity: 1; transform: translateY(0); }
}
</style>
