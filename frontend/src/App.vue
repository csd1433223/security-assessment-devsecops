<template>
  <main>
    <header><p>Enterprise DevSecOps · controlled V1</p><h1>企业软件供应链安全评估工作台</h1><span>只读夹具 · 无网络 · 无 Docker Socket · 无攻击 payload</span></header>
    <RouterView />
  </main>
</template>

<style scoped>
:global(*){box-sizing:border-box}:global(body){margin:0;background:#08121f;color:#e7eef8;font-family:Inter,system-ui,sans-serif}main{max-width:1100px;margin:auto;padding:48px 20px}header{margin-bottom:28px}header p,.eyebrow{color:#75d6bf;text-transform:uppercase;letter-spacing:.1em;font-size:.78rem}h1{font-size:clamp(2rem,5vw,3.6rem);margin:.2rem 0}header span{color:#aab8ca}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}.card{background:#112238;border:1px solid #23415d;border-radius:16px;padding:22px;box-shadow:0 18px 44px #0003}button{display:block;margin-top:20px;background:#4ed0aa;color:#042016;border:0;border-radius:8px;padding:12px 16px;font-weight:700;cursor:pointer}button:disabled{opacity:.55}label{display:block;margin-top:16px}li{display:flex;justify-content:space-between;gap:12px;padding:10px 0;border-bottom:1px solid #23415d}.success,.ok{color:#75d6bf}.pending{color:#aab8ca}.error{color:#ff9d9d}.report{grid-column:1/-1}code{color:#f3cf8f}@media(max-width:680px){main{padding:28px 14px}.grid{grid-template-columns:1fr}.report{grid-column:auto}}
</style>
