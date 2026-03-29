<template>
  <div class="home-page">
    <!-- 用户欢迎 & 核心指标统计 -->
    <div class="user-status-bar">
      <div class="flex items-center space-x-4 pr-12 border-r border-gray-100">
        <div class="w-12 h-12 rounded-full bg-blue-50 flex items-center justify-center border border-blue-100">
          <i class="fas fa-user-graduate text-blue-600"></i>
        </div>
        <div>
          <h2 class="text-lg font-bold">{{ currentUser.real_name }}</h2>
          <p class="text-xs text-gray-400">{{ currentCourse }} | {{ currentSemester }}</p>
        </div>
      </div>

      <template v-if="currentRole === 'student'">
        <div class="stat-item">
          <button type="button" class="stat-value stat-action" @click="goToStudents">{{ stats.total_students }}</button>
          <span class="stat-label">班级人数</span>
        </div>
        <div class="stat-item">
          <button type="button" class="stat-value stat-action" @click="goToHomework">{{ stats.pending_homework }}</button>
          <span class="stat-label">待完成作业</span>
        </div>
        <div class="stat-item">
          <button type="button" class="stat-value stat-action" @click="goToDefense">{{ stats.pending_defense }}</button>
          <span class="stat-label">待答辩项目</span>
        </div>
        <div class="stat-item">
          <button type="button" class="stat-value stat-action" @click="goToLastStat">{{ stats.current_score }}</button>
          <span class="stat-label">当前平时分</span>
        </div>
      </template>
      <template v-if="isStaff">
        <div class="stat-item">
          <button type="button" class="stat-value stat-action" @click="goToStudents">{{ stats.total_students }}</button>
          <span class="stat-label">班级人数</span>
        </div>
        <div class="stat-item">
          <button type="button" class="stat-value stat-action" @click="goToLastStat">{{ stats.pending_audit_resources }}</button>
          <span class="stat-label">待审核作品</span>
        </div>
        <div class="stat-item">
          <button type="button" class="stat-value stat-action" @click="goToDefense">{{ stats.pending_defense }}</button>
          <span class="stat-label">待答辩项目</span>
        </div>
        <div class="stat-item">
          <button type="button" class="stat-value stat-action" @click="goToScores">{{ stats.current_score }}</button>
          <span class="stat-label">班级平均分</span>
        </div>
      </template>

      <div class="flex-1 flex flex-col items-end">
        <div class="text-xs mb-2">
          <span class="text-gray-400 font-medium">数据来源</span>
          <span class="ml-2 font-bold">超星 + 答辩系统</span>
        </div>
        <div class="flex space-x-2">
          <button v-if="isStaff" class="btn-black" @click="syncData" :disabled="syncing">
            <i class="fas fa-sync-alt mr-2" :class="{ 'animate-spin': syncing }"></i>
            {{ syncing ? '同步中...' : '同步超星数据' }}
          </button>
          <button class="btn-outline" type="button" @click="openClassSwitcher">切换班级</button>
          <button class="btn-outline" @click="$router.push('/defense')">进入答辩</button>
        </div>
      </div>
    </div>



    <div class="grid grid-cols-12 gap-6 mt-6">
      <!-- 第一排：快捷访问 & 待处理事项 -->
      <div class="col-span-4">
        <div class="ui-card h-full">
          <h3 class="text-sm font-bold mb-6">快捷访问</h3>
          <div class="grid grid-cols-2 gap-4">
            <div class="shortcut-item" @click="goToResources">
              <p class="shortcut-title">课程资料</p>
              <p class="shortcut-name">超星大纲</p>
              <p class="shortcut-desc">浏览课程大纲与材料目录，跳转至超星查看详情。</p>
            </div>
            <div class="shortcut-item" @click="goToResources">
              <p class="shortcut-title">资源与作品</p>
              <p class="shortcut-name">上传作品</p>
              <p class="shortcut-desc">提交项目文档与附件，教师审核后公开下载。</p>
            </div>
            <div class="shortcut-item" @click="goToForum">
              <p class="shortcut-title">课程论坛</p>
              <p class="shortcut-name">发帖讨论</p>
              <p class="shortcut-desc">图文与附件发帖、评论、点赞，支持标签分类。</p>
            </div>
            <div class="shortcut-item" @click="goToScores">
              <p class="shortcut-title">成绩</p>
              <p class="shortcut-name">成绩查询</p>
              <p class="shortcut-desc">查看平时成绩、答辩成绩与自动计算后的总评。</p>
            </div>
          </div>
        </div>
      </div>

      <div class="col-span-4">
        <div class="ui-card h-full">
          <h3 class="text-sm font-bold mb-6">
            待处理事项
            <span v-if="pendingCount > 0" class="ml-2 px-2 py-0.5 bg-red-100 text-red-600 text-xs rounded-full">{{ pendingCount }}</span>
          </h3>
          <div class="space-y-3">
            <template v-if="pendingItems.length > 0">
              <div
                v-for="(item, index) in pendingItems"
                :key="index"
                class="p-3 flex items-start justify-between rounded border border-gray-100 bg-gray-50"
              >
                <div>
                  <p class="text-xs font-semibold text-gray-700">{{ item.title }}</p>
                  <p class="text-[10px] text-gray-400 mt-1">{{ item.source }}</p>
                </div>
                <span
                  class="text-[10px] font-medium cursor-pointer"
                  :class="item.actionType === 'complete' ? 'text-blue-600 hover:underline' : 'text-gray-500 hover:underline'"
                  @click="handlePendingAction(item)"
                >
                  {{ item.actionText }}
                </span>
              </div>
            </template>
            <div v-else class="text-center py-4 text-gray-400 text-sm">
              <i class="fas fa-check-circle text-green-500 text-2xl mb-2"></i>
              <p>暂无待处理事项</p>
            </div>
          </div>
        </div>
      </div>

      <!-- 学习活跃走势图表 -->
      <div class="col-span-4">
        <div class="ui-card h-full">
          <div class="flex justify-between items-center mb-6">
            <h3 class="text-sm font-bold">学习活跃走势</h3>
            <span class="text-[10px] text-gray-300">* 近期7天数据</span>
          </div>
          <div ref="chartRef" style="height: 150px;"></div>
          <div class="mt-4 flex justify-between items-center">
            <button type="button" class="text-[11px] text-gray-500 hover:underline" @click="goToLearningDetails">查看签到、作业、视频观看等明细</button>
            <button type="button" class="text-[11px] text-blue-600 font-medium hover:underline" @click="goToLearningDetails">进入数据页</button>
          </div>
        </div>
      </div>

      <!-- 第二排：成绩构成 & 课程工具 & 我的作品 -->
      <div class="col-span-4">
        <div class="ui-card h-full">
          <h3 class="text-sm font-bold mb-6">
            成绩构成
            <span v-if="isStaff" class="text-[10px] text-gray-400 ml-2">(点击可调整)</span>
            <span v-if="currentRole === 'student'" class="text-[10px] text-gray-400 ml-2">(仅供参考)</span>
          </h3>
          <div class="space-y-4">
            <div class="p-4 bg-gray-50 rounded flex items-center space-x-3">
              <i class="fas fa-percent text-gray-400 text-lg"></i>
              <div>
                <p class="text-xs font-bold text-gray-600">考核占比配置</p>
                <p class="text-[10px] text-gray-400">签到 / 作业 / 答辩等模块自动计算总评。</p>
              </div>
            </div>
            <div class="grid grid-cols-2 gap-4">
              <div class="p-3 border border-gray-100 rounded text-center">
                <p class="text-[10px] text-gray-400 mb-2">作业完成度</p>
                <p class="text-lg font-bold text-gray-700">{{ taskCompletion }}%</p>
              </div>
              <div class="p-3 border border-gray-100 rounded text-center">
                <p class="text-[10px] text-gray-400 mb-2">答辩准备度</p>
                <p class="text-lg font-bold text-gray-700">{{ defensePrep }}%</p>
              </div>
            </div>
            <div class="p-3 border border-gray-100 rounded">
              <div class="flex items-center justify-between">
                <p class="text-[11px] font-semibold text-gray-700">当前占比</p>
                <p class="text-[10px] text-gray-400" v-if="currentRole === 'teacher'">点击可调整</p>
              </div>
              <div class="mt-3 grid grid-cols-3 gap-2 text-center">
                <div class="p-2 bg-gray-50 rounded cursor-pointer hover:bg-blue-50" @click="showScoreRuleModal = true">
                  <p class="text-[10px] text-gray-400">签到</p>
                  <p class="text-xs font-bold text-gray-700">{{ scoreRule.weight_checkin }}%</p>
                </div>
                <div class="p-2 bg-gray-50 rounded cursor-pointer hover:bg-blue-50" @click="showScoreRuleModal = true">
                  <p class="text-[10px] text-gray-400">作业</p>
                  <p class="text-xs font-bold text-gray-700">{{ scoreRule.weight_cx_task }}%</p>
                </div>
                <div class="p-2 bg-gray-50 rounded cursor-pointer hover:bg-blue-50" @click="showScoreRuleModal = true">
                  <p class="text-[10px] text-gray-400">答辩</p>
                  <p class="text-xs font-bold text-gray-700">{{ scoreRule.weight_defense }}%</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div class="col-span-4" v-if="isStaff">
        <div class="ui-card h-full">
          <h3 class="text-sm font-bold mb-6">课程工具</h3>
          <div class="space-y-2">
            <div class="p-3 flex items-center justify-between hover:bg-gray-50 rounded cursor-pointer" @click="syncData">
              <div class="flex items-center space-x-3">
                <i class="fas fa-sync text-gray-400"></i>
                <span class="text-xs font-medium">同步超星数据</span>
              </div>
              <i class="fas fa-chevron-right text-[10px] text-gray-300"></i>
            </div>
            <div class="p-3 flex items-center justify-between hover:bg-gray-50 rounded cursor-pointer" @click="showAnnounceModal = true">
              <div class="flex items-center space-x-3">
                <i class="fas fa-bullhorn text-gray-400"></i>
                <span class="text-xs font-medium">发布课程公告</span>
              </div>
              <i class="fas fa-chevron-right text-[10px] text-gray-300"></i>
            </div>
            <div class="p-3 flex items-center justify-between hover:bg-gray-50 rounded cursor-pointer" @click="showScoreRuleModal = true" v-if="currentRole !== 'student'">
              <div class="flex items-center space-x-3">
                <i class="fas fa-sliders text-gray-400"></i>
                <span class="text-xs font-medium">设置成绩比例</span>
              </div>
              <i class="fas fa-chevron-right text-[10px] text-gray-300"></i>
            </div>
            <div class="p-3 flex items-center justify-between hover:bg-gray-50 rounded cursor-pointer" @click="$router.push('/audit')" v-if="currentRole !== 'student'">
              <div class="flex items-center space-x-3">
                <i class="fas fa-clipboard-check text-gray-400"></i>
                <span class="text-xs font-medium">审核中心</span>
              </div>
              <span v-if="pendingCount > 0" class="px-2 py-0.5 bg-red-100 text-red-600 text-[10px] rounded-full">{{ pendingCount }}</span>
            </div>
          </div>
        </div>
      </div>

      <div class="col-span-4 h-full">
        <div class="ui-card h-full">
          <h3 class="text-sm font-bold mb-4">
            <i class="fas fa-history text-green-500 mr-2"></i>最近动态
          </h3>
          <div class="timeline">
            <div
              v-for="(item, index) in timelineItems"
              :key="index"
              class="timeline-item"
            >
              <div class="timeline-dot" :class="item.type"></div>
              <div class="timeline-content">
                <p class="text-xs font-medium">{{ item.title }}</p>
                <p class="text-[10px] text-gray-400">{{ item.time }}</p>
              </div>
            </div>
          </div>
        </div>
      </div>

    </div>

    <!-- 跑马灯公告栏 -->
    <div class="mt-6 ui-card bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-100">
      <div class="flex items-center">
        <div class="flex items-center space-x-2 mr-4">
          <i class="fas fa-bullhorn text-blue-600"></i>
          <span class="text-sm font-bold text-blue-800">通知公告</span>
        </div>
        <div class="flex-1 overflow-hidden">
          <div class="marquee-container">
            <div class="marquee-content" :style="{ animation: announcements.length > 1 ? 'marquee 20s linear infinite' : '' }">
              <span
                v-for="(announcement, index) in announcements"
                :key="index"
                class="mx-8 text-sm text-gray-600"
              >
                <i class="fas fa-volume-up text-blue-400 mr-2"></i>
                <span class="cursor-pointer hover:text-blue-700">{{ announcement.title }}</span>
                <span class="ml-2 text-xs text-gray-400">{{ announcement.date }}</span>
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <teleport to="body">
    <div v-if="showCourseModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" @click.self="closeCourseDetail">
      <div class="bg-white rounded-lg p-6 w-[520px]">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-lg font-bold">课程详情</h3>
          <button type="button" class="text-gray-400 hover:text-gray-600" @click="closeCourseDetail">
            <i class="fas fa-times"></i>
          </button>
        </div>
        <div v-if="selectedCourse" class="space-y-3">
          <div class="flex items-center justify-between">
            <span class="text-xs text-gray-400">课程名称</span>
            <span class="text-sm font-semibold text-gray-800">{{ selectedCourse.title }}</span>
          </div>
          <div class="flex items-center justify-between">
            <span class="text-xs text-gray-400">授课教师</span>
            <span class="text-sm text-gray-700">{{ selectedCourse.teacher }}</span>
          </div>
          <div class="flex items-center justify-between">
            <span class="text-xs text-gray-400">上课地点</span>
            <span class="text-sm text-gray-700">{{ selectedCourse.location }}</span>
          </div>
          <div class="flex items-center justify-between">
            <span class="text-xs text-gray-400">上课时间</span>
            <span class="text-sm text-gray-700">{{ selectedCourse.slotLabel }} {{ selectedCourse.slotTime }}</span>
          </div>
          <div class="flex items-center justify-between">
            <span class="text-xs text-gray-400">上课日期</span>
            <span class="text-sm text-gray-700">{{ selectedCourse.dayLabel }} {{ selectedCourse.dayDate }}</span>
          </div>
        </div>
        <div class="mt-6 flex justify-end">
          <button type="button" class="btn-black" @click="closeCourseDetail">关闭</button>
        </div>
      </div>
    </div>

    <div v-if="showClassSwitchModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" @click.self="closeClassSwitcher">
      <div class="bg-white rounded-lg p-6 w-[520px]">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-lg font-bold">切换班级</h3>
          <button type="button" class="text-gray-400 hover:text-gray-600" @click="closeClassSwitcher">
            <i class="fas fa-times"></i>
          </button>
        </div>
        <div class="space-y-2">
          <label class="block text-xs text-gray-500">选择班级</label>
          <select v-model.number="selectedClassId" class="w-full px-3 py-2 border rounded text-sm">
            <option :value="0" disabled>{{ availableClasses.length ? '请选择班级' : '暂无可用班级' }}</option>
            <option v-for="c in availableClasses" :key="c.id" :value="c.id">
              {{ c.course_name }} - {{ c.class_name }}（{{ c.semester_name }}）
            </option>
          </select>
        </div>
        <div class="flex justify-end space-x-2 mt-6">
          <button type="button" class="btn-outline" @click="closeClassSwitcher">取消</button>
          <button type="button" class="btn-black" @click="confirmClassSwitch" :disabled="!selectedClassId">确定</button>
        </div>
      </div>
    </div>

    <!-- 成绩比例设置弹窗 -->
    <div v-if="showScoreRuleModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" @click.self="showScoreRuleModal = false">
      <div class="bg-white rounded-lg p-6 w-[500px]">
        <h3 class="text-lg font-bold mb-4">设置成绩比例</h3>
        <div class="space-y-4">
          <div>
            <div class="flex justify-between mb-1">
              <label class="text-sm">签到占比</label>
              <span class="text-sm font-bold">{{ scoreRuleForm.weight_checkin }}%</span>
            </div>
            <input v-model.number="scoreRuleForm.weight_checkin" type="range" min="0" max="100" class="w-full">
          </div>
          <div>
            <div class="flex justify-between mb-1">
              <label class="text-sm">作业占比</label>
              <span class="text-sm font-bold">{{ scoreRuleForm.weight_cx_task }}%</span>
            </div>
            <input v-model.number="scoreRuleForm.weight_cx_task" type="range" min="0" max="100" class="w-full">
          </div>
          <div>
            <div class="flex justify-between mb-1">
              <label class="text-sm">答辩占比</label>
              <span class="text-sm font-bold">{{ scoreRuleForm.weight_defense }}%</span>
            </div>
            <input v-model.number="scoreRuleForm.weight_defense" type="range" min="0" max="100" class="w-full">
          </div>
          <div class="p-3 bg-gray-50 rounded text-center">
            <span class="text-sm text-gray-500">总占比：</span>
            <span class="text-lg font-bold" :class="totalPercent === 100 ? 'text-green-600' : 'text-red-600'">{{ totalPercent }}%</span>
          </div>
        </div>
        <div class="flex justify-end space-x-2 mt-6">
          <button class="btn-outline" @click="showScoreRuleModal = false">取消</button>
          <button class="btn-black" @click="saveScoreRule" :disabled="totalPercent !== 100">保存配置</button>
        </div>
      </div>
    </div>

    <!-- 发布公告弹窗 -->
    <div v-if="showAnnounceModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" @click.self="showAnnounceModal = false">
      <div class="bg-white rounded-lg p-6 w-[500px]">
        <h3 class="text-lg font-bold mb-4">发布课程公告</h3>
        <div class="mb-4">
          <label class="block text-sm font-medium mb-2">公告标题</label>
          <input v-model="announceForm.title" type="text" class="w-full px-3 py-2 border rounded" placeholder="请输入公告标题">
        </div>
        <div class="mb-4">
          <label class="block text-sm font-medium mb-2">公告内容</label>
          <textarea v-model="announceForm.content" class="w-full px-3 py-2 border rounded" rows="4" placeholder="请输入公告内容"></textarea>
        </div>
        <div class="flex justify-end space-x-2">
          <button class="btn-outline" @click="showAnnounceModal = false">取消</button>
          <button class="btn-black" @click="publishAnnounce">发布</button>
        </div>
      </div>
    </div>
    </teleport>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, inject, watch } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import { dashboardAPI, eduAPI, scoreAPI, resourceAPI } from '@/api'
import { useUserStore } from '@/stores/user'
import { useSocket, SocketEvents } from '@/utils/socket'

const { connect, joinClass, on, off, emitLocal } = useSocket()

const router = useRouter()
const userStore = useUserStore()
const currentRole = inject('currentRole')
const currentClassId = inject('currentClassId')
const availableClasses = inject('availableClasses')
const showToast = inject('showToast')

const roleLower = computed(() => String(currentRole.value || '').toLowerCase())
const isStaff = computed(() => ['teacher', 'admin'].includes(roleLower.value))

const chartRef = ref(null)
let chartInstance = null

const syncing = ref(false)
const showCourseModal = ref(false)
const selectedCourse = ref(null)
const showScoreRuleModal = ref(false)
const showAnnounceModal = ref(false)
const showClassSwitchModal = ref(false)
const selectedClassId = ref(0)

const currentUser = computed(() => userStore.userInfo || { username: '', real_name: '' })

const currentCourse = ref('人工智能导论 A')
const currentSemester = ref('2026 春季学期')

// 统计数据
const stats = ref({
  total_students: 60,
  pending_homework: 2,
  pending_defense: 1,
  current_score: 86,
  pending_audit_resources: 3,
  pending_audit_posts: 2,
  weekly_forum_posts: 5
})

// 学习走势数据
const trendData = ref({
  dates: [],
  values: []
})

// 成绩规则
const scoreRule = ref({
  weight_checkin: 20,
  weight_cx_task: 30,
  weight_defense: 50
})

const scoreRuleForm = ref({ ...scoreRule.value })

// 待处理事项
const pendingItems = computed(() => {
  const items = []
  if (stats.value.pending_homework > 0) {
    items.push({
      title: `完成第 ${stats.value.pending_homework} 周测验`,
      source: '来源：超星测验数据',
      actionText: '去完成',
      actionType: 'complete',
      action: () => window.open('https://chaoxing.com', '_blank')
    })
  }
  if (stats.value.pending_defense > 0) {
    items.push({
      title: '上传项目中期报告',
      source: '模块：资源与作品（待教师审核）',
      actionText: '去上传',
      actionType: 'upload',
      action: () => router.push('/resources')
    })
  }
  if (currentRole.value !== 'student' && stats.value.pending_audit_resources > 0) {
    items.push({
      title: `${stats.value.pending_audit_resources} 个作品待审核`,
      source: '模块：资源与作品',
      actionText: '去审核',
      actionType: 'audit',
      action: () => router.push('/audit')
    })
  }
  if (currentRole.value !== 'student' && stats.value.pending_audit_posts > 0) {
    items.push({
      title: `${stats.value.pending_audit_posts} 个帖子待审核`,
      source: '模块：课程论坛',
      actionText: '去审核',
      actionType: 'audit',
      action: () => router.push('/forum')
    })
  }
  return items
})

const pendingCount = computed(() => pendingItems.value.length)

// 成绩相关
const taskCompletion = ref(70)
const defensePrep = ref(40)

const termLabel = ref('2025-2026学年第二学期')
const weekIndex = ref(1)
const weekStartDate = ref(new Date(2026, 2, 9))

const currentWeekLabel = computed(() => {
  const suffix = weekIndex.value === 1 ? '（本周）' : ''
  return `第${weekIndex.value}周${suffix}`
})

const currentMonthLabel = computed(() => {
  return `${weekStartDate.value.getMonth() + 1}月`
})

const weekDays = computed(() => {
  const labels = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
  return labels.map((label, index) => {
    const date = new Date(weekStartDate.value)
    date.setDate(weekStartDate.value.getDate() + index)
    const month = `${date.getMonth() + 1}`.padStart(2, '0')
    const day = `${date.getDate()}`.padStart(2, '0')
    return {
      label,
      date: `${month}月${day}日`
    }
  })
})

const timeSlots = ref([
  { label: '上午一', time: '08:30-10:50' },
  { label: '上午二', time: '11:00-12:20' },
  { label: '下午', time: '14:30-17:20' },
  { label: '晚上', time: '19:30-21:30' }
])

// 课程颜色映射 (与原型图一致)
const courseColorMap = {
  major: 'course-major',
  tech: 'course-tech',
  politics: 'course-politics',
  common: 'course-common'
}

const weeklyCourses = ref([
  { id: 1, day: 0, slot: 0, title: '数据库原理', location: '仙湖校区教学楼 J502', teacher: '林教授', courseType: 'major' },
  { id: 2, day: 1, slot: 0, title: '数据库原理', location: '仙湖校区教学楼 3', teacher: '林教授', courseType: 'major' },
  { id: 3, day: 1, slot: 1, title: '大学体育', location: '仙湖校区操场', teacher: '王教练', courseType: 'common' },
  { id: 4, day: 2, slot: 0, title: '毛泽东思想', location: '仙湖校区教学楼 404', teacher: '张老师', courseType: 'politics' },
  { id: 5, day: 2, slot: 1, title: '毛泽东思想', location: '仙湖校区教学楼 4', teacher: '张老师', courseType: 'politics' },
  { id: 6, day: 2, slot: 2, title: 'Python 编程', location: '仙湖校区教学楼 J503', teacher: '赵博士', courseType: 'tech' },
  { id: 7, day: 3, slot: 3, title: '匹克球', location: '体育馆', teacher: '李教练', courseType: 'common' },
  { id: 8, day: 4, slot: 3, title: 'Scala 语言', location: '仙湖校区', teacher: '孙教授', courseType: 'tech' }
])

// 为课程添加颜色class
const coloredWeeklyCourses = computed(() => {
  return weeklyCourses.value.map(course => ({
    ...course,
    colorClass: courseColorMap[course.courseType] || courseColorMap.common
  }))
})

const timetableMap = computed(() => {
  const map = {}
  coloredWeeklyCourses.value.forEach((course) => {
    const key = `${course.day}-${course.slot}`
    if (!map[key]) {
      map[key] = []
    }
    map[key].push(course)
  })
  return map
})

function openCourseDetail(course) {
  const dayInfo = weekDays.value[course.day] || { label: '', date: '' }
  const slotInfo = timeSlots.value[course.slot] || { label: '', time: '' }
  selectedCourse.value = {
    ...course,
    dayLabel: dayInfo.label,
    dayDate: dayInfo.date,
    slotLabel: slotInfo.label,
    slotTime: slotInfo.time
  }
  showCourseModal.value = true
}

function closeCourseDetail() {
  showCourseModal.value = false
  selectedCourse.value = null
}

function shiftWeek(offset) {
  const next = new Date(weekStartDate.value)
  next.setDate(next.getDate() + offset * 7)
  weekStartDate.value = next
  weekIndex.value = Math.max(1, weekIndex.value + offset)
}

function prevWeek() {
  shiftWeek(-1)
}

function nextWeek() {
  shiftWeek(1)
}

// 垂直时间轴数据
const timelineItems = ref([])

// 加载最近动态数据
async function loadRecentActivities() {
  try {
    const res = await dashboardAPI.getRecentActivities(currentClassId.value, 10)
    if (res && res.activities) {
      timelineItems.value = res.activities.map(item => ({
        title: item.title,
        time: item.time_ago,
        type: item.type
      }))
    }
  } catch (error) {
    console.error('加载最近动态失败', error)
    timelineItems.value = []
  }
}

// 加载我的作品
async function loadMyProjects() {
  try {
    const role = String(currentRole?.value || '').toLowerCase()
    const params = {
      class_id: currentClassId.value,
      page: 1,
      page_size: 6
    }
    if (role === 'student') {
      params.mine_only = true
    }
    const data = await resourceAPI.getList(params)
    myProjects.value = (data || []).map(item => {
      const status = String(item.audit_status || 'PENDING').toUpperCase()
      return {
        id: item.id,
        title: item.title,
        status: status === 'APPROVED' ? '已通过' : status === 'PENDING' ? '待审核' : '已驳回',
        statusClass: status === 'APPROVED' ? 'bg-green-100 text-green-600' : status === 'PENDING' ? 'bg-yellow-100 text-yellow-600' : 'bg-red-100 text-red-600',
        date: item.created_at ? new Date(item.created_at).toLocaleDateString() : '-'
      }
    })
  } catch (error) {
    console.error('加载我的作品失败', error)
    myProjects.value = []
  }
}

// 公告数据（跑马灯）
const announcements = ref([
  { title: '关于2026年春季学期答辩安排的通知', date: '2026-03-08' },
  { title: '人工智能导论A课程作业提交截止时间延期', date: '2026-03-07' },
  { title: '期末成绩计算规则已更新，请教师及时确认', date: '2026-03-06' }
])

// 我的作品
const myProjects = ref([])

// 公告表单
const announceForm = ref({
  title: '',
  content: ''
})

const totalPercent = computed(() => {
  return (scoreRuleForm.value.weight_checkin + scoreRuleForm.value.weight_cx_task + scoreRuleForm.value.weight_defense)
})

// 方法
async function loadDashboardData() {
  try {
    const [statsRes, trendRes] = await Promise.all([
      dashboardAPI.getStats(currentClassId.value),
      dashboardAPI.getLearningTrend(currentClassId.value)
    ])
    stats.value = statsRes
    trendData.value = trendRes
    updateChart()
  } catch (error) {
    console.error('加载数据失败', error)
  }
}

async function syncData() {
  syncing.value = true
  showToast('正在同步超星数据...', 'info')
  try {
    await new Promise(resolve => setTimeout(resolve, 2000))
    showToast('数据同步完成！', 'success')
    await Promise.all([
      loadDashboardData(),
      loadRecentActivities()
    ])
    // 同步刷新通知组件
    emitLocal(SocketEvents.NOTIFICATION, { type: 'refresh' })
  } catch (error) {
    showToast('同步失败，请重试', 'error')
  } finally {
    syncing.value = false
  }
}

function updateChart() {
  if (!chartRef.value) return

  if (!chartInstance) {
    chartInstance = echarts.init(chartRef.value)
  }

  const option = {
    grid: { left: 30, right: 10, top: 10, bottom: 20 },
    xAxis: {
      type: 'category',
      data: trendData.value.dates || ['周一', '周二', '周三', '周四', '周五', '周六', '周日'],
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { fontSize: 10, color: '#8F959E' }
    },
    yAxis: {
      type: 'value',
      show: false,
      min: 0
    },
    series: [{
      type: 'bar',
      data: trendData.value.values || [25, 35, 40, 38, 50, 45, 55],
      barWidth: '40%',
      itemStyle: {
        color: '#1B63F2',
        borderRadius: [4, 4, 0, 0]
      }
    }]
  }

  chartInstance.setOption(option)
}

function goToResources() {
  router.push('/resources')
}

function goToForum() {
  router.push('/forum')
}

function goToScores() {
  router.push('/scores')
}

function goToStudents() {
  router.push('/students')
}

function goToHomework() {
  router.push('/resources')
}

function goToDefense() {
  router.push('/defense')
}

function goToLastStat() {
  if (currentRole.value === 'student') {
    router.push('/scores')
    return
  }
  router.push('/audit')
}

function goToLearningDetails() {
  router.push({ path: '/scores', query: { tab: 'learning' } })
}

function handlePendingAction(item) {
  if (item.action) {
    item.action()
  }
}

async function saveScoreRule() {
  if (totalPercent.value !== 100) {
    showToast('各项占比总和必须等于100%', 'error')
    return
  }
  try {
    await scoreAPI.updateRule(currentClassId.value, scoreRuleForm.value)
    scoreRule.value = { ...scoreRuleForm.value }
    showScoreRuleModal.value = false
    showToast('成绩比例保存成功', 'success')
  } catch (error) {
    showToast('保存失败', 'error')
  }
}

function publishAnnounce() {
  if (!announceForm.value.title || !announceForm.value.content) {
    showToast('请填写完整的公告内容', 'error')
    return
  }
  showToast('公告发布成功', 'success')
  showAnnounceModal.value = false
  announceForm.value = { title: '', content: '' }
}

async function openClassSwitcher() {
  showClassSwitchModal.value = true
  selectedClassId.value = Number(currentClassId.value || 0)
}

function closeClassSwitcher() {
  showClassSwitchModal.value = false
  selectedClassId.value = 0
}

function confirmClassSwitch() {
  if (!selectedClassId.value) return
  const picked = availableClasses.value.find(c => Number(c.id) === Number(selectedClassId.value))
  if (picked) {
    currentCourse.value = picked.course_name || currentCourse.value
    currentSemester.value = picked.semester_name || currentSemester.value
  }
  currentClassId.value = Number(selectedClassId.value)
  closeClassSwitcher()
}

onMounted(() => {
  initSocket()
  loadDashboardData()
  loadRecentActivities()
  loadMyProjects()
  window.addEventListener('resize', () => {
    chartInstance && chartInstance.resize()
  })
})

onUnmounted(() => {
  cleanupSocket()
})

function initSocket() {
  const classId = currentClassId?.value || 1
  connect({ classId })
  joinClass(classId)

  // 统一刷新函数：同步刷新首页数据、最近动态和通知铃铛
  const refreshAll = (data) => {
    loadDashboardData()
    loadRecentActivities()
    // 如果不是由 SocketEvents.NOTIFICATION 触发的，则手动触发本地通知刷新
    if (data?.type !== 'socket_notification') {
      emitLocal(SocketEvents.NOTIFICATION, { type: 'refresh' })
    }
  }

  on(SocketEvents.NEW_POST, () => {
    refreshAll()
    showToast('有新帖子发布', 'info')
  })

  on(SocketEvents.WORK_AUDITED, () => {
    refreshAll()
    showToast('作品审核状态更新', 'info')
  })

  on(SocketEvents.DEFENSE_UPDATE, () => {
    refreshAll()
    showToast('答辩状态更新', 'info')
  })

  on(SocketEvents.NOTIFICATION, () => {
    refreshAll({ type: 'socket_notification' })
  })
}

function cleanupSocket() {
  off(SocketEvents.NEW_POST)
  off(SocketEvents.WORK_AUDITED)
  off(SocketEvents.DEFENSE_UPDATE)
}

watch(currentClassId, () => {
  loadDashboardData()
  loadRecentActivities()
})
</script>

<style scoped>
.home-page {
  animation: pullIn 0.5s cubic-bezier(0.16, 0.84, 0.44, 1) both;
}

@keyframes pullIn {
  0% { opacity: 0; transform: translateY(24px); }
  60% { opacity: 1; transform: translateY(-4px); }
  100% { opacity: 1; transform: translateY(0); }
}

/* 跑马灯样式 */
.marquee-container {
  overflow: hidden;
  white-space: nowrap;
}

.marquee-content {
  display: inline-block;
}

@keyframes marquee {
  0% { transform: translateX(0); }
  100% { transform: translateX(-50%); }
}

/* 原型图课表样式 */
.proto-timetable {
  border: 1px solid #E5E6EB;
  border-radius: 12px;
  overflow: hidden;
  height: 100%;
}

.proto-timetable-grid {
  display: grid;
  grid-template-columns: 70px repeat(7, 1fr);
}

.proto-corner {
  padding: 16px;
  border-bottom: 1px solid #F2F3F5;
  border-right: 1px solid #F2F3F5;
  background: #FAFAFB;
  display: flex;
  align-items: center;
  justify-content: center;
}

.proto-day-header {
  padding: 16px;
  border-bottom: 1px solid #F2F3F5;
  background: #FAFAFB;
  text-align: center;
}

.proto-time-slot {
  padding: 16px;
  border-bottom: 1px solid #F2F3F5;
  border-right: 1px solid #F2F3F5;
  background: #FAFAFB;
  text-align: center;
}

.proto-course-cell {
  border-bottom: 1px solid #F2F3F5;
  min-height: 140px;
  padding: 8px;
  position: relative;
  transition: background-color 0.2s;
}

.proto-course-cell:hover {
  background-color: rgba(0, 0, 0, 0.02);
}

.proto-course-card {
  height: 100%;
  width: 100%;
  border-radius: 8px;
  padding: 12px;
  border-left: 4px solid;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  transition: transform 0.2s;
  cursor: pointer;
}

.proto-course-card:hover {
  transform: scale(1.02);
}

.proto-course-card h3 {
  margin: 0;
  line-height: 1.3;
}

.proto-course-card .flex {
  margin-top: 4px;
}

.proto-course-detail-btn {
  border: none;
  background: transparent;
  padding: 0;
  cursor: pointer;
}

.proto-course-card .fa-map-marker-alt,
.proto-course-card .fa-user {
  font-size: 12px;
}

/* 课表课程颜色 */
.proto-course-card.course-major {
  background: #fff7ed;
  color: #c2410c;
  border-color: #fdba74;
}

.proto-course-card.course-tech {
  background: #eff6ff;
  color: #1d4ed8;
  border-color: #93c5fd;
}

.proto-course-card.course-politics {
  background: #f0fdf4;
  color: #15803d;
  border-color: #86efac;
}

.proto-course-card.course-common {
  background: #fdf2f8;
  color: #be185d;
  border-color: #f9a8d4;
}

/* 时间轴样式 */
.timeline {
  position: relative;
  padding-left: 20px;
  max-height: 300px;
  overflow-y: auto;
}

.timeline::before {
  content: '';
  position: absolute;
  left: 6px;
  top: 0;
  bottom: 0;
  width: 2px;
  background: linear-gradient(to bottom, #1B63F2, #10b981);
}

.timeline-item {
  position: relative;
  padding-bottom: 16px;
  padding-left: 16px;
}

.timeline-dot {
  position: absolute;
  left: -17px;
  top: 2px;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  border: 2px solid #fff;
}

.timeline-dot.upload { background: #3b82f6; }
.timeline-dot.homework { background: #f59e0b; }
.timeline-dot.forum { background: #8b5cf6; }
.timeline-dot.defense { background: #ec4899; }
.timeline-dot.score { background: #10b981; }
.timeline-dot.notification { background: #6366f1; }
.timeline-dot.info { background: #94a3b8; }

.timeline-content {
  background: #f8f9fa;
  padding: 8px 12px;
  border-radius: 6px;
}
</style>
