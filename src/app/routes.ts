import type { RouteRecordRaw } from 'vue-router'

export const routes: RouteRecordRaw[] = [
  {
    path: '/',
    redirect: '/house',
  },
  {
    path: '/house',
    name: 'house',
    component: () => import('@/game/ui/screens/HouseScreen.vue'),
  },
  {
    path: '/people',
    name: 'people',
    component: () => import('@/game/ui/screens/PeopleScreen.vue'),
  },
  {
    path: '/causality',
    name: 'causality',
    component: () => import('@/game/ui/screens/CausalityScreen.vue'),
  },
  {
    path: '/chronicle',
    name: 'chronicle',
    component: () => import('@/game/ui/screens/ChronicleScreen.vue'),
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/house',
  },
]
