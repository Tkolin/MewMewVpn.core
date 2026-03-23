export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api'

export const DEVICE_PRICE_PER_DAY = 5

export const TOPUP_PRESETS = [100, 300, 500] as const

export const MIN_TOPUP_AMOUNT = 10
export const MAX_TOPUP_AMOUNT = 100_000

export const PAYMENT_PROVIDERS = {
  stars: { label: 'Telegram Stars', icon: 'Star' },
  yookassa: { label: 'ЮKassa', icon: 'CreditCard' },
  // heleket: { label: 'Криптовалюта', icon: 'Bitcoin' },
} as const

export type PaymentProvider = keyof typeof PAYMENT_PROVIDERS

export type Platform = 'ios' | 'android' | 'windows' | 'macos' | 'linux' | 'android_tv' | 'apple_tv'

export interface PlatformAppLink {
  label: string
  url: string
  secondary?: boolean
}

export interface PlatformConfig {
  label: string
  emoji: string
  app: string
  install: {
    description: string
    links: PlatformAppLink[]
  }
  subscription: {
    description: string
    deepLinkPrefix?: string
    fallbackDescription?: string
  }
  connection: string
}

export const PLATFORM_CONFIGS: Record<Platform, PlatformConfig> = {
  ios: {
    label: 'iOS',
    emoji: '🍎',
    app: 'Happ',
    install: {
      description: 'Откройте страницу в App Store и установите приложение. Запустите его, в окне разрешения VPN-конфигурации нажмите Allow и введите свой пароль.',
      links: [
        { label: 'Happ (App Store)', url: 'https://apps.apple.com/ru/app/happ-proxy-utility-plus/id6746188973' },
        { label: 'Happ Lite (App Store)', url: 'https://apps.apple.com/us/app/happ-proxy-utility/id6504287215', secondary: true },
      ],
    },
    subscription: {
      description: 'Нажмите кнопку ниже — приложение откроется, и подписка добавится автоматически.',
      deepLinkPrefix: 'happ://add/',
    },
    connection: 'В главном разделе нажмите большую кнопку включения в центре для подключения к VPN. Не забудьте выбрать сервер в списке серверов.',
  },
  android: {
    label: 'Android',
    emoji: '🤖',
    app: 'Happ',
    install: {
      description: 'Откройте страницу в Google Play и установите приложение. Или установите приложение из APK файла напрямую, если Google Play не работает.',
      links: [
        { label: 'Google Play', url: 'https://play.google.com/store/apps/details?id=com.happproxy' },
        { label: 'Скачать APK', url: 'https://github.com/Happ-proxy/happ-android/releases/latest/download/Happ.apk', secondary: true },
      ],
    },
    subscription: {
      description: 'Нажмите кнопку ниже, чтобы добавить подписку.',
      deepLinkPrefix: 'happ://add/',
    },
    connection: 'Откройте приложение и подключитесь к серверу.',
  },
  macos: {
    label: 'macOS',
    emoji: '🍏',
    app: 'FlClash',
    install: {
      description: 'Выберите подходящую версию для вашего устройства, нажмите на кнопку ниже и установите приложение.',
      links: [
        { label: 'Скачать FlClash', url: 'https://github.com/chen08209/FlClash/releases/latest' },
      ],
    },
    subscription: {
      description: 'Нажмите кнопку ниже — приложение откроется, и подписка добавится автоматически.',
      deepLinkPrefix: 'clash://install-config?url=',
    },
    connection: 'В главном разделе нажмите большую кнопку включения в центре для подключения к VPN. Не забудьте выбрать сервер в списке серверов.',
  },
  windows: {
    label: 'Windows',
    emoji: '🖥️',
    app: 'FlClash',
    install: {
      description: 'Выберите подходящую версию для вашего устройства, нажмите на кнопку ниже и установите приложение.',
      links: [
        { label: 'Скачать FlClash', url: 'https://github.com/chen08209/FlClash/releases/latest' },
      ],
    },
    subscription: {
      description: 'Нажмите кнопку ниже, чтобы добавить подписку.',
      deepLinkPrefix: 'clash://install-config?url=',
      fallbackDescription: 'Если после нажатия на кнопку ничего не произошло, добавьте подписку вручную. Скопируйте ссылку кнопкой ниже. В FlClash перейдите в раздел Профили, нажмите «+», выберите URL, вставьте скопированную ссылку и нажмите Отправить.',
    },
    connection: 'Выберите добавленный профиль в разделе Профили. В Панели управления нажмите кнопку включить в правом нижнем углу, а затем включите переключатель у пункта TUN. После запуска в разделе Прокси вы можете изменить выбор сервера.',
  },
  linux: {
    label: 'Linux',
    emoji: '🐧',
    app: 'FlClash',
    install: {
      description: 'Выберите подходящую версию для вашего устройства, нажмите на кнопку ниже и установите приложение.',
      links: [
        { label: 'Скачать FlClash', url: 'https://github.com/chen08209/FlClash/releases/latest' },
      ],
    },
    subscription: {
      description: 'Нажмите кнопку ниже, чтобы добавить подписку.',
      deepLinkPrefix: 'clash://install-config?url=',
      fallbackDescription: 'Если после нажатия на кнопку ничего не произошло, добавьте подписку вручную. Скопируйте ссылку кнопкой ниже. В FlClash перейдите в раздел Профили, нажмите «+», выберите URL, вставьте скопированную ссылку и нажмите Отправить.',
    },
    connection: 'Выберите добавленный профиль в разделе Профили. В Панели управления нажмите кнопку включить в правом нижнем углу, а затем включите переключатель у пункта TUN. После запуска в разделе Прокси вы можете изменить выбор сервера.',
  },
  android_tv: {
    label: 'Android TV',
    emoji: '📺',
    app: 'Happ',
    install: {
      description: 'Откройте страницу в Google Play на телевизоре и установите приложение. Или установите приложение из APK файла напрямую, если Google Play не работает.',
      links: [
        { label: 'Google Play', url: 'https://play.google.com/store/apps/details?id=com.happproxy' },
        { label: 'Скачать APK', url: 'https://github.com/Happ-proxy/happ-android/releases/latest/download/Happ.apk', secondary: true },
      ],
    },
    subscription: {
      description: 'Нажмите кнопку ниже, чтобы добавить подписку, если вы открыли эту страницу на телевизоре.',
      deepLinkPrefix: 'happ://add/',
    },
    connection: 'Откройте приложение и подключитесь к серверу.',
  },
  apple_tv: {
    label: 'Apple TV',
    emoji: '🍎📺',
    app: 'Happ',
    install: {
      description: 'Откройте страницу в App Store на Apple TV и установите приложение. Запустите его, предоставьте разрешение на VPN-конфигурацию, если потребуется, и введите свой пароль.',
      links: [
        { label: 'Happ (App Store)', url: 'https://apps.apple.com/ru/app/happ-proxy-utility-plus/id6746188973' },
      ],
    },
    subscription: {
      description: 'Нажмите кнопку ниже, чтобы добавить подписку, если вы открыли эту страницу на телевизоре.',
      deepLinkPrefix: 'happ://add/',
    },
    connection: 'Откройте приложение и подключитесь к серверу.',
  },
}

export function buildDeepLink(platform: Platform, subscriptionUrl: string): string {
  const prefix = PLATFORM_CONFIGS[platform].subscription.deepLinkPrefix
  if (!prefix || !subscriptionUrl) return ''
  if (prefix.includes('?')) {
    return prefix + encodeURIComponent(subscriptionUrl)
  }
  return prefix + subscriptionUrl
}

export const BOT_USERNAME = import.meta.env.VITE_BOT_USERNAME || 'MewMewVpnBot'

export const SUPPORT_BOT = 'tklvpn_support'

export const LEGAL_DOCS = {
  terms: {
    label: 'Политика конфиденциальности и правила использования',
    url: 'https://docs.google.com/document/d/1_r-8cODbZ718IrUV3sL9bupnpPpgSSh1sNI78oE65Ho/preview',
  }
} as const

export type LegalDocKey = keyof typeof LEGAL_DOCS
