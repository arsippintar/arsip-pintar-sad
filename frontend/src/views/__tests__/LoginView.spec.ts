import { mount } from '@vue/test-utils'
import { describe, it, expect } from 'vitest'
import LoginView from '../LoginView.vue'

describe('Pengujian Halaman Login', () => {
  it('harus merender halaman tanpa error', () => {
    const wrapper = mount(LoginView)
    expect(wrapper.exists()).toBe(true)
  })
})
