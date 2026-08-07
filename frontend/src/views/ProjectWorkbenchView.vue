<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { deleteProject, eventStreamUrl, getEvents, getProject, startProject, stopProject, type SecurityProject } from '../api/security'
import { useSecurityProjectStore } from '../stores/securityProject'

const props = defineProps<{ id: string }>()
const router = useRouter(); const store = useSecurityProjectStore()
const project = ref<SecurityProject | null>(null); const error = ref(''); const busy = ref(false); let reconnectTimer: number | undefined
const token = sessionStorage.getItem('devsecops_token')
function eventDetail(event: { type: string; payload: Record<string, unknown> }): string {
  if (event.type !== 'agent.status') return ''
  const role = typeof event.payload.role === 'string' ? event.payload.role : '未知角色'
  const mode = typeof event.payload.model_mode === 'string' ? event.payload.model_mode : 'deterministic'
  const status = typeof event.payload.model_status === 'string' ? event.payload.model_status : 'not_requested'
  return `${role} · ${mode} · ${status}`
}
async function load(): Promise<void> { if (!token) { await router.replace('/'); return }; project.value = await getProject(props.id, token); store.replaceEvents(project.value.events); await compensate() }
async function compensate(): Promise<void> { if (!token) return; store.applyEventCompensation(await getEvents(props.id, store.lastEventSeq, token)) }
function connect(): void { if (!token) return; const socket = new WebSocket(eventStreamUrl(props.id, token, store.lastEventSeq)); socket.onmessage = (event) => store.applyEventCompensation([JSON.parse(event.data)]); socket.onclose = () => { reconnectTimer = window.setTimeout(() => { void compensate().then(connect).catch(() => { error.value = '实时连接已断开，可刷新事件' }) }, 1500) } }
async function run(): Promise<void> { if (!token) return; busy.value = true; try { project.value = await startProject(props.id, token); store.replaceEvents(project.value.events) } catch (reason) { error.value = reason instanceof Error ? reason.message : '启动失败' } finally { busy.value = false } }
async function stop(): Promise<void> { if (!token) return; busy.value = true; try { project.value = await stopProject(props.id, token); store.replaceEvents(project.value.events) } catch (reason) { error.value = reason instanceof Error ? reason.message : '停止失败' } finally { busy.value = false } }
async function remove(): Promise<void> { if (!token || !confirm('删除已停止项目及其项目私有记录？此操作不可撤销。')) return; busy.value = true; try { await deleteProject(props.id, token); await router.push('/') } catch (reason) { error.value = reason instanceof Error ? reason.message : '删除失败' } finally { busy.value = false } }
onMounted(() => { void load().then(connect).catch((reason) => { error.value = reason instanceof Error ? reason.message : '加载失败' }) }); onUnmounted(() => { if (reconnectTimer) window.clearTimeout(reconnectTimer) })
</script>
<template><section v-if="project" class="grid"><article class="card"><p class="eyebrow">PROJECT STATUS</p><h2>{{ project.status }}</h2><p>开始：{{ project.started_at || '尚未开始' }}</p><p v-if="project.failure_code" class="error">失败码：{{ project.failure_code }}</p><button v-if="project.status === 'created'" :disabled="busy" @click="run">启动四阶段评估</button><button v-if="project.status === 'running'" :disabled="busy" @click="stop">请求停止任务</button><RouterLink v-if="project.status === 'completed'" :to="`/projects/${project.id}/report`">阅读受控报告</RouterLink><button v-if="project.status === 'stopped'" :disabled="busy" class="danger" @click="remove">删除已停止项目</button></article><article class="card"><h2>阶段</h2><ol><li v-for="stage in project.stages" :key="stage.name"><strong>{{ stage.name }}</strong><span :class="stage.status">{{ stage.status }}</span></li></ol></article><article class="card audit-card"><h2>审计事件</h2><button @click="compensate">刷新事件</button><ol><li v-for="event in store.events" :key="event.seq"><span><code>#{{ event.seq }}</code> {{ event.type }}<small v-if="eventDetail(event)">{{ eventDetail(event) }}</small></span></li></ol></article><p v-if="error" class="error">{{ error }}</p></section><p v-else>正在加载受控项目…</p></template>

<style scoped>
.audit-card{grid-column:1/-1}.audit-card ol{max-height:360px;overflow:auto;padding-right:8px}.audit-card li{display:block}.audit-card small{display:block;margin-top:5px;color:#9fc1d9}@media(max-width:680px){.audit-card{grid-column:auto}}
</style>
