import { mount } from '@vue/test-utils'
import { createMemoryHistory, createRouter } from 'vue-router'
import { describe, expect, it } from 'vitest'

import BottomNavigation from '@/game/ui/components/navigation/BottomNavigation.vue'

describe('BottomNavigation', () => {
  it('exposes the four stable game actions as routes', async () => {
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: '/', redirect: '/house' },
        { path: '/house', component: { template: '<div />' } },
        { path: '/people', component: { template: '<div />' } },
        { path: '/causality', component: { template: '<div />' } },
        { path: '/chronicle', component: { template: '<div />' } },
      ],
    })

    await router.push('/house')
    await router.isReady()

    const wrapper = mount(BottomNavigation, {
      global: { plugins: [router] },
    })

    expect(wrapper.get('nav').attributes('aria-label')).toBe('家主事务')
    expect(wrapper.findAll('a').map((link) => link.text())).toEqual([
      '掌家',
      '识人',
      '追因',
      '修史',
    ])
    expect(wrapper.findAll('a').map((link) => link.attributes('href'))).toEqual([
      '/house',
      '/people',
      '/causality',
      '/chronicle',
    ])
  })
})
