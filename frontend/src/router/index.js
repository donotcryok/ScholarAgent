import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'
import PapersView from '../views/PapersView.vue'
import CitationsView from '../views/CitationsView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'home',
      component: HomeView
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
    }
  ]
})

export default router