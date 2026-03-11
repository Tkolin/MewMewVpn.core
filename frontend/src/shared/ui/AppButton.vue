<script setup lang="ts">
import { hapticImpact } from '@/shared/lib/telegram'

const props = withDefaults(defineProps<{
  variant?: 'primary' | 'secondary' | 'ghost'
  size?: 'sm' | 'md' | 'lg'
  disabled?: boolean
  loading?: boolean
  block?: boolean
}>(), {
  variant: 'primary',
  size: 'md',
  disabled: false,
  loading: false,
  block: true,
})

const emit = defineEmits<{
  click: [e: MouseEvent]
}>()

function handleClick(e: MouseEvent) {
  if (props.disabled || props.loading) return
  hapticImpact('light')
  emit('click', e)
}
</script>

<template>
  <button
    :class="[
      'app-button',
      `app-button--${variant}`,
      `app-button--${size}`,
      { 'app-button--block': block, 'app-button--disabled': disabled || loading },
    ]"
    :disabled="disabled || loading"
    @click="handleClick"
  >
    <span v-if="loading" class="app-button__spinner" />
    <slot v-else />
  </button>
</template>

<style scoped>
.app-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  border: none;
  cursor: pointer;
  font-family: inherit;
  font-weight: 600;
  border-radius: 12px;
  transition: transform 0.1s ease, opacity 0.15s ease;
  -webkit-tap-highlight-color: transparent;
  user-select: none;
}

.app-button:active:not(.app-button--disabled) {
  transform: scale(0.97);
}

.app-button--block {
  width: 100%;
}

.app-button--primary {
  background: var(--tg-theme-button-color, #2678b6);
  color: var(--tg-theme-button-text-color, #ffffff);
}

.app-button--secondary {
  background: transparent;
  color: var(--tg-theme-button-color, #2678b6);
  border: 1.5px solid var(--tg-theme-button-color, #2678b6);
}

.app-button--ghost {
  background: transparent;
  color: var(--tg-theme-text-color, #000000);
}

.app-button--sm {
  padding: 8px 16px;
  font-size: 13px;
}

.app-button--md {
  padding: 12px 20px;
  font-size: 15px;
}

.app-button--lg {
  padding: 16px 24px;
  font-size: 17px;
}

.app-button--disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.app-button__spinner {
  width: 20px;
  height: 20px;
  border: 2px solid currentColor;
  border-top-color: transparent;
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}
</style>
