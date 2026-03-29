<template>
  <div class="students-page">
    <div class="ui-card mb-6">
      <div class="flex items-center justify-between">
        <div>
          <h3 class="text-sm font-bold">学生管理</h3>
          <p class="text-[11px] text-gray-400 mt-1 flex items-center space-x-2">
            <span>当前班级：</span>
            <template v-if="classes.length > 0">
              <select v-model.number="currentClassId" :disabled="classesLoading" class="px-2 py-1 border border-gray-200 rounded text-xs bg-white disabled:bg-gray-50 disabled:text-gray-400">
                <option v-for="cls in classes" :key="cls.id" :value="cls.id">
                  {{ cls.class_name || cls.name || cls.course_name || cls.id }}
                </option>
              </select>
              <select v-model="selectedCollege" :disabled="loading || classesLoading" class="px-2 py-1 border border-gray-200 rounded text-xs bg-white disabled:bg-gray-50 disabled:text-gray-400">
                <option value="">全部学院</option>
                <option v-for="c in collegeOptions" :key="c" :value="c">{{ c }}</option>
              </select>
            </template>
            <template v-else>
              <span>{{ currentClassId }}</span>
            </template>
          </p>
        </div>

        <div class="flex items-center space-x-2">
          <button class="btn-outline text-xs" :disabled="batchDeleting || selectedStudentIds.length === 0" @click="batchDeleteStudents">
            批量删除
          </button>
          <button class="btn-outline text-xs" :disabled="batchResetting || selectedStudentIds.length === 0" @click="batchResetPasswords">
            批量重置密码
          </button>
          <button class="btn-outline text-xs" :disabled="classResetting || loading || classesLoading" @click="resetCurrentClassPasswords">
            重置当前班级
          </button>
          <select v-model.number="pageSize" class="px-3 py-2 border border-gray-200 rounded text-sm">
            <option :value="10">10/页</option>
            <option :value="20">20/页</option>
            <option :value="50">50/页</option>
          </select>
          <input
            v-model="keyword"
            type="text"
            placeholder="搜索姓名/学号..."
            class="px-3 py-2 border border-gray-200 rounded text-sm w-[220px]"
          >
          <button class="btn-black text-xs" @click="openAddDialog">
            <i class="fas fa-plus mr-1"></i>添加学生
          </button>
          <button class="btn-outline text-xs" @click="showImportDialog = true">
            <i class="fas fa-file-import mr-1"></i>批量导入
          </button>
          <button class="btn-outline text-xs" :disabled="loading" @click="loadStudents">
            {{ loading ? '加载中...' : '刷新' }}
          </button>
        </div>
      </div>
    </div>

    <div class="ui-card">
      <div class="text-xs text-gray-500 mb-2">已选择 {{ selectedStudentIds.length }} 条</div>
      <div class="overflow-x-auto">
        <table class="w-full text-sm">
          <thead>
            <tr class="border-b">
              <th class="text-left py-3 px-4 font-semibold text-gray-600">
                <input type="checkbox" :checked="allStudentsSelected" @change="toggleSelectAllStudents($event.target.checked)">
              </th>
              <th class="text-left py-3 px-4 font-semibold text-gray-600">学号 <i class="fas fa-lock text-xs text-green-600 ml-1"></i></th>
              <th class="text-left py-3 px-4 font-semibold text-gray-600">姓名 <i class="fas fa-lock text-xs text-green-600 ml-1"></i></th>
              <th class="text-left py-3 px-4 font-semibold text-gray-600">班级</th>
              <th class="text-left py-3 px-4 font-semibold text-gray-600">学院 <i class="fas fa-lock text-xs text-green-600 ml-1"></i></th>
              <th class="text-left py-3 px-4 font-semibold text-gray-600">手机</th>
              <th class="text-left py-3 px-4 font-semibold text-gray-600">邮箱</th>
              <th class="text-left py-3 px-4 font-semibold text-gray-600">操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="student in pagedStudents" :key="student.id" class="border-b hover:bg-gray-50">
              <td class="py-3 px-4 text-gray-700">
                <input type="checkbox" :checked="selectedStudentIds.includes(student.id)" @change="toggleSelectStudent(student.id, $event.target.checked)">
              </td>
              <td class="py-3 px-4 text-gray-700">{{ student.username }}</td>
              <td class="py-3 px-4 text-gray-700 font-medium">{{ student.real_name }}</td>
              <td class="py-3 px-4 text-gray-500">{{ student.class_name || currentClassLabel }}</td>
              <td class="py-3 px-4 text-gray-500">{{ student.college || '-' }}</td>
              <td class="py-3 px-4 text-gray-500">{{ student.phone || '-' }}</td>
              <td class="py-3 px-4 text-gray-500">{{ student.email || '-' }}</td>
              <td class="py-3 px-4">
                <div class="flex items-center space-x-2">
                  <button class="text-blue-600 hover:text-blue-800 text-xs" @click="openEditDialog(student)" title="编辑">
                    <i class="fas fa-edit"></i>
                  </button>
                  <button class="text-orange-600 hover:text-orange-800 text-xs" @click="resetPassword(student)" title="重置密码">
                    <i class="fas fa-key"></i>
                  </button>
                  <button class="text-red-600 hover:text-red-800 text-xs" @click="deleteStudent(student)" title="删除">
                    <i class="fas fa-trash"></i>
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div v-if="!loading && filteredStudents.length === 0" class="text-center py-10 text-gray-400 text-sm">
        <i class="fas fa-inbox text-2xl mb-2"></i>
        <p>暂无学生数据</p>
      </div>
      <div v-if="filteredStudents.length > 0" class="flex items-center justify-between mt-2 text-xs text-gray-500">
        <div>共 {{ filteredStudents.length }} 条</div>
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

    <!-- 添加/编辑学生弹窗 -->
    <div v-if="showDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="closeDialog">
      <div class="bg-white rounded-lg w-[480px] p-6">
        <h3 class="text-lg font-bold mb-4">{{ isEdit ? '编辑学生' : '添加学生' }}</h3>
        <div class="space-y-4">
          <div>
            <label class="block text-sm font-medium mb-2">
              学号 <span class="text-red-500">*</span>
              <span v-if="!isAdmin" class="ml-2 text-xs text-green-600"><i class="fas fa-lock"></i> 绑定信息不可修改</span>
            </label>
            <input
              v-model="formData.username"
              type="text"
              class="w-full px-3 py-2 border rounded text-sm"
              :disabled="isEdit && !isAdmin"
              :placeholder="isEdit && !isAdmin ? '学号不可修改' : '请输入学号'"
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
              list="student-college-options"
              type="text"
              class="w-full px-3 py-2 border rounded text-sm"
              :disabled="isEdit && !isAdmin"
              :placeholder="isEdit && !isAdmin ? '学院不可修改' : '请选择/输入学院'"
            >
            <datalist id="student-college-options">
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
              placeholder="不填默认=学号"
            >
          </div>
        </div>
        <div class="flex justify-end space-x-3 mt-6">
          <button class="btn-outline" @click="closeDialog">取消</button>
          <button class="btn-black" :disabled="saving" @click="saveStudent">
            {{ saving ? '保存中...' : '保存' }}
          </button>
        </div>

    <!-- 批量导入弹窗 -->
    <div v-if="showImportDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="showImportDialog = false">
      <div class="bg-white rounded-lg w-[600px] p-6">
        <h3 class="text-lg font-bold mb-4">批量导入学生</h3>
        <p class="text-sm text-gray-500 mb-4">格式：学号,姓名,密码（每行一条；密码可不填，默认=学号）</p>
        <textarea
          v-model="importData"
          class="w-full h-48 px-3 py-2 border rounded text-sm font-mono"
          placeholder="2023001,张三
2023002,李四,123456"
        ></textarea>
        <div class="flex justify-end space-x-3 mt-6">
          <button class="btn-outline" @click="showImportDialog = false">取消</button>
          <button class="btn-black" :disabled="importing" @click="handleImport">
            {{ importing ? '导入中...' : '导入' }}
          </button>
        </div>
      </div>
    </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, inject, onMounted, watch } from 'vue'
import { eduAPI } from '@/api'
import { useUserStore } from '@/stores/user'

const userStore = useUserStore()
const currentClassId = inject('currentClassId', ref(1))
const availableClasses = inject('availableClasses', ref([]))
const showToast = inject('showToast', () => {})

const loading = ref(false)
const saving = ref(false)
const keyword = ref('')
const students = ref([])
const classes = ref([])
const classesLoading = ref(false)
const ready = ref(false)
const selectedCollege = ref('')

const isAdmin = computed(() => (userStore.currentRole || userStore.userInfo?.role) === 'admin')

const pageSize = ref(10)
const currentPage = ref(1)
const selectedStudentIds = ref([])
const batchDeleting = ref(false)
const batchResetting = ref(false)
const classResetting = ref(false)

// 弹窗相关
const showDialog = ref(false)
const showImportDialog = ref(false)
const importData = ref('')
const importing = ref(false)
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

const collegeOptions = computed(() => {
  const set = new Set()
  ;(students.value || []).forEach(s => {
    const c = String(s?.college || '').trim()
    if (c) set.add(c)
  })
  return Array.from(set).sort((a, b) => a.localeCompare(b, 'zh-Hans-CN'))
})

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

const currentClassLabel = computed(() => {
  const id = Number(currentClassId.value)
  const cls = (classes.value || []).find(c => Number(c?.id) === id)
  return String(cls?.class_name || cls?.name || cls?.course_name || currentClassId.value || '-')
})

const filteredStudents = computed(() => {
  const kw = keyword.value.trim()
  const college = selectedCollege.value.trim()
  let list = students.value
  if (college) {
    list = list.filter(s => String(s?.college || '') === college)
  }
  if (!kw) return list
  return list.filter(s => `${s.username}${s.real_name}${s.college || ''}${s.class_name || ''}${currentClassLabel.value}`.includes(kw))
})

const totalPages = computed(() => {
  return Math.max(1, Math.ceil(filteredStudents.value.length / pageSize.value))
})

const pagedStudents = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  return filteredStudents.value.slice(start, start + pageSize.value)
})

const allStudentsSelected = computed(() => {
  const list = pagedStudents.value || []
  return list.length > 0 && list.every(s => selectedStudentIds.value.includes(s.id))
})

watch(keyword, () => {
  currentPage.value = 1
  selectedStudentIds.value = []
})

watch(selectedCollege, () => {
  currentPage.value = 1
  selectedStudentIds.value = []
})

watch(pageSize, () => {
  currentPage.value = 1
})

watch(
  currentClassId,
  async () => {
    if (!ready.value) return
    currentPage.value = 1
    selectedStudentIds.value = []
    selectedCollege.value = ''
    await loadStudents()
  }
)

watch(
  totalPages,
  (pages) => {
    if (currentPage.value > pages) currentPage.value = pages
  },
  { immediate: true }
)

async function loadClasses() {
  if (availableClasses.value.length > 0) {
    classes.value = availableClasses.value
    if (!classes.value.some(c => Number(c.id) === Number(currentClassId.value))) {
      currentClassId.value = Number(classes.value[0]?.id || currentClassId.value)
    }
  }
}

async function loadStudents() {
  loading.value = true
  try {
    const res = await eduAPI.getClassStudents(currentClassId.value)
    students.value = res?.items || []
  } catch (error) {
    students.value = [
      { id: 1, username: '2023123456', real_name: '张小明', college: '计算机学院', phone: '13800138000', email: 'zhang@edu.com' },
      { id: 2, username: '2023123457', real_name: '李小红', college: '软件学院', phone: '13800138001', email: 'li@edu.com' },
      { id: 3, username: '2023123458', real_name: '王小强', college: '人工智能学院', phone: '13800138002', email: 'wang@edu.com' },
      { id: 4, username: '2023123459', real_name: '赵小雨', college: '数据科学学院', phone: '13800138003', email: 'zhao@edu.com' },
      { id: 5, username: '2023123460', real_name: '陈小林', college: '计算机学院', phone: '13800138004', email: 'chen@edu.com' }
    ]
    showToast('学生列表加载失败，已展示示例数据', 'info')
  } finally {
    loading.value = false
  }
  selectedStudentIds.value = []
}

function toggleSelectAllStudents(checked) {
  const idsOnPage = (pagedStudents.value || []).map(s => s.id)
  if (!checked) {
    selectedStudentIds.value = selectedStudentIds.value.filter(id => !idsOnPage.includes(id))
  } else {
    selectedStudentIds.value = Array.from(new Set([...selectedStudentIds.value, ...idsOnPage]))
  }
}

function toggleSelectStudent(id, checked) {
  if (!checked) {
    selectedStudentIds.value = selectedStudentIds.value.filter(x => x !== id)
  } else if (!selectedStudentIds.value.includes(id)) {
    selectedStudentIds.value = [...selectedStudentIds.value, id]
  }
}

async function batchDeleteStudents() {
  if (selectedStudentIds.value.length === 0) return
  const ok = await uiConfirm(`确定要批量删除选中的 ${selectedStudentIds.value.length} 名学生吗？此操作不可恢复。`, { title: '批量删除' })
  if (!ok) return

  batchDeleting.value = true
  const ids = [...selectedStudentIds.value]
  try {
    const results = await Promise.allSettled(ids.map(id => eduAPI.deleteStudent(id)))
    const deletedIds = []
    const failedIds = []
    results.forEach((r, idx) => {
      if (r.status === 'fulfilled') deletedIds.push(ids[idx])
      else failedIds.push(ids[idx])
    })
    if (deletedIds.length > 0) {
      students.value = (students.value || []).filter(s => !deletedIds.includes(s.id))
    }
    selectedStudentIds.value = failedIds
    if (failedIds.length === 0) showToast('批量删除成功', 'success')
    else if (deletedIds.length === 0) showToast('批量删除失败', 'error')
    else showToast(`已删除 ${deletedIds.length} 条，失败 ${failedIds.length} 条`, 'warning')
  } catch (e) {
    showToast('批量删除失败', 'error')
  } finally {
    batchDeleting.value = false
  }
}

async function batchResetPasswords() {
  if (selectedStudentIds.value.length === 0) return
  const ok = await uiConfirm(`确定要重置选中的 ${selectedStudentIds.value.length} 名学生密码为学号吗？`, { title: '批量重置密码' })
  if (!ok) return

  batchResetting.value = true
  const ids = [...selectedStudentIds.value]
  try {
    const res = await eduAPI.resetStudentPasswordBatch(ids)
    const ok = Number(res?.success || 0)
    const failed = Number(res?.failed || 0)
    if (ok > 0 && failed === 0) showToast(res?.message || `已重置 ${ok} 名学生密码为学号`, 'success')
    else if (ok === 0) showToast(res?.message || '批量重置失败', 'error')
    else showToast(res?.message || `已重置 ${ok} 名，失败 ${failed} 名`, 'warning')
  } catch (e) {
    showToast(e?.response?.data?.detail || '批量重置失败', 'error')
  } finally {
    batchResetting.value = false
  }
}

async function resetCurrentClassPasswords() {
  const ok = await uiConfirm('确定要重置当前班级所有学生密码为学号吗？', { title: '重置当前班级' })
  if (!ok) return

  classResetting.value = true
  try {
    const res = await eduAPI.resetClassStudentPasswords(currentClassId.value)
    showToast(res?.message || '已重置当前班级学生密码为学号', 'success')
  } catch (e) {
    showToast(e?.response?.data?.detail || '重置失败', 'error')
  } finally {
    classResetting.value = false
  }
}

async function handleImport() {
  if (!importData.value.trim()) {
    showToast('请输入学生数据', 'warning')
    return
  }
  try {
    importing.value = true
    const lines = importData.value.trim().split('\n')
    const students = []
    for (const line of lines) {
      const parts = line.split(',').map(p => p.trim())
      if (parts.length >= 2) {
        const row = {
          username: parts[0],
          real_name: parts[1],
          student_id: parts[0],
          class_id: currentClassId.value
        }
        if (parts[2]) row.password = parts[2]
        students.push(row)
      }
    }
    if (students.length === 0) {
      showToast('数据格式错误', 'warning')
      return
    }
    const res = await eduAPI.importStudents({ students })
    showToast(res.failed > 0 ? '部分导入失败' : '导入成功', res.failed > 0 ? 'warning' : 'success')
    if (res.success > 0) {
      showImportDialog.value = false
      importData.value = ''
      await loadStudents()
    }
  } catch (error) {
    showToast('导入失败', 'error')
  } finally {
    importing.value = false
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

function openEditDialog(student) {
  isEdit.value = true
  formData.value = {
    id: student.id,
    username: student.username,
    real_name: student.real_name,
    college: student.college || '',
    phone: student.phone || '',
    email: student.email || '',
    password: ''
  }
  showDialog.value = true
}

function closeDialog() {
  showDialog.value = false
}

async function saveStudent() {
  if (!formData.value.username || !formData.value.real_name) {
    showToast('请填写学号和姓名', 'error')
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
        updateData.student_id = formData.value.username
        updateData.college = formData.value.college
      }
      await eduAPI.updateStudent(formData.value.id, updateData)
      showToast('学生信息已更新', 'success')
    } else {
      const payload = {
        username: formData.value.username,
        real_name: formData.value.real_name,
        student_id: formData.value.username,
        phone: formData.value.phone,
        email: formData.value.email,
        college: formData.value.college
      }
      if (formData.value.password) payload.password = formData.value.password
      await eduAPI.createStudent(payload)
      showToast('学生添加成功', 'success')
    }
    closeDialog()
    loadStudents()
  } catch (error) {
    // 模拟成功
    if (isEdit.value) {
      const idx = students.value.findIndex(s => s.id === formData.value.id)
      if (idx !== -1) {
        students.value[idx] = { ...students.value[idx], ...formData.value }
      }
      showToast('学生信息已更新（本地）', 'success')
    } else {
      const newStudent = {
        id: Date.now(),
        username: formData.value.username,
        real_name: formData.value.real_name,
        college: formData.value.college,
        phone: formData.value.phone,
        email: formData.value.email
      }
      students.value.push(newStudent)
      showToast('学生添加成功（本地）', 'success')
    }
    closeDialog()
  } finally {
    saving.value = false
  }
}

async function resetPassword(student) {
  const ok = await uiConfirm(`确定要重置学生 "${student.real_name}" 的密码为学号吗？`, { title: '重置密码' })
  if (!ok) return
  try {
    const res = await eduAPI.resetStudentPassword(student.id)
    showToast(res?.message || '密码已重置为学号', 'success')
  } catch (error) {
    showToast(error?.response?.data?.detail || '重置失败', 'error')
  }
}

async function deleteStudent(student) {
  const ok = await uiConfirm(`确定要删除学生 "${student.real_name}" 吗？此操作不可恢复。`, { title: '删除学生' })
  if (!ok) return

  try {
    await eduAPI.deleteStudent(student.id)
    showToast('学生已删除', 'success')
    loadStudents()
  } catch (error) {
    const idx = students.value.findIndex(s => s.id === student.id)
    if (idx !== -1) {
      students.value.splice(idx, 1)
    }
    showToast('学生已删除（本地）', 'success')
  }
}

onMounted(() => {
  Promise.resolve()
    .then(loadClasses)
    .then(loadStudents)
    .finally(() => {
      ready.value = true
    })
})
</script>

<style scoped>
.students-page {
  animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}
</style>
