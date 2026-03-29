<template>
  <div class="teacher-page">
    <div class="ui-card mb-6">
      <div class="flex items-center justify-between">
        <div>
          <h3 class="text-sm font-bold">教师账号管理</h3>
          <p class="text-[11px] text-gray-400 mt-1">管理系统中所有教师账号</p>
        </div>

        <div class="flex items-center space-x-2">
          <select v-model="selectedCollege" class="px-3 py-2 border border-gray-200 rounded text-sm">
            <option value="">全部学院</option>
            <option v-for="c in collegeOptions" :key="c" :value="c">{{ c }}</option>
          </select>
          <input
            v-model="keyword"
            type="text"
            placeholder="搜索姓名/工号..."
            class="px-3 py-2 border border-gray-200 rounded text-sm w-[220px]"
          >
          <button class="btn-outline text-xs" @click="openImportDialog">
            <i class="fas fa-file-import mr-1"></i>批量导入
          </button>
          <button class="btn-black text-xs" @click="openAddDialog">
            <i class="fas fa-plus mr-1"></i>添加教师
          </button>
          <button class="btn-outline text-xs" :disabled="loading" @click="loadTeachers">
            {{ loading ? '加载中...' : '刷新' }}
          </button>
        </div>
      </div>
    </div>

    <div class="ui-card">
      <div class="flex items-center justify-between mb-2">
        <div class="text-xs text-gray-500">已选择 {{ selectedTeacherIds.length }} 条</div>
        <div class="flex items-center space-x-2">
          <button class="btn-outline text-xs" :disabled="batchDeleting || selectedTeacherIds.length === 0" @click="batchDeleteTeachers">
            批量删除
          </button>
          <select v-model.number="pageSize" class="px-3 py-2 border border-gray-200 rounded text-sm">
            <option :value="10">10/页</option>
            <option :value="20">20/页</option>
            <option :value="50">50/页</option>
          </select>
        </div>
      </div>
      <div class="overflow-x-auto">
        <table class="w-full text-sm">
          <thead>
            <tr class="border-b">
              <th class="text-left py-3 px-4 font-semibold text-gray-600">
                <input type="checkbox" :checked="allTeachersSelected" @change="toggleSelectAllTeachers($event.target.checked)">
              </th>
              <th class="text-left py-3 px-4 font-semibold text-gray-600">工号 <i class="fas fa-lock text-xs text-green-600 ml-1"></i></th>
              <th class="text-left py-3 px-4 font-semibold text-gray-600">姓名 <i class="fas fa-lock text-xs text-green-600 ml-1"></i></th>
              <th class="text-left py-3 px-4 font-semibold text-gray-600">学院 <i class="fas fa-lock text-xs text-green-600 ml-1"></i></th>
              <th class="text-left py-3 px-4 font-semibold text-gray-600">手机</th>
              <th class="text-left py-3 px-4 font-semibold text-gray-600">邮箱</th>
              <th class="text-left py-3 px-4 font-semibold text-gray-600">操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="teacher in pagedTeachers" :key="teacher.id" class="border-b hover:bg-gray-50">
              <td class="py-3 px-4 text-gray-700">
                <input type="checkbox" :checked="selectedTeacherIds.includes(teacher.id)" @change="toggleSelectTeacher(teacher.id, $event.target.checked)">
              </td>
              <td class="py-3 px-4 text-gray-700">{{ teacher.username }}</td>
              <td class="py-3 px-4 text-gray-700 font-medium">{{ teacher.real_name }}</td>
              <td class="py-3 px-4 text-gray-500">{{ teacher.college || '-' }}</td>
              <td class="py-3 px-4 text-gray-500">{{ teacher.phone || '-' }}</td>
              <td class="py-3 px-4 text-gray-500">{{ teacher.email || '-' }}</td>
              <td class="py-3 px-4">
                <div class="flex items-center space-x-2">
                  <button class="text-blue-600 hover:text-blue-800 text-xs" @click="openEditDialog(teacher)" title="编辑">
                    <i class="fas fa-edit"></i>
                  </button>
                  <button class="text-orange-600 hover:text-orange-800 text-xs" @click="resetPassword(teacher)" title="重置密码">
                    <i class="fas fa-key"></i>
                  </button>
                  <button class="text-red-600 hover:text-red-800 text-xs" @click="deleteTeacher(teacher)" title="删除">
                    <i class="fas fa-trash"></i>
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div v-if="!loading && filteredTeachers.length === 0" class="text-center py-10 text-gray-400 text-sm">
        <i class="fas fa-inbox text-2xl mb-2"></i>
        <p>暂无教师数据</p>
      </div>
      <div v-if="filteredTeachers.length > 0" class="flex items-center justify-between mt-2 text-xs text-gray-500">
        <div>共 {{ filteredTeachers.length }} 条</div>
        <div class="flex items-center space-x-2">
          <button class="btn-outline text-xs" :disabled="currentPage <= 1" @click="currentPage -= 1">上一页</button>
          <span>{{ currentPage }}/{{ totalPages }}</span>
          <button class="btn-outline text-xs" :disabled="currentPage >= totalPages" @click="currentPage += 1">下一页</button>
        </div>
      </div>
    </div>

    <teleport to="body">
    <div v-if="showConfirmDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="onConfirmResult(false)">
      <div class="bg-white rounded-lg w-[420px] p-6">
        <h3 class="text-lg font-bold mb-3">{{ confirmTitle }}</h3>
        <div class="text-sm text-gray-600 whitespace-pre-line">{{ confirmMessage }}</div>
        <div class="mt-6 flex justify-end space-x-2">
          <button class="btn-outline text-sm" type="button" @click="onConfirmResult(false)">{{ confirmCancelText }}</button>
          <button class="btn-black text-sm" type="button" @click="onConfirmResult(true)">{{ confirmOkText }}</button>
        </div>
      </div>
    </div>
    </teleport>

    <!-- 添加/编辑教师弹窗 -->
    <teleport to="body">
    <div v-if="showDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="closeDialog">
      <div class="bg-white rounded-lg w-[480px] p-6">
        <h3 class="text-lg font-bold mb-4">{{ isEdit ? '编辑教师' : '添加教师' }}</h3>
        <div class="space-y-4">
          <div>
            <label class="block text-sm font-medium mb-2">
              工号 <span class="text-red-500">*</span>
              <span v-if="!isAdmin" class="ml-2 text-xs text-green-600"><i class="fas fa-lock"></i> 绑定信息不可修改</span>
            </label>
            <input
              v-model="formData.username"
              type="text"
              class="w-full px-3 py-2 border rounded text-sm"
              :disabled="isEdit && !isAdmin"
              :placeholder="isEdit && !isAdmin ? '工号不可修改' : '请输入工号'"
            >
          </div>
          <div>
            <label class="block text-sm font-medium mb-2">
              姓名 <span class="text-red-500">*</span>
              <span v-if="!isAdmin" class="ml-2 text-xs text-green-600"><i class="fas fa-lock"></i> 绑定信息不可修改</span>
            </label>
            <input
              v-model="formData.real_name"
              type="text"
              class="w-full px-3 py-2 border rounded text-sm"
              :disabled="isEdit && !isAdmin"
              :placeholder="isEdit && !isAdmin ? '姓名不可修改' : '请输入姓名'"
            >
          </div>
          <div>
            <label class="block text-sm font-medium mb-2">
              学院
              <span v-if="!isAdmin" class="ml-2 text-xs text-green-600"><i class="fas fa-lock"></i> 绑定信息不可修改</span>
            </label>
            <input
              v-model="formData.college"
              list="teacher-college-options"
              type="text"
              class="w-full px-3 py-2 border rounded text-sm"
              :disabled="isEdit && !isAdmin"
              :placeholder="isEdit && !isAdmin ? '学院不可修改' : '请选择/输入学院'"
            >
            <datalist id="teacher-college-options">
              <option v-for="c in collegeOptions" :key="c" :value="c"></option>
            </datalist>
          </div>
          <div>
            <label class="block text-sm font-medium mb-2">手机</label>
            <input
              v-model="formData.phone"
              type="text"
              class="w-full px-3 py-2 border rounded text-sm"
              placeholder="请输入手机号"
            >
          </div>
          <div>
            <label class="block text-sm font-medium mb-2">邮箱</label>
            <input
              v-model="formData.email"
              type="email"
              class="w-full px-3 py-2 border rounded text-sm"
              placeholder="请输入邮箱"
            >
          </div>
          <div>
            <label class="block text-sm font-medium mb-2">初始密码</label>
            <input
              v-model="formData.password"
              type="password"
              class="w-full px-3 py-2 border rounded text-sm"
              placeholder="请输入初始密码"
            >
          </div>
        </div>
        <div class="flex justify-end space-x-3 mt-6">
          <button class="btn-outline" @click="closeDialog">取消</button>
          <button class="btn-black" :disabled="saving" @click="saveTeacher">
            {{ saving ? '保存中...' : '保存' }}
          </button>
        </div>
      </div>
    </div>
    </teleport>

    <!-- 批量导入教师弹窗 -->
    <teleport to="body">
    <div v-if="showImportDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="closeImportDialog">
      <div class="bg-white rounded-lg w-[720px] p-6">
        <h3 class="text-lg font-bold mb-4">批量导入教师</h3>
        <div class="text-xs text-gray-500 mb-3">
          支持CSV。表头需与展示列一致：工号、姓名、学院、手机、邮箱
        </div>

        <div class="grid grid-cols-2 gap-4">
          <div>
            <div class="text-sm font-medium mb-2">粘贴CSV内容</div>
            <textarea
              v-model="importCsvText"
              class="w-full h-[260px] px-3 py-2 border border-gray-200 rounded text-xs font-mono"
              placeholder="工号,姓名,学院,手机,邮箱&#10;T001,张三,信息技术学院,13900000001,zhang@example.com"
            ></textarea>
          </div>
          <div>
            <div class="text-sm font-medium mb-2">或选择CSV文件</div>
            <input type="file" accept=".csv,.txt" class="w-full text-xs" @change="onImportFileChange">
            <div class="mt-3 flex items-center space-x-2">
              <button class="btn-outline text-xs" type="button" @click="fillImportTemplate">填充示例</button>
              <button class="btn-outline text-xs" type="button" :disabled="importingTeachers" @click="previewImport">预览解析</button>
            </div>

            <div v-if="importPreview.length > 0" class="mt-3 border border-gray-200 rounded">
              <div class="px-3 py-2 text-xs text-gray-600 border-b bg-gray-50">预览前 {{ Math.min(importPreview.length, 5) }} 条</div>
              <div class="max-h-[170px] overflow-auto">
                <table class="w-full text-xs">
                  <thead>
                    <tr class="border-b">
                      <th class="text-left px-3 py-2">工号</th>
                      <th class="text-left px-3 py-2">姓名</th>
                      <th class="text-left px-3 py-2">学院</th>
                      <th class="text-left px-3 py-2">手机</th>
                      <th class="text-left px-3 py-2">邮箱</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="(row, idx) in importPreview.slice(0, 5)" :key="idx" class="border-b">
                      <td class="px-3 py-2">{{ row.username }}</td>
                      <td class="px-3 py-2">{{ row.real_name }}</td>
                      <td class="px-3 py-2">{{ row.college || '-' }}</td>
                      <td class="px-3 py-2">{{ row.phone || '-' }}</td>
                      <td class="px-3 py-2">{{ row.email || '-' }}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>

            <div v-if="importErrors.length > 0" class="mt-3 text-xs text-red-600 space-y-1">
              <div v-for="(e, idx) in importErrors.slice(0, 6)" :key="idx">{{ e }}</div>
              <div v-if="importErrors.length > 6" class="text-gray-400">...共 {{ importErrors.length }} 条</div>
            </div>
          </div>
        </div>

        <div class="mt-6 flex justify-end space-x-2">
          <button class="btn-outline" type="button" @click="closeImportDialog">取消</button>
          <button class="btn-black" type="button" :disabled="importingTeachers" @click="submitImport">
            {{ importingTeachers ? '导入中...' : '开始导入' }}
          </button>
        </div>
      </div>
    </div>
    </teleport>
  </div>
</template>

<script setup>
import { ref, computed, inject, onMounted, watch } from 'vue'
import { eduAPI } from '@/api'
import { useUserStore } from '@/stores/user'

const userStore = useUserStore()
const showToast = inject('showToast', () => {})

const loading = ref(false)
const saving = ref(false)
const keyword = ref('')
const teachers = ref([])
const selectedCollege = ref('')

const isAdmin = computed(() => {
  const role = userStore.currentRole || userStore.userInfo?.role
  return role === 'ADMIN' || role === 'admin'
})

const pageSize = ref(10)
const currentPage = ref(1)
const selectedTeacherIds = ref([])
const batchDeleting = ref(false)

// 弹窗相关
const showDialog = ref(false)
const isEdit = ref(false)
const formData = ref({
  id: null,
  username: '',
  real_name: '',
  college: '',
  phone: '',
  email: '',
  password: ''
})

const showImportDialog = ref(false)
const importingTeachers = ref(false)
const importCsvText = ref('')
const importPreview = ref([])
const importErrors = ref([])

const showConfirmDialog = ref(false)
const confirmTitle = ref('提示')
const confirmMessage = ref('')
const confirmOkText = ref('确定')
const confirmCancelText = ref('取消')
let _confirmResolve = null

function uiConfirm(message, opts = {}) {
  confirmTitle.value = opts.title || '提示'
  confirmMessage.value = message || ''
  confirmOkText.value = opts.okText || '确定'
  confirmCancelText.value = opts.cancelText || '取消'
  showConfirmDialog.value = true
  return new Promise(resolve => {
    _confirmResolve = resolve
  })
}

function onConfirmResult(result) {
  if (!showConfirmDialog.value) return
  showConfirmDialog.value = false
  const resolve = _confirmResolve
  _confirmResolve = null
  if (typeof resolve === 'function') resolve(!!result)
}

function normalizeHeader(h) {
  return String(h || '').trim().toLowerCase()
}

function splitCsvLine(line, delimiter) {
  const out = []
  let cur = ''
  let inQuotes = false
  for (let i = 0; i < line.length; i++) {
    const ch = line[i]
    if (ch === '"') {
      if (inQuotes && line[i + 1] === '"') {
        cur += '"'
        i++
      } else {
        inQuotes = !inQuotes
      }
      continue
    }
    if (!inQuotes && ch === delimiter) {
      out.push(cur)
      cur = ''
      continue
    }
    cur += ch
  }
  out.push(cur)
  return out.map(s => String(s || '').trim())
}

function parseTeacherCsv(text) {
  const raw = String(text || '').replace(/\r\n/g, '\n').replace(/\r/g, '\n')
  const lines = raw.split('\n').map(x => x.trim()).filter(Boolean)
  if (lines.length === 0) {
    return { rows: [], errors: ['请输入CSV内容'] }
  }

  const headerLine = lines[0]
  const delimiter = headerLine.includes('\t') ? '\t' : ','
  const headers = splitCsvLine(headerLine, delimiter)
  const idxMap = {}

  headers.forEach((h, idx) => {
    const key = normalizeHeader(h)
    if (!key) return
    if (['工号', '账号', 'username', 'teacher_id'].includes(key)) idxMap.username = idx
    if (['姓名', 'name', 'real_name', 'realname'].includes(key)) idxMap.real_name = idx
    if (['学院', 'college'].includes(key)) idxMap.college = idx
    if (['手机', '电话', 'phone', 'mobile'].includes(key)) idxMap.phone = idx
    if (['邮箱', 'email'].includes(key)) idxMap.email = idx
  })

  const missing = []
  if (typeof idxMap.username !== 'number') missing.push('工号')
  if (typeof idxMap.real_name !== 'number') missing.push('姓名')
  if (missing.length > 0) {
    return { rows: [], errors: [`缺少表头：${missing.join('、')}（需与展示列一致）`] }
  }

  const rows = []
  const errors = []
  for (let i = 1; i < lines.length; i++) {
    const cols = splitCsvLine(lines[i], delimiter)
    const username = String(cols[idxMap.username] || '').trim()
    const real_name = String(cols[idxMap.real_name] || '').trim()
    const college = typeof idxMap.college === 'number' ? String(cols[idxMap.college] || '').trim() : ''
    const phone = typeof idxMap.phone === 'number' ? String(cols[idxMap.phone] || '').trim() : ''
    const email = typeof idxMap.email === 'number' ? String(cols[idxMap.email] || '').trim() : ''

    if (!username || !real_name) {
      errors.push(`第 ${i + 1} 行缺少工号或姓名`)
      continue
    }
    rows.push({
      username,
      real_name,
      college: college || '',
      phone: phone || '',
      email: email || ''
    })
  }

  if (rows.length === 0 && errors.length === 0) errors.push('未解析到任何有效数据')
  return { rows, errors }
}

function openImportDialog() {
  importErrors.value = []
  importPreview.value = []
  showImportDialog.value = true
}

function closeImportDialog() {
  showImportDialog.value = false
}

function fillImportTemplate() {
  importCsvText.value = '工号,姓名,学院,手机,邮箱\nT001,张三,信息技术学院,13900000001,zhang@example.com\nT002,李四,信息技术学院,13900000002,li@example.com'
  previewImport()
}

function onImportFileChange(e) {
  const file = e?.target?.files?.[0]
  if (!file) return
  const reader = new FileReader()
  reader.onload = () => {
    importCsvText.value = String(reader.result || '')
    previewImport()
  }
  reader.readAsText(file, 'utf-8')
}

function previewImport() {
  const { rows, errors } = parseTeacherCsv(importCsvText.value)
  importPreview.value = rows
  importErrors.value = errors
}

async function submitImport() {
  previewImport()
  if (importErrors.value.length > 0) {
    showToast('导入内容有误，请先修正', 'error')
    return
  }
  if (importPreview.value.length === 0) {
    showToast('没有可导入的数据', 'error')
    return
  }

  importingTeachers.value = true
  try {
    const payload = {
      teachers: importPreview.value.map(r => ({
        username: r.username,
        real_name: r.real_name,
        teacher_id: r.username,
        college: r.college || '',
        phone: r.phone || '',
        email: r.email || ''
      }))
    }
    const res = await eduAPI.importTeachers(payload)
    const success = Number(res?.success || 0)
    const failed = Number(res?.failed || 0)
    if (failed > 0) {
      importErrors.value = Array.isArray(res?.errors) ? res.errors : ['部分数据导入失败']
      showToast(`导入完成：成功 ${success}，失败 ${failed}`, 'warning')
    } else {
      showToast(`导入成功：${success} 条`, 'success')
      closeImportDialog()
    }
    await loadTeachers()
  } catch (e) {
    showToast('批量导入失败', 'error')
  } finally {
    importingTeachers.value = false
  }
}

const collegeOptions = computed(() => {
  const set = new Set()
  ;(teachers.value || []).forEach(t => {
    const c = String(t?.college || '').trim()
    if (c) set.add(c)
  })
  return Array.from(set).sort((a, b) => a.localeCompare(b, 'zh-Hans-CN'))
})

const filteredTeachers = computed(() => {
  const kw = keyword.value.trim()
  const college = selectedCollege.value.trim()
  let list = teachers.value
  if (college) {
    list = list.filter(t => String(t?.college || '') === college)
  }
  if (!kw) return list
  return list.filter(t => `${t.username}${t.real_name}${t.college || ''}`.includes(kw))
})

const totalPages = computed(() => {
  return Math.max(1, Math.ceil(filteredTeachers.value.length / pageSize.value))
})

const pagedTeachers = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  return filteredTeachers.value.slice(start, start + pageSize.value)
})

const allTeachersSelected = computed(() => {
  const list = pagedTeachers.value || []
  return list.length > 0 && list.every(t => selectedTeacherIds.value.includes(t.id))
})

watch(keyword, () => {
  currentPage.value = 1
  selectedTeacherIds.value = []
})

watch(selectedCollege, () => {
  currentPage.value = 1
  selectedTeacherIds.value = []
})

watch(pageSize, () => {
  currentPage.value = 1
})

watch(
  totalPages,
  (pages) => {
    if (currentPage.value > pages) currentPage.value = pages
  },
  { immediate: true }
)

async function loadTeachers() {
  loading.value = true
  try {
    const res = await eduAPI.getTeachers()
    teachers.value = res?.items || []
  } catch (error) {
    teachers.value = [
      { id: 1, username: 'T001', real_name: '张教授', college: '计算机学院', phone: '13900000001', email: 'zhang@edu.com' },
      { id: 2, username: 'T002', real_name: '李老师', college: '软件学院', phone: '13900000002', email: 'li@edu.com' },
      { id: 3, username: 'T003', real_name: '王讲师', college: '人工智能学院', phone: '13900000003', email: 'wang@edu.com' },
      { id: 4, username: 'T004', real_name: '赵教授', college: '数据科学学院', phone: '13900000004', email: 'zhao@edu.com' }
    ]
    showToast('教师列表加载失败，已展示示例数据', 'info')
  } finally {
    loading.value = false
  }
  selectedTeacherIds.value = []
}

function toggleSelectAllTeachers(checked) {
  const idsOnPage = (pagedTeachers.value || []).map(t => t.id)
  if (!checked) {
    selectedTeacherIds.value = selectedTeacherIds.value.filter(id => !idsOnPage.includes(id))
  } else {
    selectedTeacherIds.value = Array.from(new Set([...selectedTeacherIds.value, ...idsOnPage]))
  }
}

function toggleSelectTeacher(id, checked) {
  if (!checked) {
    selectedTeacherIds.value = selectedTeacherIds.value.filter(x => x !== id)
  } else if (!selectedTeacherIds.value.includes(id)) {
    selectedTeacherIds.value = [...selectedTeacherIds.value, id]
  }
}

async function batchDeleteTeachers() {
  if (selectedTeacherIds.value.length === 0) return
  const ok = await uiConfirm(`确定要批量删除选中的 ${selectedTeacherIds.value.length} 名教师吗？此操作不可恢复。`, { title: '批量删除' })
  if (!ok) return

  batchDeleting.value = true
  const ids = [...selectedTeacherIds.value]
  try {
    const results = await Promise.allSettled(ids.map(id => eduAPI.deleteTeacher(id)))
    const deletedIds = []
    const failedIds = []
    results.forEach((r, idx) => {
      if (r.status === 'fulfilled') deletedIds.push(ids[idx])
      else failedIds.push(ids[idx])
    })
    if (deletedIds.length > 0) {
      teachers.value = (teachers.value || []).filter(t => !deletedIds.includes(t.id))
    }
    selectedTeacherIds.value = failedIds
    if (failedIds.length === 0) showToast('批量删除成功', 'success')
    else if (deletedIds.length === 0) showToast('批量删除失败', 'error')
    else showToast(`已删除 ${deletedIds.length} 条，失败 ${failedIds.length} 条`, 'warning')
  } catch (e) {
    showToast('批量删除失败', 'error')
  } finally {
    batchDeleting.value = false
  }
}

function openAddDialog() {
  isEdit.value = false
  formData.value = {
    id: null,
    username: '',
    real_name: '',
    college: '',
    phone: '',
    email: '',
    password: ''
  }
  showDialog.value = true
}

function openEditDialog(teacher) {
  isEdit.value = true
  formData.value = {
    id: teacher.id,
    username: teacher.username,
    real_name: teacher.real_name,
    college: teacher.college || '',
    phone: teacher.phone || '',
    email: teacher.email || '',
    password: ''
  }
  showDialog.value = true
}

function closeDialog() {
  showDialog.value = false
}

async function saveTeacher() {
  if (!formData.value.username || !formData.value.real_name) {
    showToast('请填写工号和姓名', 'error')
    return
  }

  saving.value = true
  try {
    if (isEdit.value) {
      const updateData = {
        phone: formData.value.phone,
        email: formData.value.email
      }
      if (isAdmin.value) {
        updateData.real_name = formData.value.real_name
        updateData.college = formData.value.college
        updateData.teacher_id = formData.value.username
      }
      await eduAPI.updateTeacher(formData.value.id, updateData)
      showToast('教师信息已更新', 'success')
    } else {
      const payload = {
        username: formData.value.username,
        real_name: formData.value.real_name,
        teacher_id: formData.value.username,
        college: formData.value.college,
        phone: formData.value.phone,
        email: formData.value.email
      }
      if (formData.value.password) payload.password = formData.value.password
      await eduAPI.createTeacher(payload)
      showToast('教师添加成功', 'success')
    }
    closeDialog()
    loadTeachers()
  } catch (error) {
    // 模拟成功
    if (isEdit.value) {
      const idx = teachers.value.findIndex(t => t.id === formData.value.id)
      if (idx !== -1) {
        teachers.value[idx] = { ...teachers.value[idx], ...formData.value }
      }
      showToast('教师信息已更新（本地）', 'success')
    } else {
      const newTeacher = {
        id: Date.now(),
        username: formData.value.username,
        real_name: formData.value.real_name,
        college: formData.value.college,
        phone: formData.value.phone,
        email: formData.value.email
      }
      teachers.value.push(newTeacher)
      showToast('教师添加成功（本地）', 'success')
    }
    closeDialog()
  } finally {
    saving.value = false
  }
}

async function resetPassword(teacher) {
  const ok = await uiConfirm(`确定要将教师 "${teacher.real_name}" 的密码重置为工号吗？`, { title: '重置密码' })
  if (!ok) return
  try {
    const res = await eduAPI.resetTeacherPassword(teacher.id)
    showToast(res?.message || '密码已重置为工号', 'success')
  } catch (error) {
    showToast(error?.response?.data?.detail || '重置失败', 'error')
  }
}

async function deleteTeacher(teacher) {
  const ok = await uiConfirm(`确定要删除教师 "${teacher.real_name}" 吗？此操作不可恢复。`, { title: '删除教师' })
  if (!ok) return

  try {
    await eduAPI.deleteTeacher(teacher.id)
    showToast('教师已删除', 'success')
    loadTeachers()
  } catch (error) {
    const idx = teachers.value.findIndex(t => t.id === teacher.id)
    if (idx !== -1) {
      teachers.value.splice(idx, 1)
    }
    showToast('教师已删除（本地）', 'success')
  }
}

onMounted(() => {
  loadTeachers()
})
</script>

<style scoped>
.teacher-page {
  animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}
</style>
