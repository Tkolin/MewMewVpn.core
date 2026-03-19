<script setup lang="ts">
import QrcodeVue from 'qrcode.vue'
import AppSheet from './AppSheet.vue'

defineProps<{
  open: boolean
  value: string
  title?: string
}>()

const emit = defineEmits<{
  close: []
}>()
</script>

<template>
  <AppSheet :open="open" :title="title || 'QR-код'" @close="emit('close')">
    <div class="qr-modal">
      <div class="qr-modal__code">
        <QrcodeVue :value="value" :size="220" level="M" render-as="svg" />
      </div>
      <p class="qr-modal__hint">Отсканируйте QR-код камерой<br>или в приложении Hiddify</p>
    </div>
  </AppSheet>
</template>

<style scoped>
.qr-modal {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
  padding: 8px 0;
}

.qr-modal__code {
  background: #ffffff;
  padding: 16px;
  border-radius: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.qr-modal__hint {
  font-size: 13px;
  color: var(--tg-theme-hint-color, #999999);
  text-align: center;
  margin: 0;
}
</style>
