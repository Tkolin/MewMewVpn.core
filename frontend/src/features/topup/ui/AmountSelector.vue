<script setup lang="ts">
import { ref } from 'vue'
import { TOPUP_PRESETS, MIN_TOPUP_AMOUNT, MAX_TOPUP_AMOUNT } from '@/shared/config/constants'
import { hapticSelection } from '@/shared/lib/telegram'
import { formatMoneyShort } from '@/shared/lib/formatters'

defineProps<{
  modelValue: number | null
}>()

const emit = defineEmits<{
  'update:modelValue': [value: number | null]
}>()

const customAmount = ref('')
const showCustom = ref(false)

function selectPreset(value: number) {
  hapticSelection()
  showCustom.value = false
  customAmount.value = ''
  emit('update:modelValue', value)
}

function onCustomInput(e: Event) {
  const target = e.target as HTMLInputElement
  const val = parseInt(target.value, 10)
  if (!isNaN(val) && val >= MIN_TOPUP_AMOUNT && val <= MAX_TOPUP_AMOUNT) {
    emit('update:modelValue', val)
  } else {
    emit('update:modelValue', null)
  }
}

function toggleCustom() {
  hapticSelection()
  showCustom.value = true
  emit('update:modelValue', null)
}
</script>

<template>
  <div class="amount-selector">
    <div class="amount-presets">
      <button
        v-for="preset in TOPUP_PRESETS"
        :key="preset"
        :class="['preset-btn', { 'preset-btn--active': modelValue === preset && !showCustom }]"
        @click="selectPreset(preset)"
      >
        {{ formatMoneyShort(preset) }}
      </button>
    </div>
    <button
      v-if="!showCustom"
      class="custom-toggle"
      @click="toggleCustom"
    >
      Другая сумма...
    </button>
    <div v-else class="custom-input-wrap">
      <input
        v-model="customAmount"
        type="number"
        :min="MIN_TOPUP_AMOUNT"
        :max="MAX_TOPUP_AMOUNT"
        placeholder="Введите сумму"
        class="custom-input"
        inputmode="numeric"
        @input="onCustomInput"
      />
      <span class="custom-input-suffix">₽</span>
    </div>
  </div>
</template>

<style scoped>
.amount-selector {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.amount-presets {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
}

.preset-btn {
  padding: 14px 8px;
  border-radius: 12px;
  border: 1.5px solid var(--tg-theme-hint-color, #cccccc);
  background: transparent;
  color: var(--tg-theme-text-color, #000000);
  font-size: 16px;
  font-weight: 600;
  font-family: inherit;
  cursor: pointer;
  transition: all 0.15s ease;
  -webkit-tap-highlight-color: transparent;
}

.preset-btn:active {
  transform: scale(0.97);
}

.preset-btn--active {
  border-color: var(--tg-theme-button-color, #2678b6);
  background: var(--tg-theme-button-color, #2678b6);
  color: var(--tg-theme-button-text-color, #ffffff);
}

.custom-toggle {
  padding: 14px;
  border-radius: 12px;
  border: 1.5px dashed var(--tg-theme-hint-color, #cccccc);
  background: transparent;
  color: var(--tg-theme-hint-color, #999999);
  font-size: 15px;
  font-family: inherit;
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
}

.custom-input-wrap {
  position: relative;
}

.custom-input {
  width: 100%;
  padding: 14px 40px 14px 16px;
  border-radius: 12px;
  border: 1.5px solid var(--tg-theme-button-color, #2678b6);
  background: transparent;
  color: var(--tg-theme-text-color, #000000);
  font-size: 16px;
  font-family: inherit;
  outline: none;
  box-sizing: border-box;
}

.custom-input::placeholder {
  color: var(--tg-theme-hint-color, #999999);
}

.custom-input-suffix {
  position: absolute;
  right: 16px;
  top: 50%;
  transform: translateY(-50%);
  color: var(--tg-theme-hint-color, #999999);
  font-size: 16px;
}
</style>
