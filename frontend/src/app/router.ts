import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import { isDemo } from '@/shared/lib/demo'

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    component: () => import('@/pages/home/ui/HomePage.vue'),
  },
  {
    path: '/install',
    component: () => import('@/pages/install/ui/InstallPage.vue'),
  },
  {
    path: '/install/steps',
    component: () => import('@/pages/install/ui/InstallStepsPage.vue'),
  },
  {
    path: '/topup',
    component: () => import('@/pages/topup/ui/TopUpPage.vue'),
  },
  {
    path: '/referral',
    component: () => import('@/pages/referral/ui/ReferralPage.vue'),
  },
  {
    path: '/legal/:type',
    component: () => import('@/pages/legal/ui/LegalDocPage.vue'),
  },
]

export const router = createRouter({
  history: createWebHistory(isDemo ? '/demo' : undefined),
  routes,
})
