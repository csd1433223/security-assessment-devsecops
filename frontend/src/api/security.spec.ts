import { describe, expect, it, vi } from 'vitest'

import { requestJson } from './security'

describe('安全评估 API 客户端', () => {
  it('将非成功响应转换为可显示错误，不把响应体当作可信项目数据', async () => {
    const fetcher = vi.fn().mockResolvedValue(new Response(JSON.stringify({ detail: 'project_not_startable' }), { status: 409 }))

    await expect(requestJson('/projects/example/start', {}, fetcher)).rejects.toThrow('project_not_startable')
  })
})
