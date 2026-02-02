import { createRouter, createWebHistory } from 'vue-router'
import CategoryManagement from '../views/CategoryManagement.vue'
import Settings from '../views/Settings.vue'
import DataManagement from '../views/DataManagement.vue'
import Compass from '../views/Compass.vue'

const routes = [
  {
    path: '/',
    name: 'CategoryManagement',
    component: CategoryManagement
  },
  {
    path: '/settings',
    name: 'Settings',
    component: Settings
  },
  {
    path: '/data',
    name: 'DataManagement',
    component: DataManagement
  },
  {
    path: '/compass',
    name: 'Compass',
    component: Compass
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router
