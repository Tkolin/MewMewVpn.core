<script setup lang="ts">
import { ref } from 'vue'
import { copyToClipboard } from '@/shared/lib/clipboard'
import { Copy, Check } from 'lucide-vue-next'

const props = defineProps<{
  link: string
}>()

const copied = ref(false)

async function copy() {
  const ok = await copyToClipboard(props.link)
  if (ok) {
    copied.value = true
    setTimeout(() => { copied.value = false }, 2000)
  }
}
</script>

<template>
  <div class="referral-link">
    <div class="referral-link__value">{{ link }}</div>
    <button class="referral-link__copy" @click="copy">
      <component :is="copied ? Check : Copy" :size="18" />
      {{ copied ? 'Скопировано!' : 'Копировать' }}
    </button>
  </div>
</template>

<style scoped>
.referral-link {
  background: var(--tg-theme-secondary-bg-color, #f0f0f0);
  border-radius: 12px;
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.referral-link__value {
  font-size: 14px;
  color: var(--tg-theme-text-color, #000000);
  word-break: break-all;
  font-family: monospace;
}

.referral-link__copy {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  border-radius: 8px;
  border: none;
  background: var(--tg-theme-button-color, #2678b6);
  color: var(--tg-theme-button-text-color, #ffffff);
  font-size: 14px;
  font-weight: 500;
  font-family: inherit;
  cursor: pointer;
  align-self: flex-end;
  -webkit-tap-highlight-color: transparent;
  transition: transform 0.1s ease;
}

.referral-link__copy:active {
  transform: scale(0.97);
}
</style>
