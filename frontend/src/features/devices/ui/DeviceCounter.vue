<script setup lang="ts">
import { Minus, Plus } from 'lucide-vue-next'
import { hapticImpact } from '@/shared/lib/telegram'

const props = defineProps<{
  count: number
  loading: boolean
}>()

const emit = defineEmits<{
  add: []
  remove: []
}>()

function handleRemove() {
  if (props.count <= 0) return
  hapticImpact('medium')
  emit('remove')
}

function handleAdd() {
  hapticImpact('medium')
  emit('add')
}
</script>

<template>
  <div class="device-counter">
    <button
      class="counter-btn"
      :disabled="count <= 0 || loading"
      @click="handleRemove"
    >
      <Minus :size="20" />
    </button>

    <span class="counter-value">{{ count }}</span>

    <button
      class="counter-btn"
      :disabled="loading"
      @click="handleAdd"
    >
      <Plus :size="20" />
    </button>
  </div>
</template>

<style scoped>
.device-counter {
  display: flex;
  align-items: center;
  gap: 20px;
  justify-content: center;
}

.counter-btn {
  width: 44px;
  height: 44px;
  border-radius: 12px;
  border: none;
  background: var(--tg-theme-button-color, #2678b6);
  color: var(--tg-theme-button-text-color, #ffffff);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: transform 0.1s ease, opacity 0.15s ease;
  -webkit-tap-highlight-color: transparent;
}

.counter-btn:active:not(:disabled) {
  transform: scale(0.93);
}

.counter-btn:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}

.counter-value {
  font-size: 28px;
  font-weight: 700;
  color: var(--tg-theme-text-color, #000000);
  min-width: 48px;
  text-align: center;
}
</style>
