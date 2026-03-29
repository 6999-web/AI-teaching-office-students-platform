<template>
  <div class="notifications-page">
    <!-- 页面标题 -->
    <div class="mb-6">
      <h1 class="text-xl font-bold text-gray-800">通知消息</h1>
      <p class="text-sm text-gray-500 mt-1">查看所有系统通知</p>
    </div>

    <!-- 操作栏 -->
    <div class="ui-card mb-4 flex items-center justify-between">
      <div class="flex items-center space-x-4">
        <span class="text-sm text-gray-600">
          共 {{ total }} 条通知，
          <span class="text-red-500 font-medium">{{ unreadCount }} 条未读</span>
        </span>
      </div>
      <button
        v-if="unreadCount > 0"
        class="px-4 py-2 text-sm text-blue-600 border border-blue-200 rounded-lg hover:bg-blue-50 transition-colors"
        @click="markAllRead"
      >
        <i class="fas fa-check-double mr-1"></i> 全部已读
      </button>
    </div>

    <!-- 通知列表 -->
    <div class="space-y-3">
      <div v-if="loading" class="ui-card text-center py-12">
        <i class="fas fa-spinner fa-spin text-2xl text-gray-400"></i>
        <p class="text-gray-500 mt-2">加载中...</p>
      </div>

      <div v-else-if="notifications.length === 0" class="ui-card text-center py-12">
        <i class="fas fa-bell-slash text-4xl text-gray-300 mb-4"></i>
        <p class="text-gray-500">暂无通知</p>
      </div>

      <div
        v-else
        v-for="notification in notifications"
        :key="notification.id"
        class="ui-card hover:shadow-md transition-shadow cursor-pointer"
        :class="{ 'bg-blue-50': !notification.is_read }"
        @click="handleNotificationClick(notification)"
      >
        <div class="flex items-start gap-4">
          <!-- 图标 -->
          <div class="flex-shrink-0 w-10 h-10 rounded-full flex items-center justify-center"
            :class="getIconBgClass(notification.type)"
          >
            <i class="fas" :class="getIconClass(notification.type)"></i>
          </div>

          <!-- 内容 -->
          <div class="flex-1 min-w-0">
            <div class="flex items-center justify-between gap-2">
              <h4 class="text-sm font-semibold text-gray-800 truncate">
                {{ notification.title }}
              </h4>
              <span
                v-if="!notification.is_read"
                class="flex-shrink-0 w-2 h-2 bg-blue-500 rounded-full"
              ></span>
            </div>
            <p class="mt-1 text-sm text-gray-600">
              {{ notification.content }}
            </p>
            <p class="mt-2 text-xs text-gray-400">
              {{ formatTime(notification.created_at) }}
            </p>
          </div>

          <!-- 操作 -->
          <div class="flex-shrink-0 flex items-center">
            <button
              v-if="!notification.is_read"
              class="p-2 text-gray-400 hover:text-blue-500 transition-colors"
              title="标记已读"
              @click.stop="markAsRead(notification.id)"
            >
              <i class="fas fa-check"></i>
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- 分页 -->
    <div v-if="total > pageSize" class="mt-6 flex justify-center">
      <div class="flex items-center space-x-2">
        <button
          class="px-3 py-1 text-sm border rounded hover:bg-gray-50 disabled:opacity-50"
          :disabled="currentPage === 1"
          @click="loadPage(currentPage - 1)"
        >
          上一页
        </button>
        <span class="text-sm text-gray-600">
          第 {{ currentPage }} / {{ totalPages }} 页
        </span>
        <button
          class="px-3 py-1 text-sm border rounded hover:bg-gray-50 disabled:opacity-50"
          :disabled="currentPage >= totalPages"
          @click="loadPage(currentPage + 1)"
        >
          下一页
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { notificationAPI } from '@/api/notifications'

const router = useRouter()
const notifications = ref([])
const total = ref(0)
const unreadCount = ref(0)
const loading = ref(false)
const currentPage = ref(1)
const pageSize = 20

const totalPages = computed(() => Math.ceil(total.value / pageSize))

async function loadNotifications(page = 1) {
  loading.value = true
  try {
    const res = await notificationAPI.getList({
      limit: pageSize,
      offset: (page - 1) * pageSize
    })
    notifications.value = res.items || []
    total.value = res.total || 0
    unreadCount.value = res.unread_count || 0
    currentPage.value = page
  } catch (e) {
    console.error('加载通知失败', e)
  } finally {
    loading.value = false
  }
}

function loadPage(page) {
  loadNotifications(page)
}

async function markAsRead(id) {
  try {
    await notificationAPI.markAsRead(id)
    loadNotifications(currentPage.value)
  } catch (e) {
    console.error('标记已读失败', e)
  }
}

async function markAllRead() {
  try {
    await notificationAPI.markAllRead()
    loadNotifications(currentPage.value)
  } catch (e) {
    console.error('标记全部已读失败', e)
  }
}

function handleNotificationClick(notification) {
  if (!notification.is_read) {
    markAsRead(notification.id)
  }

  // 根据类型跳转
  switch (notification.related_type) {
    case 'defense_schedule':
      router.push(`/defense?schedule=${notification.related_id}`)
      break
    case 'defense_team':
      router.push('/defense')
      break
    case 'forum_post':
      router.push(`/forum?post=${notification.related_id}`)
      break
    case 'resource':
      router.push('/resources')
      break
    default:
      break
  }
}

function getIconClass(type) {
  const icons = {
    'DEFENSE_APPLICATION_APPROVED': 'fa-check-circle',
    'DEFENSE_APPLICATION_REJECTED': 'fa-times-circle',
    'DEFENSE_GROUP_ASSIGNED': 'fa-users',
    'NEW_DEFENSE_SCHEDULE': 'fa-calendar-alt',
    'POST_APPROVED': 'fa-newspaper',
    'POST_REJECTED': 'fa-newspaper',
    'POST_REPLY': 'fa-comment',
    'POST_LIKED': 'fa-heart',
    'WORK_APPROVED': 'fa-file-check',
    'WORK_REJECTED': 'fa-file-times',
    'default': 'fa-bell'
  }
  return icons[type] || icons.default
}

function getIconBgClass(type) {
  const classes = {
    'DEFENSE_APPLICATION_APPROVED': 'bg-green-100 text-green-600',
    'DEFENSE_APPLICATION_REJECTED': 'bg-red-100 text-red-600',
    'DEFENSE_GROUP_ASSIGNED': 'bg-blue-100 text-blue-600',
    'NEW_DEFENSE_SCHEDULE': 'bg-purple-100 text-purple-600',
    'POST_APPROVED': 'bg-green-100 text-green-600',
    'POST_REJECTED': 'bg-red-100 text-red-600',
    'POST_REPLY': 'bg-orange-100 text-orange-600',
    'POST_LIKED': 'bg-pink-100 text-pink-600',
    'WORK_APPROVED': 'bg-green-100 text-green-600',
    'WORK_REJECTED': 'bg-red-100 text-red-600',
    'default': 'bg-gray-100 text-gray-600'
  }
  return classes[type] || classes.default
}

function formatTime(timestamp) {
  if (!timestamp) return ''
  const date = new Date(timestamp)
  const now = new Date()
  const diff = now - date
  const minutes = Math.floor(diff / 60000)
  const hours = Math.floor(diff / 3600000)
  const days = Math.floor(diff / 86400000)

  if (minutes < 1) return '刚刚'
  if (minutes < 60) return `${minutes}分钟前`
  if (hours < 24) return `${hours}小时前`
  if (days < 7) return `${days}天前`
  return date.toLocaleDateString('zh-CN', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  })
}

onMounted(() => {
  loadNotifications()
})
</script>

<style scoped>
.notifications-page {
  padding: 24px;
  width: 90%;
  margin: 0 auto;
}
</style>
