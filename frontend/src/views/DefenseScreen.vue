<template>
  <!-- 模拟 body class="flex flex-col p-[2vw]" -->
  <div class="screen-body flex flex-col p-[2vw]">
    <!-- 评委端标识 -->
    <div v-if="isJudge" class="bg-amber-500 text-white px-6 py-2 rounded-xl mb-4 flex items-center justify-center gap-3 shadow-lg">
      <i class="fas fa-gavel text-xl"></i>
      <span class="text-xl font-black tracking-wider">评 委 端</span>
      <div class="w-2 h-2 bg-white rounded-full animate-pulse"></div>
    </div>

    <!-- 顶部状态栏 -->
    <header class="flex justify-between items-center mb-[2vh]">
      <div class="flex items-center gap-4">
        <div class="bg-indigo-600 text-white p-3 rounded-2xl shadow-xl shadow-indigo-100">
          <i class="fas fa-project-diagram text-2xl"></i>
        </div>
        <div>
          <h1 class="text-[2vw] font-black text-gray-900 leading-none">{{ scheduleData?.title || 'AI 警务创新应用答辩看板' }}</h1>
          <p class="text-[0.9vw] text-indigo-500 font-bold mt-1 tracking-widest">广西警察学院 · 在线答辩</p>
        </div>
      </div>
      <div class="flex items-center gap-6">
        <button v-if="isJudge" @click="openScorePopup" class="px-4 py-2 bg-amber-600 text-white rounded-xl font-bold hover:bg-amber-700 transition-colors shadow-lg">
          <i class="fas fa-star mr-2"></i>我要评分
        </button>
        <!-- 倒计时 -->
        <div v-if="timerState.running && timerState.remaining > 0" class="flex items-center gap-3 px-4 py-2 rounded-xl" :class="timerState.remaining <= 10 ? 'bg-red-600 animate-pulse' : 'bg-indigo-600'">
          <i class="fas fa-clock text-white"></i>
          <span class="text-white font-black text-xl">{{ formatTime(timerState.remaining) }}</span>
        </div>
        <div class="text-right">
          <div class="text-[2.5vw] font-black text-gray-800 timer-font">{{ currentTime }}</div>
          <div class="flex items-center justify-end gap-2">
            <span class="w-2 h-2 bg-indigo-500 rounded-full animate-ping"></span>
            <span class="text-[0.8vw] font-bold text-indigo-600 uppercase tracking-widest">实时排行榜</span>
          </div>
        </div>
      </div>
    </header>

    <!-- PDF全屏弹窗 -->
    <Teleport to="body">
      <div v-if="isFullscreen && currentTeam" class="fixed inset-0 z-[9999] bg-gray-900 flex flex-col">
        <!-- 顶部栏 -->
        <div class="flex justify-between items-center px-6 py-4 bg-gray-800">
          <div class="text-white flex items-center gap-4">
            <span class="text-lg font-bold">答辩PPT</span>
            <span class="text-gray-400">-</span>
            <span class="font-bold">{{ currentTeam.work_title }}</span>
          </div>
          <div class="flex items-center gap-4">
            <!-- 倒计时 -->
            <div v-if="timerState.running && timerState.remaining > 0" class="px-6 py-3 rounded-2xl font-black text-2xl animate-pulse" :class="timerState.remaining <= 10 ? 'bg-red-600 text-white' : 'bg-yellow-500 text-black'">
              <i class="fas fa-clock mr-3"></i>{{ formatTime(timerState.remaining) }}
            </div>
            <button
              @click="toggleFullscreen"
              class="p-3 rounded-xl bg-red-600 hover:bg-red-700 text-white transition-colors shadow-lg"
            >
              <i class="fas fa-times text-xl"></i>
            </button>
          </div>
        </div>
        <!-- 图片展示区域 -->
        <div class="flex-1 flex items-center justify-center overflow-auto p-4">
          <div v-if="pdfImages.length > 0" class="relative">
            <img
              :src="API_BASE_URL + pdfImages[pdfCurrentPage - 1]?.url"
              class="max-w-full max-h-full object-contain"
              alt="PPT页面"
            />
            <!-- 翻页控制 -->
            <div v-if="pdfImages.length > 1" class="fixed bottom-6 left-1/2 transform -translate-x-1/2 flex items-center gap-4 bg-gray-800/90 px-6 py-3 rounded-full">
              <button
                @click="pdfCurrentPage--"
                :disabled="pdfCurrentPage <= 1"
                class="text-white disabled:opacity-30 hover:opacity-100"
              >
                <i class="fas fa-chevron-left text-xl"></i>
              </button>
              <span class="text-white font-bold">{{ pdfCurrentPage }} / {{ pdfImages.length }}</span>
              <button
                @click="pdfCurrentPage++"
                :disabled="pdfCurrentPage >= pdfImages.length"
                class="text-white disabled:opacity-30 hover:opacity-100"
              >
                <i class="fas fa-chevron-right text-xl"></i>
              </button>
            </div>
          </div>
          <div v-else-if="pdfLoading" class="text-white text-center">
            <i class="fas fa-spinner fa-spin text-3xl mb-4"></i>
            <p>正在加载PPT...</p>
          </div>
          <div v-else class="text-white text-center">
            <i class="fas fa-file-pdf text-6xl mb-4 opacity-50"></i>
            <p>暂无PPT</p>
          </div>
        </div>
      </div>
    </Teleport>

    <!-- 主体区域 -->
    <div class="flex-1 flex gap-[2vw] overflow-hidden">
      <!-- 左侧：执行核心 -->
      <div class="flex-[1.5] flex flex-col gap-[2vh]">
        <div class="glass-card flex-1 p-[3vw] rounded-[2vw] flex flex-col justify-between relative overflow-hidden">
          <!-- 背景装饰 -->
          <div class="absolute -top-10 -right-10 w-40 h-40 bg-indigo-50 rounded-full opacity-50"></div>

          <!-- 顶部状态 -->
          <div class="flex justify-between items-start relative z-10">
            <div class="flex items-center gap-3">
              <div class="w-3 h-3 bg-indigo-500 rounded-full status-pulse" :class="{ 'animate-pulse': timerState.running }"></div>
              <span class="text-[1.2vw] font-black text-gray-600">{{ stageName }}</span>
            </div>
            <div class="px-6 py-2 bg-indigo-100 text-indigo-700 rounded-xl font-black text-[1.5vw] border border-indigo-300" v-if="currentTeam">
              第 {{ currentTeam.team_number }} 组
            </div>
          </div>

          <!-- 中间内容：作品信息 + PPT展示 -->
          <div class="flex-1 flex flex-col justify-center relative z-10" v-if="currentTeam">
            <div class="flex gap-[2vw]">
              <!-- 左侧：作品信息 -->
              <div class="flex-1 flex flex-col justify-center">
                <h2 class="text-[3vw] font-black text-gray-900 leading-tight mb-[2vh]">{{ currentTeam.work_title }}</h2>
                <div class="flex flex-wrap gap-4">
                  <!-- 组长信息 -->
                  <div class="bg-gray-50/50 px-4 py-3 rounded-2xl border border-gray-100">
                    <span class="text-xs font-bold text-gray-400 block mb-1 uppercase">组长</span>
                    <div class="flex justify-between items-end gap-4">
                      <span class="text-xl font-black text-gray-800">{{ getLeaderName() }}</span>
                      <span class="text-sm font-mono text-indigo-500 font-bold">{{ getLeaderStudentId() }}</span>
                    </div>
                  </div>
                  <!-- 成员信息 -->
                  <div class="bg-gray-50/50 px-4 py-3 rounded-2xl border border-gray-100">
                    <span class="text-xs font-bold text-gray-400 block mb-1 uppercase">团队成员</span>
                    <div class="flex gap-4 flex-wrap">
                      <span v-for="member in getOtherMembers()" :key="member.student_id" class="text-lg font-bold text-gray-700">{{ member.name }}</span>
                    </div>
                  </div>
                </div>
              </div>
              <!-- 右侧：PDF展示区域 -->
              <div class="w-[45%] flex flex-col">
                <div class="flex items-center justify-between mb-2">
                  <div class="text-xs font-bold text-gray-400 uppercase tracking-wider">答辩PPT</div>
                  <div class="flex items-center gap-2">
                    <button
                      @click="toggleFullscreen"
                      class="p-2 rounded-lg bg-indigo-100 text-indigo-600 hover:bg-indigo-200 transition-colors"
                      title="全屏展示"
                    >
                      <i class="fas fa-expand-alt"></i>
                    </button>
                  </div>
                </div>
                <div class="flex-1 bg-white rounded-2xl border-2 border-indigo-100 shadow-lg overflow-hidden flex flex-col">
                  <template v-if="currentTeam.pdf_url">
                    <iframe
                      :src="getPdfUrl(currentTeam.pdf_url)"
                      class="flex-1 w-full"
                      frameborder="0"
                    ></iframe>
                  </template>
                  <template v-else-if="currentTeam.ppt_url">
                    <div class="flex-1 flex flex-col items-center justify-center p-4">
                      <i class="fas fa-file-pdf text-5xl text-indigo-400 mb-3"></i>
                      <p class="text-sm font-bold text-indigo-600 text-center break-all line-clamp-2 mb-3">{{ currentTeam.ppt_url.split('/').pop() }}</p>
                      <p class="text-xs text-gray-400 mb-3">正在处理PDF...</p>
                    </div>
                  </template>
                  <template v-else>
                    <div class="flex-1 flex items-center justify-center text-gray-400">
                      <div class="text-center">
                        <i class="fas fa-file-pdf text-5xl mb-3 opacity-30"></i>
                        <p class="text-sm font-bold">暂未上传PPT</p>
                      </div>
                    </div>
                  </template>
                </div>
              </div>
            </div>
          </div>

          <!-- 无队伍时 -->
          <div class="my-[4vh] relative z-10 flex items-center justify-center flex-1" v-else>
            <div class="text-center">
              <i class="fas fa-hourglass-half text-6xl text-gray-300 mb-4"></i>
              <p class="text-[2vw] font-bold text-gray-400">等待教师开启答辩现场...</p>
            </div>
          </div>

          <!-- 底部进度步进 -->
          <div class="flex items-center justify-between border-t border-gray-100 pt-[3vh] relative z-10">
            <!-- 步骤1: 准备就绪 -->
            <div class="flex items-center gap-3" :class="currentStage !== 'WAITING' ? 'text-indigo-700' : 'opacity-20'">
              <span class="w-8 h-8 rounded-full flex items-center justify-center font-bold text-xs" :class="currentStage !== 'WAITING' ? 'bg-indigo-100 text-indigo-700 border border-indigo-300' : 'border border-gray-400 text-gray-400'">1</span>
              <span class="text-[1vw] font-bold text-gray-700">准备就绪</span>
            </div>

            <!-- 步骤2: PPT讲解演示 -->
            <div class="h-[1px] flex-1 mx-4 bg-gray-200"></div>
            <div class="flex items-center gap-4" :class="currentStage === 'PRESENTING' || currentStage === 'DEFENSE' || currentStage === 'JURY' || currentStage === 'FINISHED' ? 'text-indigo-700' : 'opacity-20'">
              <span class="w-12 h-12 rounded-full flex items-center justify-center font-bold text-xl shadow-xl" :class="currentStage === 'PRESENTING' || currentStage === 'DEFENSE' || currentStage === 'JURY' || currentStage === 'FINISHED' ? 'bg-indigo-100 text-indigo-700 border border-indigo-300' : 'border-2 border-gray-300 text-gray-400'">2</span>
              <span class="text-[1.8vw] font-black text-gray-700">PPT讲解</span>
            </div>

            <!-- 步骤3: 答辩环节 (仅needs_defense) -->
            <template v-if="scheduleData?.needs_defense">
              <div class="h-[1px] flex-1 mx-4 bg-gray-200"></div>
              <div class="flex items-center gap-3" :class="currentStage === 'DEFENSE' || currentStage === 'JURY' || currentStage === 'FINISHED' ? 'text-indigo-700' : 'opacity-20'">
                <span class="w-8 h-8 rounded-full flex items-center justify-center font-bold text-xs" :class="currentStage === 'DEFENSE' || currentStage === 'JURY' || currentStage === 'FINISHED' ? 'bg-indigo-100 text-indigo-700 border border-indigo-300' : 'border border-gray-400 text-gray-400'">3</span>
                <span class="text-[1vw] font-bold text-gray-700">答辩环节</span>
              </div>
            </template>

            <!-- 步骤4: 评审打分 -->
            <div class="h-[1px] flex-1 mx-4 bg-gray-200"></div>
            <div class="flex items-center gap-3" :class="currentStage === 'JURY' || currentStage === 'FINISHED' ? 'text-indigo-700' : 'opacity-20'">
              <span class="w-8 h-8 rounded-full flex items-center justify-center font-bold text-xs" :class="currentStage === 'JURY' || currentStage === 'FINISHED' ? 'bg-indigo-100 text-indigo-700 border border-indigo-300' : 'border border-gray-400 text-gray-400'">{{ scheduleData?.needs_defense ? '4' : '3' }}</span>
              <span class="text-[1vw] font-bold text-gray-700">评审打分</span>
            </div>

            <!-- 步骤5: 答辩结束 -->
            <div class="h-[1px] flex-1 mx-4 bg-gray-200"></div>
            <div class="flex items-center gap-3" :class="currentStage === 'FINISHED' ? 'text-green-700' : 'opacity-20'">
              <i class="fas fa-check-double"></i>
              <span class="text-[1vw] font-bold text-gray-700">答辩结束</span>
            </div>
          </div>
        </div>
      </div>

      <!-- 右侧：榜单与倒计时 -->
      <div class="flex-1 flex flex-col gap-[2vh]">
        <!-- 计时卡片 -->
        <div class="glass-card p-[2vw] rounded-[2vw] bg-white flex flex-col items-center border border-gray-200">
          <p class="text-indigo-600 font-black tracking-widest text-[0.7vw] mb-2 uppercase">{{ stageName }}倒计时</p>
          <div class="timer-font text-[6vw] font-black leading-none mb-4 text-gray-900" :class="{ 'text-red-500': timerState.remaining <= 60 && timerState.remaining > 0 }">
            {{ formatTime(timerState.remaining) }}
          </div>
          <div class="w-full h-1.5 bg-gray-200 rounded-full overflow-hidden">
            <div class="h-full bg-indigo-500 transition-all duration-1000" :style="{ width: timerProgressPercent + '%' }"></div>
          </div>
          <!-- 操作控制按钮 -->
          <div class="flex gap-2 mt-4" v-if="isJudge && sessionData">
            <button
              v-if="timerState.running"
              @click="pauseTimer"
              class="px-4 py-2 bg-amber-500 text-white rounded-xl font-bold text-sm hover:bg-amber-600 transition-colors shadow-lg"
            >
              <i class="fas fa-pause mr-1"></i>暂停
            </button>
            <button
              v-else-if="timerState.remaining > 0"
              @click="resumeTimer"
              class="px-4 py-2 bg-green-500 text-white rounded-xl font-bold text-sm hover:bg-green-600 transition-colors shadow-lg"
            >
              <i class="fas fa-play mr-1"></i>继续
            </button>
            <button
              v-if="timerState.remaining > 0"
              @click="stopTimer"
              class="px-4 py-2 bg-red-500 text-white rounded-xl font-bold text-sm hover:bg-red-600 transition-colors shadow-lg"
            >
              <i class="fas fa-stop mr-1"></i>停止
            </button>
          </div>
        </div>

        <!-- 排行榜 -->
        <div class="glass-card flex-1 rounded-[2vw] flex flex-col overflow-hidden border-t-[0.5vh] border-indigo-600">
          <div class="px-[1.5vw] py-[1.5vh] border-b border-gray-100 flex justify-between items-center bg-white">
            <h3 class="text-[1.2vw] font-black flex items-center gap-2">
              <i class="fas fa-list-ol text-indigo-500"></i> 实时得分排行榜
            </h3>
            <span class="px-2 py-0.5 bg-gray-100 rounded text-[0.7vw] font-bold text-gray-500">共 {{ scoredRankings.length }} 组</span>
          </div>

          <div class="flex-1 overflow-y-auto custom-scroll p-[1vw] space-y-[1vw] max-h-[60vh]">
            <template v-if="scoredRankings.length > 0">
              <div v-for="(item, index) in scoredRankings" :key="item.team_id"
                class="flex items-center gap-4 p-[1vw] rounded-xl min-h-[8vh]"
                :class="{
                  'bg-amber-50 border border-amber-200': index === 0,
                  'bg-indigo-50 border border-indigo-200': index > 0 && !item.is_current,
                  'bg-blue-50 border border-blue-300': item.is_current
                }">
                <div class="w-8 h-8 flex items-center justify-center rounded-lg font-black text-sm"
                  :class="{
                    'bg-amber-500 text-black': index === 0,
                    'bg-gray-400 text-black': index === 1,
                    'bg-gray-500 text-black': index === 2,
                    'bg-gray-300 text-gray-600': index > 2
                  }">
                  {{ index + 1 }}
                </div>
                <div class="flex-1">
                  <p class="font-black text-[1vw] text-gray-800">{{ item.work_title }}</p>
                  <p class="text-[0.7vw]" :class="index === 0 ? 'text-amber-600 font-bold uppercase' : 'text-gray-500 font-bold uppercase'">Group {{ item.team_number }}</p>
                </div>
                <div class="text-[1.8vw] font-black timer-font" :class="index === 0 ? 'text-amber-700' : 'text-gray-600'">
                  <template v-if="item.avg_score !== null && item.avg_score !== undefined">
                    {{ item.avg_score.toFixed(1) }}
                  </template>
                  <template v-else-if="item.is_current">
                    <span v-if="scoringProgress.scored > 0" class="text-[0.8vw] text-indigo-500 animate-pulse">
                      评分中 ({{ scoringProgress.scored }}/{{ scoringProgress.total }})
                    </span>
                    <span v-else class="text-[1vw] text-gray-400">--</span>
                  </template>
                  <template v-else>
                    <span class="text-[1vw] text-gray-400">--</span>
                  </template>
                </div>
              </div>
            </template>
            <template v-else>
              <div class="flex items-center gap-4 p-[1vw] rounded-2xl border border-dashed border-gray-300 bg-gray-50">
                <div class="w-8 h-8 flex items-center justify-center text-gray-400 font-black text-sm">1</div>
                <div class="flex-1">
                  <p class="font-bold text-[0.9vw] text-gray-400 italic">等待评分生成...</p>
                </div>
                <i class="fas fa-spinner fa-spin text-gray-400"></i>
              </div>
            </template>
          </div>

          <!-- 候场组 -->
          <div class="p-[1.5vw] bg-gray-100 text-gray-800 border-t border-gray-200" v-if="nextTeam">
            <div class="flex items-center justify-between mb-2">
              <span class="text-[0.6vw] font-black uppercase tracking-widest text-gray-600">下一组</span>
              <div class="flex items-center gap-1 text-gray-600">
                <i class="fas fa-walking"></i>
                <span class="text-[0.7vw] font-bold">请就位准备</span>
              </div>
            </div>
            <div class="flex justify-between items-center">
              <div>
                <p class="text-[1.4vw] font-black text-gray-900">{{ nextTeam.work_title }}</p>
                <p class="text-[0.8vw] text-gray-500">第 {{ nextTeam.team_number }} 组 · 候场中</p>
              </div>
              <i class="fas fa-chevron-right opacity-30 text-2xl text-gray-400"></i>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>

  <!-- 评分弹窗 -->
  <div v-if="scorePopupVisible" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="scorePopupVisible = false">
    <div class="bg-white rounded-2xl shadow-2xl w-[90%] max-w-[500px] overflow-hidden">
      <div class="bg-indigo-600 text-white px-6 py-4 flex justify-between items-center">
        <h3 class="text-xl font-bold">评委评分 - {{ currentTeam?.work_title || '' }}</h3>
        <button @click="scorePopupVisible = false" class="text-2xl hover:opacity-80">×</button>
      </div>
      <div class="p-6">
        <template v-if="!scheduleData?.score_dimensions || scheduleData.score_dimensions.length === 0">
          <p class="text-gray-600 mb-4 font-bold text-center">请输入本组总分（0-100分）</p>
          <input v-model.number="totalScore" type="number" min="0" max="100" class="w-full text-center text-4xl font-black border-2 border-indigo-300 rounded-xl py-4 focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500">
        </template>
        <template v-else>
          <p class="text-gray-600 mb-4 font-bold text-center">请输入各维度评分</p>
          <div class="space-y-3 max-h-[50vh] overflow-y-auto">
            <div v-for="(dim, index) in dimensionScores" :key="index" class="flex items-center gap-3">
              <span class="flex-1 text-sm font-medium text-gray-700">{{ dim.name }}</span>
              <span class="text-xs text-gray-400">({{ dim.weight }}%)</span>
              <input v-model.number="dim.score" type="number" min="0" max="100" class="w-24 text-center border-2 border-indigo-300 rounded-lg py-2 focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500" placeholder="分数">
            </div>
          </div>
          <div class="mt-4 pt-4 border-t border-gray-200 text-center">
            <span class="text-lg font-bold text-gray-700">总分：{{ calculatedTotalScore }}分</span>
          </div>
        </template>
        <div class="flex gap-4 pt-6">
          <button @click="scorePopupVisible = false" class="flex-1 px-4 py-3 bg-gray-200 text-gray-700 rounded-xl font-bold hover:bg-gray-300 transition-colors">取消</button>
          <button @click="submitScore" class="flex-1 px-4 py-3 bg-indigo-600 text-white rounded-xl font-bold hover:bg-indigo-700 transition-colors">提交评分</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, inject, watch, nextTick } from 'vue'
import { defenseAPI } from '@/api'
import { useSocket, SocketEvents } from '@/utils/socket'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const showToast = inject('showToast', () => {})

const { connect, on, off } = useSocket()
const userInfo = JSON.parse(localStorage.getItem('userInfo') || '{}')

// 检查是否是预览模式（通过大屏预览按钮打开的）
const isPreview = computed(() => {
  const params = new URLSearchParams(window.location.search)
  return params.get('preview') === '1'
})

const isJudge = computed(() => {
  // 预览模式下不允许评分
  if (isPreview.value) return false
  const role = (userInfo.role || '').toLowerCase()
  return ['teacher', 'admin'].includes(role)
})

const scheduleId = ref(null)
const scheduleData = ref(null)
const sessionData = ref(null)
const currentTeam = ref(null)
const teams = ref([])
const rankings = ref([])

// 只显示有分数的队伍
const scoredRankings = computed(() => {
  return rankings.value.filter(item => item.avg_score != null && item.avg_score !== undefined)
})
const scoringProgress = ref({ total: 0, scored: 0 })
const currentTime = ref('')
const scorePopupVisible = ref(false)
const totalScore = ref(50)
const maxScore = ref(100)
const scorePopupShown = ref(false)
const dimensionScores = ref([])

const calculatedTotalScore = computed(() => {
  if (!scheduleData.value?.score_dimensions || scheduleData.value.score_dimensions.length === 0) {
    return totalScore.value || 0
  }
  return dimensionScores.value.reduce((sum, dim) => sum + (dim.score || 0) * (dim.weight / 100), 0)
})

const timerState = ref({ running: false, endTime: null, remaining: 0 })
let timerInterval = null
let refreshTimer = null
const isFullscreen = ref(false)

// PDF图片展示
const pdfImages = ref([])
const pdfCurrentPage = ref(1)
const pdfLoading = ref(false)

const currentStage = computed(() => sessionData.value?.stage || 'WAITING')

const stageName = computed(() => {
  const schedule = scheduleData.value
  const map = {
    'PRESENTING': 'PPT讲解演示',
    'DEFENSE': '答辩环节',
    'JURY': '评审评分环节',
    'FINISHED': '答辩结束',
    'WAITING': '等待开始'
  }
  return map[currentStage.value] || '等待开始'
})

const timerProgressPercent = computed(() => {
  const schedule = scheduleData.value
  let totalSeconds = 600
  if (currentStage.value === 'PRESENTING') {
    // PPT讲解/路演始终使用 presenting_time
    totalSeconds = schedule?.presenting_time || 600
  } else if (currentStage.value === 'DEFENSE') {
    // 答辩环节使用 defense_time
    totalSeconds = schedule?.defense_time || 300
  } else if (currentStage.value === 'JURY') {
    totalSeconds = schedule?.scoring_time || 60
  }
  return Math.min(100, Math.max(0, (timerState.value.remaining / totalSeconds) * 100))
})

const nextTeam = computed(() => {
  if (!sessionData.value || teams.value.length === 0) return null
  const currentIdx = sessionData.value.current_team_index
  if (currentIdx < teams.value.length - 1) {
    return teams.value[currentIdx + 1]
  }
  return null
})

function getLeaderName() {
  if (!currentTeam.value?.members) return '-'
  const leader = currentTeam.value.members.find(m => m.is_leader)
  return leader?.name || currentTeam.value.members[0]?.name || '-'
}

function getLeaderStudentId() {
  if (!currentTeam.value?.members) return '-'
  const leader = currentTeam.value.members.find(m => m.is_leader)
  return leader?.student_id || currentTeam.value.members[0]?.student_id || '-'
}

function getOtherMembers() {
  if (!currentTeam.value?.members) return []
  return currentTeam.value.members.filter(m => !m.is_leader)
}

function formatTime(seconds) {
  const s = seconds || 0
  const m = Math.floor(s / 60)
  const sec = s % 60
  return `${m.toString().padStart(2, '0')}:${sec.toString().padStart(2, '0')}`
}

function calculateTotalScore() {
  return totalScore.value
}

async function submitScore() {
  const teamId = currentTeam.value?.team_id || currentTeam.value?.id
  if (!teamId || !sessionData.value?.id) {
    showToast('当前没有可评分的队伍', 'error')
    return
  }
  try {
    const hasDimensions = scheduleData.value?.score_dimensions && scheduleData.value.score_dimensions.length > 0
    await defenseAPI.submitScore(sessionData.value.id, {
      team_id: teamId,
      score: hasDimensions ? calculatedTotalScore.value : totalScore.value,
      dimension_scores: hasDimensions ? dimensionScores.value : undefined
    })
    showToast('评分提交成功', 'success')
    scorePopupVisible.value = false
    resetScores()
    loadData()
  } catch (error) {
    const detail = error?.response?.data?.detail || '评分提交失败'
    if (detail === '当前不是评分阶段') {
      scorePopupVisible.value = false
      alert('已过了评分时间，无法提交评分')
    } else {
      showToast(detail, 'error')
    }
  }
}

// 计时器控制
async function pauseTimer() {
  if (!sessionData.value?.id) return
  try {
    await defenseAPI.pauseTimer(sessionData.value.id)
    showToast('计时器已暂停', 'success')
  } catch (error) {
    showToast(error?.response?.data?.detail || '暂停失败', 'error')
  }
}

async function resumeTimer() {
  if (!sessionData.value?.id) return
  try {
    await defenseAPI.resumeTimer(sessionData.value.id)
    showToast('计时器已继续', 'success')
  } catch (error) {
    showToast(error?.response?.data?.detail || '恢复失败', 'error')
  }
}

async function stopTimer() {
  if (!sessionData.value?.id) return
  try {
    await defenseAPI.stopTimer(sessionData.value.id)
    showToast('计时器已停止', 'success')
    timerState.value.running = false
    timerState.value.remaining = 0
  } catch (error) {
    showToast(error?.response?.data?.detail || '停止失败', 'error')
  }
}

function getPdfUrl(url) {
  if (!url) return ''
  if (url.startsWith('/')) {
    return API_BASE_URL + url
  }
  return url
}

function resetScores() {
  totalScore.value = 50
  if (scheduleData.value?.score_dimensions && scheduleData.value.score_dimensions.length > 0) {
    dimensionScores.value = scheduleData.value.score_dimensions.map(dim => ({
      name: dim.name,
      weight: dim.weight,
      score: 0
    }))
  } else {
    dimensionScores.value = []
  }
}

function openScorePopup() {
  resetScores()
  scorePopupVisible.value = true
}

function handleSocketUpdate(data) {
  if (data.action === 'timer_started' || data.action === 'timer_stopped' || data.action === 'stage_changed' || data.action === 'started' || data.action === 'team_changed' || data.action === 'score_submitted') {
    loadData()
    if (data.action === 'stage_changed' && data.stage === 'JURY') {
      if (currentTeam.value && !scorePopupShown.value && isJudge.value && !isPreview.value) {
        scorePopupShown.value = true
        openScorePopup()
      }
    }
  }
  // 处理暂停事件
  if (data.action === 'timer_paused') {
    timerState.value.running = false
    timerState.value.remaining = data.remaining || 0
    if (timerInterval) { clearInterval(timerInterval); timerInterval = null }
  }
  // 处理恢复事件
  if (data.action === 'timer_resumed') {
    if (data.end_time) {
      timerState.value.endTime = new Date(data.end_time)
      const now = new Date()
      const diff = Math.floor((timerState.value.endTime - now) / 1000)
      timerState.value.remaining = Math.max(0, diff)
      timerState.value.running = true
      startCountdown()
    }
  }
}

function toggleFullscreen() {
  isFullscreen.value = !isFullscreen.value
  if (isFullscreen.value && currentTeam.value?.id) {
    loadPdfImages(currentTeam.value.id)
  }
}

async function loadPdfImages(teamId) {
  if (!teamId) return
  pdfLoading.value = true
  pdfImages.value = []
  pdfCurrentPage.value = 1
  try {
    const res = await defenseAPI.getPdfImages(teamId)
    if (res.images && res.images.length > 0) {
      pdfImages.value = res.images
      pdfCurrentPage.value = 1
    }
  } catch (e) {
    console.error('加载PDF图片失败:', e)
  } finally {
    pdfLoading.value = false
  }
}

function startCountdown() {
  if (timerInterval) clearInterval(timerInterval)
  const updateTimer = () => {
    if (timerState.value.running) {
      if (timerState.value.remaining > 0) timerState.value.remaining--
      if (timerState.value.remaining <= 0) {
        timerState.value.running = false
        timerState.value.remaining = 0
        clearInterval(timerInterval)
      }
    }
  }
  if (timerState.value.running && timerState.value.remaining > 0) {
    timerInterval = setInterval(updateTimer, 1000)
  }
}

async function loadData() {
  if (!scheduleId.value) return
  try {
    const prevStage = sessionData.value?.stage || null
    const data = await defenseAPI.getScreenData(scheduleId.value)
    scheduleData.value = data.schedule
    sessionData.value = data.session
    currentTeam.value = data.current_team
    teams.value = data.teams || []
    rankings.value = data.rankings || []
    scoringProgress.value = data.scoring_progress || { total: 0, scored: 0 }

    // 拿到 class_id 后加入房间
    if (data.schedule?.class_id) {
      connect({ classId: data.schedule.class_id, role: 'public' })
    }

    if (data.session?.stage === 'JURY' && data.current_team) {
      // 只有评委且非预览模式才弹出评分弹窗
      if (prevStage !== 'JURY' && !scorePopupShown.value && isJudge.value && !isPreview.value) {
        scorePopupShown.value = true
        openScorePopup()
      }
    } else {
      scorePopupShown.value = false
      scorePopupVisible.value = false // 非评分阶段强制关闭
    }

    if (data.timer?.running) {
      timerState.value.running = true
      if (data.session?.presenting_end_time && (currentStage.value === 'PRESENTING' || currentStage.value === 'DEFENSE')) {
        timerState.value.endTime = new Date(data.session.presenting_end_time)
      } else if (data.session?.scoring_end_time && currentStage.value === 'JURY') {
        timerState.value.endTime = new Date(data.session.scoring_end_time)
      }
      let calculatedRemaining = 0
      if (timerState.value.endTime) {
        const now = new Date()
        calculatedRemaining = Math.max(0, Math.floor((timerState.value.endTime - now) / 1000))
      }
      if (calculatedRemaining > 0) {
        timerState.value.remaining = calculatedRemaining
      } else {
        timerState.value.remaining = Math.max(0, data.timer.remaining || 0)
      }
      if (!timerInterval) startCountdown()
    } else {
      timerState.value.running = false
      timerState.value.remaining = 0
      if (timerInterval) { clearInterval(timerInterval); timerInterval = null }
    }
  } catch (error) {
    console.error('加载数据失败:', error)
  }
}

function updateTime() {
  const now = new Date()
  currentTime.value = now.getHours().toString().padStart(2, '0') + ":" + now.getMinutes().toString().padStart(2, '0') + ":" + now.getSeconds().toString().padStart(2, '0')
}

onMounted(() => {
  connect({ classId: 0, role: 'public' })
  on(SocketEvents.DEFENSE_UPDATE, handleSocketUpdate)
  const params = new URLSearchParams(window.location.search)
  const urlScheduleId = parseInt(params.get('schedule'))
  if (urlScheduleId) {
    scheduleId.value = urlScheduleId
    loadData()
    refreshTimer = setInterval(loadData, 5000)
  }
  updateTime()
  setInterval(updateTime, 1000)
})

onUnmounted(() => {
  off(SocketEvents.DEFENSE_UPDATE, handleSocketUpdate)
  if (refreshTimer) clearInterval(refreshTimer)
  if (timerInterval) clearInterval(timerInterval)
})
</script>

<style>
:root {
  --primary-blue: #1B63F2;
  --accent-purple: #6366F1;
  --bg-body: #F0F2F5;
  --card-bg: #FFFFFF;
  --text-main: #111827;
}

.screen-body {
  background-color: var(--bg-body);
  color: var(--text-main);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  overflow: hidden;
  height: 100vh;
  box-sizing: border-box;
}

.timer-font {
  font-family: 'Monaco', 'Courier New', monospace;
  font-variant-numeric: tabular-nums;
}

.glass-card {
  background: rgba(255, 255, 255, 0.9);
  backdrop-filter: blur(10px);
  border: 1px solid rgba(255, 255, 255, 0.5);
  box-shadow: 0 8px 32px rgba(31, 38, 135, 0.05);
}

.custom-scroll::-webkit-scrollbar {
  width: 5px;
}

.custom-scroll::-webkit-scrollbar-thumb {
  background: #D1D5DB;
  border-radius: 10px;
}

.status-pulse {
  animation: pulse-ring 2s infinite;
}

@keyframes pulse-ring {
  0% { transform: scale(1); opacity: 1; }
  50% { transform: scale(1.2); opacity: 0.5; }
  100% { transform: scale(1); opacity: 1; }
}
</style>
