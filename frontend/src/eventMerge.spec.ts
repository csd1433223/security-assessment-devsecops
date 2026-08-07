import { describe, expect, it } from 'vitest'

import { mergeEvents } from './eventMerge'

describe('审计事件补偿', () => {
  it('只合并比最后已见序号更新的事件，防止刷新或重连重复展示', () => {
    const merged = mergeEvents(
      [{ seq: 2, type: 'stage.status', payload: {} }],
      [
        { seq: 1, type: 'project.status', payload: {} },
        { seq: 2, type: 'stage.status', payload: {} },
        { seq: 3, type: 'report.ready', payload: {} },
      ],
    )

    expect(merged.map((event) => event.seq)).toEqual([2, 3])
  })
})
