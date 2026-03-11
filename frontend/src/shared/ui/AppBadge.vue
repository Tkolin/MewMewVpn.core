<script setup lang="ts">
withDefaults(defineProps<{
  variant?: 'default' | 'success' | 'danger' | 'warning'
}>(), {
  variant: 'default',
})
</script>

<template>
  <span :class="['app-badge', `app-badge--${variant}`]">
    <slot />
  </span>
</template>

<style scoped>
.app-badge {
  display: inline-flex;
  align-items: center;
  padding: 2px 10px;
  border-radius: 100px;
  font-size: 13px;
  font-weight: 600;
  line-height: 1.4;
}

.app-badge--default {
  background: var(--tg-theme-button-color, #2678b6);
  color: var(--tg-theme-button-text-color, #ffffff);
}

.app-badge--success {
  background: #34c75920;
  color: #34C759;
}

.app-badge--danger {
  background: #ff3b3020;
  color: #FF3B30;
}

.app-badge--warning {
  background: #ff950020;
  color: #FF9500;
}
</style>
