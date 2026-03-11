<script setup lang="ts">
import { Check } from 'lucide-vue-next'

withDefaults(defineProps<{
  name: string
  size?: number
}>(), {
  size: 20,
})
</script>

<template>
  <Check v-if="name === 'Check'" :size="size" />
</template>
