import { createRouter, createWebHistory } from 'vue-router'
import LoginView from '@/views/LoginView.vue'
import RegisterView from '@/views/RegisterView.vue'
import DashboardView from '@/views/DashboardView.vue'
import ForgotPasswordView from '@/views/ForgotPasswordView.vue'
import ResetPasswordView from '@/views/ResetPasswordView.vue'
import UserManagementView from '@/views/UserManagementView.vue'
import ClassifyView from '@/views/ClassifyView.vue'
import DocumentRepositoryView from '@/views/DocumentRepositoryView.vue'
import NotFoundView from '@/views/NotFoundView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/login',
      name: 'login',
      component: LoginView,
      meta: { isPublic: true, hideSidebar: true },
    },
    {
      path: '/register',
      name: 'register',
      component: RegisterView,
      meta: { isPublic: true, hideSidebar: true },
    },
    {
      path: '/forgot-password',
      name: 'forgot-password',
      component: ForgotPasswordView,
      meta: { isPublic: true },
    },
    {
      path: '/reset-password',
      name: 'reset-password',
      component: ResetPasswordView,
      meta: { isPublic: true },
    },
    {
      path: '/',
      name: 'dashboard',
      component: DashboardView,
      meta: { isPublic: false },
    },
    // {
    //   path: '/users',
    //   name: 'user-management',
    //   component: UserManagementView,
    //   meta: { isPublic: false },
    // },
    {
      path: '/classify',
      name: 'classify',
      component: ClassifyView,
      meta: { isPublic: false },
    },
    {
      path: '/repository',
      name: 'document-repository',
      component: DocumentRepositoryView,
      meta: { isPublic: false },
    },
    {
      path: '/:pathMatch(.*)*',
      name: 'NotFound',
      component: NotFoundView,
      meta: { isPublic: true, hideSidebar: true },
    },
  ],
})

router.beforeEach((to, from, next) => {
  const token = sessionStorage.getItem('access_token') || localStorage.getItem('access_token')
  const isAuthenticated = !!token
  if (to.name === 'login' && isAuthenticated) {
    next({ name: 'dashboard' })
  } else if (to.meta.isPublic === false && !isAuthenticated) {
    next({ name: 'login', query: { redirect: to.fullPath } })
  } else {
    next()
  }
})

export default router
