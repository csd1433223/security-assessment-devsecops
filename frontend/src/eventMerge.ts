export type AssessmentEvent = {
  seq: number
  type: string
  payload: Record<string, unknown>
}

/** 事件以服务端 seq 为唯一事实，重连补偿不会重复插入已有记录。 */
export function mergeEvents(current: AssessmentEvent[], incoming: AssessmentEvent[]): AssessmentEvent[] {
  const lastSeq = current.at(-1)?.seq ?? 0
  return [...current, ...incoming.filter((event) => event.seq > lastSeq)].sort((left, right) => left.seq - right.seq)
}
