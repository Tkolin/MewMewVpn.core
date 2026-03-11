<script setup lang="ts">
withDefaults(defineProps<{
  width?: string
  height?: string
  rounded?: boolean
}>(), {
  width: '100%',
  height: '20px',
  rounded: false,
})
</script>

<template>
  <div
    class="app-skeleton"
    :style="{ width, height }"
    :class="{ 'app-skeleton--rounded': rounded }"
  />
</template>

<style scoped>
.app-skeleton {
  background: linear-gradient(
    90deg,
    var(--tg-theme-secondary-bg-color, #f0f0f0) 25%,
    var(--tg-theme-bg-color, #e0e0e0) 50%,
    var(--tg-theme-secondary-bg-color, #f0f0f0) 75%
  );
  background-size: 200% 100%;
  animation: skeleton-shimmer 1.5s infinite;
  border-radius: 8px;
}

.app-skeleton--rounded {
  border-radius: 50%;
}

@keyframes skeleton-shimmer {
  0% { background-position: 200% 0; }
  100% { background-position: -200% 0; }
}
</style>
