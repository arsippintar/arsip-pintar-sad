import { createRouter, createWebHistory } from 'vue-router'
import LoginView from '../views/LoginView.vue'
import RegisterView from '../views/RegisterView.vue'
import DashboardView from '@/views/DashboardView.vue'
import ForgotPasswordView from '@/views/ForgotPasswordView.vue'
import ResetPasswordView from '@/views/ResetPasswordView.vue'
import UserManagementView from '@/views/UserManagementView.vue'
import ClassifyView from '@/views/ClassifyView.vue'
import DocumentRepositoryView from '@/views/DocumentRepositoryView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/login',
      name: 'login',
      component: LoginView,
    },
    {
      path: '/register',
      name: 'register',
      component: RegisterView,
    },
    {
      path: '/forgot-password',
      name: 'forgot-password',
      component: ForgotPasswordView,
    },
    {
      path: '/reset-password',
      name: 'reset-password',
      component: ResetPasswordView,
    },
    {
      path: '/',
      name: 'dashboard',
      component: DashboardView,
    },
    {
      path: '/users',
      name: 'user-management',
      component: UserManagementView,
    },
    {
      path: '/classify',
      name: 'classify',
      component: ClassifyView,
    },
    {
      path: '/repository',
      name: 'document-repository',
      component: DocumentRepositoryView,
    },
  ],
})

export default router
