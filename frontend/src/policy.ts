/** 前端只做提前提示；后端仍是授权和来源校验的唯一真相来源。 */
export const DEMO_SOURCE_ID = 'demo_source'

export function isAuthorizedDemoSource(sourceRef: string, authorized: boolean): boolean {
  return authorized && sourceRef === DEMO_SOURCE_ID
}
