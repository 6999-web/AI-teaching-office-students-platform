<template>
  <div class="teacher-resources-page">
    <!-- 筛选器区 -->
    <div class="ui-card mb-6">
      <div class="flex items-center justify-between">
        <div class="flex items-center space-x-4">
          <select v-model="filterClassId" @change="loadResources" class="px-3 py-2 border border-gray-200 rounded text-sm">
            <option :value="0">全部班级</option>
            <option v-for="c in teacherClasses" :key="c.id" :value="c.id">
              {{ c.course_name }} - {{ c.class_name }}
            </option>
          </select>
          <select v-model="filterType" @change="loadResources" class="px-3 py-2 border border-gray-200 rounded text-sm">
            <option value="">全部类型</option>
            <option value="SLIDE">课件</option>
            <option value="LESSON_PLAN">教案</option>
            <option value="REFERENCE">参考资料</option>
            <option value="VIDEO">视频</option>
            <option value="OTHER">其他</option>
          </select>
          <select v-model="filterStatus" @change="loadResources" class="px-3 py-2 border border-gray-200 rounded text-sm">
            <option value="">全部状态</option>
            <option value="DRAFT">草稿（仅自己可见）</option>
            <option value="APPROVED">已公布（学生可见）</option>
          </select>
          <div class="relative">
            <input
              v-model="searchKeyword"
              @input="handleSearch"
              type="text"
              placeholder="搜索资源名称..."
              class="px-3 py-2 border border-gray-200 rounded text-sm w-64 pr-8"
            >
            <i class="fas fa-search absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 text-sm"></i>
          </div>
          <button @click="loadResources" class="px-3 py-2 text-sm text-blue-600 hover:bg-blue-50 rounded">
            <i class="fas fa-filter mr-1"></i>筛选
          </button>
        </div>
        <div class="flex items-center space-x-2">
          <button
            type="button"
            class="btn-outline text-red-500 hover:text-red-600 disabled:opacity-50 disabled:cursor-not-allowed"
            :disabled="selectedCount === 0 || deleting"
            @click="confirmBatchDelete"
          >
            <i class="fas fa-trash mr-2"></i>批量删除<span v-if="selectedCount > 0">（{{ selectedCount }}）</span>
          </button>
          <button class="btn-black" @click="showUploadModal = true">
            <i class="fas fa-upload mr-2"></i>上传资料
          </button>
        </div>
      </div>
    </div>

    <div class="grid grid-cols-12 gap-6">
      <!-- 左侧资源列表 -->
      <div class="col-span-4">
        <div class="ui-card" style="max-height: 700px; overflow-y: auto;">
          <div class="flex items-center justify-between mb-4">
            <h3 class="text-sm font-bold">我的教学资源</h3>
            <label class="flex items-center text-xs text-gray-500 select-none" @click.stop>
              <input
                type="checkbox"
                class="w-4 h-4 mr-2"
                :checked="allPageSelected"
                @change="toggleSelectAllOnPage($event.target.checked)"
              >
              全选本页
            </label>
          </div>
          <div v-if="loading" class="text-center py-8">
            <i class="fas fa-spinner fa-spin text-blue-500"></i>
          </div>
          <div v-else>
            <div v-if="resources.length === 0" class="empty-state">
              <i class="fas fa-folder-open empty-icon"></i>
              <p class="text-sm text-gray-400">暂无教学资源，点击上方按钮上传</p>
            </div>
            <div v-else class="space-y-3">
              <div
                v-for="item in resources"
                :key="item.id"
                class="p-3 border rounded cursor-pointer transition-all"
                :class="selectedResource?.id === item.id ? 'border-blue-500 bg-blue-50' : 'hover:bg-gray-50'"
                @click="selectResource(item)"
              >
                <div class="flex items-center justify-between mb-1">
                  <div class="flex items-center space-x-2">
                    <label class="flex items-center" @click.stop>
                      <input
                        type="checkbox"
                        class="w-4 h-4"
                        :checked="isSelected(item.id)"
                        @change="toggleSelectItem(item.id, $event.target.checked)"
                      >
                    </label>
                    <span class="px-2 py-0.5 text-[10px] rounded" :class="getTypeClass(item.resource_type)">
                      {{ getTypeLabel(item.resource_type) }}
                    </span>
                  </div>
                  <span
                    class="px-2 py-0.5 text-[10px] rounded"
                    :class="item.audit_status === 'APPROVED' ? 'bg-green-50 text-green-600' : 'bg-gray-100 text-gray-500'"
                  >
                    {{ item.audit_status === 'APPROVED' ? '已公布' : '草稿' }}
                  </span>
                </div>
                <h4 class="text-sm font-medium mb-1">{{ item.title }}</h4>
                <p class="text-[10px] text-gray-400">{{ formatDate(item.created_at) }}</p>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 右侧详情预览区 -->
      <div class="col-span-8">
        <div class="ui-card" style="min-height: 700px;">
          <template v-if="selectedResource">
            <!-- 预览头部 -->
            <div class="flex items-center justify-between mb-4 pb-4 border-b">
              <div>
                <h3 class="text-lg font-bold">{{ selectedResource.title }}</h3>
                <p class="text-sm text-gray-500 mt-1">{{ getTypeLabel(selectedResource.resource_type) }}</p>
                <p v-if="selectedResource.description" class="text-xs text-gray-400 mt-1">{{ selectedResource.description }}</p>
              </div>
              <div class="flex space-x-2">
                <button class="btn-outline" @click="downloadResource">
                  <i class="fas fa-download mr-2"></i>下载资料
                </button>
                <button class="btn-outline" @click="togglePublish">
                  <i :class="selectedResource.audit_status === 'APPROVED' ? 'fas fa-eye-slash mr-2' : 'fas fa-share-alt mr-2'"></i>
                  {{ selectedResource.audit_status === 'APPROVED' ? '取消公布' : '公布给学生' }}
                </button>
                <button class="btn-outline" @click="editResource">
                  <i class="fas fa-edit mr-2"></i>编辑
                </button>
                <button class="btn-outline text-red-500 hover:text-red-600" @click="confirmDelete">
                  <i class="fas fa-trash mr-2"></i>删除
                </button>
              </div>
            </div>

            <!-- 资源预览 -->
            <div class="preview-container">
              <!-- PDF/PPT预览 -->
              <div v-if="isDocType(selectedResource.resource_type)" class="space-y-4">
                <div class="flex items-center justify-center h-[450px] bg-gray-50 rounded">
                  <div class="text-center">
                    <i :class="getTypeIcon(selectedResource.resource_type) + ' text-6xl text-blue-500 mb-4'"></i>
                    <p class="text-gray-600">{{ getTypeLabel(selectedResource.resource_type) }}</p>
                    <p class="text-sm text-gray-400 mt-2">点击下方按钮下载查看完整内容</p>
                    <button class="btn-black mt-4" @click="downloadResource">
                      <i class="fas fa-download mr-2"></i>下载资料
                    </button>
                  </div>
                </div>
              </div>

              <!-- 视频预览 -->
              <div v-else-if="selectedResource.resource_type === 'VIDEO'" class="video-section">
                <div class="bg-gray-900 rounded-lg p-1">
                  <video :src="buildFileUrl(selectedResource.file_url)" controls class="w-full max-h-[400px] rounded" preload="metadata">
                    您的浏览器不支持视频播放
                  </video>
                </div>
                <div class="mt-3 flex justify-center">
                  <button class="btn-outline" @click="downloadResource">
                    <i class="fas fa-download mr-2"></i>下载视频
                  </button>
                </div>
              </div>

              <!-- 图片预览 -->
              <div v-else-if="selectedResource.image_urls" class="images-section">
                <h4 class="text-sm font-medium mb-2 flex items-center">
                  <i class="fas fa-images text-green-500 mr-2"></i>资源图片
                  <span class="text-xs text-gray-400 ml-2">({{ getImageList(selectedResource).length }}张)</span>
                </h4>
                <div class="grid grid-cols-3 gap-2">
                  <div
                    v-for="(img, idx) in getImageList(selectedResource)"
                    :key="idx"
                    class="aspect-video bg-gray-100 rounded overflow-hidden cursor-pointer hover:opacity-90 transition-opacity relative group"
                    @click="openImagePreview(img)"
                  >
                    <img :src="buildFileUrl(img)" class="w-full h-full object-cover" @error="handleImageError($event)">
                    <div class="absolute inset-0 bg-black bg-opacity-0 group-hover:bg-opacity-30 transition-opacity flex items-center justify-center">
                      <i class="fas fa-search-plus text-white opacity-0 group-hover:opacity-100 text-lg"></i>
                    </div>
                  </div>
                </div>
                <div class="mt-3 flex justify-center">
                  <button class="btn-outline" @click="downloadResource">
                    <i class="fas fa-download mr-2"></i>下载图片
                  </button>
                </div>
              </div>

              <!-- 无文件 -->
              <div v-else class="flex flex-col items-center justify-center h-[300px] bg-gray-50 rounded">
                <i class="fas fa-file text-5xl text-gray-300 mb-4"></i>
                <p class="text-gray-500">暂无预览文件</p>
              </div>
            </div>

            <!-- 状态提示 -->
            <div v-if="selectedResource.audit_status !== 'APPROVED'" class="mt-4 p-3 bg-gray-50 border border-gray-200 rounded flex items-center">
              <i class="fas fa-lock text-gray-500 mr-2"></i>
              <span class="text-sm text-gray-600">该资源为草稿状态，仅您自己可见。点击"公布给学生"可让学生查看。</span>
            </div>
            <div v-else class="mt-4 p-3 bg-green-50 border border-green-200 rounded flex items-center">
              <i class="fas fa-check-circle text-green-600 mr-2"></i>
              <span class="text-sm text-green-700">该资源已公布，学生可以在资源大厅中查看。</span>
            </div>
          </template>

          <!-- 未选中资源 -->
          <div v-else class="flex flex-col items-center justify-center" style="height: 600px;">
            <i class="fas fa-book text-6xl text-gray-200 mb-4"></i>
            <p class="text-gray-400">从左侧选择一个资源查看详情</p>
          </div>
        </div>
      </div>
    </div>

    <!-- 分页 -->
    <div v-if="totalPages > 1" class="flex justify-center mt-6 space-x-2">
      <button
        v-for="page in totalPages"
        :key="page"
        class="w-8 h-8 rounded text-sm"
        :class="currentPage === page ? 'bg-blue-500 text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'"
        @click="changePage(page)"
      >
        {{ page }}
      </button>
    </div>

    <!-- 上传弹窗 -->
    <teleport to="body">
    <div v-if="showUploadModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" @click.self="showUploadModal = false">
      <div class="bg-white rounded-lg p-6 w-[600px] max-h-[90vh] overflow-y-auto">
        <h3 class="text-lg font-bold mb-4">{{ editingResource ? '编辑教学资源' : '上传教学资源' }}</h3>
        <form @submit.prevent="handleSubmit">
          <div class="space-y-4">
            <div>
              <label class="block text-sm font-medium mb-2">资源标题 <span class="text-red-500">*</span></label>
              <input v-model="uploadForm.title" type="text" class="w-full px-3 py-2 border rounded" required>
            </div>
            <div>
              <label class="block text-sm font-medium mb-2">资源类型 <span class="text-red-500">*</span></label>
              <select v-model="uploadForm.resource_type" class="w-full px-3 py-2 border rounded">
                <option value="SLIDE">课件</option>
                <option value="LESSON_PLAN">教案</option>
                <option value="REFERENCE">参考资料</option>
                <option value="VIDEO">视频</option>
                <option value="OTHER">其他</option>
              </select>
            </div>
            <div>
              <label class="block text-sm font-medium mb-2">资源描述</label>
              <textarea v-model="uploadForm.description" class="w-full px-3 py-2 border rounded" rows="2" placeholder="简单描述资源内容..."></textarea>
            </div>
            <div v-if="!editingResource">
              <label class="block text-sm font-medium mb-2">选择文件 <span class="text-red-500">*</span></label>
              <input
                type="file"
                :accept="getAcceptTypes()"
                class="w-full px-3 py-2 border rounded"
                @change="handleFileChange"
              >
              <p class="text-xs text-gray-400 mt-1">{{ getAcceptHint() }}</p>
            </div>
            <div>
              <label class="block text-sm font-medium mb-2">
                <input type="checkbox" v-model="uploadForm.publish_now" class="mr-2">立即公布给学生
              </label>
              <p class="text-xs text-gray-400">如果不勾选，资源将作为草稿保存，仅您自己可见</p>
            </div>
          </div>

          <div class="flex justify-end space-x-2 mt-6">
            <button type="button" class="btn-outline" @click="closeUploadModal">取消</button>
            <button type="submit" class="btn-black" :disabled="submitting">
              {{ submitting ? '提交中...' : '提交' }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- 删除确认弹窗 -->
    <div v-if="showDeleteModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" @click.self="showDeleteModal = false">
      <div class="bg-white rounded-lg p-6 w-[400px]">
        <h3 class="text-lg font-bold mb-4">确认删除</h3>
        <p v-if="deleteMode === 'single'" class="text-gray-600 mb-6">确定要删除资源 "{{ selectedResource?.title }}" 吗？此操作不可恢复。</p>
        <p v-else class="text-gray-600 mb-6">确定要删除已选 {{ selectedCount }} 个资源吗？此操作不可恢复。</p>
        <div class="flex justify-end space-x-2">
          <button type="button" class="btn-outline" @click="showDeleteModal = false">取消</button>
          <button
            type="button"
            class="px-4 py-2 bg-red-500 text-white rounded hover:bg-red-600 disabled:opacity-50 disabled:cursor-not-allowed"
            :disabled="deleting"
            @click="handleDeleteConfirm"
          >
            确定删除
          </button>
        </div>
      </div>
    </div>

    <!-- 图片预览弹窗 -->
    <div v-if="showImageModal" class="fixed inset-0 bg-black bg-opacity-90 flex items-center justify-center z-50" @click.self="showImageModal = false">
      <button class="absolute top-4 right-4 text-white text-2xl" @click="showImageModal = false">
        <i class="fas fa-times"></i>
      </button>
      <img :src="previewImageUrl" class="max-w-[90vw] max-h-[90vh] object-contain" @click.stop>
    </div>
    </teleport>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, inject, watch } from 'vue'
import { resourceAPI, dashboardAPI, cosUpload, getCosConfig, initCos } from '@/api'

const currentRole = inject('currentRole', ref('teacher'))
const currentClassId = inject('currentClassId', ref(1))
const availableClasses = inject('availableClasses', ref([]))
const showToast = inject('showToast', () => {})

const loading = ref(false)
const submitting = ref(false)
const resources = ref([])
const filterType = ref('')
const filterStatus = ref('')
const filterClassId = ref(0)  // 班级筛选
const teacherClasses = ref([])  // 教师班级列表
const searchKeyword = ref('')
const showUploadModal = ref(false)
const showDeleteModal = ref(false)
const deleteMode = ref('single')
const deleting = ref(false)
const showImageModal = ref(false)
const previewImageUrl = ref('')
const currentPage = ref(1)
const totalPages = ref(1)
const selectedResource = ref(null)
const editingResource = ref(null)
const selectedResourceIds = ref([])

const selectedIdSet = computed(() => new Set(selectedResourceIds.value.map(v => Number(v))))
const selectedCount = computed(() => selectedResourceIds.value.length)
const allPageSelected = computed(() => {
  if (!Array.isArray(resources.value) || resources.value.length === 0) return false
  return resources.value.every(r => selectedIdSet.value.has(Number(r.id)))
})

// 上传表单
const uploadForm = ref({
  title: '',
  resource_type: 'SLIDE',
  description: '',
  file: null,
  publish_now: false
})

const mockResources = [
  {
    id: 101,
    title: '第1讲 课程导论与评估说明',
    resource_type: 'SLIDE',
    description: '课程目标、考核方式与课堂规范',
    audit_status: 'APPROVED',
    created_at: '2026-03-01',
    file_url: '',
    image_urls: ''
  },
  {
    id: 102,
    title: '第2讲 机器学习基础教案',
    resource_type: 'LESSON_PLAN',
    description: '教学重点与课堂练习安排',
    audit_status: 'APPROVED',
    created_at: '2026-03-03',
    file_url: ''
  },
  {
    id: 103,
    title: '课程案例库：警情文本分析',
    resource_type: 'REFERENCE',
    description: '案例数据与分析思路整理',
    audit_status: 'DRAFT',
    created_at: '2026-03-04',
    file_url: ''
  },
  {
    id: 104,
    title: '答辩评分表模板',
    resource_type: 'REFERENCE',
    description: '教师评审评分项与权重说明',
    audit_status: 'APPROVED',
    created_at: '2026-03-05',
    file_url: ''
  },
  {
    id: 105,
    title: '教学视频：模型评估指标',
    resource_type: 'VIDEO',
    description: '准确率、召回率与F1解读',
    audit_status: 'APPROVED',
    created_at: '2026-03-06',
    file_url: ''
  },
  {
    id: 106,
    title: '课程作业说明与模板',
    resource_type: 'OTHER',
    description: '作业提交格式与示例模板',
    audit_status: 'DRAFT',
    created_at: '2026-03-07',
    file_url: ''
  },
  {
    id: 107,
    title: '项目里程碑检查表',
    resource_type: 'REFERENCE',
    description: '阶段目标与进度检查节点',
    audit_status: 'APPROVED',
    created_at: '2026-03-08',
    file_url: ''
  },
  {
    id: 108,
    title: '课堂实验指导：聚类算法',
    resource_type: 'LESSON_PLAN',
    description: '实验步骤与常见问题整理',
    audit_status: 'APPROVED',
    created_at: '2026-03-09',
    file_url: ''
  },
  {
    id: 109,
    title: '教学素材：数据集下载说明',
    resource_type: 'OTHER',
    description: '数据集来源与授权说明',
    audit_status: 'DRAFT',
    created_at: '2026-03-09',
    file_url: ''
  },
  {
    id: 110,
    title: '课程复习提纲',
    resource_type: 'REFERENCE',
    description: '期末复习重点与题型提示',
    audit_status: 'APPROVED',
    created_at: '2026-03-10',
    file_url: ''
  }
]

// 防抖搜索
let searchTimer = null
function handleSearch() {
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    currentPage.value = 1
    loadResources()
  }, 500)
}

// 加载资源列表
async function loadResources() {
  loading.value = true
  try {
    // 处理班级筛选：如果选择了特定班级则使用，否则不限制
    let classId = currentClassId.value
    if (filterClassId.value > 0) {
      classId = filterClassId.value
    }

    const params = {
      mine_only: true,
      page: currentPage.value,
      page_size: 12,
      upload_mode: 'TEACHER'
    }
    // 如果选择了特定班级则添加筛选
    if (filterClassId.value > 0) {
      params.class_id = filterClassId.value
    }
    if (filterType.value) {
      params.resource_type = filterType.value
    }
    if (filterStatus.value) {
      params.audit_status = filterStatus.value
    }
    if (searchKeyword.value) {
      params.search = searchKeyword.value
    }

    const res = await resourceAPI.getList(params)
    if (Array.isArray(res) && res.length > 0) {
      resources.value = res
      totalPages.value = 1
    } else {
      const filtered = mockResources.filter(item => {
        if (filterType.value && item.resource_type !== filterType.value) return false
        if (filterStatus.value && item.audit_status !== filterStatus.value) return false
        if (searchKeyword.value && !item.title.includes(searchKeyword.value)) return false
        return true
      })
      totalPages.value = Math.max(1, Math.ceil(filtered.length / 12))
      const start = (currentPage.value - 1) * 12
      resources.value = filtered.slice(start, start + 12)
    }
  } catch (error) {
    console.error('加载资源失败', error)
    totalPages.value = Math.max(1, Math.ceil(mockResources.length / 12))
    const start = (currentPage.value - 1) * 12
    resources.value = mockResources.slice(start, start + 12)
    showToast('资源加载失败', 'error')
  } finally {
    loading.value = false
  }
}

function selectResource(item) {
  selectedResource.value = item
}

function isSelected(id) {
  return selectedIdSet.value.has(Number(id))
}

function toggleSelectItem(id, checked) {
  const nextId = Number(id)
  const exists = selectedIdSet.value.has(nextId)
  if (checked) {
    if (!exists) selectedResourceIds.value = [...selectedResourceIds.value, nextId]
  } else {
    if (exists) selectedResourceIds.value = selectedResourceIds.value.filter(v => Number(v) !== nextId)
  }
}

function toggleSelectAllOnPage(checked) {
  const pageIds = (resources.value || []).map(r => Number(r.id)).filter(Boolean)
  if (checked) {
    const merged = new Set([...selectedIdSet.value, ...pageIds])
    selectedResourceIds.value = Array.from(merged)
  } else {
    const pageSet = new Set(pageIds)
    selectedResourceIds.value = selectedResourceIds.value.filter(v => !pageSet.has(Number(v)))
  }
}

// 翻页
function changePage(page) {
  currentPage.value = page
  loadResources()
}

// 获取文件类型
function getAcceptTypes() {
  const type = uploadForm.value.resource_type
  if (type === 'VIDEO') return 'video/*'
  if (type === 'SLIDE') return '.pdf,.ppt,.pptx'
  return '.pdf,.doc,.docx,.ppt,.pptx,.zip'
}

function getAcceptHint() {
  const type = uploadForm.value.resource_type
  if (type === 'VIDEO') return '支持 mp4, webm, avi 格式'
  if (type === 'SLIDE') return '支持 PDF, PPT, PPTX 格式'
  return '支持 PDF, Word, PPT, 压缩包等格式'
}

// 处理文件选择
function handleFileChange(e) {
  const files = e.target.files
  if (!files || files.length === 0) return
  uploadForm.value.file = files[0]
}

// 提交表单 - 支持COS直传
async function handleSubmit() {
  if (!uploadForm.value.title) {
    showToast('请填写资源标题', 'error')
    return
  }
  if (!editingResource.value && !uploadForm.value.file) {
    showToast('请选择要上传的文件', 'error')
    return
  }

  submitting.value = true
  try {
    // 获取COS配置
    const cosConfig = await getCosConfig()
    const isCosEnabled = cosConfig && cosConfig.enabled
    

    // 如果有新文件需要上传
    let fileUrl = null
    if (uploadForm.value.file) {
      if (isCosEnabled) {
        // COS上传
        const prefix = `resources/${currentClassId.value}/${Date.now()}/`
        const result = await cosUpload(cosConfig, uploadForm.value.file, prefix)
        fileUrl = result.url
      } else {
        // 本地上传
        const formData = new FormData()
        formData.append('file', uploadForm.value.file)
        formData.append('class_id', currentClassId.value)
        formData.append('title', uploadForm.value.title)
        const res = await resourceAPI.uploadResource(formData)
        fileUrl = res?.file_url || res?.url
      }
    }

    // 使用URL方式创建资源
    const type = uploadForm.value.resource_type
    await resourceAPI.createByUrl({
      class_id: currentClassId.value,
      title: uploadForm.value.title,
      description: uploadForm.value.description || '',
      resource_type: uploadForm.value.resource_type,
      upload_mode: 'TEACHER',
      audit_status: uploadForm.value.publish_now ? 'APPROVED' : 'DRAFT',
      ppt_url: type === 'SLIDE' ? fileUrl : null,
      doc_url: type !== 'SLIDE' && type !== 'VIDEO' ? fileUrl : null,
      video_url: type === 'VIDEO' ? fileUrl : null
    })

    showToast(editingResource.value ? '修改成功' : '上传成功', 'success')
    closeUploadModal()
    loadResources()
  } catch (error) {
    console.error('提交失败', error)
    showToast('提交失败，请重试', 'error')
  } finally {
    submitting.value = false
  }
}

// 关闭上传弹窗
function closeUploadModal() {
  showUploadModal.value = false
  editingResource.value = null
  uploadForm.value = {
    title: '',
    resource_type: 'SLIDE',
    description: '',
    file: null,
    publish_now: false
  }
}

// 编辑资源
function editResource() {
  editingResource.value = selectedResource.value
  uploadForm.value = {
    title: selectedResource.value.title,
    resource_type: selectedResource.value.resource_type || 'SLIDE',
    description: selectedResource.value.description || '',
    file: null,
    publish_now: selectedResource.value.audit_status === 'APPROVED'
  }
  showUploadModal.value = true
}

// 确认删除
function confirmDelete() {
  deleteMode.value = 'single'
  showDeleteModal.value = true
}

function confirmBatchDelete() {
  if (selectedCount.value <= 0) return
  deleteMode.value = 'batch'
  showDeleteModal.value = true
}

async function handleDeleteConfirm() {
  if (deleting.value) return
  deleting.value = true
  try {
    if (deleteMode.value === 'batch') {
      const ids = selectedResourceIds.value.slice()
      if (ids.length === 0) {
        showDeleteModal.value = false
        return
      }

      const results = await Promise.all(
        ids.map(id =>
          resourceAPI
            .delete(id)
            .then(() => ({ id, ok: true }))
            .catch((error) => ({ id, ok: false, error }))
        )
      )

      const okCount = results.filter(r => r.ok).length
      const failCount = results.length - okCount

      if (okCount > 0) showToast(`已删除 ${okCount} 个资源`, 'success')
      if (failCount > 0) showToast(`有 ${failCount} 个资源删除失败`, 'error')

      const failedIds = results.filter(r => !r.ok).map(r => r.id)
      selectedResourceIds.value = failedIds
      if (selectedResource.value && results.some(r => r.ok && Number(r.id) === Number(selectedResource.value.id))) {
        selectedResource.value = null
      }
      showDeleteModal.value = false
      await loadResources()
      return
    }

    if (!selectedResource.value) {
      showDeleteModal.value = false
      return
    }
    const id = Number(selectedResource.value.id)
    await resourceAPI.delete(id)
    showToast('删除成功', 'success')
    showDeleteModal.value = false
    selectedResource.value = null
    selectedResourceIds.value = selectedResourceIds.value.filter(v => Number(v) !== id)
    await loadResources()
  } catch (error) {
    console.error('删除失败', error)
    showToast('删除失败', 'error')
  } finally {
    deleting.value = false
  }
}

// 切换公布状态
async function togglePublish() {
  const newStatus = selectedResource.value.audit_status === 'APPROVED' ? 'DRAFT' : 'APPROVED'
  try {
    await resourceAPI.audit(selectedResource.value.id, {
      audit_status: newStatus
    })
    selectedResource.value.audit_status = newStatus
    showToast(newStatus === 'APPROVED' ? '已公布给学生' : '已取消公布', 'success')
    loadResources()
  } catch (error) {
    console.error('操作失败', error)
    showToast('操作失败', 'error')
  }
}

// 下载资源
function downloadResource() {
  if (!selectedResource.value) return
  const resource = selectedResource.value

  // 如果有文件URL，通过ID下载
  if (resource.file_url || resource.ppt_url || resource.doc_url || resource.video_url) {
    const url = buildDownloadUrl(resource.id)
    window.open(url, '_blank')
  } else if (resource.image_urls) {
    // 如果是图片，下载第一张
    const images = getImageList(resource)
    if (images.length > 0) {
      const url = buildFileUrl(images[0])
      // 触发下载
      const link = document.createElement('a')
      link.href = url
      link.download = ''
      link.target = '_blank'
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
    }
  } else {
    // 通过ID下载
    const url = buildDownloadUrl(resource.id)
    window.open(url, '_blank')
  }
}

function buildDownloadUrl(resourceId) {
  const token = localStorage.getItem('token')
  const baseUrl = `/api/v1/resources/${resourceId}/download`
  return token ? `${baseUrl}?token=${encodeURIComponent(token)}` : baseUrl
}

// 构建文件URL
function buildFileUrl(filePath) {
  if (!filePath) return ''
  const value = String(filePath || '')
  if (/^https?:\/\//i.test(value)) return value
  if (value.startsWith('/')) return value
  return `/api/v1/resources/file?path=${encodeURIComponent(value)}`
}

// 图片列表
function getImageList(item) {
  if (!item.image_urls) return []
  return item.image_urls.split(',').filter(url => url)
}

// 打开图片预览
function openImagePreview(url) {
  previewImageUrl.value = buildFileUrl(url)
  showImageModal.value = true
}

// 图片错误处理
function handleImageError(e) {
  e.target.src = 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjAwIiBoZWlnaHQ9IjE1MCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMjAwIiBoZWlnaHQ9IjE1MCIgZmlsbD0iI2Y1ZjVmNSIvPjx0ZXh0IHg9IjEwMCIgeT0iNzUiIGZpbGw9IiM5Y2EzYWYiIGRvbWluYW50LWJhc2VsaW5lPSJtaWRkbGUiIHRleHQtYW5jaG9yPSJtaWRkbGUiIGZvbnQtZmFtaWx5PSJBcmlhbCIgZm9udC1zaXplPSIxNCI+Tm8gSW1hZ2U8L3RleHQ+PC9zdmc+'
}

// 类型样式
function getTypeClass(type) {
  const classes = {
    'SLIDE': 'bg-blue-50 text-blue-600',
    'LESSON_PLAN': 'bg-purple-50 text-purple-600',
    'REFERENCE': 'bg-green-50 text-green-600',
    'VIDEO': 'bg-red-50 text-red-600',
    'OTHER': 'bg-gray-50 text-gray-600'
  }
  return classes[type] || 'bg-gray-50 text-gray-600'
}

function getTypeLabel(type) {
  const labels = {
    'SLIDE': '课件',
    'LESSON_PLAN': '教案',
    'REFERENCE': '参考资料',
    'VIDEO': '视频',
    'OTHER': '其他'
  }
  return labels[type] || type
}

function getTypeIcon(type) {
  const icons = {
    'SLIDE': 'fas fa-file-powerpoint',
    'LESSON_PLAN': 'fas fa-clipboard-list',
    'REFERENCE': 'fas fa-book',
    'VIDEO': 'fas fa-video',
    'OTHER': 'fas fa-file'
  }
  return icons[type] || 'fas fa-file'
}

function isDocType(type) {
  return ['SLIDE', 'LESSON_PLAN', 'REFERENCE', 'OTHER'].includes(type)
}

function formatDate(dateStr) {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`
}

onMounted(async () => {
  loadResources()
  // 加载教师班级列表
  try {
    const res = await dashboardAPI.getTeacherClasses()
    teacherClasses.value = res || []
  } catch (error) {
    console.error('加载班级列表失败', error)
  }
})

watch(
  () => currentClassId.value,
  () => {
    selectedResource.value = null
    currentPage.value = 1
    loadResources()
  }
)
</script>

<style scoped>
.teacher-resources-page {
  animation: pullIn 0.5s cubic-bezier(0.16, 0.84, 0.44, 1) both;
}

@keyframes pullIn {
  0% { opacity: 0; transform: translateY(24px); }
  60% { opacity: 1; transform: translateY(-4px); }
  100% { opacity: 1; transform: translateY(0); }
}
</style>
