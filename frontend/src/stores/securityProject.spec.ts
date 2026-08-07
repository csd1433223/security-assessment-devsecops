import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it } from 'vitest'

import { useSecurityProjectStore } from './securityProject'

describe('安全评估项目状态', () => {
  beforeEach(() => setActivePinia(createPinia()))

  it('应用事件补偿时只保留新的服务端序号', () => {
    const store = useSecurityProjectStore()
    store.replaceEvents([{ seq: 2, type: 'stage.status', payload: {} }])
    store.applyEventCompensation([
      { seq: 1, type: 'project.status', payload: {} },
      { seq: 2, type: 'stage.status', payload: {} },
      { seq: 3, type: 'report.ready', payload: {} },
    ])

    expect(store.lastEventSeq).toBe(3)
    expect(store.events.map((event) => event.seq)).toEqual([2, 3])
  })
})
