<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/entities/user'
import { AppButton, AppSheet } from '@/shared/ui'
import { copyToClipboard } from '@/shared/lib/clipboard'
import { hapticImpact, hapticNotification } from '@/shared/lib/telegram'
import { Download, Wallet, Copy, Check } from 'lucide-vue-next'

const router = useRouter()
const userStore = useUserStore()
const copied = ref(false)
const showKeyModal = ref(false)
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
  <div class="action-buttons">
    <AppButton variant="secondary" size="lg" @click="handleCopyKey">
      <component :is="copied ? Check : Copy" :size="20" />
      {{ copied ? 'Скопировано!' : 'Скопировать ключ' }}
    </AppButton>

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
    <AppButton variant="secondary" size="lg" @click="goInstall">
      <Download :size="20" />
      Установить
    </AppButton>
    <AppButton variant="primary" size="lg" class="action-buttons__topup" @click="goTopup">
      <Wallet :size="20" />
      Пополнить
    </AppButton>
  </div>
</template>

<style scoped>
.action-buttons {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}

.action-buttons__topup {
  grid-column: 1 / -1;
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
