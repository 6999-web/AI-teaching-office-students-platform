<template>
  <!-- 登录页面不显示布局 -->
  <div v-if="isLoginPage" class="login-page-wrapper">
    <router-view :key="'login-' + $route.fullPath" />
  </div>

  <!-- 大屏页面不显示布局（导航栏和侧边栏） -->
  <div v-else-if="isScreenPage" class="screen-page-wrapper">
    <router-view :key="'screen-' + $route.fullPath" />
  </div>

  <!-- 其他页面显示完整布局 -->
  <div
    v-else
    class="app-container"
    :class="{ 'sidebar-collapsed': sidebarCollapsed }"
    :style="{ '--sidebar-width': sidebarCollapsed ? '64px' : '220px' }"
  >
    <!-- 侧边栏 -->
    <aside class="sidebar pull-in-500">
      <div class="sidebar-logo">{{ sidebarCollapsed ? 'AI' : 'AI 教学平台' }}</div>

      <nav class="flex-1 overflow-y-auto">
        <!-- 课程模块菜单 -->
        <div v-if="!sidebarCollapsed" class="nav-group-title">课程</div>
        <router-link
          v-for="menu in courseMenus"
          :key="menu.path"
          :to="menu.path"
          class="nav-link"
          :class="{ active: $route.path === menu.path }"
          :title="sidebarCollapsed ? menu.name : ''"
        >
          <i :class="menu.icon + ' w-6'"></i>
          <span v-if="!sidebarCollapsed">{{ menu.name }}</span>
        </router-link>

        <!-- 教学管理菜单（教师/管理员可见） -->
        <template v-if="currentRole !== 'student'">
          <div v-if="!sidebarCollapsed" class="nav-group-title">教学管理</div>
          <router-link
            v-for="menu in adminMenus"
            :key="menu.path"
            :to="menu.path"
            class="nav-link"
            :class="{ active: $route.path === menu.path }"
            :title="sidebarCollapsed ? menu.name : ''"
          >
            <i :class="menu.icon + ' w-6'"></i>
            <span v-if="!sidebarCollapsed">{{ menu.name }}</span>
          </router-link>
        </template>

        <!-- 审核中心（教师可见） -->
        <template v-if="currentRole === 'teacher' || currentRole === 'admin'">
          <div v-if="!sidebarCollapsed" class="nav-group-title">审核中心</div>
          <router-link
            to="/audit"
            class="nav-link"
            :class="{ active: $route.path === '/audit' }"
            :title="sidebarCollapsed ? '审核中心' : ''"
          >
            <i class="fas fa-check-circle w-6"></i>
            <span v-if="!sidebarCollapsed">审核中心</span>
          </router-link>
          <router-link
            to="/qq-robot"
            class="nav-link"
            :class="{ active: $route.path === '/qq-robot' }"
            :title="sidebarCollapsed ? 'QQ机器人管理' : ''"
          >
            <i class="fas fa-robot w-6"></i>
            <span v-if="!sidebarCollapsed">QQ机器人管理</span>
          </router-link>
        </template>
      </nav>

      <div class="sidebar-footer p-4 text-[10px] text-gray-300 border-t border-gray-50">
        <span v-if="!sidebarCollapsed">© 2026 人工智能教学平台（教学使用）</span>
        <button
          type="button"
          class="sidebar-toggle-btn"
          :title="sidebarCollapsed ? '展开导航栏' : '收起导航栏'"
          @click="sidebarCollapsed = !sidebarCollapsed"
        >
          <img
            :src="sidebarCollapsed ? expandIcon : collapseIcon"
            :alt="sidebarCollapsed ? '展开' : '收缩'"
            class="w-4 h-4"
          >
        </button>
      </div>
    </aside>

    <!-- 顶部导航 -->
    <header class="top-nav pull-in-500">
      <div class="flex items-center space-x-6">
        <div class="text-sm font-semibold">{{ pageTitle }}</div>

        <select
          v-if="userStore.isLoggedIn && availableCourses.length > 0"
          v-model="currentCourseId"
          class="px-3 py-1.5 border border-gray-200 rounded text-xs"
        >
          <option v-for="c in availableCourses" :key="c.id" :value="c.id">{{ c.course_name }}</option>
        </select>

        <select
          v-if="userStore.isLoggedIn && availableClasses.length > 0"
          v-model="currentClassId"
          class="px-3 py-1.5 border border-gray-200 rounded text-xs"
        >
          <option v-for="c in availableClasses" :key="c.id" :value="c.id">{{ c.class_name }}</option>
        </select>
      </div>

      <div class="flex items-center space-x-6">
        <!-- 铃铛通知 -->
        <NotificationBell v-if="userStore.isLoggedIn" />

        <template v-if="userStore.isLoggedIn">
          <div
            class="relative"
            ref="userMenuRoot"
            @mouseenter="openUserMenu"
            @mouseleave="scheduleCloseUserMenu"
          >
            <button
              type="button"
              class="flex items-center space-x-3"
              ref="userMenuButton"
              @click="toggleUserMenu"
            >
              <div class="text-right">
                <p class="text-xs font-bold">{{ userStore.userInfo?.real_name || userStore.userInfo?.username }}</p>
                <p class="text-[10px] text-emerald-500 font-medium">
                  {{ roleLabel }} | 已登录
                </p>
              </div>
              <div class="w-8 h-8 rounded-full bg-gray-100 border border-gray-200 overflow-hidden">
                <img :src="avatarUrl" alt="avatar">
              </div>
            </button>

            <div
              v-if="userMenuOpen"
              class="absolute right-0 top-11 w-72 bg-white border border-gray-200 rounded-lg shadow-lg p-3 z-[200] pull-in-500"
            >
              <div class="flex items-center gap-3">
                <div class="w-10 h-10 rounded-full bg-gray-100 border border-gray-200 overflow-hidden">
                  <img :src="avatarUrl" alt="avatar">
                </div>
                <div class="flex-1 min-w-0">
                  <div class="text-sm font-semibold truncate">
                    {{ userStore.userInfo?.real_name || userStore.userInfo?.username }}
                  </div>
                  <div class="text-[11px] text-gray-500 truncate">
                    {{ userStore.userInfo?.username }} · {{ roleLabel }}
                  </div>
                </div>
              </div>

              <div class="mt-3 space-y-1 text-[12px] text-gray-600">
                <div class="flex items-center justify-between gap-3">
                  <span class="text-gray-400">学院</span>
                  <span class="truncate">{{ userStore.userInfo?.college || '-' }}</span>
                </div>
                <div class="flex items-center justify-between gap-3">
                  <span class="text-gray-400">手机</span>
                  <span class="truncate">{{ userStore.userInfo?.phone || '-' }}</span>
                </div>
                <div class="flex items-center justify-between gap-3">
                  <span class="text-gray-400">邮箱</span>
                  <span class="truncate">{{ userStore.userInfo?.email || '-' }}</span>
                </div>
              </div>

              <div class="mt-3 flex gap-2">
                <button
                  type="button"
                  class="flex-1 px-3 py-2 text-xs bg-blue-600 text-white rounded hover:bg-blue-700 transition-colors"
                  @click="goProfile"
                >
                  个人信息
                </button>
                <button
                  type="button"
                  class="flex-1 px-3 py-2 text-xs border border-gray-200 rounded text-red-600 hover:border-red-300 hover:bg-red-50 transition-colors"
                  @click="handleLogout"
                >
                  退出登录
                </button>
              </div>
            </div>
          </div>
        </template>

        <!-- 未登录：显示登录按钮 -->
        <template v-else>
          <div class="flex items-center space-x-3">
            <span class="text-xs text-gray-400">未登录</span>
            <button
              class="px-4 py-2 text-xs bg-blue-600 text-white rounded hover:bg-blue-700 transition-colors"
              @click="$router.push('/login')"
            >
              立即登录
            </button>
          </div>
        </template>
      </div>
    </header>

    <!-- 内容区 -->
    <main class="main-container">
      <router-view :key="'app-' + $route.fullPath" />
    </main>

    <!-- 全局Footer -->
    <footer class="global-footer">
      <div class="footer-content">
        <div class="footer-left">
          <span class="footer-copyright">© 2026 人工智能教学平台（教学使用）</span>
          <span class="footer-divider">|</span>
          <a href="#" class="footer-link">帮助文档</a>
          <a href="#" class="footer-link">系统反馈</a>
        </div>
        <div class="footer-right">
          <span class="footer-info">数据来源：超星学习通 + 自研答辩系统</span>
        </div>
      </div>
    </footer>

    <!-- 通用消息提示 -->
    <div v-if="toast.show" class="fixed top-20 right-6 z-50 animate-fade-in">
      <div
        class="px-4 py-3 rounded-lg shadow-lg text-sm"
        :class="toast.type === 'success' ? 'bg-green-500 text-white' : toast.type === 'error' ? 'bg-red-500 text-white' : 'bg-blue-500 text-white'"
      >
        {{ toast.message }}
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, provide, onMounted, onBeforeUnmount, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { eduAPI } from '@/api'
import collapseIcon from '@/静态/收缩.svg'
import expandIcon from '@/静态/展开.svg'
import NotificationBell from '@/components/NotificationBell.vue'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const currentRole = computed(() => userStore.currentRole || userStore.userInfo?.role || 'student')
const currentCourseId = ref(Number(localStorage.getItem('currentCourseId') || 0) || null)
const currentClassId = ref(Number(localStorage.getItem('currentClassId') || 0) || 1)
const sidebarCollapsed = ref(false)
const initializingCourses = ref(false)
const availableClasses = ref([])

const availableCourses = computed(() => {
  const courseMap = new Map()
  for (const cls of availableClasses.value) {
    if (cls.course_id && !courseMap.has(cls.course_id)) {
      courseMap.set(cls.course_id, {
        id: cls.course_id,
        course_name: cls.course_name
      })
    }
  }
  return Array.from(courseMap.values())
})

watch(currentCourseId, (next) => {
  if (next > 0) localStorage.setItem('currentCourseId', String(next))
  if (next && availableClasses.value.length > 0) {
    const firstClassOfCourse = availableClasses.value.find(c => c.course_id === next)
    if (firstClassOfCourse) {
      currentClassId.value = firstClassOfCourse.id
    }
  }
})

async function loadAvailableClasses() {
  if (!userStore.isLoggedIn) return
  try {
    const res = await eduAPI.getCourses()
    availableClasses.value = res?.items || []
    if (availableClasses.value.length > 0) {
      if (!currentCourseId.value) {
        currentCourseId.value = availableClasses.value[0].course_id
      }
      const current = Number(currentClassId.value || 0)
      if (!availableClasses.value.some(c => Number(c.id) === current)) {
        currentClassId.value = Number(availableClasses.value[0].id)
      }
    }
  } catch (error) {
    console.error('加载班级列表失败', error)
  }
}

// 动态菜单配置
const courseMenus = computed(() => {
  const menus = [
    { path: '/home', name: '课程首页', icon: 'fas fa-house' },
    { path: '/resources', name: '资源与作品', icon: 'fas fa-folder-open' },
    { path: '/defense', name: '在线答辩', icon: 'fas fa-chalkboard-user' },
    { path: '/forum', name: '课程论坛', icon: 'fas fa-comments' },
    ...(currentRole.value === 'student' ? [
      { path: '/archive-showcase', name: '归档展示', icon: 'fas fa-archive' }
    ] : []),
    { path: '/scores', name: '成绩', icon: 'fas fa-graduation-cap' }
  ]
  return menus
})

const adminMenus = computed(() => {
  if (currentRole.value === 'admin') {
    return [
      { path: '/settings', name: '系统设置', icon: 'fas fa-cog' },
      { path: '/students', name: '学生管理', icon: 'fas fa-users' },
      { path: '/teachers', name: '教师管理', icon: 'fas fa-chalkboard-teacher' },
      { path: '/teacher-teams', name: '团队管理', icon: 'fas fa-users-cog' },
      { path: '/teacher-archive', name: '材料归档', icon: 'fas fa-archive' }
    ]
  }
  return [
    { path: '/settings', name: '教学设置', icon: 'fas fa-cog' },
    { path: '/teacher-teams', name: '团队管理', icon: 'fas fa-users-cog' },
    { path: '/teacher-archive', name: '材料归档', icon: 'fas fa-archive' }
  ]
})

// 判断是否是登录页面
const isLoginPage = computed(() => route.path === '/login')
const isScreenPage = computed(() => route.path === '/defense/screen')

const pageTitle = computed(() => {
  const titles = {
    '/': '首页',
    '/home': '课程首页',
    '/resources': '资源与作品',
    '/defense': '在线答辩',
    '/forum': '课程论坛',
    '/scores': '成绩',
    '/archive-showcase': '归档展示',
    '/profile': '个人中心',
    '/settings': '教学设置',
    '/audit': '审核中心',
    '/notifications': '通知消息',
    '/students': '学生管理',
    '/teachers': '教师管理',
    '/teacher-teams': '团队管理',
    '/teacher-archive': '材料归档',
    '/qq-robot': 'QQ机器人管理'
  }
  return titles[route.path] || '首页'
})

const roleLabel = computed(() => {
  const labels = {
    student: '学生',
    teacher: '教师',
    admin: '管理员'
  }
  return labels[currentRole.value]
})

const avatarUrl = computed(() => {
  if (userStore.userInfo?.avatar_url) return userStore.userInfo.avatar_url
  const seeds = {
    student: 'Felix',
    teacher: 'Alice',
    admin: 'Bob'
  }
  return `https://api.dicebear.com/7.x/avataaars/svg?seed=${seeds[currentRole.value]}`
})

// Toast提示
const toast = ref({
  show: false,
  message: '',
  type: 'info'
})

function showToast(message, type = 'info') {
  toast.value = { show: true, message, type }
  setTimeout(() => {
    toast.value.show = false
  }, 3000)
}

function handleLogout() {
  userStore.logout()
  showToast('已退出登录', 'success')
  // 跳转到公开首页
  router.push('/')
}

const userMenuOpen = ref(false)
const userMenuPinned = ref(false)
const userMenuRoot = ref(null)
const userMenuButton = ref(null)
const userMenuCloseTimer = ref(null)

function toggleUserMenu() {
  if (userMenuPinned.value) {
    closeUserMenu()
    return
  }
  userMenuOpen.value = true
  userMenuPinned.value = true
}

function openUserMenu() {
  if (userMenuCloseTimer.value) {
    clearTimeout(userMenuCloseTimer.value)
    userMenuCloseTimer.value = null
  }
  userMenuOpen.value = true
}

function scheduleCloseUserMenu() {
  if (userMenuPinned.value) return
  if (userMenuCloseTimer.value) {
    clearTimeout(userMenuCloseTimer.value)
    userMenuCloseTimer.value = null
  }
  userMenuCloseTimer.value = setTimeout(() => {
    userMenuOpen.value = false
    userMenuCloseTimer.value = null
  }, 120)
}

function closeUserMenu() {
  if (userMenuCloseTimer.value) {
    clearTimeout(userMenuCloseTimer.value)
    userMenuCloseTimer.value = null
  }
  userMenuOpen.value = false
  userMenuPinned.value = false
}

function goProfile() {
  closeUserMenu()
  router.push('/profile')
}

// 提供给子组件使用
provide('currentRole', currentRole)
provide('currentCourseId', currentCourseId)
provide('currentClassId', currentClassId)
provide('availableClasses', availableClasses)
provide('availableCourses', availableCourses)
provide('showToast', showToast)

function handleUnauthorized() {
  showToast('登录状态异常，请重新登录', 'error')
  userStore.logout()
  if (route.path !== '/login') {
    router.push({ path: '/login', query: { redirect: route.fullPath } })
  }
}

function handleDocumentClick(e) {
  if (!userMenuOpen.value) return
  const root = userMenuRoot.value
  if (root && root.contains(e.target)) return
  closeUserMenu()
}

async function ensureCurrentClass() {
  if (!userStore.isLoggedIn) return
  if (initializingCourses.value) return
  initializingCourses.value = true
  try {
    await userStore.fetchSemesters()
    await userStore.fetchCourses()
    await loadAvailableClasses()
  } finally {
    initializingCourses.value = false
  }
}

onMounted(() => {
  if (userStore.isLoggedIn && !userStore.userInfo) {
    userStore.fetchUserInfo()
  }
  ensureCurrentClass()
  window.addEventListener('api:unauthorized', handleUnauthorized)
  document.addEventListener('click', handleDocumentClick)
})

watch(
  () => userStore.isLoggedIn,
  () => {
    ensureCurrentClass()
  }
)

watch(
  () => currentClassId.value,
  (val) => {
    const next = Number(val || 0)
    if (next > 0) localStorage.setItem('currentClassId', String(next))
  }
)

onBeforeUnmount(() => {
  window.removeEventListener('api:unauthorized', handleUnauthorized)
  document.removeEventListener('click', handleDocumentClick)
  if (userMenuCloseTimer.value) {
    clearTimeout(userMenuCloseTimer.value)
    userMenuCloseTimer.value = null
  }
})
</script>

<style scoped>
.app-container {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.main-container {
  min-height: calc(100vh - 200px);
  flex: 1;
}

/* 全局Footer */
.global-footer {
  background: #f8f9fa;
  border-top: 1px solid #e9ecef;
  padding: 16px 32px;
  margin-left: var(--sidebar-width);
  transition: margin-left 0.5s cubic-bezier(0.16, 0.84, 0.44, 1);
}

.footer-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.footer-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.footer-copyright {
  font-size: 11px;
  color: #8F959E;
}

.footer-divider {
  color: #dee0e3;
}

.footer-link {
  font-size: 11px;
  color: #646A73;
  text-decoration: none;
}

.footer-link:hover {
  color: #1B63F2;
}

.footer-info {
  font-size: 11px;
  color: #8F959E;
}

@keyframes pullIn {
  0% { opacity: 0; transform: translateY(24px); }
  60% { opacity: 1; transform: translateY(-4px); }
  100% { opacity: 1; transform: translateY(0); }
}

.pull-in-500 {
  animation: pullIn 0.5s cubic-bezier(0.16, 0.84, 0.44, 1) both;
}

@keyframes fade-in {
  from { opacity: 0; transform: translateX(20px); }
  to { opacity: 1; transform: translateX(0); }
}

.animate-fade-in {
  animation: fade-in 0.3s ease;
}

/* 登录页面包装器 */
.login-page-wrapper {
  min-height: 100vh;
}


/* 大屏页面样式 */
.screen-page-wrapper {
  width: 100vw;
  height: 100vh;
  overflow: hidden;
  position: fixed;
  top: 0;
  left: 0;
  z-index: 9999;
  background: #0F172A;
}
</style>
