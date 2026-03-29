<template>
  <div class="settings-page">
    <!-- 学期管理 -->
    <div class="ui-card mb-6">
      <h3 class="text-sm font-bold mb-4">学期管理</h3>
      <div class="space-y-3">
        <div v-for="semester in semesters" :key="semester.id" class="flex items-center justify-between p-3 border rounded">
          <div class="flex items-center space-x-3">
            <span class="text-sm font-medium">{{ semester.name }}</span>
            <span v-if="semester.is_current" class="px-2 py-0.5 text-[10px] bg-blue-100 text-blue-600 rounded">当前学期</span>
          </div>
          <div class="space-x-2">
            <button v-if="!semester.is_current" class="btn-outline text-xs" @click="setCurrentSemester(semester.id)">设为当前</button>
          </div>
        </div>
      </div>
    </div>

    <!-- 课程管理 -->
    <div class="ui-card mb-6">
      <div class="flex items-center justify-between mb-4">
        <h3 class="text-sm font-bold">课程管理</h3>
        <button class="btn-black text-xs" type="button" @click="openAddCourseDialog">添加课程</button>
      </div>
      <div v-if="loadingCourses" class="text-center py-8 text-gray-400 text-sm">
        加载中...
      </div>
      <div v-else class="space-y-4">
        <div v-for="courseGroup in groupedCourses" :key="courseGroup.course_id" class="border rounded-lg overflow-hidden">
          <!-- 课程标题行 -->
          <div 
            class="flex items-center justify-between p-4 bg-gray-50 cursor-pointer hover:bg-gray-100 transition-colors"
            @click="toggleCourse(courseGroup.course_id)"
          >
            <div class="flex items-center space-x-3">
              <i 
                class="fas text-gray-400 transition-transform" 
                :class="expandedCourses.has(courseGroup.course_id) ? 'fa-chevron-down' : 'fa-chevron-right'"
              ></i>
              <span class="text-sm font-semibold">{{ courseGroup.course_name }}</span>
              <span class="px-2 py-0.5 text-[10px] bg-gray-200 text-gray-600 rounded">{{ courseGroup.classes.length }}个班级</span>
            </div>
          </div>
          <!-- 班级列表 -->
          <div v-if="expandedCourses.has(courseGroup.course_id)" class="divide-y">
            <div 
              v-for="cls in courseGroup.classes" 
              :key="cls.id"
              class="flex items-center justify-between p-3 hover:bg-blue-50 transition-colors cursor-pointer"
              :class="{ 'bg-blue-50': cls.id === currentClassId }"
              @click="switchClass(cls)"
            >
              <div class="flex items-center space-x-3 pl-8">
                <span class="text-sm" :class="{ 'font-semibold text-blue-600': cls.id === currentClassId }">
                  {{ cls.class_name }}
                </span>
                <span class="text-xs text-gray-400">{{ cls.semester_name }}</span>
                <span v-if="cls.id === currentClassId" class="px-2 py-0.5 text-[10px] bg-blue-500 text-white rounded">当前</span>
              </div>
              <div class="space-x-2" @click.stop>
                <button class="btn-outline text-xs" @click="editCourse(courseGroup)">编辑课程</button>
              </div>
            </div>
          </div>
        </div>
        <div v-if="groupedCourses.length === 0" class="text-center py-8 text-gray-400 text-sm">
          暂无可用课程
        </div>
      </div>
    </div>

    <teleport to="body">
    <div v-if="showAddCourseDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="closeAddCourseDialog">
      <div class="bg-white rounded-lg w-[520px] p-6">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-lg font-bold">添加课程</h3>
          <button class="text-gray-500 hover:text-gray-700" type="button" @click="closeAddCourseDialog">
            <i class="fas fa-times"></i>
          </button>
        </div>

        <div class="space-y-4">
          <div>
            <label class="block text-sm font-medium mb-2">课程名称 <span class="text-red-500">*</span></label>
            <input v-model="addCourseForm.course_name" type="text" class="w-full px-3 py-2 border rounded text-sm" placeholder="例如：人工智能导论">
          </div>

          <div>
            <label class="block text-sm font-medium mb-2">课程简介</label>
            <textarea v-model="addCourseForm.course_description" class="w-full px-3 py-2 border rounded text-sm" rows="3" placeholder="可选"></textarea>
          </div>

          <div class="grid grid-cols-2 gap-4">
            <div>
              <label class="block text-sm font-medium mb-2">学期 <span class="text-red-500">*</span></label>
              <select v-model.number="addCourseForm.semester_id" class="w-full px-3 py-2 border rounded text-sm">
                <option v-for="s in semesters" :key="s.id" :value="s.id">{{ s.name }}</option>
              </select>
            </div>
            <div v-if="currentRole === 'admin'">
              <label class="block text-sm font-medium mb-2">授课教师</label>
              <select v-model.number="addCourseForm.teacher_id" class="w-full px-3 py-2 border rounded text-sm">
                <option :value="0">暂不指定</option>
                <option v-for="t in teachers" :key="t.id" :value="t.id">{{ t.real_name }} ({{ t.username }})</option>
              </select>
            </div>
          </div>

          <div>
            <label class="block text-sm font-medium mb-2">班级名称（可多个，一行一个） <span class="text-red-500">*</span></label>
            <textarea v-model="addCourseForm.class_names" class="w-full px-3 py-2 border rounded text-sm" rows="4" placeholder="例如：&#10;24级计科1班&#10;24级计科2班"></textarea>
          </div>
        </div>

        <div class="mt-6 flex justify-end space-x-2">
          <button class="btn-outline text-sm" type="button" @click="closeAddCourseDialog">取消</button>
          <button class="btn-black text-sm" type="button" :disabled="creatingCourse" @click="submitAddCourse">
            {{ creatingCourse ? '创建中...' : '创建' }}
          </button>
        </div>
      </div>
    </div>
    </teleport>

    <!-- 编辑课程弹窗 -->
    <teleport to="body">
    <div v-if="showEditCourseDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="closeEditCourseDialog">
      <div class="bg-white rounded-lg w-[480px] p-6">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-lg font-bold">编辑课程</h3>
          <button class="text-gray-500 hover:text-gray-700" type="button" @click="closeEditCourseDialog">
            <i class="fas fa-times"></i>
          </button>
        </div>

        <div class="space-y-4">
          <div>
            <label class="block text-sm font-medium mb-2">课程名称 <span class="text-red-500">*</span></label>
            <input v-model="editCourseForm.name" type="text" class="w-full px-3 py-2 border rounded text-sm" placeholder="例如：人工智能导论">
          </div>

          <div>
            <label class="block text-sm font-medium mb-2">课程简介</label>
            <textarea v-model="editCourseForm.description" class="w-full px-3 py-2 border rounded text-sm" rows="3" placeholder="可选"></textarea>
          </div>
        </div>

        <div class="mt-6 flex justify-between">
          <button v-if="currentRole === 'admin'" class="btn-outline text-sm text-red-600 hover:bg-red-50" type="button" @click="deleteCourse">
            删除课程
          </button>
          <div class="flex space-x-2 ml-auto">
            <button class="btn-outline text-sm" type="button" @click="closeEditCourseDialog">取消</button>
            <button class="btn-black text-sm" type="button" :disabled="savingCourse" @click="submitEditCourse">
              {{ savingCourse ? '保存中...' : '保存' }}
            </button>
          </div>
        </div>
      </div>
    </div>
    </teleport>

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

    <!-- 系统设置（管理员） -->
    <div v-if="currentRole === 'admin'" class="ui-card">
      <h3 class="text-sm font-bold mb-4">系统设置</h3>
      <div class="space-y-4">
        <div>
          <label class="block text-sm font-medium mb-2">超星API配置</label>
          <div class="grid grid-cols-2 gap-4">
            <input type="text" placeholder="API Key" class="px-3 py-2 border rounded text-sm">
            <input type="text" placeholder="API URL" class="px-3 py-2 border rounded text-sm">
          </div>
        </div>
        <div>
          <label class="block text-sm font-medium mb-2">答辩系统配置</label>
          <input type="text" placeholder="答辩系统API地址" class="w-full px-3 py-2 border rounded text-sm">
        </div>
        <button class="btn-black">保存配置</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, inject, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { eduAPI } from '@/api'

const router = useRouter()
const currentRole = inject('currentRole', ref('student'))
const currentClassId = inject('currentClassId')
const showToast = inject('showToast')

const semesters = ref([])

const groupedCourses = ref([])
const loadingCourses = ref(false)
const expandedCourses = ref(new Set())
const showAddCourseDialog = ref(false)
const creatingCourse = ref(false)
const teachers = ref([])
const addCourseForm = ref({
  course_name: '',
  course_description: '',
  semester_id: 0,
  teacher_id: 0,
  class_names: ''
})

const showEditCourseDialog = ref(false)
const savingCourse = ref(false)
const editingCourse = ref(null)
const editCourseForm = ref({
  name: '',
  description: ''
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

function setCurrentSemester(id) {
  semesters.value.forEach(s => {
    s.is_current = s.id === id
  })
}

async function loadSemesters() {
  try {
    const res = await eduAPI.getSemesters()
    semesters.value = res?.items || []
  } catch (error) {
    semesters.value = semesters.value.length ? semesters.value : [
      { id: 1, name: '2026年春季学期', is_current: true },
      { id: 2, name: '2025年秋季学期', is_current: false }
    ]
  }
}

async function loadGroupedCourses() {
  loadingCourses.value = true
  try {
    const res = await eduAPI.getCoursesGrouped()
    groupedCourses.value = res?.items || []
    if (groupedCourses.value.length > 0) {
      expandedCourses.value.add(groupedCourses.value[0].course_id)
    }
  } catch (error) {
    console.error('加载课程分组失败', error)
    showToast?.('加载课程失败', 'error')
  } finally {
    loadingCourses.value = false
  }
}

function toggleCourse(courseId) {
  if (expandedCourses.value.has(courseId)) {
    expandedCourses.value.delete(courseId)
  } else {
    expandedCourses.value.add(courseId)
  }
}

function switchClass(cls) {
  if (cls.id === currentClassId.value) {
    return
  }
  currentClassId.value = cls.id
  showToast?.(`已切换到 ${cls.class_name}`, 'success')
  router.push('/home')
}

function editCourse(courseGroup) {
  if (currentRole.value === 'student') {
    showToast?.('无权限', 'error')
    return
  }
  editingCourse.value = courseGroup
  editCourseForm.value = {
    name: courseGroup.course_name || '',
    description: ''
  }
  showEditCourseDialog.value = true
}

function closeEditCourseDialog() {
  showEditCourseDialog.value = false
  editingCourse.value = null
}

async function submitEditCourse() {
  if (savingCourse.value || !editingCourse.value) return
  const name = (editCourseForm.value.name || '').trim()
  if (!name) {
    showToast?.('请填写课程名称', 'error')
    return
  }
  savingCourse.value = true
  try {
    await eduAPI.updateCourse(editingCourse.value.course_id, {
      name,
      description: editCourseForm.value.description || undefined
    })
    closeEditCourseDialog()
    await loadGroupedCourses()
    showToast?.('保存成功', 'success')
  } catch (error) {
    showToast?.(error?.response?.data?.detail || '保存失败', 'error')
  } finally {
    savingCourse.value = false
  }
}

async function deleteCourse() {
  if (!editingCourse.value) return
  const ok = await uiConfirm(`确定要删除课程"${editingCourse.value.course_name}"吗？此操作不可恢复。`, { title: '删除课程' })
  if (!ok) return
  try {
    await eduAPI.deleteCourse(editingCourse.value.course_id)
    closeEditCourseDialog()
    await loadGroupedCourses()
    showToast?.('删除成功', 'success')
  } catch (error) {
    showToast?.(error?.response?.data?.detail || '删除失败', 'error')
  }
}

async function openAddCourseDialog() {
  if (currentRole.value === 'student') {
    showToast?.('无权限', 'error')
    return
  }
  if (semesters.value.length === 0) await loadSemesters()
  const current = semesters.value.find(s => s.is_current) || semesters.value[0]
  addCourseForm.value = {
    course_name: '',
    course_description: '',
    semester_id: Number(current?.id || 0),
    teacher_id: 0,
    class_names: ''
  }
  if (currentRole.value === 'admin' && teachers.value.length === 0) {
    try {
      const res = await eduAPI.getTeachers()
      teachers.value = res?.items || res || []
    } catch {
      teachers.value = []
    }
  }
  showAddCourseDialog.value = true
}

function closeAddCourseDialog() {
  showAddCourseDialog.value = false
}

async function submitAddCourse() {
  if (creatingCourse.value) return
  const courseName = (addCourseForm.value.course_name || '').trim()
  const classNames = Array.from(
    new Set(
      String(addCourseForm.value.class_names || '')
        .split(/\r?\n|,|，/)
        .map(s => s.trim())
        .filter(Boolean)
    )
  )
  const semesterId = Number(addCourseForm.value.semester_id || 0)
  const teacherId = Number(addCourseForm.value.teacher_id || 0)
  if (!courseName || classNames.length === 0 || !semesterId) {
    showToast?.('请填写课程名称、学期和班级名称', 'error')
    return
  }
  creatingCourse.value = true
  try {
    const courseRes = await eduAPI.createCourse({
      name: courseName,
      description: addCourseForm.value.course_description || undefined
    })
    const courseId = Number(courseRes?.id || courseRes?.course_id || 0)
    if (!courseId) {
      throw new Error('missing course_id')
    }
    const results = await Promise.allSettled(
      classNames.map((name) => eduAPI.createClass({
        course_id: courseId,
        semester_id: semesterId,
        name,
        teacher_id: currentRole.value === 'admin' && teacherId > 0 ? teacherId : undefined
      }))
    )
    closeAddCourseDialog()
    await loadGroupedCourses()
    const createdCourseId = Number(courseRes?.id || courseRes?.course_id || 0)
    if (createdCourseId) expandedCourses.value.add(createdCourseId)
    const ok = results.filter(r => r.status === 'fulfilled')
    const fail = results.filter(r => r.status === 'rejected')
    const createdClassId = Number(ok[0]?.value?.id || 0)
    if (createdClassId) currentClassId.value = createdClassId
    if (fail.length === 0) showToast?.(`已创建 ${ok.length} 个班级`, 'success')
    else if (ok.length === 0) showToast?.('创建失败', 'error')
    else showToast?.(`已创建 ${ok.length} 个班级，失败 ${fail.length} 个`, 'warning')
  } catch (error) {
    showToast?.(error?.response?.data?.detail || '创建失败', 'error')
  } finally {
    creatingCourse.value = false
  }
}

onMounted(() => {
  loadSemesters()
  loadGroupedCourses()
})
</script>

<style scoped>
.settings-page {
  animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}
</style>
