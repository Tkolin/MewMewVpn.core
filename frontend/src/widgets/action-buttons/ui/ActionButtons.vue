<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/entities/user'
import { AppButton } from '@/shared/ui'
import { copyToClipboard } from '@/shared/lib/clipboard'
import { hapticImpact } from '@/shared/lib/telegram'
import { Download, Wallet, Copy, Check } from 'lucide-vue-next'

const router = useRouter()
const userStore = useUserStore()
const copied = ref(false)

function goInstall() {
  hapticImpact('medium')
  router.push('/install')
}

function goTopup() {
  hapticImpact('medium')
  router.push('/topup')
}

async function handleCopyKey() {
  const url = userStore.connection?.subscription_url
  if (!url) return
  hapticImpact('medium')
  const ok = await copyToClipboard(url)
  if (ok) {
    copied.value = true
    setTimeout(() => { copied.value = false }, 2000)
  }
}
</script>

<template>
  <div class="action-buttons">
    <AppButton variant="secondary" size="lg" @click="handleCopyKey">
      <component :is="copied ? Check : Copy" :size="20" />
      {{ copied ? 'Скопировано!' : 'Скопировать ключ' }}
    </AppButton>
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
</style>
