import { createRouter, createWebHistory } from 'vue-router'
import ChatView from '../views/ChatView.vue'

export const routes = [
  { path: '/', name: 'chat', component: ChatView },
  { path: '/knowledge', name: 'knowledge', component: () => import('../views/KnowledgeView.vue') },
  { path: '/approvals', name: 'approvals', component: () => import('../views/ApprovalsView.vue') },
  { path: '/status', name: 'status', component: () => import('../views/StatusView.vue') },
  { path: '/settings', name: 'settings', component: () => import('../views/SettingsView.vue') },
]

export default createRouter({
  history: createWebHistory(),
  routes,
})
