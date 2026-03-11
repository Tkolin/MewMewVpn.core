<script setup lang="ts">
import { hapticImpact } from '@/shared/lib/telegram'

const props = withDefaults(defineProps<{
  clickable?: boolean
  padding?: 'sm' | 'md' | 'lg'
}>(), {
  clickable: false,
  padding: 'md',
})

const emit = defineEmits<{
  click: [e: MouseEvent]
}>()

function handleClick(e: MouseEvent) {
  if (!props.clickable) return
  hapticImpact('light')
  emit('click', e)
}
</script>

<template>
  <div
    :class="[
      'app-card',
      `app-card--${padding}`,
      { 'app-card--clickable': clickable },
    ]"
    @click="handleClick"
  >
    <slot />
  </div>
</template>

<style scoped>
.app-card {
  background: var(--tg-theme-secondary-bg-color, #f0f0f0);
  border-radius: 16px;
  transition: transform 0.1s ease;
}

.app-card--clickable {
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
}

.app-card--clickable:active {
  transform: scale(0.98);
}

.app-card--sm {
  padding: 12px;
}

.app-card--md {
  padding: 16px;
}

.app-card--lg {
  padding: 20px;
}
</style>
