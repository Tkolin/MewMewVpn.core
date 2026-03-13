import { copyTextToClipboard } from '@telegram-apps/sdk-vue'
import { hapticNotification } from './telegram'

export async function copyToClipboard(text: string): Promise<boolean> {
  try {
    await copyTextToClipboard(text)
    hapticNotification('success')
    return true
  } catch {
    return false
  }
}
