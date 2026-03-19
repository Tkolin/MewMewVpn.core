<script setup lang="ts">
import { useUserStore } from '@/entities/user'
import { detectPlatform } from '@/pages/install/model/useDeviceDetect'
import { INSTALL_LINKS } from '@/shared/config/constants'
import { copyToClipboard } from '@/shared/lib/clipboard'
import { hapticImpact, hapticNotification, openLink } from '@/shared/lib/telegram'
import { AppButton, AppSheet, QrModal } from '@/shared/ui'
import { Check, Copy, Download, QrCode, Wallet } from 'lucide-vue-next'
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()
const userStore = useUserStore()
const copied = ref(false)
const showKeyModal = ref(false)
const showQrModal = ref(false)
const showHiddifyModal = ref(false)
const copyAttempts = ref(0)

function goInstall() {
  hapticImpact('medium')
  router.push('/install')
}

function goTopup() {
  hapticImpact('medium')
  router.push('/topup')
}

function openKeyModal() {
  hapticNotification('warning')
  showKeyModal.value = true
}

async function handleCopyKey() {
  const url = userStore.connection?.subscription_url
  if (!url) return
  hapticImpact('medium')
  copyAttempts.value++

  if (copyAttempts.value >= 3) {
    copyAttempts.value = 0
    openKeyModal()
    return
  }

  const ok = await copyToClipboard(url)
  if (ok) {
    copied.value = true
    copyAttempts.value = 0
    showHiddifyModal.value = true
    setTimeout(() => { copied.value = false }, 2000)
  } else {
    openKeyModal()
  }
}

function selectAll(event: Event) {
  const el = event.target as HTMLTextAreaElement
  el.select()
}

const platform = detectPlatform()
const hiddifyLink = computed(() => INSTALL_LINKS[platform])

function openHiddify() {
  hapticImpact('light')
  openLink(hiddifyLink.value.store)
}
</script>

<template>
  <div class="action-buttons">
    <div class="action-buttons__copy-row">
      <AppButton variant="secondary" size="lg" @click="handleCopyKey">
        <component :is="copied ? Check : Copy" :size="20" />
        {{ copied ? 'Скопировано!' : 'Скопировать ключ' }}
      </AppButton>
      <button class="action-buttons__qr-btn" @click="showQrModal = true">
        <QrCode :size="22" />
      </button>
    </div>

    <AppSheet :open="showKeyModal" title="Ключ подписки" @close="showKeyModal = false">
      <p class="key-modal-hint">Выделите и скопируйте ключ вручную:</p>
      <textarea
        class="key-modal-textarea"
        readonly
        :value="userStore.connection?.subscription_url"
        @focus="selectAll"
        @click="selectAll"
      />
    </AppSheet>

    <QrModal
      :open="showQrModal"
      :value="userStore.connection?.subscription_url || ''"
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

    <AppButton variant="secondary" size="lg" @click="goInstall">
      <Download :size="20" />
      Установить
    </AppButton>
    <AppButton variant="primary" size="lg" @click="goTopup">
      <Wallet :size="20" />
      Пополнить
    </AppButton>
  </div>
</template>

<style scoped>
.action-buttons {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.action-buttons__copy-row {
  display: flex;
  gap: 8px;
}

.action-buttons__copy-row .app-button {
  flex: 1;
  min-width: 0;
}

.action-buttons__qr-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 52px;
  flex-shrink: 0;
  border: 1.5px solid var(--tg-theme-button-color, #2678b6);
  border-radius: 12px;
  background: transparent;
  color: var(--tg-theme-button-color, #2678b6);
  cursor: pointer;
  transition: transform 0.1s ease;
  -webkit-tap-highlight-color: transparent;
}

.action-buttons__qr-btn:active {
  transform: scale(0.95);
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
}
</style>
