<script setup lang="ts">
import { ref } from 'vue'
import type { InstallStep } from '../model/useInstallSteps'
import { AppButton } from '@/shared/ui'
import { copyToClipboard } from '@/shared/lib/clipboard'
import { openLink, hapticImpact } from '@/shared/lib/telegram'
import { Copy, Check, ExternalLink, Home, CheckCircle } from 'lucide-vue-next'

const props = defineProps<{
  step: InstallStep
  isFinal: boolean
}>()

const emit = defineEmits<{
  done: []
}>()

const copied = ref(false)

async function handleAction() {
  if (!props.step.action) return

  hapticImpact('medium')

  switch (props.step.action.type) {
    case 'link':
      if (props.step.action.url) {
        openLink(props.step.action.url)
      }
      break
    case 'copy':
      if (props.step.action.url) {
        const ok = await copyToClipboard(props.step.action.url)
        if (ok) {
          copied.value = true
          setTimeout(() => { copied.value = false }, 2000)
        }
      }
      break
    case 'done':
      emit('done')
      break
  }
}
</script>

<template>
  <div class="step-card">
    <div v-if="isFinal" class="step-card__done-icon">
      <CheckCircle :size="64" />
    </div>

    <h3 class="step-card__title">{{ step.title }}</h3>
    <p class="step-card__desc">{{ step.description }}</p>

    <AppButton
      v-if="step.action"
      :variant="isFinal ? 'primary' : 'secondary'"
      size="md"
      @click="handleAction"
    >
      <template v-if="step.action.type === 'copy'">
        <component :is="copied ? Check : Copy" :size="18" />
        {{ copied ? 'Скопировано!' : step.action.label }}
      </template>
      <template v-else-if="step.action.type === 'link'">
        <ExternalLink :size="18" />
        {{ step.action.label }}
      </template>
      <template v-else>
        <Home :size="18" />
        {{ step.action.label }}
      </template>
    </AppButton>
  </div>
</template>

<style scoped>
.step-card {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 8px 0;
}

.step-card__done-icon {
  text-align: center;
  color: #34C759;
  margin-bottom: 8px;
}

.step-card__title {
  font-size: 22px;
  font-weight: 700;
  color: var(--tg-theme-text-color, #000000);
  margin: 0;
}

.step-card__desc {
  font-size: 15px;
  line-height: 1.5;
  color: var(--tg-theme-hint-color, #999999);
  margin: 0;
}
</style>
