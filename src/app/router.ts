import { createRouter, createWebHashHistory } from 'vue-router'

import { routes } from '@/app/routes'

export const router = createRouter({
  history: createWebHashHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})
