<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import type { Platform } from '@/shared/config/constants'
import { INSTALL_LINKS } from '@/shared/config/constants'
import { AppButton, AppSheet, QrModal } from '@/shared/ui'
import { showBackButton, onBackButtonClick, offBackButtonClick, hapticImpact, hapticNotification, openLink } from '@/shared/lib/telegram'
import { copyToClipboard } from '@/shared/lib/clipboard'
import { DeviceSelector } from '@/features/install'
import { useUserStore } from '@/entities/user'
import { detectPlatform } from '../model/useDeviceDetect'
import { Copy, Check, QrCode } from 'lucide-vue-next'

const router = useRouter()
const userStore = useUserStore()
const detected = detectPlatform()
const selectedPlatform = ref<Platform>(detected)
const copied = ref(false)
const showQrModal = ref(false)
const showHiddifyModal = ref(false)

const hiddifyLink = computed(() => INSTALL_LINKS[detected])

const subscriptionUrl = computed(() => userStore.connection?.subscription_url || '')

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

function goNext() {
  router.push({
    path: '/install/steps',
    query: { platform: selectedPlatform.value },
  })
}

async function copyLink() {
  if (!subscriptionUrl.value) return
  hapticImpact('medium')
  const ok = await copyToClipboard(subscriptionUrl.value)
  if (ok) {
    copied.value = true
    hapticNotification('success')
    showHiddifyModal.value = true
    setTimeout(() => { copied.value = false }, 2000)
  }
}

function openHiddify() {
  hapticImpact('light')
  openLink(hiddifyLink.value.store)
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

    <div v-if="subscriptionUrl" class="install-page__copy-section">
      <p class="install-page__copy-hint">
        Если вы знаете, как настроить Hiddify, можете сразу скопировать ссылку для подключения:
      </p>
      <div class="install-page__copy-row">
        <button class="install-page__copy-btn" @click="copyLink">
          <component :is="copied ? Check : Copy" :size="16" />
          {{ copied ? 'Скопировано!' : 'Скопировать ссылку' }}
        </button>
        <button class="install-page__qr-btn" @click="showQrModal = true">
          <QrCode :size="18" />
        </button>
      </div>
    </div>

    <QrModal
      :open="showQrModal"
      :value="subscriptionUrl"
      title="QR-код ключа"
      @close="showQrModal = false"
    />

    <AppSheet :open="showHiddifyModal" title="Ключ скопирован!" @close="showHiddifyModal = false">
      <div class="hiddify-modal">
        <p class="hiddify-modal__hint">Вставьте ключ в приложение Hiddify</p>
        <AppButton variant="primary" size="lg" @click="openHiddify">
          Открыть Hiddify
        </AppButton>
      </div>
    </AppSheet>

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

.install-page__copy-section {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 14px 16px;
  background: var(--tg-theme-secondary-bg-color, #f0f0f0);
  border-radius: 14px;
}

.install-page__copy-hint {
  font-size: 13px;
  line-height: 1.4;
  color: var(--tg-theme-hint-color, #999999);
  margin: 0;
}

.install-page__copy-row {
  display: flex;
  gap: 8px;
}

.install-page__copy-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  flex: 1;
  padding: 10px 16px;
  border: none;
  border-radius: 10px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  background: var(--tg-theme-button-color, #2678b6);
  color: var(--tg-theme-button-text-color, #ffffff);
  transition: transform 0.1s ease;
  -webkit-tap-highlight-color: transparent;
}

.install-page__copy-btn:active {
  transform: scale(0.97);
}

.install-page__qr-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 42px;
  flex-shrink: 0;
  border: none;
  border-radius: 10px;
  background: var(--tg-theme-button-color, #2678b6);
  color: var(--tg-theme-button-text-color, #ffffff);
  cursor: pointer;
  transition: transform 0.1s ease;
  -webkit-tap-highlight-color: transparent;
}

.install-page__qr-btn:active {
  transform: scale(0.95);
}

.install-page__footer {
  margin-top: auto;
  padding-bottom: 16px;
}

.hiddify-modal {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
  padding: 8px 0;
}

.hiddify-modal__hint {
  font-size: 15px;
  color: var(--tg-theme-hint-color, #999999);
  text-align: center;
  margin: 0;
}

@keyframes fadeSlideUp {
  from { opacity: 0; transform: translateY(12px); }
  to { opacity: 1; transform: translateY(0); }
}
</style>
