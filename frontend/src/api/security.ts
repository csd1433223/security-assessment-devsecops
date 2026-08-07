export type ApiFetch = typeof fetch

const serviceBaseUrl = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8002').replace(/\/$/, '')
const baseUrl = `${serviceBaseUrl}/api/v1/security`

export type SecurityEvent = { seq: number; type: string; payload: Record<string, unknown>; occurred_at?: string }
export type SecurityProject = {
  id: string
  status: string
  fingerprint: string
  started_at: string | null
  finished_at: string | null
  failure_code: string | null
  events: SecurityEvent[]
  stages: { name: string; status: string }[]
}

/** 将 HTTP 非成功状态统一变成可展示错误；调用者不会误把错误 JSON 当业务事实。 */
export async function requestJson<T>(path: string, init: RequestInit, fetcher: ApiFetch = fetch): Promise<T> {
  const response = await fetcher(`${baseUrl}${path}`, init)
  if (!response.ok) {
    const body: unknown = await response.json().catch(() => null)
    const detail = typeof body === 'object' && body !== null && 'detail' in body && typeof body.detail === 'string' ? body.detail : `request_failed_${response.status}`
    throw new Error(detail)
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

export async function requestText(path: string, init: RequestInit, fetcher: ApiFetch = fetch): Promise<string> {
  const response = await fetcher(`${baseUrl}${path}`, init)
  if (!response.ok) throw new Error(`request_failed_${response.status}`)
  return response.text()
}

export function authHeaders(token: string): HeadersInit {
  return { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` }
}

export function getProject(projectId: string, token: string): Promise<SecurityProject> {
  return requestJson(`/projects/${projectId}`, { headers: authHeaders(token) })
}

export function getEvents(projectId: string, afterSeq: number, token: string): Promise<SecurityEvent[]> {
  return requestJson(`/projects/${projectId}/events?after_seq=${afterSeq}`, { headers: authHeaders(token) })
}

export function login(displayName: string): Promise<{ access_token: string }> {
  return requestJson('/auth/demo-login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ display_name: displayName }) })
}

export function createProject(token: string): Promise<SecurityProject> {
  return requestJson('/projects', { method: 'POST', headers: authHeaders(token), body: JSON.stringify({ source_type: 'demo_source', source_ref: 'demo_source', authorized: true }) })
}

export function startProject(projectId: string, token: string): Promise<SecurityProject> {
  return requestJson(`/projects/${projectId}/start`, { method: 'POST', headers: authHeaders(token) })
}

export function stopProject(projectId: string, token: string): Promise<SecurityProject> {
  return requestJson(`/projects/${projectId}/stop`, { method: 'POST', headers: authHeaders(token) })
}

export function deleteProject(projectId: string, token: string): Promise<void> {
  return requestJson(`/projects/${projectId}`, { method: 'DELETE', headers: authHeaders(token) })
}

export function reportUrl(projectId: string): string {
  return `${baseUrl}/projects/${projectId}/report`
}

export function getReportHtml(projectId: string, token: string): Promise<string> {
  return requestText(`/projects/${projectId}/report`, { headers: authHeaders(token) })
}

export function eventStreamUrl(projectId: string, token: string, afterSeq: number): string {
  const wsBase = serviceBaseUrl.replace(/^http/, 'ws')
  return `${wsBase}/api/v1/security/projects/${projectId}/stream?token=${encodeURIComponent(token)}&after_seq=${afterSeq}`
}
