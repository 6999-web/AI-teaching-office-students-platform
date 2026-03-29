<template>
  <div
    class="absolute right-0 top-12 w-96 bg-white border border-gray-200 rounded-lg shadow-lg z-[200] pull-in-500 overflow-hidden"
    @mouseenter="handleMouseEnter"
    @mouseleave="handleMouseLeave"
  >
    <!-- 头部 -->
    <div class="flex items-center justify-between px-4 py-3 border-b border-gray-100 bg-gray-50">
      <div class="flex items-center gap-2">
        <span class="text-sm font-semibold text-gray-700">通知消息</span>
        <span v-if="unreadCount > 0" class="px-2 py-0.5 text-[10px] font-medium text-white bg-red-500 rounded-full">
          {{ unreadCount }} 未读
        </span>
      </div>
      <button
        v-if="unreadCount > 0"
        type="button"
        class="text-xs text-blue-600 hover:text-blue-700"
        @click.stop="$emit('mark-all-read')"
      >
        全部已读
      </button>
    </div>

    <!-- 通知列表 -->
    <div class="max-h-[400px] overflow-y-auto">
      <div v-if="notifications.length === 0" class="py-12 text-center text-gray-400">
        <i class="fas fa-bell-slash text-3xl mb-3"></i>
        <p class="text-sm">暂无通知</p>
      </div>

      <div
        v-for="notification in notifications"
        :key="notification.id"
        class="px-4 py-3 border-b border-gray-50 hover:bg-gray-50 transition-colors cursor-pointer"
        :class="{ 'bg-blue-50': !notification.is_read }"
        @click="$emit('view-details', notification)"
      >
        <div class="flex items-start gap-3">
          <!-- 图标 -->
          <div class="flex-shrink-0 mt-0.5 w-8 h-8 rounded-full flex items-center justify-center"
            :class="getIconBgClass(notification.type)"
          >
            <i class="fas text-sm" :class="getIconClass(notification.type)"></i>
          </div>

          <!-- 内容 -->
          <div class="flex-1 min-w-0">
            <div class="flex items-center justify-between gap-2">
              <p class="text-sm font-medium text-gray-800 truncate">
                {{ notification.title }}
              </p>
              <!-- 未读点 -->
              <span
                v-if="!notification.is_read"
                class="flex-shrink-0 w-2 h-2 bg-blue-500 rounded-full"
              ></span>
            </div>
            <p class="mt-0.5 text-xs text-gray-500 line-clamp-2">
              {{ notification.content }}
            </p>
            <p class="mt-1 text-[10px] text-gray-400">
              {{ formatTime(notification.created_at) }}
            </p>
          </div>
        </div>
      </div>
    </div>

    <!-- 底部 -->
    <div class="px-4 py-2 border-t border-gray-100 bg-gray-50 text-center">
      <router-link
        to="/notifications"
        class="text-xs text-blue-600 hover:text-blue-700"
        @click="$emit('close')"
      >
        查看全部消息
      </router-link>
    </div>
  </div>
</template>

<script setup>
import { ref, onBeforeUnmount } from 'vue'

const props = defineProps({
  notifications: {
    type: Array,
    default: () => []
  },
  unreadCount: {
    type: Number,
    default: 0
  }
})

const emit = defineEmits(['close', 'mark-read', 'mark-all-read', 'view-details', 'mouseenter', 'mouseleave'])

const closeTimer = ref(null)

function handleMouseEnter() {
  emit('mouseenter')
}

function handleMouseLeave() {
  emit('mouseleave')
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
  return date.toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' })
}

onBeforeUnmount(() => {
  if (closeTimer.value) {
    clearTimeout(closeTimer.value)
  }
})
</script>

<style scoped>
.line-clamp-2 {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

@keyframes pullIn {
  0% { opacity: 0; transform: translateY(8px); }
  100% { opacity: 1; transform: translateY(0); }
}

.pull-in-500 {
  animation: pullIn 0.3s ease;
}
</style>
