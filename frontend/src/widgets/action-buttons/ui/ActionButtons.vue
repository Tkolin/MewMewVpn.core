<script setup lang="ts">
import { hapticImpact } from '@/shared/lib/telegram'
import { AppButton } from '@/shared/ui'
import { Download, Wallet } from 'lucide-vue-next'
import { useRouter } from 'vue-router'

const router = useRouter()

function goInstall() {
  hapticImpact('medium')
  router.push('/install')
}

function goTopup() {
  hapticImpact('medium')
  router.push('/topup')
}
</script>

<template>
  <div class="action-buttons">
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
</style>
