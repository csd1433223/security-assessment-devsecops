import { createRouter, createWebHistory } from 'vue-router'

import CreateProjectView from './views/CreateProjectView.vue'
import ProjectWorkbenchView from './views/ProjectWorkbenchView.vue'
import ReportView from './views/ReportView.vue'

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: CreateProjectView },
    { path: '/projects/:id', component: ProjectWorkbenchView, props: true },
    { path: '/projects/:id/report', component: ReportView, props: true },
  ],
})
