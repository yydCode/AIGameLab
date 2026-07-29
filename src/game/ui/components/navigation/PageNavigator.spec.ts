import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import PageNavigator from '@/game/ui/components/navigation/PageNavigator.vue'

describe('PageNavigator', () => {
  it('exposes page position and emits only valid page changes', async () => {
    const wrapper = mount(PageNavigator, {
      props: { currentPage: 1, totalPages: 2, label: '因果线索' },
    })

    const previous = wrapper.get('button[aria-label="因果线索上一页"]')
    const next = wrapper.get('button[aria-label="因果线索下一页"]')

    expect(previous.attributes('disabled')).toBeDefined()
    expect(wrapper.text()).toContain('第 1 / 2 页')

    await next.trigger('click')
    expect(wrapper.emitted('change')).toEqual([[2]])
  })
})
