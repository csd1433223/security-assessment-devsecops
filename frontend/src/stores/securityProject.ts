import { defineStore } from 'pinia'
import { ref } from 'vue'

import { mergeEvents, type AssessmentEvent } from '../eventMerge'

/** 跨页面共享的项目事件事实；执行命令始终要经后端 API 确认。 */
export const useSecurityProjectStore = defineStore('securityProject', () => {
  const events = ref<AssessmentEvent[]>([])
  const lastEventSeq = ref(0)

  function replaceEvents(nextEvents: AssessmentEvent[]): void {
    events.value = [...nextEvents].sort((left, right) => left.seq - right.seq)
    lastEventSeq.value = events.value.at(-1)?.seq ?? 0
  }

  function applyEventCompensation(incoming: AssessmentEvent[]): void {
    replaceEvents(mergeEvents(events.value, incoming))
  }

  return { events, lastEventSeq, replaceEvents, applyEventCompensation }
})
