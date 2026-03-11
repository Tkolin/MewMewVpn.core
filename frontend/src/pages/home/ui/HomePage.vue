<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/entities/user'
import { StatusCard } from '@/widgets/status-card'
import { ActionButtons } from '@/widgets/action-buttons'
import { DeviceCounter, useDevices } from '@/features/devices'
import { AppCard, AppSheet } from '@/shared/ui'
import { hapticImpact, hideBackButton } from '@/shared/lib/telegram'
import { Smartphone, Users, ChevronRight } from 'lucide-vue-next'

const router = useRouter()
const userStore = useUserStore()
const { addDevice, removeDevice, loading: devicesLoading } = useDevices()

const deviceSheetOpen = ref(false)

onMounted(() => {
  hideBackButton()
  userStore.fetchUser()
  userStore.fetchConnection()
})

function openDeviceSheet() {
  hapticImpact('light')
  deviceSheetOpen.value = true
}

function goReferral() {
  hapticImpact('light')
  router.push('/referral')
}

async function handleAddDevice() {
  const locations = userStore.connection?.locations
  if (locations?.length) {
    await addDevice(locations[0].id)
  }
}

async function handleRemoveDevice() {
  const locations = userStore.connection?.locations
  if (locations?.length) {
    await removeDevice(locations[0].id)
  }
}
</script>

<template>
  <div class="home-page">
    <StatusCard
      :user="userStore.user"
      :loading="userStore.loading"
      class="home-section"
    />

    <ActionButtons class="home-section" />

    <div class="home-menu home-section">
      <AppCard :clickable="true" padding="md" @click="openDeviceSheet">
        <div class="menu-item">
          <Smartphone :size="20" class="menu-item__icon" />
          <span class="menu-item__label">Устройства</span>
          <span class="menu-item__value">{{ userStore.user?.devices_count ?? 0 }}</span>
          <ChevronRight :size="18" class="menu-item__arrow" />
        </div>
      </AppCard>

      <AppCard :clickable="true" padding="md" @click="goReferral">
        <div class="menu-item">
          <Users :size="20" class="menu-item__icon" />
          <span class="menu-item__label">Рефералы</span>
          <span class="menu-item__value">{{ userStore.user?.referrals_count ?? 0 }}</span>
          <ChevronRight :size="18" class="menu-item__arrow" />
        </div>
      </AppCard>
    </div>

    <AppSheet
      :open="deviceSheetOpen"
      title="Устройства"
      @close="deviceSheetOpen = false"
    >
      <div class="device-sheet">
        <p class="device-sheet__hint">
          Добавьте или удалите устройства. Каждое устройство стоит 5 ₽/день.
        </p>
        <DeviceCounter
          :count="userStore.user?.devices_count ?? 0"
          :loading="devicesLoading"
          @add="handleAddDevice"
          @remove="handleRemoveDevice"
        />
      </div>
    </AppSheet>
  </div>
</template>

<style scoped>
.home-page {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 16px;
  min-height: 100vh;
  box-sizing: border-box;
}

.home-section {
  animation: fadeSlideUp 0.35s ease both;
}

.home-section:nth-child(2) { animation-delay: 0.05s; }
.home-section:nth-child(3) { animation-delay: 0.1s; }

.home-menu {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.menu-item {
  display: flex;
  align-items: center;
  gap: 12px;
}

.menu-item__icon {
  color: var(--tg-theme-button-color, #2678b6);
}

.menu-item__label {
  flex: 1;
  font-size: 15px;
  font-weight: 500;
  color: var(--tg-theme-text-color, #000000);
}

.menu-item__value {
  font-size: 15px;
  font-weight: 600;
  color: var(--tg-theme-hint-color, #999999);
}

.menu-item__arrow {
  color: var(--tg-theme-hint-color, #999999);
}

.device-sheet {
  display: flex;
  flex-direction: column;
  gap: 24px;
  padding: 8px 0 16px;
}

.device-sheet__hint {
  font-size: 14px;
  color: var(--tg-theme-hint-color, #999999);
  text-align: center;
  margin: 0;
  line-height: 1.4;
}

@keyframes fadeSlideUp {
  from {
    opacity: 0;
    transform: translateY(12px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
</style>
