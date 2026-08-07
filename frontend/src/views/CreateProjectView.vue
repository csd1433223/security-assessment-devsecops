<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'

import { createProject, login } from '../api/security'
import { isAuthorizedDemoSource, DEMO_SOURCE_ID } from '../policy'

const router = useRouter()
const displayName = ref('Ada')
const authorized = ref(false)
const busy = ref(false)
const error = ref('')

async function submit(): Promise<void> {
  if (!isAuthorizedDemoSource(DEMO_SOURCE_ID, authorized.value)) { error.value = '请先确认课程夹具的授权范围'; return }
  busy.value = true; error.value = ''
  try {
    const { access_token: token } = await login(displayName.value)
    sessionStorage.setItem('devsecops_token', token)
    const project = await createProject(token)
    await router.push(`/projects/${project.id}`)
  } catch (reason) { error.value = reason instanceof Error ? reason.message : '创建失败' } finally { busy.value = false }
}
</script>
<template><section class="card"><p class="eyebrow">AUTHORIZATION GATE</p><h2>创建授权评估项目</h2><p>本演示只分析登记课程夹具；不接受公网目标、远程仓库或任意路径。</p><label>演示用户<input v-model="displayName" maxlength="80"></label><label><input v-model="authorized" type="checkbox"> 我确认仅分析已授权课程夹具</label><button :disabled="busy" @click="submit">{{ busy ? '创建中…' : '创建受控项目' }}</button><p v-if="error" class="error">{{ error }}</p></section></template>
