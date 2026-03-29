<template>
  <div class="min-h-screen" :style="cssVars">
    <!-- 顶部导航 -->
    <header class="h-16 bg-white border-b px-6 flex items-center justify-between sticky top-0 z-10">
      <div class="flex items-center gap-4">
        <button class="text-gray-400 hover:text-blue-600 transition-colors" @click="goBack">
          <i class="fas fa-arrow-left"></i>
        </button>
        <div class="h-4 w-[1px] bg-gray-300"></div>
        <h1 class="text-base font-semibold text-gray-800">{{ schedule?.title || '答辩现场控制台' }}</h1>
      </div>
      <div class="flex items-center gap-4">
        <button class="bg-gray-900 text-white px-4 py-2 rounded font-bold hover:bg-black transition-all flex items-center gap-2" @click="openScreen">
          <i class="fas fa-tv text-xs"></i> 大屏预览
        </button>
      </div>
    </header>

    <!-- 进度条 -->
    <div class="bg-white border-b px-6 py-3">
      <div class="flex items-center gap-2 text-sm">
        <i class="fas fa-list-ol text-gray-400"></i>
        <span class="text-gray-600">第</span>
        <span class="font-bold text-blue-600">{{ Math.min((session?.current_team_index || 0) + 1, teams.length) }}</span>
        <span class="text-gray-600">组 / 共</span>
        <span class="font-bold">{{ teams.length }}</span>
        <span class="text-gray-600">组</span>
      </div>
    </div>

    <div class="p-6 max-w-[1600px] mx-auto grid grid-cols-12 gap-6">
      <!-- 左侧：执行核心 (8列) -->
      <div class="col-span-12 lg:col-span-8 space-y-6">

        <!-- 1. 当前环节状态指示 (流程条) -->
        <div class="card p-4">
          <div class="flex items-center justify-between px-10 relative">
            <!-- 线条背景 -->
            <div class="absolute top-1/2 left-0 w-full h-[2px] bg-gray-100 -translate-y-1/2 z-0"></div>

            <div class="relative z-10 flex flex-col items-center gap-2">
              <div class="w-8 h-8 rounded-full flex items-center justify-center text-xs shadow-lg"
                :class="currentStage === 'WAITING' || currentStage === 'PRESENTING' || currentStage === 'DEFENSE' || currentStage === 'JURY' || currentStage === 'FINISHED' ? 'bg-blue-600 text-white shadow-blue-100' : 'bg-white border-2 border-gray-200 text-gray-400'">
                1
              </div>
              <span class="text-xs font-bold" :class="currentStage === 'WAITING' || currentStage === 'PRESENTING' || currentStage === 'DEFENSE' || currentStage === 'JURY' || currentStage === 'FINISHED' ? 'text-blue-600' : 'text-gray-400'">等待进入</span>
            </div>
            <div class="relative z-10 flex flex-col items-center gap-2">
              <div class="w-8 h-8 rounded-full flex items-center justify-center text-xs shadow-lg"
                :class="currentStage === 'PRESENTING' || currentStage === 'DEFENSE' || currentStage === 'JURY' || currentStage === 'FINISHED' ? 'bg-blue-600 text-white shadow-blue-100' : 'bg-white border-2 border-gray-200 text-gray-400'">
                2
              </div>
              <span class="text-xs font-bold" :class="currentStage === 'PRESENTING' || currentStage === 'DEFENSE' || currentStage === 'JURY' || currentStage === 'FINISHED' ? 'text-blue-600' : 'text-gray-400'">PPT讲解</span>
            </div>
            <!-- 答辩环节 (仅 needs_defense 为 true 时显示) -->
            <template v-if="schedule?.needs_defense">
              <div class="relative z-10 flex flex-col items-center gap-2">
                <div class="w-8 h-8 rounded-full flex items-center justify-center text-xs shadow-lg"
                  :class="currentStage === 'DEFENSE' || currentStage === 'JURY' || currentStage === 'FINISHED' ? 'bg-blue-600 text-white shadow-blue-100' : 'bg-white border-2 border-gray-200 text-gray-400'">
                  3
                </div>
                <span class="text-xs font-medium" :class="currentStage === 'DEFENSE' || currentStage === 'JURY' || currentStage === 'FINISHED' ? 'text-blue-600' : 'text-gray-400'">答辩环节</span>
              </div>
            </template>
            <!-- 提问环节/评审打分: 编号根据 needs_defense 调整 -->
            <div class="relative z-10 flex flex-col items-center gap-2">
              <div class="w-8 h-8 rounded-full flex items-center justify-center text-xs shadow-lg"
                :class="currentStage === 'JURY' || currentStage === 'FINISHED' ? 'bg-blue-600 text-white shadow-blue-100' : 'bg-white border-2 border-gray-200 text-gray-400'">
                {{ schedule?.needs_defense ? '4' : '3' }}
              </div>
              <span class="text-xs font-medium" :class="currentStage === 'JURY' || currentStage === 'FINISHED' ? 'text-blue-600' : 'text-gray-400'">{{ schedule?.needs_defense ? '提问环节' : '评审打分' }}</span>
            </div>
            <template v-if="schedule?.needs_defense">
              <div class="relative z-10 flex flex-col items-center gap-2">
                <div class="w-8 h-8 rounded-full flex items-center justify-center text-xs shadow-lg"
                  :class="currentStage === 'FINISHED' ? 'bg-blue-600 text-white shadow-blue-100' : 'bg-white border-2 border-gray-200 text-gray-400'">
                  5
                </div>
                <span class="text-xs font-medium" :class="currentStage === 'FINISHED' ? 'text-blue-600' : 'text-gray-400'">评审打分</span>
              </div>
            </template>
          </div>
        </div>

        <!-- 2. 主展示区：队伍信息与计时 -->
        <div class="card overflow-hidden">
          <!-- 当前阶段标题 -->
          <div class="px-6 py-4 border-b border-gray-100">
            <div class="flex items-center gap-3">
              <span class="text-sm font-bold text-gray-600">当前阶段</span>
              <span class="px-3 py-1 rounded-full text-sm font-bold" :class="stageClass">
                {{ stageName }}
              </span>
            </div>
          </div>

          <div class="flex h-[280px]">
            <!-- 队伍卡片 -->
            <div class="w-1/2 p-8 border-r border-gray-100" v-if="currentTeam">
              <div class="mb-6">
                <span class="text-[10px] bg-blue-600 text-white px-2 py-0.5 rounded font-bold uppercase tracking-wider">当前正在答辩</span>
                <h2 class="text-2xl font-black mt-2 text-gray-900">第 {{ currentTeam.team_number }} 组：{{ currentTeam.work_title }}</h2>
              </div>
              <div class="space-y-4">
                <div>
                  <p class="text-[11px] text-gray-400 font-bold mb-2 uppercase tracking-tighter">答辩成员名单</p>
                  <div class="grid grid-cols-1 gap-2">
                    <div v-for="member in currentTeam.members" :key="member.id" class="flex items-center justify-between bg-gray-50 px-3 py-2 rounded border border-gray-100">
                      <span class="text-sm font-bold text-gray-700">
                        {{ member.name }}
                        <span v-if="member.is_leader" class="ml-2 px-1.5 py-0.5 bg-blue-100 text-blue-600 text-[9px] rounded">组长</span>
                      </span>
                      <span class="text-xs font-mono text-gray-500 tracking-wider">{{ member.student_id }}</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
            <div class="w-1/2 p-8 border-r border-gray-100 flex items-center justify-center" v-else>
              <div class="text-center">
                <i class="fas fa-user-slash text-4xl text-gray-300 mb-3"></i>
                <p class="text-gray-400">暂无进行中的答辩</p>
              </div>
            </div>
            <!-- 计时器大区 -->
            <div class="w-1/2 flex flex-col items-center justify-center bg-gray-50/50">
              <div class="text-[96px] timer-display" :class="{ warning: timer.remaining <= 30 && timer.remaining > 0 }">
                {{ formatTime(timer.remaining) }}
              </div>
              <p class="text-xs text-gray-400 font-medium -mt-2 mb-6">{{ timerLabel }}</p>
              <div class="flex gap-4">
                <button
                  v-if="!timer.running"
                  @click="startTimer"
                  class="bg-gray-900 text-white px-8 py-3 rounded font-bold hover:bg-black transition-all flex items-center gap-3"
                  :disabled="!session || isFinished"
                >
                  <i class="fas fa-play"></i> 开始
                </button>
                <button
                  v-else
                  @click="stopTimer"
                  class="bg-orange-500 text-white px-8 py-3 rounded font-bold hover:bg-orange-600 transition-all flex items-center gap-3"
                >
                  <i class="fas fa-pause"></i> 暂停
                </button>
              </div>
            </div>
          </div>
        </div>

        <!-- 3. 评委评分进度 (仅在JURY阶段显示) -->
        <div class="card p-6" v-if="session?.stage === 'JURY'">
          <h3 class="font-bold text-sm mb-4 text-gray-800 flex items-center gap-2">
            <i class="fas fa-star text-blue-500"></i> 评委评分进度
          </h3>
          <div class="mb-4">
            <div class="flex justify-between text-sm mb-2">
              <span class="text-gray-500">评分进度</span>
              <span class="font-bold text-blue-600">{{ scoringProgress.scored }} / {{ scoringProgress.total }}</span>
            </div>
            <div class="h-2 bg-gray-100 rounded-full overflow-hidden">
              <div class="h-full bg-blue-600 transition-all" :style="{ width: scoringPercent + '%' }"></div>
            </div>
          </div>
          <div class="grid grid-cols-2 md:grid-cols-3 gap-3">
            <div v-for="s in scoringProgress.scores" :key="s.jury_name" class="bg-gray-50 px-3 py-2 rounded flex justify-between items-center">
              <span class="text-sm font-medium text-gray-700">{{ s.jury_name }}</span>
              <span class="font-bold" :class="s.score ? 'text-blue-600' : 'text-gray-400'">{{ s.score || '未评分' }}</span>
            </div>
          </div>
          <!-- 教师评分按钮 -->
          <div class="mt-4 text-center" v-if="currentTeam">
            <button class="bg-blue-600 text-white px-6 py-2 rounded font-bold hover:bg-blue-700 transition-all" @click="openScoreModal">
              <i class="fas fa-star mr-2"></i> 教师评分
            </button>
          </div>
        </div>

        <!-- 4. 操作控制区 -->
        <div class="card p-6">
          <h3 class="font-bold text-sm mb-4 text-gray-800 flex items-center gap-2">
            <i class="fas fa-cog text-blue-500"></i> 操作控制
          </h3>
          <div class="flex gap-4">
            <!-- 未开始 -->
            <template v-if="!session">
              <button
                class="next-phase-btn flex-1 text-white py-4 rounded-lg font-bold hover:opacity-90 transition-all flex items-center justify-center gap-3"
                :disabled="isFinished"
                @click="startDefense"
              >
                <i class="fas fa-play"></i> 开始答辩
              </button>
            </template>

            <!-- 答辩陈述阶段 -->
            <template v-else-if="session.stage === 'PRESENTING'">
              <button
                v-if="schedule?.needs_defense"
                class="next-phase-btn flex-1 text-white py-4 rounded-lg font-bold hover:opacity-90 transition-all flex items-center justify-center gap-3"
                :disabled="isFinished"
                @click="changeStage('DEFENSE')"
              >
                <i class="fas fa-arrow-right"></i> 下一个环节（答辩环节）
              </button>
              <button
                v-else
                class="next-phase-btn flex-1 text-white py-4 rounded-lg font-bold hover:opacity-90 transition-all flex items-center justify-center gap-3"
                :disabled="isFinished"
                @click="changeStage('JURY')"
              >
                <i class="fas fa-arrow-right"></i> 下一个环节（评委评分）
              </button>
            </template>

            <!-- 答辩环节阶段 (仅 needs_defense 时显示) -->
            <template v-else-if="session.stage === 'DEFENSE'">
              <button
                class="next-phase-btn flex-1 text-white py-4 rounded-lg font-bold hover:opacity-90 transition-all flex items-center justify-center gap-3"
                :disabled="isFinished"
                @click="changeStage('JURY')"
              >
                <i class="fas fa-arrow-right"></i> 下一个环节（评委评分）
              </button>
            </template>

            <!-- 评委评分阶段 -->
            <template v-else-if="session.stage === 'JURY'">
              <button
                v-if="schedule?.needs_defense"
                class="bg-gray-900 text-white px-6 py-4 rounded-lg font-bold hover:bg-black transition-all flex items-center justify-center gap-3"
                :disabled="isFinished"
                @click="changeStage('DEFENSE')"
              >
                <i class="fas fa-arrow-left"></i> 回到答辩环节
              </button>
              <button
                v-else
                class="bg-gray-900 text-white px-6 py-4 rounded-lg font-bold hover:bg-black transition-all flex items-center justify-center gap-3"
                :disabled="isFinished"
                @click="changeStage('PRESENTING')"
              >
                <i class="fas fa-arrow-left"></i> 回到答辩陈述
              </button>
              <button
                class="next-phase-btn flex-1 text-white py-4 rounded-lg font-bold hover:opacity-90 transition-all flex items-center justify-center gap-3"
                :disabled="isFinished || scoringProgress.scored < scoringProgress.total"
                @click="nextTeam"
              >
                <i class="fas fa-arrow-right"></i> 下一组
              </button>
            </template>

            <!-- 已完成 -->
            <template v-else-if="session.stage === 'FINISHED'">
              <div class="flex-1 text-center py-4 text-green-600 font-bold flex items-center justify-center gap-3">
                <i class="fas fa-check-circle text-xl"></i>
                <span>全部队伍答辩完成</span>
              </div>
            </template>
          </div>
        </div>
      </div>

      <!-- 右侧：队伍列表 (4列) -->
      <div class="col-span-12 lg:col-span-4">
        <div class="card flex flex-col h-full">
          <div class="px-5 py-4 border-b border-gray-100 flex justify-between items-center bg-gray-50/50 rounded-t-lg">
            <h3 class="font-bold text-sm text-gray-700">队伍列表</h3>
            <span class="text-[11px] text-blue-600 font-bold">共 {{ teams.length }} 组</span>
          </div>
          <div class="team-list-container flex-1 overflow-y-auto">
            <div
              v-for="(team, index) in teams"
              :key="team.id"
              class="team-item p-4 border-b border-gray-50 flex items-center justify-between transition-all"
              :class="{
                'opacity-50 bg-gray-50/30': index < (session?.current_team_index || 0),
                'active': index === session?.current_team_index
              }"
            >
              <div class="flex items-center gap-3">
                <span class="text-xs font-bold w-6 h-6 rounded flex items-center justify-center"
                  :class="index < (session?.current_team_index || 0) ? 'bg-green-100 text-green-600' : index === session?.current_team_index ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-400'">
                  {{ team.team_number }}
                </span>
                <div>
                  <p class="text-sm font-semibold" :class="index < (session?.current_team_index || 0) ? 'text-gray-400 line-through' : index === session?.current_team_index ? 'text-gray-900 font-bold' : 'text-gray-600'">
                    {{ team.work_title }}
                  </p>
                  <p class="text-[10px] text-gray-400">{{ getTeamStatus(team.status) }}</p>
                </div>
              </div>
              <div v-if="index < (session?.current_team_index || 0)">
                <i class="fas fa-check-circle text-green-500"></i>
              </div>
              <div v-else-if="index === session?.current_team_index">
                <span class="text-[10px] bg-blue-100 text-blue-600 px-2 py-0.5 rounded font-bold">答辩中</span>
              </div>
              <div v-if="team.final_score !== null && team.final_score !== undefined" class="font-bold text-blue-600 text-sm">
                {{ team.final_score }}
              </div>
              <div v-else class="text-gray-400 text-sm">--</div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 评分弹窗 -->
    <div v-if="showScoreModal" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="showScoreModal = false">
      <div class="bg-white rounded-2xl shadow-2xl w-[90%] max-w-[500px] overflow-hidden">
        <div class="bg-indigo-600 text-white px-6 py-4 flex justify-between items-center">
          <h3 class="text-xl font-bold">评委评分 - {{ currentTeam?.work_title || '' }}</h3>
          <button @click="showScoreModal = false" class="text-2xl hover:opacity-80">×</button>
        </div>
        <div class="p-6">
          <template v-if="!schedule?.score_dimensions || schedule.score_dimensions.length === 0">
            <p class="text-gray-600 mb-4 font-bold text-center">请输入本组总分（0-100分）</p>
            <input v-model.number="teacherScore" type="number" min="0" max="100" class="w-full text-center text-4xl font-black border-2 border-indigo-300 rounded-xl py-4 focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500">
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
              <span class="text-lg font-bold text-gray-700">总分：{{ calculatedTeacherScore }}分</span>
            </div>
          </template>
          <div class="flex gap-4 pt-6">
            <button @click="showScoreModal = false" class="flex-1 px-4 py-3 bg-gray-200 text-gray-700 rounded-xl font-bold hover:bg-gray-300 transition-colors">取消</button>
            <button @click="submitTeacherScore" class="flex-1 px-4 py-3 bg-indigo-600 text-white rounded-xl font-bold hover:bg-indigo-700 transition-colors">提交评分</button>
          </div>
        </div>
      </div>
    </div>

    <!-- 确认弹窗 -->
    <div v-if="showConfirmModal" class="modal-overlay">
      <div class="modal-content text-center">
        <i class="fas fa-clock text-4xl text-blue-500 mb-4"></i>
        <h3 class="text-lg font-bold mb-2">时间到！</h3>
        <p class="text-gray-500 mb-4">{{ confirmCountdown }}秒后自动进入下一环节</p>
        <div class="flex gap-3 justify-center">
          <button class="px-6 py-2 border border-gray-200 rounded-lg hover:bg-gray-50 transition-all" @click="cancelProceed">取消</button>
          <button class="px-6 py-2 bg-blue-600 text-white rounded-lg font-bold hover:bg-blue-700 transition-all" @click="confirmProceed">确认进入</button>
        </div>
      </div>
    </div>

    <!-- 分数结果弹窗 -->
    <div v-if="showScoreResultModal" class="modal-overlay">
      <div class="modal-content score-result-modal">
        <template v-if="currentTeamScore?.isFinal">
          <h3 class="text-lg font-bold mb-4 text-center">全部队伍答辩完成！</h3>
          <div class="rankings-list max-h-80 overflow-y-auto">
            <div v-for="(item, index) in currentTeamScore.rankings" :key="index" class="ranking-item flex items-center justify-between p-3 rounded-lg mb-2" :class="{ 'bg-yellow-100': index === 0, 'bg-yellow-50': index === 1 || index === 2, 'bg-gray-50': index > 2 }">
              <div class="flex items-center gap-3">
                <span class="font-bold w-8" :class="index === 0 ? 'text-yellow-600' : 'text-gray-500'">第{{ index + 1 }}名</span>
                <span class="font-medium">{{ item.work_title }}</span>
              </div>
              <span class="font-bold text-blue-600 text-lg">{{ item.avg_score ? item.avg_score.toFixed(1) : '--' }}</span>
            </div>
          </div>
          <div class="mt-4 text-center">
            <button class="px-6 py-2 bg-blue-600 text-white rounded-lg font-bold hover:bg-blue-700 transition-all" @click="showScoreResultModal = false; finishDefense()">结束答辩</button>
          </div>
        </template>
        <template v-else>
          <h3 class="text-lg font-bold mb-2 text-center">{{ currentTeamScore?.team?.work_title }} - 评分结果</h3>
          <div class="score-result-list max-h-60 overflow-y-auto mb-4">
            <div v-for="s in currentTeamScore?.scores" :key="s.jury_name" class="flex justify-between items-center p-3 bg-gray-50 rounded-lg mb-2">
              <span class="font-medium text-gray-700">{{ s.jury_name }}</span>
              <span class="font-bold text-blue-600 text-lg">{{ s.score }}</span>
            </div>
            <div class="text-center p-4 bg-blue-50 rounded-lg">
              <span class="text-gray-600">平均分：</span>
              <span class="font-bold text-blue-600 text-xl">{{ currentTeamScore?.average?.toFixed(1) }}</span>
            </div>
          </div>
          <div class="text-center">
            <button v-if="currentTeamScore?.isFinal" class="px-6 py-2 bg-green-600 text-white rounded-lg font-bold hover:bg-green-700 transition-all" @click="showScoreResultModal = false; finishDefense()">
              结束答辩
            </button>
            <button v-else class="px-6 py-2 bg-blue-600 text-white rounded-lg font-bold hover:bg-blue-700 transition-all" @click="startNextTeamCountdown()">
              {{ nextTeamCountdown > 0 ? nextTeamCountdown + '秒后进入下一组' : '下一组' }}
            </button>
          </div>
        </template>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { defenseAPI } from '@/api'
import { useSocket, SocketEvents } from '@/utils/socket'

const route = useRoute()
const router = useRouter()
const { connect, on, off } = useSocket()

const scheduleId = parseInt(route.params.id)
const schedule = ref(null)
const session = ref(null)
const teams = ref([])
const timer = ref({ running: false, remaining: 0, endTime: null })
const teacherScore = ref(null)
const teacherComment = ref('')
const dimensionScores = ref([])
const showScoreModal = ref(false)
const showScoreResultModal = ref(false)
const nextTeamCountdown = ref(0)
let nextTeamTimer = null

function startNextTeamCountdown() {
  if (nextTeamCountdown.value > 0) {
    clearInterval(nextTeamTimer)
    nextTeamCountdown.value = 0
    proceedToNextTeam()
  } else {
    nextTeamCountdown.value = 10
    nextTeamTimer = setInterval(() => {
      nextTeamCountdown.value--
      if (nextTeamCountdown.value <= 0) {
        clearInterval(nextTeamTimer)
        proceedToNextTeam()
      }
    }, 1000)
  }
}
const currentTeamScore = ref(null)
const showConfirmModal = ref(false)
const confirmCountdown = ref(10)
let confirmTimer = null

const currentTeam = computed(() => {
  if (!session.value || teams.value.length === 0) return null
  const idx = session.value.current_team_index
  return teams.value[idx] || null
})

const currentStage = computed(() => session.value?.stage || 'WAITING')

const stageName = computed(() => {
  const map = { 'PRESENTING': 'PPT讲解', 'DEFENSE': '答辩环节', 'JURY': '教师提问', 'FINISHED': '已完成', 'WAITING': '等待开始' }
  return map[session.value?.stage] || '等待开始'
})

const stageClass = computed(() => {
  const map = {
    'PRESENTING': 'bg-gray-900 text-white',
    'DEFENSE': 'bg-indigo-600 text-white',
    'JURY': 'bg-purple-600 text-white',
    'FINISHED': 'bg-green-500 text-white',
    'WAITING': 'bg-gray-100 text-gray-500'
  }
  return map[currentStage.value] || 'bg-gray-100 text-gray-500'
})

const timerLabel = computed(() => {
  // 后端存储的是秒，前端表单输入是分钟，所以显示时需要除以60
  const defenseTime = Math.round((schedule.value?.defense_time || 300) / 60)
  const presentingTime = Math.round((schedule.value?.presenting_time || 600) / 60)
  const scoringTime = Math.round((schedule.value?.scoring_time || 60) / 60)
  return session.value?.stage === 'PRESENTING' ? `PPT讲解倒计时 (限时${presentingTime}分钟)` :
         session.value?.stage === 'DEFENSE' ? `答辩环节倒计时 (限时${defenseTime}分钟)` :
         session.value?.stage === 'JURY' ? `教师提问倒计时 (限时${scoringTime}分钟)` : '倒计时'
})

const scoringProgress = computed(() => {
  if (!session.value) return { total: 0, scored: 0, scores: [] }
  return session.value.scoring_progress || { total: 0, scored: 0, scores: [] }
})

const scoringPercent = computed(() => {
  const { total, scored } = scoringProgress.value
  return total > 0 ? Math.round((scored / total) * 100) : 0
})

const isFinished = computed(() => session.value?.stage === 'FINISHED')

// CSS 变量
const cssVars = {
  '--primary-blue': '#1B63F2',
  '--bg-body': '#F5F7FA',
  '--text-main': '#1F2329',
  '--text-second': '#646A73',
  '--border-color': '#E5E6EB'
}

function formatMembers(members) {
  if (!members || !Array.isArray(members)) return ''
  return members.map(m => m.name || m.student_id).join('、')
}

function formatTime(seconds) {
  const s = seconds || 0
  const m = Math.floor(s / 60)
  const sec = s % 60
  return `${m.toString().padStart(2, '0')}:${sec.toString().padStart(2, '0')}`
}

function getTeamStatus(status) {
  const map = { 'PENDING': '待答辩', 'PRESENTING': '答辩中', 'SCORED': '已评分', 'FINISHED': '已完成' }
  return map[status] || status
}

// 多维度评分总分计算
const calculatedTeacherScore = computed(() => {
  if (!schedule.value?.score_dimensions || schedule.value.score_dimensions.length === 0) {
    return teacherScore.value || 0
  }
  return dimensionScores.value.reduce((sum, dim) => sum + (dim.score || 0) * (dim.weight / 100), 0)
})

// 打开评分弹窗
function openScoreModal() {
  if (schedule.value?.score_dimensions && schedule.value.score_dimensions.length > 0) {
    dimensionScores.value = schedule.value.score_dimensions.map(dim => ({
      name: dim.name,
      weight: dim.weight,
      score: 0
    }))
  }
  teacherScore.value = null
  teacherComment.value = ''
  showScoreModal.value = true
}

// 返回上一页
function goBack() {
  router.push('/defense')
}

async function loadData() {
  try {
    const schedData = await defenseAPI.getSchedule(scheduleId)
    schedule.value = schedData
    
    // 拿到 class_id 后加入房间
    if (schedData?.class_id) {
      connect({ classId: schedData.class_id, role: 'teacher' })
    }

    const teamsData = await defenseAPI.getTeams(scheduleId)
    teams.value = teamsData || []
    if (schedData.status === 'IN_PROGRESS') {
      try {
        const sessData = await defenseAPI.createSession(scheduleId)
        if (sessData && sessData.id) {
          const detail = await defenseAPI.getSession(sessData.id)
          session.value = detail
          if (detail.timer) {
            timer.value = { running: false, remaining: 0, endTime: null }

            if (detail.timer && detail.timer.running && detail.timer.remaining > 0) {
              timer.value.running = true
              timer.value.remaining = detail.timer.remaining
              timer.value.endTime = detail.timer.end_time
              startCountdown()
            } else if (detail.stage === 'PRESENTING' && detail.presenting_end_time) {
              timer.value.running = true
              timer.value.endTime = detail.presenting_end_time
              startCountdown()
            } else if (detail.stage === 'JURY' && detail.scoring_end_time) {
              const duration = schedule.value?.scoring_time || 60
              timer.value.running = true
              timer.value.remaining = duration
              timer.value.endTime = detail.scoring_end_time
              startCountdown()

              if (session.value?.stage !== 'JURY') {
                setTimeout(() => { openScoreModal() }, 500)
              }
            }
          }
        }
      } catch (e) { console.log('现场可能不存在:', e) }
    }
  } catch (error) { console.error('加载失败:', error) }
}

let timerInterval = null

function startCountdown() {
  if (timerInterval) clearInterval(timerInterval)
  const updateTimer = () => {
    if (timer.value.running) {
      if (timer.value.remaining > 0) timer.value.remaining--
      if (timer.value.remaining <= 0) {
        timer.value.running = false
        timer.value.remaining = 0
        clearInterval(timerInterval)
        showConfirmModal.value = true
        confirmCountdown.value = 10
        confirmTimer = setInterval(() => {
          confirmCountdown.value--
          if (confirmCountdown.value <= 0) {
            clearInterval(confirmTimer)
            showConfirmModal.value = false
            confirmProceed()
          }
        }, 1000)
      }
    }
  }
  if (timer.value.running && timer.value.remaining > 0) timerInterval = setInterval(updateTimer, 1000)
}

async function startDefense() {
  try {
    const sessionData = await defenseAPI.createSession(scheduleId)
    if (sessionData && sessionData.id) session.value = await defenseAPI.getSession(sessionData.id)
    await loadData()
  } catch (error) { console.error('开始答辩失败:', error) }
}

async function startTimer() {
  if (isFinished.value) return
  try { await defenseAPI.startTimer(session.value.id); await loadData() } catch (error) { console.error('开始计时失败:', error) }
}

async function stopTimer() {
  if (isFinished.value) return
  try { await defenseAPI.stopTimer(session.value.id); await loadData() } catch (error) { console.error('停止计时失败:', error) }
}

async function changeStage(stage) {
  try {
    await defenseAPI.changeStage(session.value.id, stage)
    const detail = await defenseAPI.getSession(session.value.id)
    session.value = detail

    if (stage === "PRESENTING" && detail.presenting_end_time) {
      const duration = schedule.value?.presenting_time || 600
      timer.value = { running: true, remaining: duration, endTime: detail.presenting_end_time }
      startCountdown()
    } else if (stage === "DEFENSE" && detail.defense_end_time) {
      const duration = schedule.value?.defense_time || 300
      timer.value = { running: true, remaining: duration, endTime: detail.defense_end_time }
      startCountdown()
    } else if (stage === "JURY" && detail.scoring_end_time) {
      const duration = schedule.value?.scoring_time || 60
      timer.value = { running: true, remaining: duration, endTime: detail.scoring_end_time }
      startCountdown()
    }

    await loadData()
  } catch (error) { console.error('切换阶段失败:', error) }
}

async function nextTeam() {
  const isLastTeam = session.value?.current_team_index >= teams.value.length - 1

  try {
    const scores = await defenseAPI.getScores(session.value.id, currentTeam.value.id)
    if (scores && scores.length > 0) {
      currentTeamScore.value = {
        team: currentTeam.value,
        scores: scores,
        average: scores.reduce((a, b) => a + (b.score || 0), 0) / scores.length,
        isFinal: isLastTeam
      }
      showScoreResultModal.value = true
      if (!isLastTeam) {
        setTimeout(() => startNextTeamCountdown(), 1000)
      }
      return
    }
  } catch (e) { console.log('获取分数失败:', e) }

  await proceedToNextTeam()
}

async function proceedToNextTeam() {
  if (nextTeamTimer) clearInterval(nextTeamTimer)
  nextTeamCountdown.value = 0
  showScoreResultModal.value = false
  try {
    await defenseAPI.nextTeam(session.value.id)
    await loadData()
    if (session.value?.stage === 'PRESENTING' && timer.value.endTime) {
      timer.value.running = true
      startCountdown()
    }
  } catch (error) { console.error('下一组失败:', error) }
}

async function confirmProceed() {
  showConfirmModal.value = false
  if (confirmTimer) clearInterval(confirmTimer)

  const isLastTeam = session.value?.current_team_index >= teams.value.length - 1

  if (isLastTeam && session.value?.stage === 'JURY') {
    try {
      const rankings = await defenseAPI.getRankings(session.value.id)
      currentTeamScore.value = { rankings: rankings, isFinal: true }
      showScoreResultModal.value = true
      if (!currentTeamScore.value?.isFinal) {
        setTimeout(() => startNextTeamCountdown(), 1000)
      }
      return
    } catch (e) { console.log('获取排名失败:', e) }
  }

  if (session.value?.stage === 'PRESENTING') {
    changeStage('JURY')
  } else if (session.value?.stage === 'JURY') {
    nextTeam()
  }
}

async function submitTeacherScore() {
  if (!session.value || !currentTeam.value) return
  const hasDimensions = schedule.value?.score_dimensions && schedule.value.score_dimensions.length > 0
  const finalScore = hasDimensions ? calculatedTeacherScore.value : teacherScore.value
  if (!hasDimensions && (finalScore < 0 || finalScore > 100)) {
    alert('分数必须在0-100之间')
    return
  }
  try {
    await defenseAPI.submitScore(session.value.id, {
      team_id: currentTeam.value.id,
      score: finalScore,
      dimension_scores: hasDimensions ? dimensionScores.value : undefined
    })
    showScoreModal.value = false
    teacherScore.value = null
    teacherComment.value = ''
    dimensionScores.value = []
    await loadData()
  } catch (error) {
    const detail = error?.response?.data?.detail || '评分提交失败'
    if (detail === '当前不是评分阶段') {
      showScoreModal.value = false
      alert('已过了评分时间，无法提交评分')
    } else {
      alert(detail)
    }
  }
}

function cancelProceed() {
  showConfirmModal.value = false
  if (confirmTimer) clearInterval(confirmTimer)
}

async function finishDefense() {
  try {
    await defenseAPI.changeStage(session.value.id, 'FINISHED')
    await loadData()
  } catch (error) { console.error('结束答辩失败:', error) }
}

function openScreen() { window.open(`/defense/screen?schedule=${scheduleId}&preview=1`, '_blank') }

function handleSocketUpdate(data) {
  if (data.action === 'timer_started' || data.action === 'timer_stopped') {
    defenseAPI.getSession(session.value.id).then(detail => {
      if (detail.timer) {
        timer.value = { running: false, remaining: 0, endTime: null }
        if (detail.timer && detail.timer.running && detail.timer.remaining > 0) {
          timer.value.running = true
          timer.value.remaining = detail.timer.remaining
          timer.value.endTime = detail.timer.end_time
          startCountdown()
        }
      }
      if (!detail.timer?.running) { timer.value.running = false; if (timerInterval) clearInterval(timerInterval) }
    }).catch(console.error)
  } else { loadData() }

  // 当阶段切换到JURY时，自动打开评分弹窗
  if (data.action === 'stage_changed' && data.stage === 'JURY') {
    setTimeout(() => { openScoreModal() }, 500)
  }
}

onMounted(() => { connect({ classId: 0, role: 'teacher' }); on(SocketEvents.DEFENSE_UPDATE, handleSocketUpdate); loadData() })
onUnmounted(() => { off(SocketEvents.DEFENSE_UPDATE, handleSocketUpdate); if (timerInterval) clearInterval(timerInterval) })
</script>

<style scoped>
:root {
  --primary-blue: #1B63F2;
  --bg-body: #F5F7FA;
  --text-main: #1F2329;
  --text-second: #646A73;
  --border-color: #E5E6EB;
}

.min-h-screen {
  background-color: var(--bg-body);
  color: var(--text-main);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}

.card {
  background: #fff;
  border-radius: 8px;
  border: 1px solid var(--border-color);
}

/* 倒计时巨型数字 */
.timer-display {
  font-family: 'Monaco', 'Courier New', monospace;
  font-variant-numeric: tabular-nums;
  color: var(--text-main);
  font-weight: 800;
}

.timer-display.warning {
  color: #ef4444;
}

/* 列表滚动 */
.team-list-container {
  max-height: calc(100vh - 450px);
  overflow-y: auto;
}

.team-item.active {
  border-left: 4px solid var(--primary-blue);
  background: rgba(27, 99, 242, 0.04);
}

/* 下一环节按钮特殊样式 */
.next-phase-btn {
  background: linear-gradient(135deg, #1B63F2 0%, #0D47A1 100%);
  box-shadow: 0 4px 12px rgba(27, 99, 242, 0.3);
}
.next-phase-btn:disabled {
  background: #ccc;
  box-shadow: none;
  cursor: not-allowed;
}

/* 弹窗样式 */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal-content {
  background: white;
  border-radius: 12px;
  padding: 24px;
  width: 90%;
  max-width: 450px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.2);
}

.score-result-modal {
  max-width: 500px;
}

.score-input {
  font-size: 24px;
  font-weight: 700;
}

/* 排名列表 */
.rankings-list {
  max-height: 350px;
  overflow-y: auto;
}

.ranking-item {
  transition: all 0.2s;
}

/* 滚动条 */
.team-list-container::-webkit-scrollbar {
  width: 6px;
}

.team-list-container::-webkit-scrollbar-track {
  background: #f5f5f5;
  border-radius: 3px;
}

.team-list-container::-webkit-scrollbar-thumb {
  background: #ddd;
  border-radius: 3px;
}

.team-list-container::-webkit-scrollbar-thumb:hover {
  background: #bbb;
}
</style>
