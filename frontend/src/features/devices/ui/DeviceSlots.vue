<script setup lang="ts">
import { computed } from 'vue'
import { Plus, Smartphone, X, Undo2 } from 'lucide-vue-next'
import { hapticImpact } from '@/shared/lib/telegram'

const props = defineProps<{
  ipLimit: number
  pendingRemoval: number
  loading: boolean
}>()

const emit = defineEmits<{
  add: []
  remove: []
  cancelRemove: []
}>()

interface Slot {
  type: 'active' | 'pending' | 'add'
  index: number
}

const slots = computed<Slot[]>(() => {
  const result: Slot[] = []
  const activeCount = props.ipLimit - props.pendingRemoval

  for (let i = 0; i < activeCount; i++) {
    result.push({ type: 'active', index: i })
  }
  for (let i = 0; i < props.pendingRemoval; i++) {
    result.push({ type: 'pending', index: activeCount + i })
  }
  result.push({ type: 'add', index: props.ipLimit })

  return result
})

const canRemove = computed(() => {
  const activeCount = props.ipLimit - props.pendingRemoval
  return activeCount > 1
})

function handleSlotClick(slot: Slot) {
  if (props.loading) return
  hapticImpact('medium')

  if (slot.type === 'active' && canRemove.value) {
    emit('remove')
  } else if (slot.type === 'pending') {
    emit('cancelRemove')
  } else if (slot.type === 'add') {
    emit('add')
  }
}
</script>

<template>
  <div class="device-slots">
    <div class="slots-grid">
      <button
        v-for="slot in slots"
        :key="`${slot.type}-${slot.index}`"
        :class="[
          'slot',
          `slot--${slot.type}`,
          { 'slot--disabled': loading || (slot.type === 'active' && !canRemove) },
        ]"
        :disabled="loading"
        @click="handleSlotClick(slot)"
      >
        <!-- Active slot -->
        <template v-if="slot.type === 'active'">
          <Smartphone :size="24" class="slot__icon" />
          <span class="slot__label">IP {{ slot.index + 1 }}</span>
          <div v-if="canRemove" class="slot__remove-hint">
            <X :size="14" />
          </div>
        </template>

        <!-- Pending removal slot -->
        <template v-if="slot.type === 'pending'">
          <Smartphone :size="24" class="slot__icon" />
          <span class="slot__label">Будет удалено</span>
          <div class="slot__undo-hint">
            <Undo2 :size="14" />
          </div>
        </template>

        <!-- Add slot -->
        <template v-if="slot.type === 'add'">
          <Plus :size="28" class="slot__icon" />
          <span class="slot__label">Добавить</span>
        </template>
      </button>
    </div>
  </div>
</template>

<style scoped>
.slots-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
}

.slot {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 16px 8px;
  border-radius: 14px;
  border: none;
  cursor: pointer;
  transition: transform 0.1s ease, opacity 0.15s ease;
  -webkit-tap-highlight-color: transparent;
  min-height: 88px;
}

.slot:active:not(:disabled) {
  transform: scale(0.95);
}

.slot--active {
  background: var(--tg-theme-secondary-bg-color, #f0f0f0);
}

.slot--active .slot__icon {
  color: var(--tg-theme-button-color, #2678b6);
}

.slot--active .slot__label {
  color: var(--tg-theme-text-color, #000000);
  font-weight: 500;
}

.slot--active.slot--disabled {
  cursor: default;
}

.slot--pending {
  background: var(--tg-theme-secondary-bg-color, #f0f0f0);
  opacity: 0.5;
}

.slot--pending .slot__icon {
  color: var(--tg-theme-hint-color, #999999);
}

.slot--pending .slot__label {
  color: var(--tg-theme-hint-color, #999999);
  font-weight: 500;
  font-size: 11px;
}

.slot--add {
  background: transparent;
  border: 2px dashed var(--tg-theme-hint-color, #999999);
  opacity: 0.6;
}

.slot--add .slot__icon {
  color: var(--tg-theme-hint-color, #999999);
}

.slot--add .slot__label {
  color: var(--tg-theme-hint-color, #999999);
  font-weight: 500;
}

.slot:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}

.slot__icon {
  flex-shrink: 0;
}

.slot__label {
  font-size: 12px;
  line-height: 1.2;
  text-align: center;
}

.slot__remove-hint {
  position: absolute;
  top: 6px;
  right: 6px;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: rgba(255, 59, 48, 0.12);
  color: #ff3b30;
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0;
  transition: opacity 0.15s ease;
}

.slot--active:not(.slot--disabled):hover .slot__remove-hint,
.slot--active:not(.slot--disabled):active .slot__remove-hint {
  opacity: 1;
}

@media (hover: none) {
  .slot__remove-hint {
    opacity: 1;
  }
}

.slot__undo-hint {
  position: absolute;
  top: 6px;
  right: 6px;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: rgba(52, 199, 89, 0.12);
  color: #34c759;
  display: flex;
  align-items: center;
  justify-content: center;
}
</style>
