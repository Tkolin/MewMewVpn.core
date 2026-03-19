<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  Plus,
  Smartphone,
  Monitor,
  Laptop,
  Terminal,
  X,
  Undo2,
  RefreshCw,
  ChevronDown,
  ChevronUp,
} from 'lucide-vue-next'
import { hapticImpact } from '@/shared/lib/telegram'
import type { Device } from '@/entities/user'

defineProps<{
  devices: Device[]
  deviceLimit: number
  loading: boolean
  pendingSlot: boolean
}>()

const emit = defineEmits<{
  add: []
  remove: [hwid: string]
  cancelRemove: [hwid: string]
  cancelPending: []
  refresh: []
}>()

const router = useRouter()
const expandedHwid = ref<string | null>(null)

const platformIcons: Record<string, typeof Smartphone> = {
  iOS: Smartphone,
  Android: Smartphone,
  AndroidTV: Monitor,
  Windows: Monitor,
  macOS: Laptop,
  Linux: Terminal,
}

function getIcon(platform: string) {
  return platformIcons[platform] || Smartphone
}

function formatDate(iso: string): string {
  if (!iso) return ''
  const d = new Date(iso)
  return d.toLocaleDateString('ru-RU', { day: 'numeric', month: 'short', year: 'numeric' })
}

function toggleExpand(hwid: string) {
  hapticImpact('light')
  expandedHwid.value = expandedHwid.value === hwid ? null : hwid
}

function handleRemove(hwid: string) {
  hapticImpact('medium')
  emit('remove', hwid)
}

function handleCancelRemove(hwid: string) {
  hapticImpact('medium')
  emit('cancelRemove', hwid)
}

function handleAdd() {
  hapticImpact('medium')
  emit('add')
}

function handleCancelPending() {
  hapticImpact('medium')
  emit('cancelPending')
}

function handleRefresh() {
  hapticImpact('light')
  emit('refresh')
}

function goInstall() {
  hapticImpact('medium')
  router.push('/install')
}
</script>

<template>
  <div class="device-slots" :class="{ 'device-slots--loading': loading }">
    <!-- Real devices -->
    <div
      v-for="device in devices"
      :key="device.hwid"
      class="device-card"
      :class="{ 'device-card--pending': device.pending_removal }"
    >
      <button class="device-card__header" @click="toggleExpand(device.hwid)">
        <component :is="getIcon(device.platform)" :size="20" class="device-card__icon" />
        <div class="device-card__info">
          <span class="device-card__model">{{ device.device_model || device.platform }}</span>
          <span class="device-card__date">{{ formatDate(device.created_at) }}</span>
        </div>
        <span v-if="device.pending_removal" class="device-card__badge device-card__badge--pending">
          Удалится завтра
        </span>
        <component
          :is="expandedHwid === device.hwid ? ChevronUp : ChevronDown"
          :size="16"
          class="device-card__chevron"
        />
      </button>

      <!-- Expanded details -->
      <div v-if="expandedHwid === device.hwid" class="device-card__details">
        <div class="device-detail">
          <span class="device-detail__label">Платформа</span>
          <span class="device-detail__value">{{ device.platform }}</span>
        </div>
        <div v-if="device.os_version" class="device-detail">
          <span class="device-detail__label">Версия ОС</span>
          <span class="device-detail__value">{{ device.os_version }}</span>
        </div>
        <div v-if="device.device_model" class="device-detail">
          <span class="device-detail__label">Модель</span>
          <span class="device-detail__value">{{ device.device_model }}</span>
        </div>
        <div v-if="device.user_agent" class="device-detail">
          <span class="device-detail__label">User Agent</span>
          <span class="device-detail__value device-detail__value--small">{{ device.user_agent }}</span>
        </div>
        <div class="device-detail">
          <span class="device-detail__label">HWID</span>
          <span class="device-detail__value device-detail__value--small">{{ device.hwid }}</span>
        </div>
        <div v-if="device.updated_at" class="device-detail">
          <span class="device-detail__label">Последнее обновление</span>
          <span class="device-detail__value">{{ formatDate(device.updated_at) }}</span>
        </div>

        <!-- Action buttons -->
        <div class="device-card__actions">
          <button
            v-if="device.pending_removal"
            class="device-action device-action--undo"
            :disabled="loading"
            @click.stop="handleCancelRemove(device.hwid)"
          >
            <Undo2 :size="14" />
            Отменить удаление
          </button>
          <button
            v-else-if="deviceLimit > 1"
            class="device-action device-action--remove"
            :disabled="loading"
            @click.stop="handleRemove(device.hwid)"
          >
            <X :size="14" />
            Удалить устройство
          </button>
        </div>
      </div>
    </div>

    <!-- Unoccupied slots -->
    <div v-if="pendingSlot" class="device-card device-card--empty">
      <div class="device-card__header device-card__header--empty">
        <Smartphone :size="20" class="device-card__icon device-card__icon--empty" />
        <div class="device-card__info">
          <span class="device-card__model device-card__model--empty">Ещё не занято</span>
          <span class="device-card__date">После подключения будет получена информация</span>
        </div>
      </div>
      <div class="device-card__empty-actions device-card__empty-actions--col">
        <button class="device-action device-action--install" @click="goInstall">
          <Plus :size="14" />
          Подключить
        </button>
        <div v-if="devices.length > 0" class="device-card__empty-actions-row">
          <button class="device-action device-action--refresh" :disabled="loading" @click="handleRefresh">
            <RefreshCw :size="14" :class="{ spinning: loading }" />
            Обновить список
          </button>
          <button class="device-action device-action--cancel" :disabled="loading" @click="handleCancelPending">
            <X :size="14" />
            Отменить (+5 ₽)
          </button>
        </div>
        <button v-else class="device-action device-action--refresh" :disabled="loading" @click="handleRefresh">
          <RefreshCw :size="14" :class="{ spinning: loading }" />
          Обновить список
        </button>
      </div>
    </div>

    <!-- Add button (only when all slots filled and no pending) -->
    <button
      v-if="!pendingSlot"
      class="device-card device-card--add"
      :disabled="loading"
      @click="handleAdd"
    >
      <Plus :size="24" class="device-card__icon device-card__icon--add" />
      <span class="device-card__model device-card__model--add">Добавить устройство</span>
    </button>
  </div>
</template>

<style scoped>
.device-slots {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.device-slots--loading {
  opacity: 0.6;
  pointer-events: none;
}

.device-card {
  background: var(--tg-theme-secondary-bg-color, #f0f0f0);
  border-radius: 14px;
  overflow: hidden;
}

.device-card--pending {
  opacity: 0.55;
}

.device-card--empty {
  border: 2px dashed var(--tg-theme-hint-color, #999999);
  background: transparent;
}

.device-card--add {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 16px;
  border: 2px dashed var(--tg-theme-hint-color, #999999);
  background: transparent;
  border-radius: 14px;
  cursor: pointer;
  transition: transform 0.1s ease, opacity 0.15s ease;
  -webkit-tap-highlight-color: transparent;
  opacity: 0.6;
}

.device-card--add:active:not(:disabled) {
  transform: scale(0.98);
}

.device-card--add:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}

.device-card__header {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 16px;
  width: 100%;
  border: none;
  background: none;
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
  text-align: left;
}

.device-card__header--empty {
  cursor: default;
}

.device-card__icon {
  color: var(--tg-theme-button-color, #2678b6);
  flex-shrink: 0;
}

.device-card__icon--empty,
.device-card__icon--add {
  color: var(--tg-theme-hint-color, #999999);
}

.device-card__info {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.device-card__model {
  font-size: 14px;
  font-weight: 600;
  color: var(--tg-theme-text-color, #000000);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.device-card__model--empty,
.device-card__model--add {
  color: var(--tg-theme-hint-color, #999999);
  font-weight: 500;
}

.device-card__date {
  font-size: 12px;
  color: var(--tg-theme-hint-color, #999999);
}

.device-card__badge--pending {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 6px;
  background: rgba(255, 59, 48, 0.12);
  color: #ff3b30;
  font-weight: 500;
  white-space: nowrap;
}

.device-card__chevron {
  color: var(--tg-theme-hint-color, #999999);
  flex-shrink: 0;
}

.device-card__details {
  padding: 0 16px 14px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  border-top: 1px solid var(--tg-theme-bg-color, #ffffff);
}

.device-detail {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  padding-top: 8px;
}

.device-detail__label {
  font-size: 13px;
  color: var(--tg-theme-hint-color, #999999);
  flex-shrink: 0;
}

.device-detail__value {
  font-size: 13px;
  color: var(--tg-theme-text-color, #000000);
  text-align: right;
  word-break: break-all;
}

.device-detail__value--small {
  font-size: 11px;
  font-family: monospace;
}

.device-card__actions {
  padding-top: 8px;
}

.device-card__empty-actions {
  display: flex;
  gap: 8px;
  padding: 0 16px 14px;
}

.device-card__empty-actions--col {
  flex-direction: column;
}

.device-card__empty-actions-row {
  display: flex;
  gap: 8px;
}

.device-action {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 8px 14px;
  border: none;
  border-radius: 10px;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: transform 0.1s ease;
  -webkit-tap-highlight-color: transparent;
  width: 100%;
}

.device-action:active:not(:disabled) {
  transform: scale(0.97);
}

.device-action:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.device-action--remove {
  background: rgba(255, 59, 48, 0.12);
  color: #ff3b30;
}

.device-action--undo {
  background: rgba(52, 199, 89, 0.12);
  color: #34c759;
}

.device-action--refresh {
  background: var(--tg-theme-button-color, #2678b6);
  color: var(--tg-theme-button-text-color, #ffffff);
  flex: 1;
}

.device-action--cancel {
  background: rgba(255, 59, 48, 0.12);
  color: #ff3b30;
  flex: 1;
}

.device-action--install {
  background: var(--tg-theme-button-color, #2678b6);
  color: var(--tg-theme-button-text-color, #ffffff);
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.spinning {
  animation: spin 1s linear infinite;
}
</style>
