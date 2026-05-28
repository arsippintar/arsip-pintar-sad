import { mount } from '@vue/test-utils'
import { describe, it, expect } from 'vitest'
import RegisterView from '../RegisterView.vue'

describe('Pengujian Halaman Register', () => {
  it('harus merender halaman tanpa error', () => {
    const wrapper = mount(RegisterView)
    expect(wrapper.exists()).toBe(true)
  })
})
