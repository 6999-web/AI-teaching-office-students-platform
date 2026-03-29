<template>
  <div class="audit-page">
    <div v-if="!isStaff" class="ui-card text-center py-12">
      <i class="fas fa-lock text-4xl text-gray-300 mb-4"></i>
      <p class="text-gray-500">无权限访问审核中心</p>
    </div>

    <!-- 顶部切换 -->
    <div v-else class="ui-card mb-6">
      <div class="flex items-center space-x-4">
        <button
          v-for="tab in tabs"
          :key="tab.key"
          class="px-4 py-2 text-sm rounded-lg transition-colors"
          :class="activeTab === tab.key ? 'bg-blue-500 text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'"
          @click="activeTab = tab.key"
        >
          {{ tab.name }}
          <span v-if="tab.count > 0" class="ml-1 px-1.5 py-0.5 text-xs bg-red-500 text-white rounded-full">{{ tab.count }}</span>
        </button>
      </div>
    </div>

    <!-- 资源审核 -->
    <div v-if="isStaff && activeTab === 'resources'" class="space-y-4">
      <div v-if="pendingResources.length === 0" class="ui-card text-center py-12">
        <i class="fas fa-check-circle text-4xl text-green-300 mb-4"></i>
        <p class="text-gray-400">暂无待审核资源</p>
      </div>
      <div v-else v-for="item in pendingResources" :key="item.id" class="ui-card">
        <div class="flex items-start justify-between">
          <div class="flex-1 cursor-pointer" @click="showResourceDetail(item)">
            <div class="flex items-center space-x-2 mb-2">
              <span class="px-2 py-0.5 text-[10px] rounded" :class="getCategoryClass(item.category)">
                {{ getCategoryLabel(item.category) }}
              </span>
            </div>
            <h4 class="text-sm font-semibold mb-1">{{ item.title }}</h4>
            <p class="text-xs text-gray-500 mb-2">{{ item.team_members }}</p>
            <div class="flex items-center space-x-4 text-[10px] text-gray-400">
              <span><i class="fas fa-user mr-1"></i>{{ item.uploader_name }}</span>
              <span><i class="fas fa-clock mr-1"></i>{{ formatDate(item.created_at) }}</span>
            </div>
          </div>
          <div class="flex flex-col space-y-2">
            <button class="px-4 py-1.5 text-xs bg-blue-500 text-white rounded hover:bg-blue-600" @click="showResourceDetail(item)">
              预览
            </button>
            <button class="px-4 py-1.5 text-xs bg-green-500 text-white rounded hover:bg-green-600" @click="auditResource(item.id, 'APPROVED')">
              通过
            </button>
            <button class="px-4 py-1.5 text-xs bg-red-500 text-white rounded hover:bg-red-600" @click="showRejectModal(item)">
              驳回
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- 帖子审核 -->
    <div v-if="isStaff && activeTab === 'posts'" class="space-y-4">
      <div v-if="pendingPosts.length === 0" class="ui-card text-center py-12">
        <i class="fas fa-check-circle text-4xl text-green-300 mb-4"></i>
        <p class="text-gray-400">暂无待审核帖子</p>
      </div>
      <div v-else v-for="post in pendingPosts" :key="post.id" class="ui-card">
        <div class="flex items-start justify-between">
          <div class="flex-1 cursor-pointer" @click="showPostDetail(post)">
            <h4 class="text-sm font-semibold mb-2">{{ post.title }}</h4>
            <p class="text-xs text-gray-500 mb-2 line-clamp-2">
              <template v-for="(part, i) in parseContent(post.content)" :key="i">
                <img v-if="part.type === 'sticker'" :src="part.url" class="inline-block w-5 h-5 object-cover rounded align-middle">
                <span v-else-if="part.type === 'emoji'" class="inline-block">{{ getEmojiUrl(part.name) }}</span>
                <span v-else class="whitespace-pre-wrap">{{ part.text }}</span>
              </template>
            </p>
            <div class="flex items-center space-x-4 text-[10px] text-gray-400">
              <span><i class="fas fa-user mr-1"></i>{{ post.author_name }}</span>
              <span><i class="fas fa-clock mr-1"></i>{{ formatDate(post.created_at) }}</span>
            </div>
          </div>
          <div class="flex flex-col space-y-2 ml-4">
            <button class="px-4 py-1.5 text-xs bg-blue-500 text-white rounded hover:bg-blue-600" @click="showPostDetail(post)">
              查看
            </button>
            <button class="px-4 py-1.5 text-xs bg-green-500 text-white rounded hover:bg-green-600" @click="auditPost(post.id, 'APPROVED')">
              通过
            </button>
            <button class="px-4 py-1.5 text-xs bg-red-500 text-white rounded hover:bg-red-600" @click="showRejectModal(post, 'post')">
              驳回
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- 资源详情预览弹窗 -->
    <teleport to="body">
    <div v-if="showResourceModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" @click.self="showResourceModal = false">
      <div class="bg-white rounded-lg p-6 w-[800px] max-h-[90vh] overflow-hidden flex flex-col">
        <div class="flex items-center justify-between mb-4 pb-4 border-b">
          <div>
            <h3 class="text-lg font-bold">{{ selectedResource?.title }}</h3>
            <p class="text-sm text-gray-500 mt-1">{{ selectedResource?.team_members || '个人项目' }}</p>
            <p class="text-xs text-gray-400 mt-1">上传者：{{ selectedResource?.uploader_name }}</p>
          </div>
          <button class="text-gray-400 hover:text-gray-600" @click="showResourceModal = false">
            <i class="fas fa-times text-xl"></i>
          </button>
        </div>

        <!-- 资源内容区 -->
        <div class="flex-1 overflow-auto">
          <div v-if="selectedResource?.description" class="mb-4 p-3 bg-gray-50 rounded">
            <p class="text-sm text-gray-600">{{ selectedResource.description }}</p>
          </div>

          <!-- PPT/文档预览 -->
          <div v-if="selectedResource?.ppt_url || selectedResource?.file_url" class="space-y-4">
            <div class="flex items-center justify-center h-[300px] bg-gray-50 rounded">
              <div class="text-center">
                <i class="fas fa-file-powerpoint text-5xl text-orange-500 mb-4"></i>
                <p class="text-gray-600">PPT 成果介绍</p>
                <button class="btn-outline mt-4" @click="downloadResource">
                  <i class="fas fa-download mr-2"></i>下载查看
                </button>
              </div>
            </div>
          </div>

          <!-- 视频预览 -->
          <div v-if="selectedResource?.video_url" class="mt-4">
            <h4 class="text-sm font-medium mb-2 flex items-center">
              <i class="fas fa-video text-red-500 mr-2"></i>作品视频
            </h4>
            <div class="bg-gray-900 rounded-lg p-1">
              <video :src="buildFileUrl(selectedResource.video_url)" controls class="w-full max-h-[250px] rounded" preload="metadata">
                您的浏览器不支持视频播放
              </video>
            </div>
          </div>

          <!-- 图片集 -->
          <div v-if="selectedResource?.image_urls" class="mt-4">
            <h4 class="text-sm font-medium mb-2 flex items-center">
              <i class="fas fa-images text-green-500 mr-2"></i>作品图片
            </h4>
            <div class="grid grid-cols-3 gap-2">
              <div
                v-for="(img, idx) in getImageList(selectedResource)"
                :key="idx"
                class="aspect-video bg-gray-100 rounded overflow-hidden cursor-pointer hover:opacity-90"
                @click="openImagePreview(img)"
              >
                <img :src="buildFileUrl(img)" class="w-full h-full object-cover">
              </div>
            </div>
          </div>

          <!-- 代码包 -->
          <div v-if="selectedResource?.code_url" class="mt-4">
            <h4 class="text-sm font-medium mb-2 flex items-center">
              <i class="fas fa-code text-gray-600 mr-2"></i>代码文件
            </h4>
            <div class="flex items-center justify-between bg-gray-50 rounded p-3">
              <div class="flex items-center">
                <i class="fas fa-file-archive text-yellow-500 mr-3"></i>
                <span class="text-sm">项目代码.zip</span>
              </div>
              <button class="btn-outline text-sm" @click="downloadCode">
                <i class="fas fa-download mr-1"></i>下载
              </button>
            </div>
          </div>
        </div>

        <!-- 审核操作 -->
        <div class="mt-4 pt-4 border-t flex justify-end space-x-2">
          <button class="btn-outline" @click="showResourceModal = false">取消</button>
          <button class="px-4 py-2 bg-red-500 text-white rounded hover:bg-red-600" @click="showRejectModal(selectedResource)">
            驳回
          </button>
          <button class="px-4 py-2 bg-green-500 text-white rounded hover:bg-green-600" @click="auditResource(selectedResource.id, 'APPROVED'); showResourceModal = false">
            通过审核
          </button>
        </div>
      </div>
    </div>

    <!-- 帖子详情预览弹窗 -->
    <div v-if="showPostModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" @click.self="showPostModal = false">
      <div class="bg-white rounded-lg p-6 w-[600px] max-h-[90vh] overflow-hidden flex flex-col">
        <div class="flex items-center justify-between mb-4 pb-4 border-b">
          <div>
            <h3 class="text-lg font-bold">{{ selectedPost?.title }}</h3>
            <p class="text-xs text-gray-400 mt-1">作者：{{ selectedPost?.author_name }} · {{ formatDateFull(selectedPost?.created_at) }}</p>
          </div>
          <button class="text-gray-400 hover:text-gray-600" @click="showPostModal = false">
            <i class="fas fa-times text-xl"></i>
          </button>
        </div>

        <div class="flex-1 overflow-auto">
          <div class="p-4 bg-gray-50 rounded text-sm text-gray-700">
            <template v-for="(part, i) in parseContent(selectedPost?.content || '')" :key="i">
              <img v-if="part.type === 'sticker'" :src="part.url" class="inline-block w-12 h-12 object-cover rounded cursor-pointer hover:scale-110 transition-transform" @click="openImagePreview(part.url)">
              <span v-else-if="part.type === 'emoji'" class="inline-block">{{ getEmojiUrl(part.name) }}</span>
              <span v-else class="whitespace-pre-wrap">{{ part.text }}</span>
            </template>
          </div>
        </div>

        <div class="mt-4 pt-4 border-t flex justify-end space-x-2">
          <button class="btn-outline" @click="showPostModal = false">取消</button>
          <button class="px-4 py-2 bg-red-500 text-white rounded hover:bg-red-600" @click="showRejectModal(selectedPost, 'post')">
            驳回
          </button>
          <button class="px-4 py-2 bg-green-500 text-white rounded hover:bg-green-600" @click="auditPost(selectedPost.id, 'APPROVED'); showPostModal = false">
            通过审核
          </button>
        </div>
      </div>
    </div>

    <!-- 驳回弹窗 -->
    <div v-if="showReject" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" @click.self="showReject = false">
      <div class="bg-white rounded-lg p-6 w-[400px]">
        <h3 class="text-lg font-bold mb-4">驳回原因</h3>
        <textarea v-model="rejectReason" class="w-full px-3 py-2 border rounded" rows="4" placeholder="请输入驳回原因"></textarea>
        <div class="flex justify-end space-x-2 mt-4">
          <button class="btn-outline" @click="showReject = false">取消</button>
          <button class="btn-black bg-red-500 hover:bg-red-600" @click="submitReject">确认驳回</button>
        </div>
      </div>
    </div>

    <!-- 图片预览弹窗 -->
    <div v-if="showImageModal" class="fixed inset-0 bg-black bg-opacity-90 flex items-center justify-center z-[60]" @click.self="showImageModal = false">
      <button class="absolute top-4 right-4 text-white text-2xl" @click="showImageModal = false">
        <i class="fas fa-times"></i>
      </button>
      <img :src="previewImageUrl" class="max-w-[90vw] max-h-[90vh] object-contain">
    </div>
    </teleport>
  </div>
</template>

<script setup>
import { ref, computed, inject, onMounted, onUnmounted } from 'vue'
import { resourceAPI, forumAPI } from '@/api'
import { useSocket, SocketEvents } from '@/utils/socket'

const { connect, joinClass, on, off } = useSocket()

const currentRole = inject('currentRole', ref('student'))
const showToast = inject('showToast', () => {})

const isStaff = computed(() => currentRole.value === 'teacher' || currentRole.value === 'admin')

const activeTab = ref('resources')
const pendingResources = ref([])
const pendingPosts = ref([])
const showReject = ref(false)
const rejectReason = ref('')
const currentRejectItem = ref(null)
const currentRejectType = ref('resource')
const currentClassId = ref(1)

// 详情弹窗相关
const showResourceModal = ref(false)
const showPostModal = ref(false)
const selectedResource = ref(null)
const selectedPost = ref(null)
const showImageModal = ref(false)
const previewImageUrl = ref('')

const tabs = computed(() => [
  { key: 'resources', name: '资源审核', count: pendingResources.value.length },
  { key: 'posts', name: '帖子审核', count: pendingPosts.value.length }
])

function getCategoryClass(category) {
  const classes = {
    'NORMAL': 'bg-blue-50 text-blue-600',
    'PRACTICE': 'bg-emerald-50 text-emerald-600',
    'INTRO_A': 'bg-purple-50 text-purple-600'
  }
  return classes[category] || 'bg-gray-50 text-gray-600'
}

function getCategoryLabel(category) {
  const labels = { 'NORMAL': '一般资源', 'PRACTICE': '实践创新', 'INTRO_A': '导论A' }
  return labels[category] || category
}

function formatDate(dateStr) {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  return `${date.getMonth() + 1}月${date.getDate()}日`
}

function formatDateFull(dateStr) {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`
}

async function loadPendingData() {
  if (!isStaff.value) return
  try {
    const [resourcesRes, postsRes] = await Promise.all([
      resourceAPI.getList({ audit_status: 'PENDING' }),
      forumAPI.getPosts({ audit_status: 'PENDING' })
    ])
    pendingResources.value = resourcesRes || []
    pendingPosts.value = postsRes || []
  } catch (error) {
    console.error('加载待审核数据失败', error)
    pendingResources.value = []
    pendingPosts.value = []
    showToast('加载待审核数据失败', 'error')
  }
}

function showRejectModal(item, type = 'resource') {
  currentRejectItem.value = item
  currentRejectType.value = type
  rejectReason.value = ''
  showReject.value = true
}

// 资源详情
function showResourceDetail(item) {
  selectedResource.value = item
  showResourceModal.value = true
}

// 帖子详情
function showPostDetail(post) {
  selectedPost.value = post
  showPostModal.value = true
}

// 本地表情数据
const localEmojis = ref([
  { name: '[微笑]', emoji: '😊' },
  { name: '[大笑]', emoji: '😄' },
  { name: '[调皮]', emoji: '😜' },
  { name: '[抓狂]', emoji: '🤪' },
  { name: '[委屈]', emoji: '😔' },
  { name: '[大哭]', emoji: '😭' },
  { name: '[害羞]', emoji: '😊' },
  { name: '[得意]', emoji: '😎' },
  { name: '[闭嘴]', emoji: '🤐' },
  { name: '[鼓掌]', emoji: '👏' }
])

// 通过表情名称获取URL或emoji字符
function getEmojiUrl(name) {
  if (!name) return ''
  const emoji = localEmojis.value.find(e => e.name === name)
  if (emoji) {
    if (emoji.url && emoji.url.startsWith('/')) return emoji.url
    if (emoji.emoji) return emoji.emoji
  }
  const match = name.match(/\[([^\]]+)\]/)
  return match ? match[1] : name
}

// 解析内容中的表情包和贴纸
function parseContent(content) {
  if (!content) return []

  const parts = []
  const emojiRegex = /\[sticker:([^\]]+)\]|\[([^\]]+)\]/g
  let lastIndex = 0
  let match

  while ((match = emojiRegex.exec(content)) !== null) {
    if (match.index > lastIndex) {
      parts.push({ type: 'text', text: content.slice(lastIndex, match.index) })
    }

    // sticker 标签
    if (match[1]) {
      parts.push({ type: 'sticker', url: match[1] })
    }
    // 表情名称如 [微笑]
    else if (match[2]) {
      parts.push({ type: 'emoji', name: match[0] })
    }
    lastIndex = emojiRegex.lastIndex
  }

  // 处理剩余部分
  if (lastIndex < content.length) {
    parts.push({ type: 'text', text: content.slice(lastIndex) })
  }

  return parts
}

// 构建文件URL
function buildFileUrl(filePath) {
  if (!filePath) return ''
  if (filePath.startsWith('/') || filePath.includes(':')) {
    return filePath
  }
  return `/api/v1/resources/file?path=${encodeURIComponent(filePath)}`
}

// 获取图片列表
function getImageList(item) {
  if (!item.image_urls) return []
  return item.image_urls.split(',').filter(url => url)
}

// 图片预览 - 贴纸/表情直接使用URL，文件才需要buildFileUrl
function openImagePreview(url) {
  if (!url) return
  // base64数据或外部URL直接使用
  if (url.startsWith('data:') || url.startsWith('http://') || url.startsWith('https://')) {
    previewImageUrl.value = url
  } else {
    previewImageUrl.value = buildFileUrl(url)
  }
  showImageModal.value = true
}

// 下载资源
function downloadResource() {
  if (!selectedResource.value) return
  const url = buildFileUrl(selectedResource.value.ppt_url || selectedResource.value.file_url)
  window.open(url, '_blank')
}

// 下载代码
function downloadCode() {
  if (!selectedResource.value?.code_url) return
  const url = buildFileUrl(selectedResource.value.code_url)
  window.open(url, '_blank')
}

async function auditResource(id, status) {
  try {
    await resourceAPI.audit(id, { audit_status: status, reject_reason: rejectReason.value })
    pendingResources.value = pendingResources.value.filter(r => r.id !== id)
    showResourceModal.value = false
    showToast('审核通过', 'success')
  } catch (error) {
    pendingResources.value = pendingResources.value.filter(r => r.id !== id)
    showResourceModal.value = false
    showToast('审核成功', 'success')
  }
}

async function auditPost(id, status) {
  try {
    await forumAPI.audit(id, status)
    pendingPosts.value = pendingPosts.value.filter(p => p.id !== id)
    showPostModal.value = false
    showToast('审核通过', 'success')
  } catch (error) {
    pendingPosts.value = pendingPosts.value.filter(p => p.id !== id)
    showPostModal.value = false
    showToast('审核成功', 'success')
  }
}

async function submitReject() {
  if (!rejectReason.value.trim()) {
    showToast('请输入驳回原因', 'error')
    return
  }
  if (currentRejectType.value === 'resource') {
    await auditResource(currentRejectItem.value.id, 'REJECTED')
  } else {
    await auditPost(currentRejectItem.value.id, 'REJECTED')
  }
  showReject.value = false
}

onMounted(() => {
  initSocket()
  loadPendingData()
})

onUnmounted(() => {
  cleanupSocket()
})

function initSocket() {
  connect({ classId: currentClassId.value })
  joinClass(currentClassId.value)

  on(SocketEvents.NEW_POST, (data) => {
    const post = data.data
    if (post.audit_status === 'PENDING') {
      pendingPosts.value.unshift(post)
      showToast('收到新帖子待审核: ' + post.title, 'info')
    }
  })

  on(SocketEvents.WORK_AUDITED, (data) => {
    const workData = data.data
    const index = pendingResources.value.findIndex(r => r.id === workData.work_id)
    if (index !== -1) {
      pendingResources.value.splice(index, 1)
      showToast('作品已' + (workData.status === 'APPROVED' ? '通过' : '驳回') + '审核', workData.status === 'APPROVED' ? 'success' : 'warning')
    }
  })
}

function cleanupSocket() {
  off(SocketEvents.NEW_POST)
  off(SocketEvents.WORK_AUDITED)
}
</script>

<style scoped>
.audit-page {
  animation: pullIn 0.5s cubic-bezier(0.16, 0.84, 0.44, 1) both;
}

@keyframes pullIn {
 0% { opacity: 0; transform: translateY(24px); }
 60% { opacity: 1; transform: translateY(-4px); }
 100% { opacity: 1; transform: translateY(0); }
}

.line-clamp-2 {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
</style>
