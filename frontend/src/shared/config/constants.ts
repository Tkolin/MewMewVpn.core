export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api'

export const DEVICE_PRICE_PER_DAY = 5

export const TOPUP_PRESETS = [100, 300, 500] as const

export const MIN_TOPUP_AMOUNT = 10
export const MAX_TOPUP_AMOUNT = 100_000

export const PAYMENT_PROVIDERS = {
  stars: { label: 'Telegram Stars', icon: 'Star' },
  yoomoney: { label: 'YooMoney', icon: 'CreditCard' },
  heleket: { label: 'Криптовалюта', icon: 'Bitcoin' },
} as const

export type PaymentProvider = keyof typeof PAYMENT_PROVIDERS

export const INSTALL_LINKS = {
  ios: {
    store: 'https://apps.apple.com/app/hiddify-proxy-vpn/id6596777532',
    label: 'Открыть App Store',
  },
  android: {
    store: 'https://play.google.com/store/apps/details?id=app.hiddify.com',
    label: 'Открыть Google Play',
  },
  windows: {
    store: 'https://github.com/hiddify/hiddify-app/releases/latest',
    label: 'Скачать .exe',
  },
  macos: {
    store: 'https://apps.apple.com/app/hiddify-proxy-vpn/id6596777532',
    label: 'Открыть App Store',
  },
  linux: {
    store: 'https://github.com/hiddify/hiddify-app/releases/latest',
    label: 'Инструкция по установке',
  },
} as const

export type Platform = keyof typeof INSTALL_LINKS

export const BOT_USERNAME = import.meta.env.VITE_BOT_USERNAME || 'tklvpn_bot'

export const SUPPORT_BOT = 'tklvpn_support'

export const LEGAL_DOCS = {
  terms: {
    label: 'Правила использования',
    url: 'https://docs.google.com/document/d/1_r-8cODbZ718IrUV3sL9bupnpPpgSSh1sNI78oE65Ho/edit?usp=sharing',
  },
  offer: {
    label: 'Публичная оферта',
    url: 'https://docs.google.com/document/d/1otRCnhy94WEXRa_ctL4CNLxqlT9_nJ-qXXC1zhwdtlw/edit?tab=t.0',
  },
  privacy: {
    label: 'Политика конфиденциальности',
    url: 'https://docs.google.com/document/d/14CMenpntbQ_IgaYRrEkhmKQKKvvF8aqb2IrEvVYz3kk/edit?usp=sharing',
  },
  refund: {
    label: 'Политика возврата',
    url: 'https://docs.google.com/document/d/1G4dcy_pwN9WnMK7JW7-NbEXhaQ_UEx9N21-xKLHcww4/edit?usp=sharing',
  },
} as const

export type LegalDocKey = keyof typeof LEGAL_DOCS
