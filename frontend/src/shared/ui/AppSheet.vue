<script setup lang="ts">
import { watch } from 'vue'

const props = defineProps<{
  open: boolean
  title?: string
}>()

const emit = defineEmits<{
  close: []
}>()

watch(() => props.open, (isOpen) => {
  document.body.style.overflow = isOpen ? 'hidden' : ''
})

function handleOverlayClick() {
  emit('close')
}
</script>

<template>
  <Teleport to="body">
    <Transition name="sheet">
      <div v-if="open" class="sheet-overlay" @click.self="handleOverlayClick">
        <div class="sheet-content">
          <div class="sheet-handle" />
          <div v-if="title" class="sheet-title">{{ title }}</div>
          <slot />
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.sheet-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.4);
  z-index: 100;
  display: flex;
  align-items: flex-end;
}

.sheet-content {
  width: 100%;
  background: var(--tg-theme-bg-color, #ffffff);
  border-radius: 16px 16px 0 0;
  padding: 8px 16px 32px;
  max-height: 80vh;
  overflow-y: auto;
}

.sheet-handle {
  width: 36px;
  height: 4px;
  background: var(--tg-theme-hint-color, #999999);
  border-radius: 2px;
  margin: 0 auto 16px;
  opacity: 0.4;
}

.sheet-title {
  font-size: 17px;
  font-weight: 600;
  color: var(--tg-theme-text-color, #000000);
  text-align: center;
  margin-bottom: 16px;
}

.sheet-enter-active,
.sheet-leave-active {
  transition: opacity 0.25s ease;
}
.sheet-enter-active .sheet-content,
.sheet-leave-active .sheet-content {
  transition: transform 0.25s ease;
}
.sheet-enter-from,
.sheet-leave-to {
  opacity: 0;
}
.sheet-enter-from .sheet-content,
.sheet-leave-to .sheet-content {
  transform: translateY(100%);
}
</style>
