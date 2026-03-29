<template>
  <div class="teacher-page">
    <div class="ui-card mb-6">
      <div class="flex items-center justify-between">
        <div>
          <h3 class="text-sm font-bold">团队管理</h3>
          <p class="text-[11px] text-gray-400 mt-1">创建和管理学生团队</p>
        </div>

        <div class="flex items-center space-x-2">
          <select v-model="selectedClassId" class="px-3 py-2 border border-gray-200 rounded text-sm">
            <option :value="null">全部班级</option>
            <option v-for="cls in classes" :key="cls.id" :value="cls.id">{{ cls.class_name }}</option>
          </select>
          <button class="btn-black text-xs" @click="openAddDialog">
            <i class="fas fa-plus mr-1"></i>创建团队
          </button>
          <button class="btn-outline text-xs" @click="showImportModal = true">
            <i class="fas fa-file-import mr-1"></i>批量导入
          </button>
          <button class="btn-outline text-xs" :disabled="loading" @click="loadAll">
            {{ loading ? '加载中...' : '刷新' }}
          </button>
        </div>
      </div>
    </div>

    <div class="ui-card">
      <div class="flex items-center justify-between mb-4">
        <div class="flex items-center space-x-2">
          <button
            class="px-3 py-1.5 rounded text-xs"
            :class="activeTab === 'team' ? 'bg-black text-white' : 'bg-gray-100 text-gray-600'"
            @click="activeTab = 'team'"
          >
            团队视图
          </button>
          <button
            class="px-3 py-1.5 rounded text-xs"
            :class="activeTab === 'student' ? 'bg-black text-white' : 'bg-gray-100 text-gray-600'"
            @click="activeTab = 'student'"
          >
            个人视图
          </button>
        </div>
        <div class="flex items-center space-x-3">
          <div class="text-xs text-gray-400">
            团队视图展示团队信息与成员，个人视图展示学生归属信息
          </div>
          <div class="text-xs text-gray-500">共 {{ totalItems }} 条</div>
          <div v-if="activeTab === 'student'" class="flex items-center space-x-2 text-xs text-gray-500">
            <input
              v-model="studentKeyword"
              type="text"
              placeholder="搜索姓名/学号/队伍..."
              class="px-2 py-1 border border-gray-200 rounded text-xs w-[180px]"
            >
            <span>已选择 {{ selectedStudentIds.length }} 条</span>
            <button class="btn-outline text-xs" type="button" @click="openAddStudentDialog">
              新建人员
            </button>
            <button class="btn-outline text-xs" type="button" :disabled="selectedStudentIds.length === 0" @click="openBatchAddDialog">
              批量新增
            </button>
            <button class="btn-outline text-xs" type="button" :disabled="selectedStudentIds.length === 0" @click="batchRemoveStudents">
              批量删除
            </button>
          </div>
          <select v-model.number="pageSize" class="px-3 py-2 border border-gray-200 rounded text-sm">
            <option :value="10">10/页</option>
            <option :value="20">20/页</option>
            <option :value="50">50/页</option>
          </select>
        </div>
      </div>

      <div v-if="loading" class="text-center py-10 text-gray-400">
        <i class="fas fa-spinner fa-spin text-xl"></i>
        <p class="mt-2">加载中...</p>
      </div>
      <template v-else>
        <div v-if="activeTab === 'team'">
          <div v-if="teamOverview.length === 0" class="text-center py-10 text-gray-400 text-sm">
            <i class="fas fa-users text-2xl mb-2"></i>
            <p>暂无团队数据</p>
          </div>
          <div v-else class="overflow-x-auto">
            <table class="w-full text-sm">
              <thead>
                <tr class="border-b">
                  <th class="text-left py-3 px-4 font-semibold text-gray-600">团队名称</th>
                  <th class="text-left py-3 px-4 font-semibold text-gray-600">班级</th>
                  <th class="text-left py-3 px-4 font-semibold text-gray-600">团队长</th>
                  <th class="text-left py-3 px-4 font-semibold text-gray-600">成员</th>
                  <th class="text-left py-3 px-4 font-semibold text-gray-600">人数</th>
                  <th class="text-left py-3 px-4 font-semibold text-gray-600">创建时间</th>
                  <th class="text-left py-3 px-4 font-semibold text-gray-600">操作</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="team in pagedTeamOverview" :key="team.id" class="border-b">
                  <td class="py-3 px-4 text-gray-700">{{ team.name }}</td>
                  <td class="py-3 px-4 text-gray-500">{{ team.class_name || '-' }}</td>
                  <td class="py-3 px-4" :class="team.leader_name ? 'text-gray-700' : 'text-gray-500'">
                    <span v-if="team.leader_name">{{ team.leader_name }}</span>
                  </td>
                  <td class="py-3 px-4 text-gray-500">
                    <span v-if="team.member_names?.length">{{ team.member_names.join('、') }}</span>
                    <span v-else>-</span>
                  </td>
                  <td class="py-3 px-4 text-gray-500">{{ team.member_count }}</td>
                  <td class="py-3 px-4 text-gray-500">{{ formatDate(team.created_at) }}</td>
                  <td class="py-3 px-4 text-gray-500">
                    <div class="flex items-center space-x-2">
                      <button class="text-xs text-blue-600 hover:text-blue-800" @click="openMemberDialog(team)">
                        成员
                      </button>
                      <button class="text-xs text-green-600 hover:text-green-800" @click="openEditDialog(team)">
                        编辑
                      </button>
                      <button class="text-xs text-red-600 hover:text-red-800" @click="deleteTeam(team)">
                        删除
                      </button>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <div v-else>
          <div v-if="filteredStudentOverview.length === 0" class="text-center py-10 text-gray-400 text-sm">
            <i class="fas fa-user text-2xl mb-2"></i>
            <p>暂无学生数据</p>
          </div>
          <div v-else class="overflow-x-auto">
            <table class="w-full text-sm">
              <thead>
                <tr class="border-b">
                  <th class="text-left py-3 px-4 font-semibold text-gray-600">
                    <input type="checkbox" :checked="allStudentsSelected" @change="toggleSelectAllStudents($event.target.checked)">
                  </th>
                  <th class="text-left py-3 px-4 font-semibold text-gray-600">学号</th>
                  <th class="text-left py-3 px-4 font-semibold text-gray-600">姓名</th>
                  <th class="text-left py-3 px-4 font-semibold text-gray-600">班级</th>
                  <th class="text-left py-3 px-4 font-semibold text-gray-600">归属队伍</th>
                  <th class="text-left py-3 px-4 font-semibold text-gray-600">角色</th>
                  <th class="text-left py-3 px-4 font-semibold text-gray-600">操作</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="student in pagedStudentOverview" :key="student.student_id" class="border-b">
                  <td class="py-3 px-4">
                    <input
                      type="checkbox"
                      :disabled="!isStudentSelectable(student)"
                      :checked="selectedStudentIds.includes(student.student_id)"
                      @change="toggleSelectStudent(student, $event.target.checked)"
                    >
                  </td>
                  <td class="py-3 px-4 text-gray-700">{{ student.student_username || '-' }}</td>
                  <td class="py-3 px-4 text-gray-500">{{ student.student_name || '-' }}</td>
                  <td class="py-3 px-4 text-gray-500">{{ student.class_name || '-' }}</td>
                  <td class="py-3 px-4 text-gray-500">{{ student.team_name || '-' }}</td>
                  <td class="py-3 px-4 text-gray-500">
                    <span v-if="student.team_role === 'LEADER'" class="text-yellow-700">队长</span>
                    <span v-else-if="student.team_role === 'MEMBER'" class="text-gray-600">成员</span>
                    <span v-else>-</span>
                  </td>
                  <td class="py-3 px-4 flex space-x-2">
                    <button class="btn-outline text-xs" type="button" @click="openStudentEditDialog(student)">修改</button>
                    <button class="btn-outline text-xs" type="button" @click="removeStudentFromTeam(student)">删除</button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <div v-if="totalPages > 1" class="flex items-center justify-end mt-2 space-x-2 text-xs text-gray-500">
          <button class="btn-outline text-xs" type="button" :disabled="currentPage <= 1" @click="changePage(currentPage - 1)">上一页</button>
          <span>{{ currentPage }}/{{ totalPages }}</span>
          <button class="btn-outline text-xs" type="button" :disabled="currentPage >= totalPages" @click="changePage(currentPage + 1)">下一页</button>
        </div>
      </template>
    </div>

    <!-- 创建/编辑团队弹窗 -->
    <teleport to="body">
    <div v-if="showDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="closeDialog">
      <div class="bg-white rounded-lg w-[480px] p-6">
        <h3 class="text-lg font-bold mb-4">{{ isEdit ? '编辑团队' : '创建团队' }}</h3>
        <div class="space-y-4">
          <div>
            <label class="block text-sm font-medium mb-2">所属班级 <span class="text-red-500">*</span></label>
            <select v-model="formData.class_id" class="w-full px-3 py-2 border rounded text-sm">
              <option :value="null">请选择班级</option>
              <option v-for="cls in classes" :key="cls.id" :value="cls.id">{{ cls.class_name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium mb-2">团队名称 <span class="text-red-500">*</span></label>
            <input v-model="formData.name" type="text" class="w-full px-3 py-2 border rounded text-sm" placeholder="请输入团队名称">
          </div>
          <div>
            <label class="block text-sm font-medium mb-2">团队描述</label>
            <textarea v-model="formData.description" class="w-full px-3 py-2 border rounded text-sm" rows="3" placeholder="请输入团队描述"></textarea>
          </div>
          <div v-if="!isEdit">
            <label class="block text-sm font-medium mb-2">团队长</label>
            <select v-model="formData.leader_id" class="w-full px-3 py-2 border rounded text-sm">
              <option :value="null">暂不设置</option>
              <option v-for="s in availableStudents" :key="s.id" :value="s.id">{{ s.real_name }} ({{ s.username }})</option>
            </select>
            <p class="text-xs text-gray-500 mt-1" v-if="formData.class_id">选择班级后将显示班级学生</p>
          </div>
        </div>
        <div class="mt-6 flex justify-end space-x-2">
          <button class="btn-outline text-sm" @click="closeDialog">取消</button>
          <button class="btn-black text-sm" :disabled="saving" @click="saveTeam">
            {{ saving ? '保存中...' : '保存' }}
          </button>
        </div>
      </div>
    </div>

    <!-- 成员管理弹窗 -->
    <div v-if="showMemberDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="closeMemberDialog">
      <div class="bg-white rounded-lg w-[600px] p-6">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-lg font-bold">成员管理 - {{ currentTeam?.name }}</h3>
          <button class="text-gray-500 hover:text-gray-700" @click="closeMemberDialog">
            <i class="fas fa-times"></i>
          </button>
        </div>

        <div class="max-h-[400px] overflow-y-auto">
          <table class="w-full text-sm">
            <thead>
              <tr class="border-b">
                <th class="text-left py-2 px-3 font-semibold text-gray-600">学号</th>
                <th class="text-left py-2 px-3 font-semibold text-gray-600">姓名</th>
                <th class="text-left py-2 px-3 font-semibold text-gray-600">角色</th>
                <th class="text-left py-2 px-3 font-semibold text-gray-600">操作</th>
              </tr>
            </thead>
            <tbody>
              <tr class="border-b bg-gray-50">
                <td class="py-2 px-3">
                  <input
                    :value="selectedAddMemberUsername"
                    type="text"
                    placeholder="学号自动同步"
                    class="w-full px-2 py-1 border border-gray-200 rounded text-xs bg-gray-100"
                    disabled
                  >
                </td>
                <td class="py-2 px-3">
                  <div class="space-y-1">
                    <input
                      v-model="addMemberKeyword"
                      type="text"
                      placeholder="搜索姓名/学号..."
                      class="w-full px-2 py-1 border border-gray-200 rounded text-xs"
                    >
                    <select v-model="selectedAddMemberId" class="w-full px-2 py-1 border border-gray-200 rounded text-xs">
                      <option :value="null">请选择学生</option>
                      <option v-for="student in addableMembers" :key="student.id" :value="student.id">
                        {{ student.real_name }} ({{ student.username }})
                      </option>
                    </select>
                  </div>
                </td>
                <td class="py-2 px-3 text-gray-500">成员</td>
                <td class="py-2 px-3">
                  <div class="flex items-center space-x-2">
                    <button
                      class="text-blue-600 hover:text-blue-800 text-xs"
                      :disabled="!selectedAddMemberId"
                      @click="addSelectedMember"
                    >
                      添加
                    </button>
                    <button class="text-gray-600 hover:text-gray-800 text-xs" type="button" @click="openAddStudentDialog(currentTeam?.class_id)">
                      新建人员
                    </button>
                  </div>
                </td>
              </tr>
              <tr v-for="member in uniqueMembers" :key="member.id" class="border-b">
                <td class="py-2 px-3">{{ member.student_username }}</td>
                <td class="py-2 px-3">{{ member.student_name }}</td>
                <td class="py-2 px-3">
                  <span :class="member.role === 'LEADER' ? 'bg-yellow-100 text-yellow-700' : 'bg-gray-100 text-gray-700'" class="px-2 py-1 rounded text-xs">
                    {{ member.role === 'LEADER' ? '团队长' : '成员' }}
                  </span>
                </td>
                <td class="py-2 px-3">
                  <button v-if="member.role !== 'LEADER' && member.student_id" class="text-red-600 hover:text-red-800 text-xs" @click="removeMember(member)">
                    移除
                  </button>
                  <span v-else class="text-gray-400 text-xs">-</span>
                </td>
              </tr>
            </tbody>
          </table>
          <div v-if="uniqueMembers.length === 0" class="text-center py-8 text-gray-400 text-sm">
            暂无成员
          </div>
        </div>
      </div>
    </div>

    <div v-if="showBatchAddDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="closeBatchAddDialog">
      <div class="bg-white rounded-lg w-[480px] p-6">
        <h3 class="text-lg font-bold mb-4">批量新增</h3>
        <div class="space-y-4">
          <div>
            <label class="block text-sm font-medium mb-2">目标团队</label>
            <select v-model="batchTeamId" class="w-full px-3 py-2 border rounded text-sm">
              <option :value="null">请选择团队</option>
              <option v-for="team in teamOptions" :key="team.id" :value="team.id">{{ team.name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium mb-2">角色</label>
            <select v-model="batchRole" class="w-full px-3 py-2 border rounded text-sm">
              <option value="MEMBER">成员</option>
              <option value="LEADER">队长</option>
            </select>
          </div>
        </div>
        <div class="mt-6 flex justify-end space-x-2">
          <button class="btn-outline text-sm" type="button" @click="closeBatchAddDialog">取消</button>
          <button class="btn-black text-sm" type="button" :disabled="batchSaving" @click="confirmBatchAdd">
            {{ batchSaving ? '处理中...' : '确认' }}
          </button>
        </div>
      </div>
    </div>

    <div v-if="showStudentEditDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="closeStudentEditDialog">
      <div class="bg-white rounded-lg w-[480px] p-6">
        <h3 class="text-lg font-bold mb-4">修改归属</h3>
        <div class="space-y-4">
          <div class="text-sm text-gray-600">{{ editTargetStudent?.student_name || editTargetStudent?.student_username || '' }}</div>
          <div>
            <label class="block text-sm font-medium mb-2">目标团队</label>
            <select v-model="editTeamId" class="w-full px-3 py-2 border rounded text-sm">
              <option :value="null">请选择团队</option>
              <option v-for="team in teamOptions" :key="team.id" :value="team.id">{{ team.name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium mb-2">角色</label>
            <select v-model="editRole" class="w-full px-3 py-2 border rounded text-sm">
              <option value="MEMBER">成员</option>
              <option value="LEADER">队长</option>
            </select>
          </div>
        </div>
        <div class="mt-6 flex justify-end space-x-2">
          <button class="btn-outline text-sm" type="button" @click="closeStudentEditDialog">取消</button>
          <button class="btn-black text-sm" type="button" :disabled="batchSaving" @click="saveStudentEdit">
            {{ batchSaving ? '处理中...' : '保存' }}
          </button>
        </div>
      </div>
    </div>

    <div v-if="showAddStudentDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="closeAddStudentDialog">
      <div class="bg-white rounded-lg w-[480px] p-6">
        <h3 class="text-lg font-bold mb-4">新建人员</h3>
        <div class="space-y-4">
          <div>
            <label class="block text-sm font-medium mb-2">所属班级 <span class="text-red-500">*</span></label>
            <select v-model="newStudentForm.class_id" class="w-full px-3 py-2 border rounded text-sm">
              <option :value="null">请选择班级</option>
              <option v-for="cls in classes" :key="cls.id" :value="cls.id">{{ cls.class_name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium mb-2">学号 <span class="text-red-500">*</span></label>
            <input v-model="newStudentForm.username" type="text" class="w-full px-3 py-2 border rounded text-sm" placeholder="请输入学号">
          </div>
          <div>
            <label class="block text-sm font-medium mb-2">姓名 <span class="text-red-500">*</span></label>
            <input v-model="newStudentForm.real_name" type="text" class="w-full px-3 py-2 border rounded text-sm" placeholder="请输入姓名">
          </div>
          <div>
            <label class="block text-sm font-medium mb-2">手机</label>
            <input v-model="newStudentForm.phone" type="text" class="w-full px-3 py-2 border rounded text-sm" placeholder="请输入手机号">
          </div>
          <div>
            <label class="block text-sm font-medium mb-2">邮箱</label>
            <input v-model="newStudentForm.email" type="email" class="w-full px-3 py-2 border rounded text-sm" placeholder="请输入邮箱">
          </div>
          <div>
            <label class="block text-sm font-medium mb-2">初始密码</label>
            <input v-model="newStudentForm.password" type="password" class="w-full px-3 py-2 border rounded text-sm" placeholder="不填默认=学号">
          </div>
        </div>
        <div class="mt-6 flex justify-end space-x-2">
          <button class="btn-outline text-sm" type="button" @click="closeAddStudentDialog">取消</button>
          <button class="btn-black text-sm" type="button" :disabled="creatingStudent" @click="saveNewStudent">
            {{ creatingStudent ? '保存中...' : '保存' }}
          </button>
        </div>
      </div>
    </div>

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

    <!-- 弹窗：批量导入团队 -->
    <div v-if="showImportModal" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="showImportModal = false">
      <div class="bg-white rounded-lg w-[500px] p-6">
        <h3 class="text-lg font-bold mb-4">批量导入团队</h3>
        <div class="space-y-4">
          <div class="p-4 bg-gray-50 rounded">
            <p class="text-sm text-gray-600 mb-2">Excel格式要求：</p>
            <ul class="text-xs text-gray-500 list-disc list-inside">
              <li>第一行为表头</li>
              <li>必须包含"团队名称"、"班级名称"列</li>
              <li>成员信息列：成员1姓名、成员1学号、成员2姓名、成员2学号...</li>
              <li>可选列：团队长姓名、团队长学号</li>
            </ul>
          </div>
          <div>
            <label class="block text-sm font-medium mb-2">选择Excel文件</label>
            <input type="file" accept=".xlsx,.xls,.csv" class="form-input" @change="handleImportFile">
          </div>
          <div class="mt-3">
            <button type="button" class="text-sm text-blue-600 hover:underline" @click="downloadTemplate">
              <i class="fas fa-download mr-1"></i>下载模板
            </button>
          </div>
        </div>
        <div class="flex justify-end gap-3 mt-6">
          <button type="button" class="btn-outline" @click="showImportModal = false">取消</button>
          <button class="btn-black" :disabled="!importFile" @click="importTeams">
            <i class="fas fa-upload mr-1"></i>导入
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, inject } from 'vue'
import { teamAPI, eduAPI } from '@/api'
import { dashboardAPI } from '@/api'
import * as XLSX from 'xlsx'

const showToast = inject('showToast', () => {})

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

const loading = ref(false)
const saving = ref(false)
const teamOverview = ref([])
const studentOverview = ref([])
const classes = ref([])
const selectedClassId = ref(null)
const activeTab = ref('team')
const pageSize = ref(10)
const currentPage = ref(1)
const selectedStudentIds = ref([])
const showBatchAddDialog = ref(false)
const showStudentEditDialog = ref(false)
const batchTeamId = ref(null)
const batchRole = ref('MEMBER')
const batchSaving = ref(false)
const editTargetStudent = ref(null)
const editTeamId = ref(null)
const editRole = ref('MEMBER')
const studentKeyword = ref('')
const showAddStudentDialog = ref(false)
const creatingStudent = ref(false)
const showImportModal = ref(false)
const importFile = ref(null)
const newStudentForm = ref({
  class_id: null,
  username: '',
  real_name: '',
  phone: '',
  email: '',
  password: ''
})

const showDialog = ref(false)
const isEdit = ref(false)
const formData = ref({
  class_id: null,
  name: '',
  description: '',
  leader_id: null
})

const showMemberDialog = ref(false)
const currentTeam = ref(null)
const members = ref([])
const availableMembers = ref([])
const addMemberKeyword = ref('')
const selectedAddMemberId = ref(null)

const availableStudents = computed(() => {
  return []
})

const displayedTeamOverview = computed(() => {
  return teamOverview.value.filter(t => !!(t && t.leader_name))
})

const uniqueMembers = computed(() => {
  const list = []
  const indexByKey = new Map()
  members.value.forEach(member => {
    if (!member) return
    const key = member.student_id ? `s:${member.student_id}` : `id:${member.id}`
    if (!indexByKey.has(key)) {
      indexByKey.set(key, list.length)
      list.push(member)
      return
    }
    const idx = indexByKey.get(key)
    const prev = list[idx]
    const prevRole = String(prev?.role || '').toUpperCase()
    const nextRole = String(member.role || '').toUpperCase()
    if (prevRole !== 'LEADER' && nextRole === 'LEADER') {
      list[idx] = member
    }
  })
  return list
})

const teamOptions = computed(() => {
  return teamOverview.value.map(t => ({ id: t.id, name: t.name, class_id: t.class_id }))
})

const selectableStudentIds = computed(() => {
  return filteredStudentOverview.value.filter(s => isStudentSelectable(s)).map(s => s.student_id)
})

const allStudentsSelected = computed(() => {
  if (selectableStudentIds.value.length === 0) return false
  return selectableStudentIds.value.every(id => selectedStudentIds.value.includes(id))
})

const filteredStudentOverview = computed(() => {
  const keyword = studentKeyword.value.trim().toLowerCase()
  if (!keyword) return studentOverview.value
  return studentOverview.value.filter(student => {
    const fields = [
      student.student_username,
      student.student_name,
      student.team_name,
      student.class_name
    ]
    return fields.some(value => String(value || '').toLowerCase().includes(keyword))
  })
})

const filteredAvailableMembers = computed(() => {
  const keyword = addMemberKeyword.value.trim().toLowerCase()
  if (!keyword) return availableMembers.value
  return availableMembers.value.filter(student => {
    const fields = [student.username, student.real_name]
    return fields.some(value => String(value || '').toLowerCase().includes(keyword))
  })
})

const addableMembers = computed(() => {
  return filteredAvailableMembers.value.filter(student => !student.is_in_team)
})

const selectedAddMemberUsername = computed(() => {
  const target = availableMembers.value.find(student => student.id === selectedAddMemberId.value)
  return target?.username || ''
})

const totalItems = computed(() => {
  return activeTab.value === 'team' ? displayedTeamOverview.value.length : filteredStudentOverview.value.length
})

const totalPages = computed(() => {
  return Math.max(1, Math.ceil(totalItems.value / pageSize.value))
})

const pagedTeamOverview = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  return displayedTeamOverview.value.slice(start, start + pageSize.value)
})

const pagedStudentOverview = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  return filteredStudentOverview.value.slice(start, start + pageSize.value)
})

onMounted(async () => {
  await loadClasses()
  await loadAll()
})

async function loadClasses() {
  try {
    const res = await dashboardAPI.getTeacherClasses()
    classes.value = Array.isArray(res) ? res : (res?.items || res?.data || [])
  } catch (e) {
    console.error('加载班级失败', e)
  }
}

async function loadAll() {
  loading.value = true
  try {
    const params = selectedClassId.value ? { class_id: selectedClassId.value } : {}
    const [teamRes, studentRes] = await Promise.all([
      teamAPI.getOverview(params),
      teamAPI.getStudents(params)
    ])
    teamOverview.value = Array.isArray(teamRes) ? teamRes : (teamRes?.items || teamRes?.data || [])
    studentOverview.value = Array.isArray(studentRes) ? studentRes : (studentRes?.items || studentRes?.data || [])
    selectedStudentIds.value = []
    if (currentPage.value > totalPages.value) currentPage.value = 1
  } catch (e) {
    console.error('加载数据失败', e)
  } finally {
    loading.value = false
  }
}

watch(selectedClassId, () => {
  currentPage.value = 1
  loadAll()
})

watch([activeTab, pageSize], () => {
  currentPage.value = 1
  if (activeTab.value !== 'student') {
    selectedStudentIds.value = []
  }
})

watch(studentKeyword, () => {
  currentPage.value = 1
})

watch(addMemberKeyword, () => {
  if (!addMemberKeyword.value) return
  const keyword = addMemberKeyword.value.trim().toLowerCase()
  const exact = addableMembers.value.find(student => {
    const name = String(student.real_name || '').toLowerCase()
    const username = String(student.username || '').toLowerCase()
    return name === keyword || username === keyword
  })
  if (exact) {
    selectedAddMemberId.value = exact.id
  }
})

function changePage(page) {
  if (page < 1 || page > totalPages.value) return
  currentPage.value = page
}

function isStudentSelectable(student) {
  return !!(student && typeof student.student_id === 'number' && student.student_id > 0)
}

function toggleSelectStudent(student, checked) {
  if (!isStudentSelectable(student)) return
  if (checked) {
    if (!selectedStudentIds.value.includes(student.student_id)) {
      selectedStudentIds.value = [...selectedStudentIds.value, student.student_id]
    }
  } else {
    selectedStudentIds.value = selectedStudentIds.value.filter(id => id !== student.student_id)
  }
}

function toggleSelectAllStudents(checked) {
  if (checked) {
    selectedStudentIds.value = [...selectableStudentIds.value]
  } else {
    selectedStudentIds.value = []
  }
}

function openAddDialog() {
  isEdit.value = false
  formData.value = {
    class_id: selectedClassId.value || (classes.value[0]?.id || null),
    name: '',
    description: '',
    leader_id: null
  }
  showDialog.value = true
}

function openEditDialog(team) {
  isEdit.value = true
  formData.value = {
    id: team.id,
    class_id: team.class_id,
    name: team.name,
    description: team.description,
    leader_id: team.leader_id
  }
  showDialog.value = true
}

function closeDialog() {
  showDialog.value = false
}

async function saveTeam() {
  if (!formData.value.class_id || !formData.value.name) {
    showToast('请填写必填项', 'warning')
    return
  }
  saving.value = true
  try {
    if (isEdit.value) {
      await teamAPI.update(formData.value.id, formData.value)
    } else {
      await teamAPI.create(formData.value)
    }
    closeDialog()
    await loadAll()
  } catch (e) {
    showToast(e.response?.data?.detail || '操作失败', 'error')
  } finally {
    saving.value = false
  }
}

async function deleteTeam(team) {
  const ok = await uiConfirm(`确定要删除团队"${team.name}"吗？`, { title: '删除团队' })
  if (!ok) return
  try {
    await teamAPI.delete(team.id)
    await loadAll()
  } catch (e) {
    showToast(e.response?.data?.detail || '删除失败', 'error')
  }
}

async function openMemberDialog(team) {
  currentTeam.value = team
  showMemberDialog.value = true
  await loadMembers()
  await loadAvailableMembers()
}

function closeMemberDialog() {
  showMemberDialog.value = false
  currentTeam.value = null
  members.value = []
  availableMembers.value = []
  addMemberKeyword.value = ''
  selectedAddMemberId.value = null
}

async function loadMembers() {
  if (!currentTeam.value) return
  try {
    const res = await teamAPI.getMembers(currentTeam.value.id)
    members.value = Array.isArray(res) ? res : (res?.items || res?.data || [])
  } catch (e) {
    console.error('加载成员失败', e)
  }
}

async function loadAvailableMembers() {
  if (!currentTeam.value) return
  try {
    const res = await teamAPI.getClassStudents(currentTeam.value.class_id)
    availableMembers.value = Array.isArray(res) ? res : (res?.items || res?.data || [])
  } catch (e) {
    console.error('加载学生列表失败', e)
  }
}

async function addMember(student) {
  try {
    await teamAPI.addMember(currentTeam.value.id, {
      student_id: student.id,
      role: 'MEMBER'
    })
    await loadMembers()
    await loadAvailableMembers()
    selectedAddMemberId.value = null
  } catch (e) {
    showToast(e.response?.data?.detail || '添加失败', 'error')
  }
}

async function addSelectedMember() {
  if (!selectedAddMemberId.value) return
  const target = availableMembers.value.find(s => s.id === selectedAddMemberId.value)
  if (!target || target.is_in_team) return
  await addMember(target)
}

async function removeMember(member) {
  const ok = await uiConfirm('确定要移除该成员吗？', { title: '移除成员' })
  if (!ok) return
  try {
    await teamAPI.removeMember(currentTeam.value.id, member.student_id)
    await loadMembers()
  } catch (e) {
    showToast(e.response?.data?.detail || '移除失败', 'error')
  }
}

function openBatchAddDialog() {
  batchTeamId.value = teamOptions.value[0]?.id || null
  batchRole.value = 'MEMBER'
  showBatchAddDialog.value = true
}

function closeBatchAddDialog() {
  showBatchAddDialog.value = false
}

function openAddStudentDialog(classId) {
  newStudentForm.value = {
    class_id: classId || selectedClassId.value || classes.value[0]?.id || null,
    username: '',
    real_name: '',
    phone: '',
    email: '',
    password: ''
  }
  showAddStudentDialog.value = true
}

function closeAddStudentDialog() {
  showAddStudentDialog.value = false
}

async function saveNewStudent() {
  if (!newStudentForm.value.class_id || !newStudentForm.value.username || !newStudentForm.value.real_name) {
    showToast('请填写班级、学号和姓名', 'warning')
    return
  }
  creatingStudent.value = true
  try {
    const payload = {
      username: newStudentForm.value.username,
      real_name: newStudentForm.value.real_name,
      phone: newStudentForm.value.phone || undefined,
      email: newStudentForm.value.email || undefined
    }
    if (newStudentForm.value.password) payload.password = newStudentForm.value.password
    await eduAPI.addClassStudent(newStudentForm.value.class_id, payload)
    closeAddStudentDialog()
    await loadAll()
    if (showMemberDialog.value) {
      await loadAvailableMembers()
    }
  } catch (e) {
    showToast(e.response?.data?.detail || '新增失败', 'error')
  } finally {
    creatingStudent.value = false
  }
}

async function confirmBatchAdd() {
  if (!batchTeamId.value) {
    showToast('请选择目标团队', 'warning')
    return
  }
  const selectedStudents = studentOverview.value.filter(s => selectedStudentIds.value.includes(s.student_id))
  const validStudents = selectedStudents.filter(s => isStudentSelectable(s))
  if (validStudents.length === 0) {
    showToast('没有可添加的学生', 'warning')
    return
  }
  batchSaving.value = true
  try {
    for (const student of validStudents) {
      if (student.team_id === batchTeamId.value) continue
      await teamAPI.addMember(batchTeamId.value, {
        student_id: student.student_id,
        role: batchRole.value
      })
    }
    closeBatchAddDialog()
    await loadAll()
  } catch (e) {
    showToast(e.response?.data?.detail || '批量新增失败', 'error')
  } finally {
    batchSaving.value = false
  }
}

async function batchRemoveStudents() {
  const selectedStudents = studentOverview.value.filter(s => selectedStudentIds.value.includes(s.student_id))
  const removable = selectedStudents.filter(s => isStudentSelectable(s) && s.team_id)
  if (removable.length === 0) {
    showToast('没有可删除的学生', 'warning')
    return
  }
  const ok = await uiConfirm(`确定要移除 ${removable.length} 名学生吗？`, { title: '批量移除' })
  if (!ok) return
  batchSaving.value = true
  try {
    for (const student of removable) {
      await teamAPI.removeMember(student.team_id, student.student_id)
    }
    selectedStudentIds.value = []
    await loadAll()
  } catch (e) {
    showToast(e.response?.data?.detail || '批量删除失败', 'error')
  } finally {
    batchSaving.value = false
  }
}

function openStudentEditDialog(student) {
  if (!isStudentSelectable(student)) {
    showToast('该学生无法编辑', 'warning')
    return
  }
  editTargetStudent.value = student
  editTeamId.value = student.team_id || null
  editRole.value = student.team_role || 'MEMBER'
  showStudentEditDialog.value = true
}

function closeStudentEditDialog() {
  showStudentEditDialog.value = false
  editTargetStudent.value = null
}

async function saveStudentEdit() {
  const student = editTargetStudent.value
  if (!student || !isStudentSelectable(student)) return
  if (!editTeamId.value) {
    showToast('请选择目标团队', 'warning')
    return
  }
  batchSaving.value = true
  try {
    if (student.team_id && student.team_id !== editTeamId.value) {
      await teamAPI.removeMember(student.team_id, student.student_id)
    }
    await teamAPI.addMember(editTeamId.value, {
      student_id: student.student_id,
      role: editRole.value
    })
    closeStudentEditDialog()
    await loadAll()
  } catch (e) {
    showToast(e.response?.data?.detail || '修改失败', 'error')
  } finally {
    batchSaving.value = false
  }
}

async function removeStudentFromTeam(student) {
  if (!isStudentSelectable(student) || !student.team_id) {
    showToast('该学生暂无队伍', 'warning')
    return
  }
  const ok = await uiConfirm('确定要移除该学生吗？', { title: '移除学生' })
  if (!ok) return
  batchSaving.value = true
  try {
    await teamAPI.removeMember(student.team_id, student.student_id)
    await loadAll()
  } catch (e) {
    showToast(e.response?.data?.detail || '删除失败', 'error')
  } finally {
    batchSaving.value = false
  }
}

function formatDate(value) {
  if (!value) return '-'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString()
}

function handleImportFile(event) {
  const file = event.target.files[0]
  if (file) {
    importFile.value = file
  }
}

function downloadTemplate() {
  const headers = ['团队名称', '班级名称', '成员1姓名', '成员1学号', '成员2姓名', '成员2学号', '团队长姓名', '团队长学号']
  const sampleData = [
    ['AI智能系统', '24级计科1班', '张三', '2024001', '李四', '2024002', '张三', '2024001'],
    ['智能分析平台', '24级计科1班', '王五', '2024003', '赵六', '2024004', '', '']
  ]
  const wsData = [headers, ...sampleData]
  const ws = XLSX.utils.aoa_to_sheet(wsData)
  const wb = XLSX.utils.book_new()
  XLSX.utils.book_append_sheet(wb, ws, '团队导入模板')
  XLSX.writeFile(wb, '团队导入模板.xlsx')
}

async function importTeams() {
  if (!importFile.value) return
  try {
    await teamAPI.importTeams(importFile.value)
    showToast('批量导入成功', 'success')
    showImportModal.value = false
    importFile.value = null
    await loadAll()
  } catch (error) {
    console.error('批量导入失败:', error)
    showToast(error.response?.data?.detail || '批量导入失败', 'error')
  }
}
</script>
