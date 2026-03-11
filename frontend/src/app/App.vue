<script setup lang="ts">
import { onMounted } from 'vue'
import { expandApp } from '@/shared/lib/telegram'

onMounted(() => {
  expandApp()
})
</script>

<template>
  <RouterView v-slot="{ Component, route }">
    <Transition :name="route.meta.transition as string || 'page'" mode="out-in">
      <component :is="Component" :key="route.path" />
    </Transition>
  </RouterView>
</template>

<style>
.page-enter-active,
.page-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}

.page-enter-from {
  opacity: 0;
  transform: translateX(16px);
}

.page-leave-to {
  opacity: 0;
  transform: translateX(-16px);
}
</style>
