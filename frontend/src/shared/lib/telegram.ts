export function hapticImpact(style: 'light' | 'medium' | 'heavy' | 'rigid' | 'soft' = 'medium') {
  window.Telegram?.WebApp?.HapticFeedback?.impactOccurred(style)
}

export function hapticNotification(type: 'error' | 'success' | 'warning') {
  window.Telegram?.WebApp?.HapticFeedback?.notificationOccurred(type)
}

export function hapticSelection() {
  window.Telegram?.WebApp?.HapticFeedback?.selectionChanged()
}

export function expandApp() {
  window.Telegram?.WebApp?.expand()
}

export function closeApp() {
  window.Telegram?.WebApp?.close()
}

export function openLink(url: string) {
  window.Telegram?.WebApp?.openLink(url)
}

export function openTelegramLink(url: string) {
  window.Telegram?.WebApp?.openTelegramLink(url)
}

export function showBackButton() {
  window.Telegram?.WebApp?.BackButton?.show()
}

export function hideBackButton() {
  window.Telegram?.WebApp?.BackButton?.hide()
}

export function onBackButtonClick(callback: () => void) {
  window.Telegram?.WebApp?.BackButton?.onClick(callback)
}

export function offBackButtonClick(callback: () => void) {
  window.Telegram?.WebApp?.BackButton?.offClick(callback)
}

export function setMainButton(text: string, onClick: () => void) {
  const btn = window.Telegram?.WebApp?.MainButton
  if (!btn) return
  btn.setText(text)
  btn.onClick(onClick)
  btn.show()
}

export function hideMainButton() {
  window.Telegram?.WebApp?.MainButton?.hide()
}

export function showMainButtonProgress() {
  window.Telegram?.WebApp?.MainButton?.showProgress()
}

export function hideMainButtonProgress() {
  window.Telegram?.WebApp?.MainButton?.hideProgress()
}

declare global {
  interface Window {
    Telegram?: {
      WebApp?: {
        initData: string
        themeParams: Record<string, string>
        expand: () => void
        close: () => void
        openLink: (url: string) => void
        openTelegramLink: (url: string) => void
        switchInlineQuery: (query: string, chatTypes?: string[]) => void
        HapticFeedback?: {
          impactOccurred: (style: string) => void
          notificationOccurred: (type: string) => void
          selectionChanged: () => void
        }
        BackButton?: {
          show: () => void
          hide: () => void
          onClick: (cb: () => void) => void
          offClick: (cb: () => void) => void
        }
        MainButton?: {
          setText: (text: string) => void
          show: () => void
          hide: () => void
          onClick: (cb: () => void) => void
          offClick: (cb: () => void) => void
          showProgress: () => void
          hideProgress: () => void
        }
      }
    }
  }
}
