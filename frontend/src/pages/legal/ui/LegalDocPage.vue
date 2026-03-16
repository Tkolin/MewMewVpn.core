<script setup lang="ts">
import { computed, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import { LEGAL_DOCS, type LegalDocKey } from '@/shared/config/constants'
import { showBackButton, onBackButtonClick, offBackButtonClick, hideBackButton } from '@/shared/lib/telegram'
import { useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()

const docKey = computed(() => route.params.type as LegalDocKey)
const doc = computed(() => LEGAL_DOCS[docKey.value])

function goBack() {
  router.back()
}

onMounted(() => {
  showBackButton()
  onBackButtonClick(goBack)
})

onUnmounted(() => {
  offBackButtonClick(goBack)
  hideBackButton()
})
</script>

<template>
  <div class="legal-page">
    <h1 class="legal-page__title">{{ doc?.label }}</h1>
    <iframe
      v-if="doc"
      :src="doc.url"
      class="legal-page__frame"
      frameborder="0"
    />
  </div>
</template>

<style scoped>
.legal-page {
  display: flex;
  flex-direction: column;
  height: 100vh;
  box-sizing: border-box;
}

.legal-page__title {
  font-size: 17px;
  font-weight: 600;
  color: var(--tg-theme-text-color, #000000);
  padding: 16px;
  margin: 0;
}

.legal-page__frame {
  flex: 1;
  width: 100%;
  border: none;
  background: var(--tg-theme-bg-color, #ffffff);
}
</style>
