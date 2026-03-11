import { computed } from 'vue'
import type { Platform } from '@/shared/config/constants'
import { INSTALL_LINKS } from '@/shared/config/constants'

export interface InstallStep {
  title: string
  description: string
  action?: {
    label: string
    type: 'link' | 'copy' | 'done'
    url?: string
  }
}

function getSteps(platform: Platform, vlessLink: string): InstallStep[] {
  const links = INSTALL_LINKS[platform]

  const downloadStep: InstallStep = {
    title: platform === 'linux' ? 'Установите Hiddify' : 'Скачайте Hiddify',
    description: platform === 'linux'
      ? 'Установите приложение Hiddify, следуя инструкции на GitHub.'
      : platform === 'windows'
        ? 'Скачайте установщик Hiddify — бесплатный VPN-клиент.'
        : `Откройте ${platform === 'android' ? 'Google Play' : 'App Store'} и установите Hiddify — бесплатный VPN-клиент.`,
    action: {
      label: links.label,
      type: 'link',
      url: links.store,
    },
  }

  const copyStep: InstallStep = {
    title: 'Скопируйте ключ',
    description: 'Нажмите кнопку ниже, чтобы скопировать ваш VPN-ключ в буфер обмена.',
    action: {
      label: 'Скопировать ключ',
      type: 'copy',
      url: vlessLink,
    },
  }

  const pasteStep: InstallStep = {
    title: 'Вставьте ключ в Hiddify',
    description: 'Откройте Hiddify, нажмите «+» или «Добавить профиль», и вставьте скопированный ключ.',
    action: platform !== 'linux' ? {
      label: 'Открыть Hiddify',
      type: 'link',
      url: 'hiddify://import/',
    } : undefined,
  }

  const doneStep: InstallStep = {
    title: 'Готово!',
    description: 'VPN настроен и готов к работе. Включите подключение в Hiddify.',
    action: {
      label: 'На главную',
      type: 'done',
    },
  }

  return [downloadStep, copyStep, pasteStep, doneStep]
}

export function useInstallSteps(platform: () => Platform, vlessLink: () => string) {
  const steps = computed(() => getSteps(platform(), vlessLink()))
  const totalSteps = computed(() => steps.value.length)

  return { steps, totalSteps }
}
