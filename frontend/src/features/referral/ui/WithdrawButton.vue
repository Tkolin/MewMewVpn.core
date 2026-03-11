<script setup lang="ts">
import { AppButton } from '@/shared/ui'
import { SUPPORT_BOT } from '@/shared/config/constants'
import { openTelegramLink } from '@/shared/lib/telegram'
import { MessageCircle } from 'lucide-vue-next'

function openSupport() {
  openTelegramLink(`https://t.me/${SUPPORT_BOT}`)
}
</script>

<template>
  <AppButton variant="secondary" size="md" @click="openSupport">
    <MessageCircle :size="18" />
    Связаться для вывода
  </AppButton>
</template>
