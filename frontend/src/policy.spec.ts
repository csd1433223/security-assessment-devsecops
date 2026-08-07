import { describe, expect, it } from 'vitest'

import { DEMO_SOURCE_ID, isAuthorizedDemoSource } from './policy'

describe('前端受控来源策略', () => {
  it('只允许带授权声明的登记演示夹具', () => {
    expect(isAuthorizedDemoSource(DEMO_SOURCE_ID, true)).toBe(true)
    expect(isAuthorizedDemoSource('/tmp/unknown', true)).toBe(false)
    expect(isAuthorizedDemoSource(DEMO_SOURCE_ID, false)).toBe(false)
  })
})
