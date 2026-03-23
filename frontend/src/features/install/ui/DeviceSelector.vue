<script setup lang="ts">
import { hapticSelection } from '@/shared/lib/telegram'
import type { Platform } from '@/shared/config/constants'
import { PLATFORM_CONFIGS } from '@/shared/config/constants'

defineProps<{
  modelValue: Platform
  detected: Platform
}>()

const emit = defineEmits<{
  'update:modelValue': [value: Platform]
}>()

const platforms = (Object.keys(PLATFORM_CONFIGS) as Platform[]).map((key) => ({
  key,
  emoji: PLATFORM_CONFIGS[key].emoji,
  label: PLATFORM_CONFIGS[key].label,
}))

function select(platform: Platform) {
  hapticSelection()
  emit('update:modelValue', platform)
}
</script>

<template>
  <div class="device-selector">
    <div class="device-grid">
      <button
        v-for="p in platforms"
        :key="p.key"
        :class="['device-btn', { 'device-btn--active': modelValue === p.key }]"
        @click="select(p.key)"
      >
        <span class="device-btn__emoji">{{ p.emoji }}</span>
        <span class="device-btn__label">{{ p.label }}</span>
        <span v-if="p.key === detected" class="device-btn__detected">авто</span>
      </button>
    </div>
  </div>
</template>

<style scoped>
.device-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
}

.device-btn {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 12px 4px;
  border-radius: 12px;
  border: 1.5px solid var(--tg-theme-hint-color, #cccccc);
  background: transparent;
  cursor: pointer;
  transition: all 0.15s ease;
  -webkit-tap-highlight-color: transparent;
  position: relative;
}

.device-btn:active {
  transform: scale(0.97);
}

.device-btn--active {
  border-color: var(--tg-theme-button-color, #2678b6);
  background: var(--tg-theme-button-color, #2678b6);
}

.device-btn__emoji {
  font-size: 24px;
  line-height: 1;
}

.device-btn__label {
  font-size: 11px;
  font-weight: 500;
  color: var(--tg-theme-text-color, #000000);
  white-space: nowrap;
}

.device-btn--active .device-btn__label {
  color: var(--tg-theme-button-text-color, #ffffff);
}

.device-btn__detected {
  position: absolute;
  top: 3px;
  right: 3px;
  font-size: 8px;
  padding: 1px 4px;
  border-radius: 4px;
  background: var(--tg-theme-button-color, #2678b6);
  color: var(--tg-theme-button-text-color, #ffffff);
}

.device-btn--active .device-btn__detected {
  background: var(--tg-theme-button-text-color, #ffffff);
  color: var(--tg-theme-button-color, #2678b6);
}
</style>
