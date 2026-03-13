import { hapticNotification } from './telegram'

/**
 * Copies text to clipboard with multiple fallback strategies.
 *
 * Strategy order:
 * 1. execCommand('copy') — synchronous, preserves user activation in WebView
 * 2. navigator.clipboard.writeText — async Clipboard API (may fail in Telegram WebView)
 */
export async function copyToClipboard(text: string): Promise<boolean> {
  // Try synchronous execCommand first — it works best in Telegram WebView
  // because it preserves the user activation context (no await before copy)
  if (tryCopyExecCommand(text)) {
    hapticNotification('success')
    return true
  }

  // Fallback to async Clipboard API
  if (navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(text)
      hapticNotification('success')
      return true
    } catch {
      // Clipboard API denied
    }
  }

  return false
}

function tryCopyExecCommand(text: string): boolean {
  const textarea = document.createElement('textarea')
  textarea.value = text
  textarea.setAttribute('readonly', '')
  textarea.style.position = 'fixed'
  textarea.style.left = '-9999px'
  textarea.style.opacity = '0'
  document.body.appendChild(textarea)

  textarea.focus()
  textarea.select()

  let ok = false
  try {
    ok = document.execCommand('copy')
  } catch {
    ok = false
  } finally {
    document.body.removeChild(textarea)
  }
  return ok
}
