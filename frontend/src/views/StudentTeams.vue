<template>
  <div class="student-page">
    <div class="ui-card mb-6">
      <div class="flex items-center justify-between">
        <div>
          <h3 class="text-sm font-bold">我的团队</h3>
          <p class="text-[11px] text-gray-400 mt-1">创建或加入团队，与同学协作完成课程任务</p>
        </div>
        <div class="flex items-center space-x-2">
          <button class="btn-outline text-xs" :disabled="loading" @click="loadTeams">
            {{ loading ? '加载中...' : '刷新' }}
          </button>
        </div>
      </div>
    </div>

    <!-- 我的团队 -->
    <div class="ui-card mb-6">
      <div class="flex items-center justify-between mb-4">
        <h4 class="font-semibold text-gray-700">我的团队</h4>
        <button v-if="!myTeam" class="btn-black text-xs" @click="openCreateDialog">
          <i class="fas fa-plus mr-1"></i>创建团队
        </button>
      </div>

      <div v-if="loading" class="text-center py-8 text-gray-400">
        <i class="fas fa-spinner fa-spin text-xl"></i>
        <p class="mt-2">加载中...</p>
      </div>
      <template v-else>
        <div v-if="myTeam" class="bg-gray-50 rounded-lg p-4">
          <div class="flex items-start justify-between">
            <div class="flex-1">
              <div class="flex items-center space-x-2">
                <h5 class="font-semibold text-gray-800">{{ myTeam.name }}</h5>
                <span v-if="myTeam.my_role === 'LEADER'" class="bg-yellow-100 text-yellow-700 px-2 py-0.5 rounded text-xs">
                  队长
                </span>
                <span v-else class="bg-blue-100 text-blue-700 px-2 py-0.5 rounded text-xs">
                  成员
                </span>
              </div>
              <p class="text-sm text-gray-500 mt-1">{{ myTeam.class_name }}</p>
              <p v-if="myTeam.description" class="text-sm text-gray-400 mt-2">{{ myTeam.description }}</p>
              <div class="flex items-center space-x-4 mt-3 text-xs text-gray-500">
                <span><i class="fas fa-user mr-1"></i>队长: {{ myTeam.leader_name || '-' }}</span>
                <span><i class="fas fa-users mr-1"></i>成员: {{ myTeam.member_count }}人</span>
              </div>
              <!-- 直接显示成员列表 -->
              <div v-if="myTeam.members && myTeam.members.length > 0" class="mt-3 flex flex-wrap gap-2">
                <span
                  v-for="member in myTeam.members"
                  :key="member.student_id"
                  :class="member.role === 'LEADER' ? 'bg-yellow-100 text-yellow-700' : 'bg-gray-100 text-gray-700'"
                  class="px-2 py-1 rounded text-xs"
                >
                  {{ member.student_name || member.student_username || '未知' }}
                  {{ member.role === 'LEADER' ? '(队长)' : '' }}
                </span>
              </div>
            </div>
            <div class="flex flex-col space-y-2">
              <button class="btn-outline text-xs" @click="openMemberDialog(myTeam)">
                查看成员
              </button>
              <button v-if="myTeam.my_role === 'LEADER'" class="btn-outline text-xs" @click="openEditDialog(myTeam)">
                编辑团队
              </button>
              <button class="btn-outline text-xs text-red-600" @click="leaveTeam(myTeam)">
                退出团队
              </button>
            </div>
          </div>
        </div>
        <div v-else class="text-center py-8 text-gray-400 text-sm">
          <i class="fas fa-users text-2xl mb-2"></i>
          <p>您还没有加入团队</p>
          <p class="mt-1">可以创建新团队或加入已有团队</p>
        </div>
      </template>
    </div>

    <!-- 班级团队列表 -->
    <div class="ui-card">
      <div class="flex items-center justify-between mb-4">
        <h4 class="font-semibold text-gray-700">班级团队</h4>
        <select v-model="selectedClassId" class="px-3 py-2 border border-gray-200 rounded text-sm">
          <option :value="null">全部班级</option>
          <option v-for="cls in myClasses" :key="cls.id" :value="cls.id">{{ cls.name }}</option>
        </select>
      </div>

      <div v-if="loading" class="text-center py-8 text-gray-400">
        <i class="fas fa-spinner fa-spin text-xl"></i>
      </div>
      <template v-else>
        <div v-if="filteredTeams.length === 0" class="text-center py-8 text-gray-400 text-sm">
          <i class="fas fa-folder-open text-2xl mb-2"></i>
          <p>暂无团队</p>
        </div>
        <div v-else class="space-y-3">
          <div v-for="team in filteredTeams" :key="team.id" class="border rounded-lg p-4 hover:shadow-sm transition-shadow">
            <div class="flex items-start justify-between">
              <div class="flex-1">
                <div class="flex items-center space-x-2">
                  <h5 class="font-semibold text-gray-800">{{ team.name }}</h5>
                  <span v-if="team.is_my_team" class="bg-green-100 text-green-700 px-2 py-0.5 rounded text-xs">
                    已加入
                  </span>
                </div>
                <p class="text-sm text-gray-500 mt-1">{{ team.class_name }}</p>
                <div class="flex items-center space-x-4 mt-2 text-xs text-gray-500">
                  <span><i class="fas fa-user mr-1"></i>队长: {{ team.leader_name || '-' }}</span>
                  <span><i class="fas fa-users mr-1"></i>{{ team.member_count }}人</span>
                </div>
              </div>
              <div v-if="!team.is_my_team" class="flex flex-col space-y-2">
                <button class="btn-black text-xs" :disabled="!!myTeam" @click="joinTeam(team)">
                  加入团队
                </button>
              </div>
              <div v-else class="flex flex-col space-y-2">
                <button class="btn-outline text-xs" @click="openMemberDialog(team)">
                  查看成员
                </button>
              </div>
            </div>
          </div>
        </div>
      </template>
    </div>

    <!-- 创建团队弹窗 -->
    <teleport to="body">
      <div v-if="showCreateDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="closeCreateDialog">
        <div class="bg-white rounded-lg w-[480px] p-6">
          <h3 class="text-lg font-bold mb-4">创建团队</h3>
          <div class="space-y-4">
            <div>
              <label class="block text-sm font-medium mb-2">所属班级 <span class="text-red-500">*</span></label>
              <select v-model="formData.class_id" class="w-full px-3 py-2 border rounded text-sm">
                <option :value="null">请选择班级</option>
                <option v-for="cls in myClasses" :key="cls.id" :value="cls.id">{{ cls.name }}</option>
              </select>
            </div>
            <div>
              <label class="block text-sm font-medium mb-2">团队名称 <span class="text-red-500">*</span></label>
              <input v-model="formData.name" type="text" class="w-full px-3 py-2 border rounded text-sm" placeholder="请输入团队名称">
            </div>
            <div>
              <label class="block text-sm font-medium mb-2">团队描述</label>
              <textarea v-model="formData.description" class="w-full px-3 py-2 border rounded text-sm" rows="3" placeholder="请输入团队描述（选填）"></textarea>
            </div>
          </div>
          <div class="mt-6 flex justify-end space-x-2">
            <button class="btn-outline text-sm" @click="closeCreateDialog">取消</button>
            <button class="btn-black text-sm" :disabled="saving" @click="createTeam">
              {{ saving ? '创建中...' : '创建' }}
            </button>
          </div>
        </div>
      </div>

      <!-- 编辑团队弹窗 -->
      <div v-if="showEditDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="closeEditDialog">
        <div class="bg-white rounded-lg w-[480px] p-6">
          <h3 class="text-lg font-bold mb-4">编辑团队</h3>
          <div class="space-y-4">
            <div>
              <label class="block text-sm font-medium mb-2">团队名称 <span class="text-red-500">*</span></label>
              <input v-model="formData.name" type="text" class="w-full px-3 py-2 border rounded text-sm" placeholder="请输入团队名称">
            </div>
            <div>
              <label class="block text-sm font-medium mb-2">团队描述</label>
              <textarea v-model="formData.description" class="w-full px-3 py-2 border rounded text-sm" rows="3" placeholder="请输入团队描述（选填）"></textarea>
            </div>
          </div>
          <div class="mt-6 flex justify-end space-x-2">
            <button class="btn-outline text-sm" @click="closeEditDialog">取消</button>
            <button class="btn-black text-sm" :disabled="saving" @click="updateTeam">
              {{ saving ? '保存中...' : '保存' }}
            </button>
          </div>
        </div>
      </div>

      <!-- 成员查看弹窗 -->
      <div v-if="showMemberDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="closeMemberDialog">
        <div class="bg-white rounded-lg w-[480px] p-6">
          <div class="flex items-center justify-between mb-4">
            <h3 class="text-lg font-bold">成员列表 - {{ currentTeam?.name }}</h3>
            <button class="text-gray-500 hover:text-gray-700" @click="closeMemberDialog">
              <i class="fas fa-times"></i>
            </button>
          </div>
          <div class="max-h-[400px] overflow-y-auto">
            <div v-if="membersLoading" class="text-center py-8 text-gray-400">
              <i class="fas fa-spinner fa-spin"></i>
            </div>
            <div v-else-if="teamMembers.length === 0" class="text-center py-8 text-gray-400 text-sm">
              暂无成员
            </div>
            <div v-else class="space-y-2">
              <div v-for="member in teamMembers" :key="member.id" class="flex items-center justify-between py-2 border-b">
                <div class="flex items-center space-x-3">
                  <div class="w-8 h-8 bg-gray-200 rounded-full flex items-center justify-center">
                    <i class="fas fa-user text-gray-500 text-sm"></i>
                  </div>
                  <div>
                    <div class="text-sm font-medium">{{ member.student_name || '-' }}</div>
                    <div class="text-xs text-gray-500">{{ member.student_username || '-' }}</div>
                  </div>
                </div>
                <span :class="member.role === 'LEADER' ? 'bg-yellow-100 text-yellow-700' : 'bg-gray-100 text-gray-700'" class="px-2 py-1 rounded text-xs">
                  {{ member.role === 'LEADER' ? '队长' : '成员' }}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 确认弹窗 -->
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
  </div>
</template>

<script setup>
import { ref, computed, onMounted, inject } from 'vue'
import { studentTeamAPI, teamAPI } from '@/api'
import { dashboardAPI } from '@/api'

const showToast = inject('showToast', () => {})

const loading = ref(false)
const saving = ref(false)
const teams = ref([])
const myClasses = ref([])
const selectedClassId = ref(null)

const showCreateDialog = ref(false)
const showEditDialog = ref(false)
const showMemberDialog = ref(false)
const showConfirmDialog = ref(false)
const confirmTitle = ref('提示')
const confirmMessage = ref('')
const confirmOkText = ref('确定')
const confirmCancelText = ref('取消')
let _confirmResolve = null

const formData = ref({
  class_id: null,
  name: '',
  description: ''
})

const currentTeam = ref(null)
const teamMembers = ref([])
const membersLoading = ref(false)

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

const myTeam = computed(() => {
  return teams.value.find(t => t.is_my_team) || null
})

const filteredTeams = computed(() => {
  if (!selectedClassId.value) return teams.value
  return teams.value.filter(t => t.class_id === selectedClassId.value)
})

onMounted(async () => {
  await loadClasses()
  await loadTeams()
})

async function loadClasses() {
  try {
    const res = await dashboardAPI.getTeacherClasses()
    myClasses.value = Array.isArray(res) ? res : (res?.items || res?.data || [])
  } catch (e) {
    console.error('加载班级失败', e)
  }
}

async function loadTeams() {
  loading.value = true
  try {
    const res = await studentTeamAPI.myTeams()
    teams.value = Array.isArray(res) ? res : (res?.items || res?.data || [])
  } catch (e) {
    console.error('加载团队失败', e)
    showToast(e.response?.data?.detail || '加载失败', 'error')
  } finally {
    loading.value = false
  }
}

function openCreateDialog() {
  formData.value = {
    class_id: myClasses.value[0]?.id || null,
    name: '',
    description: ''
  }
  showCreateDialog.value = true
}

function closeCreateDialog() {
  showCreateDialog.value = false
}

async function createTeam() {
  if (!formData.value.class_id || !formData.value.name) {
    showToast('请填写必填项', 'warning')
    return
  }
  saving.value = true
  try {
    await studentTeamAPI.create(formData.value)
    closeCreateDialog()
    await loadTeams()
    showToast('团队创建成功', 'success')
  } catch (e) {
    showToast(e.response?.data?.detail || '创建失败', 'error')
  } finally {
    saving.value = false
  }
}

function openEditDialog(team) {
  currentTeam.value = team
  formData.value = {
    name: team.name,
    description: team.description || ''
  }
  showEditDialog.value = true
}

function closeEditDialog() {
  showEditDialog.value = false
  currentTeam.value = null
}

async function updateTeam() {
  if (!formData.value.name) {
    showToast('请填写团队名称', 'warning')
    return
  }
  saving.value = true
  try {
    await teamAPI.update(currentTeam.value.id, formData.value)
    closeEditDialog()
    await loadTeams()
    showToast('保存成功', 'success')
  } catch (e) {
    showToast(e.response?.data?.detail || '保存失败', 'error')
  } finally {
    saving.value = false
  }
}

async function joinTeam(team) {
  const ok = await uiConfirm(`确定要加入团队"${team.name}"吗？`, { title: '加入团队' })
  if (!ok) return
  try {
    await studentTeamAPI.join({
      team_id: team.id,
      student_id: 0 // 后端会根据当前用户自动获取
    })
    await loadTeams()
    showToast('加入成功', 'success')
  } catch (e) {
    showToast(e.response?.data?.detail || '加入失败', 'error')
  }
}

async function leaveTeam(team) {
  const ok = await uiConfirm(`确定要退出团队"${team.name}"吗？`, { title: '退出团队' })
  if (!ok) return
  try {
    await studentTeamAPI.leave(team.id)
    await loadTeams()
    showToast('已退出团队', 'success')
  } catch (e) {
    showToast(e.response?.data?.detail || '退出失败', 'error')
  }
}

async function openMemberDialog(team) {
  currentTeam.value = team
  showMemberDialog.value = true
  membersLoading.value = true
  try {
    const res = await teamAPI.getMembers(team.id)
    teamMembers.value = Array.isArray(res) ? res : (res?.items || res?.data || [])
  } catch (e) {
    console.error('加载成员失败', e)
  } finally {
    membersLoading.value = false
  }
}

function closeMemberDialog() {
  showMemberDialog.value = false
  currentTeam.value = null
  teamMembers.value = []
}
</script>
