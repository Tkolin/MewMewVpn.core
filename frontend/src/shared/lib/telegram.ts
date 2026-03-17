import type { SwitchInlineQueryChatType } from '@telegram-apps/bridge'
import {
  hapticFeedbackImpactOccurred,
  hapticFeedbackNotificationOccurred,
  hapticFeedbackSelectionChanged,
  expandViewport,
  closeMiniApp,
  openLink as sdkOpenLink,
  openTelegramLink as sdkOpenTelegramLink,
  switchInlineQuery as sdkSwitchInlineQuery,
  showBackButton as sdkShowBackButton,
  hideBackButton as sdkHideBackButton,
  onBackButtonClick as sdkOnBackButtonClick,
  offBackButtonClick as sdkOffBackButtonClick,
  setMainButtonParams,
  mountMainButton,
  unmountMainButton,
  onMainButtonClick,
  offMainButtonClick,
  retrieveRawInitData,
  openInvoice as sdkOpenInvoice,
} from '@telegram-apps/sdk-vue'
import { popup } from '@telegram-apps/sdk'

// — Haptics —

export function hapticImpact(style: 'light' | 'medium' | 'heavy' | 'rigid' | 'soft' = 'medium') {
  if (hapticFeedbackImpactOccurred.isAvailable()) {
    hapticFeedbackImpactOccurred(style)
  }
}

export function hapticNotification(type: 'error' | 'success' | 'warning') {
  if (hapticFeedbackNotificationOccurred.isAvailable()) {
    hapticFeedbackNotificationOccurred(type)
  }
}

export function hapticSelection() {
  if (hapticFeedbackSelectionChanged.isAvailable()) {
    hapticFeedbackSelectionChanged()
  }
}

// — App lifecycle —

export function expandApp() {
  if (expandViewport.isAvailable()) {
    expandViewport()
  }
}

export function closeApp() {
  if (closeMiniApp.isAvailable()) {
    closeMiniApp()
  }
}

// — Links —

export function openLink(url: string) {
  if (sdkOpenLink.isAvailable()) {
    sdkOpenLink(url)
  }
}

export function openTelegramLink(url: string) {
  if (sdkOpenTelegramLink.isAvailable()) {
    sdkOpenTelegramLink(url)
  }
}

export function switchInlineQuery(query: string, chatTypes?: SwitchInlineQueryChatType[]) {
  if (sdkSwitchInlineQuery.isAvailable()) {
    sdkSwitchInlineQuery(query, chatTypes)
  }
}

// — Invoice —

export async function openInvoice(url: string): Promise<string> {
  if (sdkOpenInvoice.isAvailable()) {
    return await sdkOpenInvoice(url, 'url')
  }
  throw new Error('openInvoice is not available')
}

// — Back Button —

export function showBackButton() {
  if (sdkShowBackButton.isAvailable()) {
    sdkShowBackButton()
  }
}

export function hideBackButton() {
  if (sdkHideBackButton.isAvailable()) {
    sdkHideBackButton()
  }
}

export function onBackButtonClick(callback: () => void) {
  if (sdkOnBackButtonClick.isAvailable()) {
    sdkOnBackButtonClick(callback)
  }
}

export function offBackButtonClick(callback: () => void) {
  if (sdkOffBackButtonClick.isAvailable()) {
    sdkOffBackButtonClick(callback)
  }
}

// — Main Button —

let mainButtonMounted = false
let mainButtonCallback: (() => void) | null = null

export function setMainButton(text: string, onClick: () => void) {
  if (!setMainButtonParams.isAvailable()) return

  if (!mainButtonMounted) {
    try {
      mountMainButton()
      mainButtonMounted = true
    } catch {
      // already mounted
      mainButtonMounted = true
    }
  }

  if (mainButtonCallback) {
    offMainButtonClick(mainButtonCallback)
  }
  mainButtonCallback = onClick

  setMainButtonParams({
    text,
    isVisible: true,
    isEnabled: true,
  })
  onMainButtonClick(onClick)
}

export function hideMainButton() {
  try {
    if (mainButtonCallback) {
      offMainButtonClick(mainButtonCallback)
      mainButtonCallback = null
    }
    setMainButtonParams({ isVisible: false })
    unmountMainButton()
    mainButtonMounted = false
  } catch {
    // not mounted
  }
}

export function showMainButtonProgress() {
  try {
    setMainButtonParams({ isLoaderVisible: true })
  } catch {
    // not mounted
  }
}

export function hideMainButtonProgress() {
  try {
    setMainButtonParams({ isLoaderVisible: false })
  } catch {
    // not mounted
  }
}

// — Popup —

export async function showConfirm(message: string, title?: string): Promise<boolean> {
  if (popup.show.isAvailable()) {
    const result = await popup.show({
      title: title || '',
      message,
      buttons: [
        { id: 'ok', type: 'default', text: 'Да' },
        { id: 'cancel', type: 'destructive', text: 'Отмена' },
      ],
    })
    return result === 'ok'
  }
  return window.confirm(message)
}

export async function showAlert(message: string, title?: string): Promise<void> {
  if (popup.show.isAvailable()) {
    await popup.show({
      title: title || '',
      message,
      buttons: [{ id: 'ok', type: 'default', text: 'OK' }],
    })
    return
  }
  window.alert(message)
}

// — Init Data —

export function getInitData(): string {
  try {
    return retrieveRawInitData() || ''
  } catch {
    return ''
  }
}
