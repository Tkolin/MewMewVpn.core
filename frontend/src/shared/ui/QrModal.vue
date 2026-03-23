<script setup lang="ts">
import { detectPlatform } from '@/pages/install/model/useDeviceDetect';
import QrcodeVue from 'qrcode.vue';
import { computed } from 'vue';
import { PLATFORM_CONFIGS } from '../config/constants';
import { hapticImpact, openLink } from '../lib/telegram';
import AppSheet from './AppSheet.vue';

defineProps<{
  open: boolean
  value: string
  title?: string
}>()

const platform = detectPlatform()
const platformConfig = computed(() => PLATFORM_CONFIGS[platform])

function openAppStore() {
  hapticImpact('light')
  const firstLink = platformConfig.value.install.links[0]
  if (firstLink) {
    openLink(firstLink.url)
  }
}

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
      <p class="qr-modal__hint">Отсканируйте QR-код камерой<br> в приложении
         <a href="#" class="qr-modal__app-link" @click.prevent="openAppStore">
          {{ platformConfig.app }}
        </a>
      </p>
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

.qr-modal__app-link {
  color: var(--tg-theme-link-color, #2678b6);
  text-decoration: none;
}
</style>
