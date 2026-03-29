<template>
  <div class="relative" ref="bellRoot" @mouseenter="handleMouseEnter" @mouseleave="handleMouseLeave">
    <!-- 铃铛按钮 -->
    <button
      type="button"
      class="relative p-2 text-gray-600 hover:text-gray-800 transition-colors"
    >
      <i class="fas fa-bell text-lg"></i>
      <!-- 未读数量角标 -->
      <span
        v-if="unreadCount > 0"
        class="absolute -top-1 -right-1 flex items-center justify-center min-w-[18px] h-[18px] px-1 text-[10px] font-bold text-white bg-red-500 rounded-full"
      >
        {{ unreadCount > 99 ? '99+' : unreadCount }}
      </span>
    </button>

    <!-- 消息下拉弹窗 -->
    <NotificationDropdown
      v-if="dropdownOpen"
      :notifications="notifications"
      :unread-count="unreadCount"
      @close="closeDropdown"
      @mark-read="handleMarkRead"
      @mark-all-read="handleMarkAllRead"
      @view-details="handleViewDetails"
      @mouseenter="cancelClose"
      @mouseleave="scheduleClose"
    />
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import { notificationAPI } from '@/api/notifications'
import NotificationDropdown from './NotificationDropdown.vue'
import { useSocket, SocketEvents } from '@/utils/socket'

const { on, off } = useSocket()
const router = useRouter()
const bellRoot = ref(null)
const dropdownOpen = ref(false)
const notifications = ref([])
const unreadCount = ref(0)
let closeTimer = null
let refreshTimer = null

// 加载未读数量
async function loadUnreadCount() {
  try {
    const res = await notificationAPI.getUnreadCount()
    unreadCount.value = res.unread_count || 0
  } catch (e) {
    console.error('加载未读数量失败', e)
  }
}

// 加载通知列表
async function loadNotifications() {
  try {
    const res = await notificationAPI.getList({ limit: 20, offset: 0 })
    notifications.value = res.items || []
    unreadCount.value = res.unread_count || 0
  } catch (e) {
    console.error('加载通知列表失败', e)
  }
}

function openDropdown() {
  if (closeTimer) {
    clearTimeout(closeTimer)
    closeTimer = null
  }
  dropdownOpen.value = true
  loadNotifications()
}

function scheduleClose() {
  closeTimer = setTimeout(() => {
    closeDropdown()
  }, 200)
}

function cancelClose() {
  if (closeTimer) {
    clearTimeout(closeTimer)
    closeTimer = null
  }
}

function closeDropdown() {
  dropdownOpen.value = false
}

function handleMouseEnter() {
  openDropdown()
}

function handleMouseLeave() {
  scheduleClose()
}

function handleMarkRead(notificationId) {
  notificationAPI.markAsRead(notificationId).then(() => {
    loadUnreadCount()
    loadNotifications()
  })
}

function handleMarkAllRead() {
  notificationAPI.markAllRead().then(() => {
    loadUnreadCount()
    loadNotifications()
  })
}

function handleViewDetails(notification) {
  // 标记已读
  if (!notification.is_read) {
    handleMarkRead(notification.id)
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
      router.push('/forum')
      break
    case 'resource':
      router.push('/resources')
      break
    default:
      break
  }

  closeDropdown()
}

function handleDocumentClick(e) {
  if (!bellRoot.value || bellRoot.value.contains(e.target)) return
  closeDropdown()
}

// Socket.IO 监听
function setupSocketListener() {
  const refreshBell = (data) => {
    console.log('刷新通知铃铛', data)
    loadUnreadCount()
    if (dropdownOpen.value) {
      loadNotifications()
    }
  }

  // 监听所有可能触发通知的事件，保持与首页最近动态同步
  on(SocketEvents.NOTIFICATION, refreshBell)
  on(SocketEvents.NEW_POST, () => refreshBell({ type: 'new_post' }))
  on(SocketEvents.WORK_AUDITED, () => refreshBell({ type: 'work_audited' }))
  on(SocketEvents.DEFENSE_UPDATE, () => refreshBell({ type: 'defense_update' }))
}

onMounted(() => {
  loadUnreadCount()
  // 定期刷新未读数
  refreshTimer = setInterval(loadUnreadCount, 30000)
  document.addEventListener('click', handleDocumentClick)
  // 延迟设置Socket监听，确保socket已初始化
  setTimeout(setupSocketListener, 1000)
})

onBeforeUnmount(() => {
  if (refreshTimer) {
    clearInterval(refreshTimer)
  }
  document.removeEventListener('click', handleDocumentClick)
  if (closeTimer) {
    clearTimeout(closeTimer)
  }
  // 移除socket监听
  off(SocketEvents.NOTIFICATION)
  off(SocketEvents.NEW_POST)
  off(SocketEvents.WORK_AUDITED)
  off(SocketEvents.DEFENSE_UPDATE)
})
</script>
