import { createApp } from 'vue'
import { createPinia } from 'pinia'
import { init } from '@telegram-apps/sdk-vue'
import App from './App.vue'
import { router } from './router'

import './styles/tailwind.css'
import './styles/global.css'

try {
  init()
} catch {
  // Outside Telegram — SDK init fails, app works in demo mode
}

const app = createApp(App)

app.use(createPinia())
app.use(router)

app.mount('#app')
