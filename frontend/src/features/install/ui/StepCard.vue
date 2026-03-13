<script setup lang="ts">
import { ref } from 'vue'
import type { InstallStep } from '../model/useInstallSteps'
import { AppButton, AppSheet } from '@/shared/ui'
import { copyToClipboard } from '@/shared/lib/clipboard'
import { openLink, hapticImpact, hapticNotification } from '@/shared/lib/telegram'
import { Copy, Check, ExternalLink, Home, CheckCircle } from 'lucide-vue-next'

const props = defineProps<{
  step: InstallStep
  isFinal: boolean
}>()

const emit = defineEmits<{
  done: []
}>()

const copied = ref(false)
const showKeyModal = ref(false)
const copyAttempts = ref(0)

function openKeyModal() {
  hapticNotification('warning')
  showKeyModal.value = true
}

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
        copyAttempts.value++

        if (copyAttempts.value >= 3) {
          copyAttempts.value = 0
          openKeyModal()
          return
        }

        const ok = await copyToClipboard(props.step.action.url)
        if (ok) {
          copied.value = true
          copyAttempts.value = 0
          setTimeout(() => { copied.value = false }, 2000)
        } else {
          openKeyModal()
        }
      }
      break
    case 'done':
      emit('done')
      break
  }
}

function selectAll(event: Event) {
  const el = event.target as HTMLTextAreaElement
  el.select()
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

    <AppSheet :open="showKeyModal" title="Ключ подписки" @close="showKeyModal = false">
      <p class="key-modal-hint">Выделите и скопируйте ключ вручную:</p>
      <textarea
        class="key-modal-textarea"
        readonly
        :value="step.action?.url"
        @focus="selectAll"
        @click="selectAll"
      />
    </AppSheet>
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

.key-modal-hint {
  font-size: 14px;
  color: var(--tg-theme-hint-color, #999999);
  margin-bottom: 12px;
}

.key-modal-textarea {
  width: 100%;
  min-height: 80px;
  padding: 12px;
  font-size: 13px;
  font-family: monospace;
  color: var(--tg-theme-text-color, #000000);
  background: var(--tg-theme-secondary-bg-color, #f0f0f0);
  border: 1px solid var(--tg-theme-hint-color, #cccccc);
  border-radius: 10px;
  resize: none;
  word-break: break-all;
}
</style>
