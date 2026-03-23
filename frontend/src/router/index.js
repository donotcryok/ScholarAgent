import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'
import DashboardView from '../views/DashboardView.vue'
import PapersView from '../views/PapersView.vue'
import CitationsView from '../views/CitationsView.vue'
import SettingsView from '../views/SettingsView.vue'
import ScholarsView from '../views/ScholarsView.vue'
import ChatView from '../views/ChatView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'home',
      component: HomeView
    },
    {
      path: '/dashboard',
      name: 'dashboard',
      component: DashboardView
    },
    {
      path: '/papers',
      name: 'papers',
      component: PapersView
    },
    {
      path: '/papers/:id/citations',
      name: 'citations',
      component: CitationsView
    },
    {
      path: '/papers/:id/chat',
      name: 'chat',
      component: ChatView
    },
    {
      path: '/settings',
      name: 'settings',
      component: SettingsView
    },
    {
      path: '/scholars',
      name: 'scholars',
      component: ScholarsView
    }
  ]
})

export default router