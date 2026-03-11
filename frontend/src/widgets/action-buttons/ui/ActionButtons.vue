<script setup lang="ts">
import { useRouter } from 'vue-router'
import { AppButton } from '@/shared/ui'
import { hapticImpact } from '@/shared/lib/telegram'
import { Download, Wallet } from 'lucide-vue-next'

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
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}
</style>
