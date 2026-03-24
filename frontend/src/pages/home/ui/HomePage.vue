<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/entities/user'
import { StatusCard } from '@/widgets/status-card'
import { ActionButtons } from '@/widgets/action-buttons'
import { DeviceSlots, useDevices } from '@/features/devices'
import { AppCard, AppSheet } from '@/shared/ui'
import { hapticImpact, hideBackButton } from '@/shared/lib/telegram'
import { Smartphone, Users, ChevronRight, Wifi, WifiOff } from 'lucide-vue-next'
import { LEGAL_DOCS } from '@/shared/config/constants'
import { VERSION_STRING } from '@/shared/config/version'

const router = useRouter()
const userStore = useUserStore()
const {
  addDevice,
  removeDevice,
  cancelRemoveDevice,
  cancelPendingDevice,
  refreshDevices,
  loading: devicesLoading,
  vpnStatus,
  vpnStatusLoading,
  devices,
  deviceLimit,
  pendingSlot,
  fetchVpnStatus,
  startPolling,
  stopPolling,
} = useDevices()

const deviceSheetOpen = ref(false)

onMounted(() => {
  hideBackButton()
  userStore.refresh().catch(() => {})
  userStore.fetchConnection()
})

watch(deviceSheetOpen, (isOpen) => {
  if (isOpen) {
    fetchVpnStatus()
  } else {
    stopPolling()
  }
})

// Start polling when there's a pending slot and sheet is open
watch(pendingSlot, (hasPending) => {
  if (hasPending && deviceSheetOpen.value) {
    startPolling()
  }
})

const trafficFormatted = computed(() => {
  if (!vpnStatus.value) return null
  const bytes = vpnStatus.value.used_traffic_bytes
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} КБ`
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} МБ`
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} ГБ`
})

const vpnOnline = computed(() => {
  if (!vpnStatus.value) return false
  return vpnStatus.value.status === 'ACTIVE'
})

function openDeviceSheet() {
  hapticImpact('light')
  deviceSheetOpen.value = true
}

function goReferral() {
  hapticImpact('light')
  router.push('/referral')
}

function goLegal(type: string) {
  hapticImpact('light')
  router.push(`/legal/${type}`)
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
          <span class="menu-item__value">{{ userStore.user?.device_limit ?? 0 }}</span>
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

    <div class="home-footer home-section">
      <span class="home-footer__title">О приложении</span>
      <div class="home-footer__links">
        <span
          v-for="(doc, key) in LEGAL_DOCS"
          :key="key"
          class="home-footer__link"
          @click="goLegal(key)"
        >
          {{ doc.label }}
        </span>
      </div>
      <span class="home-footer__version">{{ VERSION_STRING }}</span>
    </div>

    <AppSheet
      :open="deviceSheetOpen"
      title="Управление устройствами"
      @close="deviceSheetOpen = false"
    >
      <div class="device-sheet">
        <!-- VPN status info -->
        <div v-if="vpnStatusLoading" class="vpn-status vpn-status--loading">
          Загрузка...
        </div>
        <div v-else-if="vpnStatus" class="vpn-status">
          <div class="vpn-status__row">
            <component :is="vpnOnline ? Wifi : WifiOff" :size="16" :class="['vpn-status__icon', vpnOnline ? 'vpn-status__icon--online' : 'vpn-status__icon--offline']" />
            <span class="vpn-status__label">{{ vpnOnline ? 'Подключено' : 'Отключено' }}</span>
          </div>
          <div class="vpn-status__row">
            <span class="vpn-status__label">Трафик:</span>
            <span class="vpn-status__value">{{ trafficFormatted }}</span>
          </div>
          <div class="vpn-status__row">
            <span class="vpn-status__label">Лимит устройств:</span>
            <span class="vpn-status__value">{{ vpnStatus.device_limit }}</span>
          </div>
        </div>

        <p class="device-sheet__hint">
          Каждое устройство стоит 5 &#8381;/день. Нажмите на устройство для подробностей.
        </p>
        <DeviceSlots
          :devices="devices"
          :device-limit="deviceLimit"
          :loading="devicesLoading"
          :pending-slot="pendingSlot"
          @add="addDevice"
          @remove="removeDevice"
          @cancel-remove="cancelRemoveDevice"
          @cancel-pending="cancelPendingDevice"
          @refresh="refreshDevices"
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
  gap: 16px;
  padding: 8px 0 16px;
}

.device-sheet__hint {
  font-size: 14px;
  color: var(--tg-theme-hint-color, #999999);
  text-align: center;
  margin: 0;
  line-height: 1.4;
}

.vpn-status {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px 16px;
  background: var(--tg-theme-secondary-bg-color, #f0f0f0);
  border-radius: 12px;
}

.vpn-status--loading {
  text-align: center;
  color: var(--tg-theme-hint-color, #999999);
  font-size: 13px;
}

.vpn-status__row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.vpn-status__icon--online {
  color: #34c759;
}

.vpn-status__icon--offline {
  color: var(--tg-theme-hint-color, #999999);
}

.vpn-status__label {
  font-size: 13px;
  color: var(--tg-theme-text-color, #000000);
}

.vpn-status__value {
  font-size: 13px;
  font-weight: 600;
  color: var(--tg-theme-text-color, #000000);
  margin-left: auto;
}

.home-footer {
  margin-top: 8px;
  text-align: center;
}

.home-footer__title {
  display: block;
  font-size: 13px;
  font-weight: 600;
  color: var(--tg-theme-hint-color, #999999);
  margin-bottom: 8px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.home-footer__links {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.home-footer__link {
  font-size: 13px;
  color: var(--tg-theme-link-color, #2678b6);
  cursor: pointer;
  transition: opacity 0.15s;
}

.home-footer__link:active {
  opacity: 0.6;
}

.home-footer__version {
  display: block;
  margin-top: 10px;
  font-size: 11px;
  color: var(--tg-theme-hint-color, #999999);
  opacity: 0.5;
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
