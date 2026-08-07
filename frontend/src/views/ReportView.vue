<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { getReportHtml } from '../api/security'
const props = defineProps<{ id: string }>(); const error = ref(''); const documentUrl = ref('')
onMounted(async () => { const token = sessionStorage.getItem('devsecops_token'); if (!token) { error.value = '登录状态已失效，请返回创建页重新进入。'; return }; try { documentUrl.value = URL.createObjectURL(new Blob([await getReportHtml(props.id, token)], { type: 'text/html' })) } catch (reason) { error.value = reason instanceof Error ? reason.message : '报告尚未就绪' } })
onUnmounted(() => { if (documentUrl.value) URL.revokeObjectURL(documentUrl.value) })
</script>
<template>
  <section class="report-reader">
    <header class="reader-header">
      <div><p>REPORT VIEWER · EVIDENCE ONLY</p><h2>受控安全评估报告</h2><span>报告基于已保存证据生成，不包含攻击 payload 或凭据。</span></div>
      <RouterLink class="back-link" :to="`/projects/${id}`">← 返回项目看板</RouterLink>
    </header>
    <p v-if="error" class="error">{{ error }}</p>
    <div v-else-if="documentUrl" class="document-shell"><iframe :src="documentUrl" title="受控安全评估报告" /></div>
    <div v-else class="loading">正在加载已保存的报告证据…</div>
  </section>
</template>

<style scoped>
.report-reader{max-width:1100px;margin:0 auto;background:#10233a;border:1px solid #294b69;border-radius:18px;padding:28px;box-shadow:0 24px 60px #0005}.reader-header{display:flex;justify-content:space-between;gap:24px;align-items:flex-start;margin-bottom:24px}.reader-header p{margin:0 0 8px;color:#6fe0c5;font-size:.75rem;font-weight:700;letter-spacing:.12em}.reader-header h2{margin:0;color:#f2f7ff;font-size:1.7rem}.reader-header span{display:block;margin-top:8px;color:#b7c8dc}.back-link{flex:0 0 auto;padding:10px 14px;border:1px solid #3d6689;border-radius:9px;color:#8ee7d0;text-decoration:none}.document-shell{height:760px;padding:12px;border-radius:12px;background:#d9e3ee;box-shadow:inset 0 0 0 1px #54738f}.document-shell iframe{display:block;width:100%;height:100%;border:0;border-radius:7px;background:#fff;box-shadow:0 10px 28px #0a162433}.loading,.error{padding:20px;border-radius:10px;background:#172f4a;color:#c9d9e8}.error{color:#ffb0b0;background:#47232c}@media(max-width:720px){.report-reader{padding:18px}.reader-header{flex-direction:column}.document-shell{height:620px}}
</style>
