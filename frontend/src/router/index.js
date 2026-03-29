import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue')
  },
  // 公开首页（未登录时显示）
  {
    path: '/',
    name: 'PublicHome',
    component: () => import('@/views/PublicHome.vue')
  },
  // 功能首页（已登录时显示）
  {
    path: '/home',
    name: 'Home',
    component: () => import('@/views/Home.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/resources',
    name: 'Resources',
    component: () => import('@/views/Resources.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/defense',
    name: 'Defense',
    component: () => import('@/views/Defense.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/forum',
    name: 'Forum',
    component: () => import('@/views/Forum.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/scores',
    name: 'Scores',
    component: () => import('@/views/Scores.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/archive-showcase',
    name: 'ArchiveShowcase',
    component: () => import('@/views/ArchiveShowcase.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/profile',
    name: 'Profile',
    component: () => import('@/views/Profile.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/settings',
    name: 'Settings',
    component: () => import('@/views/Settings.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/audit',
    name: 'Audit',
    component: () => import('@/views/Audit.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/notifications',
    name: 'Notifications',
    component: () => import('@/views/Notifications.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/qq-robot',
    name: 'QQRobot',
    component: () => import('@/views/QQRobot.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/students',
    name: 'Students',
    component: () => import('@/views/Students.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/teachers',
    name: 'Teachers',
    component: () => import('@/views/TeacherManage.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/teacher-teams',
    name: 'TeacherTeams',
    component: () => import('@/views/TeacherTeams.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/student-teams',
    name: 'StudentTeams',
    component: () => import('@/views/StudentTeams.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/teacher-archive',
    name: 'TeacherArchive',
    component: () => import('@/views/TeacherArchive.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/defense/screen',
    name: 'DefenseScreen',
    component: () => import('@/views/DefenseScreen.vue')
  },
  {
    path: '/defense/live/:id',
    name: 'DefenseLive',
    component: () => import('@/views/DefenseLive.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/defense/student',
    name: 'DefenseStudent',
    component: () => import('@/views/DefenseStudent.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/defense/teacher-console/:id',
    name: 'DefenseTeacherConsole',
    component: () => import('@/views/DefenseTeacherConsole.vue'),
    meta: { requiresAuth: true }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

function clearAuthStorage() {
  localStorage.removeItem('token')
  localStorage.removeItem('role')
  localStorage.removeItem('userInfo')
}

function isJwtLike(token) {
  if (!token || typeof token !== 'string') return false
  if (token.startsWith('mock-token-')) return false
  return token.split('.').length === 3
}

function isJwtExpired(token) {
  try {
    const [, payload] = token.split('.')
    if (!payload) return true
    const base64 = payload.replace(/-/g, '+').replace(/_/g, '/')
    const padded = base64 + '='.repeat((4 - (base64.length % 4)) % 4)
    const json = atob(padded)
    const data = JSON.parse(json)
    if (!data?.exp) return false
    return Date.now() >= Number(data.exp) * 1000
  } catch {
    return true
  }
}

// 路由守卫：检查登录状态
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  const hasValidToken = isJwtLike(token) && !isJwtExpired(token)

  if (token && !hasValidToken) {
    clearAuthStorage()
  }

  // 需要登录的页面
  if (to.meta.requiresAuth) {
    if (!hasValidToken) {
      // 未登录，跳转到登录页
      next({ path: '/login', query: { redirect: to.fullPath } })
      return
    }
    
    // 检查角色权限
    if (to.meta.roles) {
      const userInfo = JSON.parse(localStorage.getItem('userInfo') || '{}')
      const userRole = (userInfo.role || '').toUpperCase()
      if (!to.meta.roles.some(r => r.toUpperCase() === userRole)) {
        // 角色不匹配，跳转到答辩主页
        next({ path: '/defense' })
        return
      }
    }
  }

  // 已登录用户访问登录页或公开首页，跳转到功能首页
  if ((to.path === '/login' || to.path === '/') && hasValidToken) {
    next({ path: '/home' })
    return
  }

  // 大屏页面和学生端不需要登录，直接访问
  if (to.path === '/defense/screen' || to.path === '/defense/student') {
    next()
    return
  }

  next()
})

export default router
