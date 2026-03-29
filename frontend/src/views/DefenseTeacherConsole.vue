<template>
  <div class="min-h-screen" :style="cssVars">
    <!-- 顶部导航 -->
    <header class="h-16 bg-white border-b px-6 flex items-center justify-between sticky top-0 z-10">
      <div class="flex items-center gap-4">
        <button class="text-gray-400 hover:text-blue-600 transition-colors" @click="goBack">
          <i class="fas fa-arrow-left"></i>
        </button>
        <div class="h-4 w-[1px] bg-gray-300"></div>
        <div>
          <span class="text-sm text-gray-500">答辩管理 / </span>
          <span class="text-sm font-semibold text-gray-800">{{ schedule?.title || '教师控制台' }}</span>
        </div>
      </div>
      <div class="flex items-center gap-6">
        <div class="flex items-center gap-2">
          <div class="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
          <span class="text-xs text-gray-500">服务状态：已连接</span>
        </div>
        <div class="flex items-center gap-3 border-l pl-6">
          <span class="text-sm font-bold text-gray-800">{{ currentUser?.name || currentUser?.username }} ({{ currentUser?.role === 'ADMIN' || schedule?.host_user_id === currentUser?.id ? '主持人' : '评委' }})</span>
          <img v-if="currentUser?.avatar" :src="currentUser.avatar" class="w-8 h-8 rounded-full border">
          <img v-else src="https://api.dicebear.com/7.x/avataaars/svg?seed=Felix" class="w-8 h-8 rounded-full border">
        </div>
      </div>
    </header>

    <div class="p-6 max-w-[1600px] mx-auto grid grid-cols-12 gap-6">
      <!-- 左侧：执行核心 (8列) -->
      <div class="col-span-12 lg:col-span-8 space-y-6">

        <!-- 1. 当前环节状态指示 (流程条) -->
        <div class="card p-4">
          <div class="flex items-center justify-between px-10 relative">
            <!-- 线条背景 -->
            <div class="absolute top-1/2 left-0 w-full h-[2px] bg-gray-100 -translate-y-1/2 z-0"></div>

            <!-- 步骤1: 等待进入 -->
            <div class="relative z-10 flex flex-col items-center gap-2">
              <div class="w-8 h-8 rounded-full flex items-center justify-center text-xs shadow-lg"
                :class="currentStage !== 'WAITING' ? 'bg-blue-600 text-white shadow-blue-100' : 'bg-white border-2 border-gray-200 text-gray-400'">
                1
              </div>
              <span class="text-xs font-bold" :class="currentStage !== 'WAITING' ? 'text-blue-600' : 'text-gray-400'">等待进入</span>
            </div>

            <!-- 步骤2: PPT讲解 -->
            <div class="relative z-10 flex flex-col items-center gap-2">
              <div class="w-8 h-8 rounded-full flex items-center justify-center text-xs shadow-lg"
                :class="currentStage === 'PRESENTING' || currentStage === 'DEFENSE' || currentStage === 'JURY' || currentStage === 'FINISHED' ? 'bg-blue-600 text-white shadow-blue-100' : 'bg-white border-2 border-gray-200 text-gray-400'">
                2
              </div>
              <span class="text-xs font-bold" :class="currentStage === 'PRESENTING' || currentStage === 'DEFENSE' || currentStage === 'JURY' || currentStage === 'FINISHED' ? 'text-blue-600' : 'text-gray-400'">PPT讲解</span>
            </div>

            <!-- 步骤3: 答辩环节 (仅needs_defense) -->
            <template v-if="schedule?.needs_defense">
              <div class="relative z-10 flex flex-col items-center gap-2">
                <div class="w-8 h-8 rounded-full flex items-center justify-center text-xs shadow-lg"
                  :class="currentStage === 'DEFENSE' || currentStage === 'JURY' || currentStage === 'FINISHED' ? 'bg-blue-600 text-white shadow-blue-100' : 'bg-white border-2 border-gray-200 text-gray-400'">
                  3
                </div>
                <span class="text-xs font-medium" :class="currentStage === 'DEFENSE' || currentStage === 'JURY' || currentStage === 'FINISHED' ? 'text-blue-600' : 'text-gray-400'">答辩环节</span>
              </div>
            </template>

            <!-- 步骤4: 评审打分 -->
            <div class="relative z-10 flex flex-col items-center gap-2">
              <div class="w-8 h-8 rounded-full flex items-center justify-center text-xs shadow-lg"
                :class="currentStage === 'FINISHED' ? 'bg-blue-600 text-white shadow-blue-100' : 'bg-white border-2 border-gray-200 text-gray-400'">
                {{ schedule?.needs_defense ? '4' : '3' }}
              </div>
              <span class="text-xs font-medium" :class="currentStage === 'FINISHED' ? 'text-blue-600' : 'text-gray-400'">评审打分</span>
            </div>

            <!-- 步骤5: 答辩结束 -->
            <div class="relative z-10 flex flex-col items-center gap-2">
              <div class="w-8 h-8 rounded-full flex items-center justify-center text-xs shadow-lg"
                :class="currentStage === 'FINISHED' ? 'bg-green-600 text-white shadow-green-100' : 'bg-white border-2 border-gray-200 text-gray-400'">
                <i class="fas fa-check-double text-[10px]" :class="currentStage === 'FINISHED' ? '' : 'text-gray-400'"></i>
              </div>
              <span class="text-xs font-medium" :class="currentStage === 'FINISHED' ? 'text-green-600' : 'text-gray-400'">答辩结束</span>
            </div>
          </div>
        </div>

        <!-- 2. 主展示区：队伍信息与计时 -->
        <div class="card overflow-hidden">
          <div class="flex h-[320px]">
            <!-- 队伍卡片 -->
            <div class="w-1/2 p-8 border-r border-gray-100">
              <div class="mb-6">
                <span class="text-[10px] bg-blue-600 text-white px-2 py-0.5 rounded font-bold uppercase tracking-wider">当前正在答辩</span>
                <h2 class="text-2xl font-black mt-2 text-gray-900">第 {{ currentTeam?.team_number || '-' }} 组：{{ currentTeam?.work_title || '等待中...' }}</h2>
              </div>
              <div class="space-y-4">
                <div>
                  <p class="text-[11px] text-gray-400 font-bold mb-2 uppercase tracking-tighter">答辩成员名单</p>
                  <div class="grid grid-cols-1 gap-2">
                    <div v-for="member in currentTeam?.members" :key="member.id" class="flex items-center justify-between bg-gray-50 px-3 py-2 rounded border border-gray-100">
                      <span class="text-sm font-bold text-gray-700">
                        {{ member.name }}
                        <span v-if="member.is_leader" class="ml-2 px-1.5 py-0.5 bg-blue-100 text-blue-600 text-[9px] rounded">组长</span>
                      </span>
                      <span class="text-xs font-mono text-gray-500 tracking-wider">{{ member.student_id }}</span>
                    </div>
                    <div v-if="!currentTeam?.members?.length" class="text-sm text-gray-400">暂无成员信息</div>
                  </div>
                </div>
              </div>
            </div>
            <!-- 计时器大区 -->
            <div class="w-1/2 flex flex-col items-center justify-center bg-gray-50/50">
              <div class="text-[96px] timer-display" :class="{ warning: currentTimer <= 30 && currentTimer > 0 }">
                {{ formatTime(currentTimer) }}
              </div>
              <p class="text-xs text-gray-400 font-medium -mt-2 mb-6">当前环节：{{ stageName }} ({{ timerLabel }})</p>
              <div class="flex gap-4">
                <button
                  v-if="!timerRunning"
                  @click="startTimer"
                  class="bg-gray-900 text-white px-8 py-3 rounded font-bold hover:bg-black transition-all flex items-center gap-3"
                  :disabled="currentStage === 'FINISHED' || !currentTeam"
                >
                  <i class="fas fa-play"></i> 开始计时
                </button>
                <button
                  v-if="timerRunning"
                  @click="pauseTimer"
                  class="bg-orange-500 text-white px-8 py-3 rounded font-bold hover:bg-orange-600 transition-all flex items-center gap-3"
                >
                  <i class="fas fa-pause"></i> 暂停计时
                </button>
                <button
                  v-if="!timerRunning && timerPaused"
                  @click="resumeTimer"
                  class="bg-green-500 text-white px-8 py-3 rounded font-bold hover:bg-green-600 transition-all flex items-center gap-3"
                >
                  <i class="fas fa-play"></i> 继续计时
                </button>
                <button
                  @click="resetTimer"
                  class="bg-white text-red-600 border border-red-200 px-6 py-3 rounded font-bold hover:bg-red-50 transition-all"
                >
                  <i class="fas fa-undo"></i> 重置
                </button>
              </div>
            </div>
          </div>
        </div>

        <!-- 3. 环节控制区 - 只有主持人可见 -->
        <div v-if="isHost" class="flex gap-4">
          <div class="grid grid-cols-5 gap-4 flex-1">
            <button
              class="phase-card p-4 rounded-lg text-left hover:shadow-md transition-all group"
              :class="{ active: currentStage === 'WAITING' }"
              @click="changeStage('PRESENTING')"
              :disabled="!isHost || currentStage === 'FINISHED'"
            >
              <div class="flex items-center justify-between mb-1">
                <i class="fas fa-sign-in-alt text-gray-400 group-hover:text-blue-500 phase-icon"></i>
                <span class="text-[9px]" :class="currentStage === 'WAITING' ? 'text-blue-500' : 'text-gray-400'">F1</span>
              </div>
              <p class="text-sm font-bold">进入答辩</p>
            </button>
            <button
              class="phase-card p-4 rounded-lg text-left hover:shadow-md transition-all group"
              :class="{ active: currentStage === 'PRESENTING' }"
              @click="changeStage('PRESENTING')"
              :disabled="!isHost || currentStage === 'FINISHED'"
            >
              <div class="flex items-center justify-between mb-1">
                <i class="fas fa-desktop text-gray-400 group-hover:text-blue-500 phase-icon"></i>
                <span class="text-[9px]" :class="currentStage === 'PRESENTING' ? 'text-blue-500' : 'text-gray-400'">F2</span>
              </div>
              <p class="text-sm font-bold">PPT讲解</p>
            </button>
            <button
              v-if="schedule?.needs_defense"
              class="phase-card p-4 rounded-lg text-left hover:shadow-md transition-all group"
              :class="{ active: currentStage === 'DEFENSE' }"
              @click="changeStage('DEFENSE')"
              :disabled="!isHost || currentStage === 'FINISHED'"
            >
              <div class="flex items-center justify-between mb-1">
                <i class="fas fa-user-check text-gray-400 group-hover:text-blue-500 phase-icon"></i>
                <span class="text-[9px]" :class="currentStage === 'DEFENSE' ? 'text-blue-500' : 'text-gray-400'">F3</span>
              </div>
              <p class="text-sm font-bold">答辩环节</p>
            </button>
            <button
              class="phase-card p-4 rounded-lg text-left hover:shadow-md transition-all group"
              :class="{ active: currentStage === 'JURY' }"
              @click="changeStage('JURY')"
              :disabled="!isHost || currentStage === 'FINISHED'"
            >
              <div class="flex items-center justify-between mb-1">
                <i class="fas fa-comments text-gray-400 group-hover:text-blue-500 phase-icon"></i>
                <span class="text-[9px]" :class="currentStage === 'JURY' ? 'text-blue-500' : 'text-gray-400'">{{ schedule?.needs_defense ? 'F4' : 'F3' }}</span>
              </div>
              <p class="text-sm font-bold">评审打分</p>
            </button>
            <button
              class="phase-card p-4 rounded-lg text-left hover:shadow-md transition-all group"
              :class="{ active: currentStage === 'FINISHED' }"
              @click="changeStage('FINISHED')"
              :disabled="!isHost || currentStage === 'FINISHED'"
            >
              <div class="flex items-center justify-between mb-1">
                <i class="fas fa-check-double text-gray-400 group-hover:text-blue-500 phase-icon"></i>
                <span class="text-[9px]" :class="currentStage === 'FINISHED' ? 'text-blue-500' : 'text-gray-400'">{{ schedule?.needs_defense ? 'F5' : 'F4' }}</span>
              </div>
              <p class="text-sm font-bold">答辩结束</p>
            </button>
          </div>
          <!-- 下一个环节主按钮 -->
          <button
            v-if="isHost"
            class="next-phase-btn w-48 text-white rounded-lg flex flex-col items-center justify-center hover:opacity-90 transition-all active:scale-95"
            :disabled="!isHost || currentStage === 'FINISHED'"
            @click="nextStage"
          >
            <span class="text-[10px] opacity-70 mb-1">Next Step</span>
            <span class="text-base font-bold flex items-center gap-2">
              下一环节 <i class="fas fa-chevron-right text-xs"></i>
            </span>
            <span class="text-[10px] mt-1 px-2 py-0.5 bg-white/20 rounded">Space 空格键</span>
          </button>
        </div>
      </div>

      <!-- 右侧：队列与全局控制 (4列) -->
      <div class="col-span-12 lg:col-span-4 space-y-6">

        <!-- 队列卡片 -->
        <div class="card flex flex-col h-[520px]">
          <div class="px-5 py-4 border-b border-gray-100 flex justify-between items-center bg-gray-50/50 rounded-t-lg">
            <h3 class="font-bold text-sm text-gray-700">答辩队列</h3>
            <span class="text-[11px] text-blue-600 font-bold">进度 {{ completedTeams }}/{{ teams.length }}</span>
          </div>
          <div class="team-list-container flex-1">
            <div
              v-for="(team, index) in teams"
              :key="team.id"
              class="team-item p-4 border-b border-gray-50 flex items-center justify-between transition-all cursor-pointer"
              :class="{
                'opacity-50 bg-gray-50/30': index < session?.current_team_index,
                'active': index === session?.current_team_index,
                'hover:bg-gray-50': index > session?.current_team_index,
                'dragging': dragIndex === index
              }"
              draggable="true"
              @click="showTeamDetail(team)"
              @dragstart="handleDragStart($event, index)"
              @dragend="handleDragEnd"
              @dragover="handleDragOver($event, index)"
              @drop="handleDrop($event, index)"
            >
              <div class="flex items-center gap-3">
                <span class="text-xs font-bold w-4" :class="index < session?.current_team_index ? 'text-green-500' : index === session?.current_team_index ? 'text-blue-600' : 'text-gray-400'">
                  {{ String(index + 1).padStart(2, '0') }}
                </span>
                <p class="text-sm font-semibold text-ellipsis overflow-hidden whitespace-nowrap" :class="index < session?.current_team_index ? 'text-gray-500 line-through' : index === session?.current_team_index ? 'text-gray-900 font-bold' : 'text-gray-600'">
                  {{ team.work_title }}
                </p>
              </div>
              <div v-if="index < session?.current_team_index">
                <i class="fas fa-check-circle text-green-500"></i>
              </div>
              <div v-else-if="index === session?.current_team_index">
                <span class="text-[10px] bg-blue-100 text-blue-600 px-2 py-0.5 rounded font-bold">答辩中</span>
              </div>
              <div v-else>
                <i class="fas fa-ellipsis-h text-gray-300"></i>
              </div>
            </div>
          </div>
          <!-- 底部操作区 -->
          <div class="p-4 border-t bg-gray-50/50">
            <!-- 答辩已结束 -->
            <button
              v-if="currentStage === 'FINISHED'"
              class="w-full bg-green-600 text-white py-3 rounded font-bold shadow-lg transition-all flex items-center justify-center gap-3"
              @click="goBack"
            >
              <i class="fas fa-check-circle text-xs"></i> 答辩已结束，点击返回
            </button>
            <!-- 还有下一组 -->
            <button
              v-else
              class="w-full bg-gray-900 text-white py-3 rounded font-bold hover:bg-black shadow-lg shadow-gray-200 transition-all flex items-center justify-center gap-3"
              :disabled="!isHost || !canNextTeam"
              @click="nextTeam"
            >
              <i class="fas fa-user-plus text-xs"></i> 确认并进入下一组
            </button>
            <div class="flex justify-center gap-6 mt-3 text-[11px] text-gray-400">
              <label class="flex items-center gap-2 cursor-pointer">
                <input type="checkbox" v-model="autoStartTimer" class="rounded border-gray-300"> 自动开启计时
              </label>
              <label class="flex items-center gap-2 cursor-pointer">
                <input type="checkbox" v-model="lockCurrentTeam" class="rounded border-gray-300"> 锁定当前组
              </label>
            </div>
          </div>
        </div>

        <!-- 备忘录 -->
        <div class="card p-5">
          <h3 class="font-bold text-sm mb-3 text-gray-800 flex items-center gap-2">
            <i class="far fa-sticky-note text-blue-500"></i> 评审备忘录
          </h3>
          <textarea
            v-model="memo"
            class="w-full h-24 text-sm border-none bg-gray-50 rounded p-3 focus:ring-1 focus:ring-blue-100 placeholder-gray-300"
            placeholder="记录提问重点或学生回答要点..."
          ></textarea>
        </div>
      </div>
    </div>

    <!-- 评分弹窗 -->
    <div v-if="showScoreModal" class="fixed inset-0 bg-black/50 flex items-center justify-center z-[200]" @click.self="closeScoreModal">
      <div class="bg-white rounded-2xl shadow-2xl w-[90%] max-w-[500px] overflow-hidden">
        <div class="bg-gradient-to-r from-indigo-600 to-purple-600 text-white px-6 py-4 flex justify-between items-center">
          <h3 class="text-xl font-bold">为 {{ currentTeam?.work_title || '' }} 评分</h3>
          <button @click="closeScoreModal" class="text-2xl hover:opacity-80 w-8 h-8 flex items-center justify-center rounded-full hover:bg-white/20">×</button>
        </div>
        <div class="p-6">
          <template v-if="!schedule?.score_dimensions || schedule.score_dimensions.length === 0">
            <p class="text-gray-600 mb-4 font-bold text-center">请输入本组总分（0-100分）</p>
            <input v-model.number="totalScore" type="number" min="0" max="100" class="w-full text-center text-4xl font-black border-2 border-indigo-300 rounded-xl py-4 focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500">
          </template>
          <template v-else>
            <p class="text-gray-600 mb-4 font-bold text-center">请输入各维度评分</p>
            <div class="space-y-3 max-h-[50vh] overflow-y-auto pr-2">
              <div v-for="(dim, index) in dimensionScores" :key="index" class="flex items-center gap-3 bg-gray-50 rounded-xl p-3">
                <span class="flex-1 text-sm font-bold text-gray-700">{{ dim.name }}</span>
                <span class="text-xs text-gray-400 bg-gray-200 px-2 py-1 rounded-full">({{ dim.weight }}%)</span>
                <input v-model.number="dim.score" type="number" min="0" max="100" class="w-20 text-center border-2 border-indigo-300 rounded-lg py-2 focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 font-bold" placeholder="分数">
              </div>
            </div>
            <div class="mt-4 pt-4 border-t-2 border-indigo-100 text-center bg-indigo-50 rounded-xl py-3">
              <span class="text-lg font-black text-indigo-700">总分：{{ calculatedTotalScore }}分</span>
            </div>
          </template>
          <div class="flex gap-4 pt-6">
            <button @click="closeScoreModal" class="flex-1 px-4 py-3 bg-gray-200 text-gray-700 rounded-xl font-bold hover:bg-gray-300 transition-colors">取消</button>
            <button @click="submitScore" class="flex-1 px-4 py-3 bg-gradient-to-r from-indigo-600 to-purple-600 text-white rounded-xl font-bold hover:from-indigo-700 hover:to-purple-700 transition-colors shadow-lg">提交评分</button>
          </div>
        </div>
      </div>
    </div>

    <!-- 确认弹窗 -->
    <ConfirmModal
      :visible="showConfirmModal"
      :title="confirmModalTitle"
      :message="confirmModalMessage"
      :confirm-text="confirmModalConfirmText"
      @confirm="executeConfirmAction"
      @cancel="closeConfirmModal"
    />

    <!-- 组别详情弹窗 -->
    <teleport to="body">
      <div v-if="showTeamDetailModal" class="modal-overlay" @click.self="closeTeamDetailModal">
        <div class="modal-content team-detail-modal">
          <h3 class="text-lg font-bold mb-4">组别详情</h3>
          <div class="detail-item">
            <span class="detail-label">组别编号：</span>
            <span class="detail-value">第 {{ selectedTeam?.team_number }} 组</span>
          </div>
          <div class="detail-item">
            <span class="detail-label">作品标题：</span>
            <span class="detail-value">{{ selectedTeam?.work_title }}</span>
          </div>
          <div class="detail-item">
            <span class="detail-label">成员列表：</span>
            <span class="detail-value">{{ formatMembers(selectedTeam?.members) || '无' }}</span>
          </div>
          <div class="detail-item" v-if="selectedTeam?.final_score">
            <span class="detail-label">最终得分：</span>
            <span class="detail-value">{{ selectedTeam?.final_score }}分</span>
          </div>
          <div class="detail-actions">
            <button class="btn-primary" @click="closeTeamDetailModal">关闭</button>
            <button v-if="isHost && currentStage === 'JURY'" class="btn-action collect" @click="openCollectScoresModal">
              收集分数
            </button>
          </div>
        </div>
      </div>
    </teleport>

    <!-- 收集分数弹窗 -->
    <teleport to="body">
      <div v-if="showCollectScoresModal" class="modal-overlay" @click.self="closeCollectScoresModal">
        <div class="modal-content collect-scores-modal">
          <h3 class="text-lg font-bold mb-4">收集评委分数</h3>
          <p class="text-sm text-gray-600 mb-4">第 {{ currentTeam?.team_number }} 组 - {{ currentTeam?.work_title }}</p>

          <div class="scores-list">
            <div v-for="jury in juries" :key="jury.id" class="score-item">
              <div class="jury-info">
                <span class="jury-name">{{ jury.jury_name }}</span>
              </div>
              <div class="score-inputs">
                <input
                  v-model.number="collectScores[jury.id].score"
                  type="number"
                  class="form-input score-input"
                  placeholder="分数"
                  min="0"
                  max="100"
                  step="0.1"
                >
                <input
                  v-model="collectScores[jury.id].comment"
                  type="text"
                  class="form-input comment-input"
                  placeholder="评语（可选）"
                >
              </div>
            </div>
          </div>

          <div class="flex justify-end gap-3 mt-6">
            <button class="btn-outline" @click="closeCollectScoresModal">取消</button>
            <button class="btn-primary" @click="submitCollectedScores">提交分数</button>
          </div>
        </div>
      </div>
    </teleport>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted, inject } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { defenseAPI, authAPI } from '@/api'
import { useSocket, SocketEvents } from '@/utils/socket'
import ScoreModal from '@/components/ScoreModal.vue'
import ConfirmModal from '@/components/ConfirmModal.vue'

const route = useRoute()
const router = useRouter()
const { connect, on, off } = useSocket()
const showToast = inject('showToast', () => {})

const scheduleId = computed(() => parseInt(route.params.id) || parseInt(route.query.schedule) || 0)
const schedule = ref(null)
const session = ref(null)
const teams = ref([])
const currentUser = ref(null)
const memo = ref('')
const autoStartTimer = ref(true)
const lockCurrentTeam = ref(false)

// 计时器状态
const presentingTimer = ref(600) // 10 分钟
const scoringTimer = ref(60)     // 1 分钟
const timerRunning = ref(false)
const timerPaused = ref(false)   // 是否暂停过（用于显示继续按钮）
const currentTimerType = ref('presenting')

// 弹窗状态
const showScoreModal = ref(false)
const showConfirmModal = ref(false)
const showCollectScoresModal = ref(false)
const collectScores = ref({})
const confirmModalTitle = ref('进入下一环节')
const confirmModalMessage = ref('是否进入下一环节？')
const confirmModalConfirmText = ref('确认')
let confirmAction = null

// 多维度评分状态
const totalScore = ref(50)
const dimensionScores = ref([])
const calculatedTotalScore = computed(() => {
  if (!schedule.value?.score_dimensions || schedule.value.score_dimensions.length === 0) {
    return totalScore.value || 0
  }
  return dimensionScores.value.reduce((sum, dim) => sum + (dim.score || 0) * (dim.weight / 100), 0)
})

// 拖动排序状态
const isDragging = ref(false)
const dragIndex = ref(-1)

// 详情弹窗状态
const showTeamDetailModal = ref(false)
const selectedTeam = ref(null)

// 阶段顺序
const stageOrder = ['WAITING', 'PRESENTING', 'DEFENSE', 'JURY', 'FINISHED']

// 计算属性
const currentStage = computed(() => session.value?.stage || 'WAITING')

// 权限判断：是否是主持人
const isHost = computed(() => {
  if (!schedule.value || !currentUser.value) return false
  console.log('isHost check:', {
    currentUserId: currentUser.value.id,
    hostUserId: schedule.value.host_user_id,
    role: currentUser.value.role,
    match: schedule.value.host_user_id === currentUser.value.id
  })
  // 主持人：有host_user_id且匹配，或者是ADMIN
  if (currentUser.value.role === 'ADMIN') return true
  if (schedule.value.host_user_id && schedule.value.host_user_id === currentUser.value.id) return true
  // 兼容旧数据：没有host_user_id时，第一个评委也算主持人
  if (!schedule.value.host_user_id && juries.value.length > 0 && juries.value[0]?.jury_user_id === currentUser.value.id) return true
  return false
})

// 权限判断：是否是评委（但不是主持人）
const isJury = computed(() => {
  if (!currentUser.value) return false
  return currentUser.value.role === 'TEACHER' && !isHost.value
})

// 获取评委列表
const juries = ref([])

const currentTeam = computed(() => {
  if (!session.value || teams.value.length === 0) return null
  const idx = session.value.current_team_index
  return teams.value[idx] || null
})

const currentTimer = computed(() => {
  if (currentTimerType.value === 'presenting') {
    return presentingTimer.value
  }
  return scoringTimer.value
})

const completedTeams = computed(() => {
  return session.value?.current_team_index || 0
})

const canNextTeam = computed(() => {
  if (!session.value || teams.value.length === 0) return false
  const currentIdx = session.value.current_team_index
  return currentIdx < teams.value.length - 1
})

const stageName = computed(() => {
  const map = {
    'WAITING': '等待开始',
    'PRESENTING': 'PPT讲解演示',
    'DEFENSE': '答辩环节',
    'JURY': '教师提问',
    'FINISHED': '已完成'
  }
  return map[currentStage.value] || '等待开始'
})

const timerLabel = computed(() => {
  if (currentStage.value === 'PRESENTING') {
    const mins = Math.round((schedule.value?.presenting_time || 600) / 60)
    return `限时${mins}分钟`
  } else if (currentStage.value === 'DEFENSE') {
    const mins = Math.round((schedule.value?.defense_time || 300) / 60)
    return `限时${mins}分钟`
  } else if (currentStage.value === 'JURY') {
    const mins = Math.round((schedule.value?.scoring_time || 60) / 60)
    return `限时${mins}分钟`
  }
  return '-'
})

// CSS 变量
const cssVars = {
  '--primary-blue': '#1B63F2',
  '--bg-body': '#F5F7FA',
  '--text-main': '#1F2329',
  '--text-second': '#646A73',
  '--border-color': '#E5E6EB'
}

// 格式化时间
function formatTime(seconds) {
  const m = Math.floor(seconds / 60)
  const s = seconds % 60
  return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`
}

// 格式化成员
function formatMembers(members) {
  if (!members || !Array.isArray(members)) return ''
  return members.map(m => m.name || m.student_id).join('、')
}

// 拖动排序功能
function handleDragStart(event, index) {
  if (!isHost.value) return
  isDragging.value = true
  dragIndex.value = index
  event.dataTransfer.effectAllowed = 'move'
}

function handleDragEnd() {
  isDragging.value = false
  dragIndex.value = -1
}

function handleDragOver(event, index) {
  event.dataTransfer.dropEffect = 'move'
  event.preventDefault()
}

async function handleDrop(event, index) {
  if (!isHost.value || dragIndex.value === -1 || dragIndex.value === index) {
    isDragging.value = false
    dragIndex.value = -1
    return
  }

  const fromIndex = dragIndex.value
  const toIndex = index

  // 重新排序数组
  const newTeams = [...teams.value]
  const [removed] = newTeams.splice(fromIndex, 1)
  newTeams.splice(toIndex, 0, removed)
  teams.value = newTeams

  // 保存到后端
  try {
    const teamOrders = newTeams.map((team, idx) => ({
      id: team.id,
      display_order: idx + 1
    }))
    await defenseAPI.reorderTeams(scheduleId.value, teamOrders)
  } catch (error) {
    console.error('保存顺序失败:', error)
    // 重新加载数据
    await loadData()
  }

  isDragging.value = false
  dragIndex.value = -1
}

// 显示组别详情
function showTeamDetail(team) {
  selectedTeam.value = team
  showTeamDetailModal.value = true
}

// 关闭组别详情
function closeTeamDetailModal() {
  showTeamDetailModal.value = false
  selectedTeam.value = null
}

// 切换到指定阶段
async function changeStage(stage) {
  if (!isHost.value || !session.value) return
  try {
    await defenseAPI.changeStage(session.value.id, stage)
    await loadData()
  } catch (error) {
    console.error('切换阶段失败:', error)
  }
}

// 启动计时器
function startTimer() {
  if (timerRunning.value) return
  timerRunning.value = true
  if (currentStage.value === 'PRESENTING') {
    currentTimerType.value = 'presenting'
  } else if (currentStage.value === 'JURY') {
    currentTimerType.value = 'scoring'
  }
  startCountdown()
}

// 停止计时
function stopTimer() {
  timerRunning.value = false
  timerPaused.value = false
  if (timerInterval) clearInterval(timerInterval)
}

// 暂停计时（调用后端API）
async function pauseTimer() {
  if (!session.value?.id) return
  try {
    await defenseAPI.pauseTimer(session.value.id)
    timerRunning.value = false
    timerPaused.value = true
    if (timerInterval) clearInterval(timerInterval)
  } catch (error) {
    console.error('暂停计时失败:', error)
  }
}

// 继续计时（调用后端API）
async function resumeTimer() {
  if (!session.value?.id) return
  try {
    await defenseAPI.resumeTimer(session.value.id)
    timerRunning.value = true
    timerPaused.value = false
    startCountdown()
  } catch (error) {
    console.error('继续计时失败:', error)
  }
}

// 重置计时器
function resetTimer() {
  if (currentStage.value === 'PRESENTING') {
    presentingTimer.value = 600
  } else if (currentStage.value === 'JURY') {
    scoringTimer.value = 60
  }
  timerRunning.value = false
  timerPaused.value = false
  if (timerInterval) clearInterval(timerInterval)
}

let timerInterval = null

// 启动倒计时
function startCountdown() {
  if (timerInterval) clearInterval(timerInterval)
  timerInterval = setInterval(() => {
    if (!timerRunning.value) return

    if (currentTimerType.value === 'presenting') {
      if (presentingTimer.value > 0) {
        presentingTimer.value--
      } else {
        timerRunning.value = false
        clearInterval(timerInterval)
        // 倒计时结束，显示确认弹窗
        showConfirmForNextStage('答辩陈述时间到，是否进入下一环节？')
      }
    } else if (currentTimerType.value === 'scoring') {
      if (scoringTimer.value > 0) {
        scoringTimer.value--
      } else {
        timerRunning.value = false
        clearInterval(timerInterval)
        // 倒计时结束，显示确认弹窗
        showConfirmForNextStage('评分时间到，是否公布成绩并进入下一组？')
      }
    }
  }, 1000)
}

// 下一个环节
async function nextStage() {
  if (!session.value || currentStage.value === 'FINISHED') return
  try {
    // 根据配置构建实际可用的阶段顺序
    let actualStageOrder = ['WAITING', 'PRESENTING', 'JURY', 'FINISHED']
    if (schedule.value?.needs_defense) {
      actualStageOrder = ['WAITING', 'PRESENTING', 'DEFENSE', 'JURY', 'FINISHED']
    }

    const nextStageIdx = actualStageOrder.indexOf(currentStage.value) + 1
    if (nextStageIdx < actualStageOrder.length) {
      await defenseAPI.changeStage(session.value.id, actualStageOrder[nextStageIdx])
      // 切换阶段后重置计时器
      if (actualStageOrder[nextStageIdx] === 'JURY') {
        scoringTimer.value = 60
      }
      await loadData()
    }
  } catch (error) {
    console.error('切换阶段失败:', error)
  }
}

// 下一组
async function nextTeam() {
  if (!canNextTeam.value) return
  try {
    await defenseAPI.nextTeam(session.value.id)
    // 切换组别后重置阶段为 PRESENTING，并重置计时器
    presentingTimer.value = 600
    timerRunning.value = false
    if (timerInterval) clearInterval(timerInterval)
    await loadData()
  } catch (error) {
    console.error('下一组失败:', error)
  }
}

// 打开评分弹窗
function openScoreModal() {
  // 初始化多维度评分
  if (schedule.value?.score_dimensions && schedule.value.score_dimensions.length > 0) {
    dimensionScores.value = schedule.value.score_dimensions.map(dim => ({
      name: dim.name,
      weight: dim.weight,
      score: 0
    }))
  }
  totalScore.value = 50
  showScoreModal.value = true
}

// 关闭评分弹窗
function closeScoreModal() {
  showScoreModal.value = false
}

// 提交评分
async function submitScore() {
  if (!session.value) return

  try {
    const hasDimensions = schedule.value?.score_dimensions && schedule.value.score_dimensions.length > 0
    const scoreData = {
      team_id: currentTeam.value?.id,
      score: hasDimensions ? calculatedTotalScore.value : totalScore.value,
      dimension_scores: hasDimensions ? dimensionScores.value : undefined
    }
    await defenseAPI.submitScore(session.value.id, scoreData)
    showToast('评分提交成功', 'success')
    showScoreModal.value = false
    await loadData()
  } catch (error) {
    const detail = error?.response?.data?.detail || '评分提交失败'
    if (detail === '当前不是评分阶段') {
      showScoreModal.value = false
      alert('已过了评分时间，无法提交评分')
    } else {
      showToast(detail, 'error')
    }
  }
}

// 显示确认进入下一环节的弹窗
function showConfirmForNextStage(message) {
  if (currentStage.value === 'FINISHED') return

  if (currentStage.value === 'JURY') {
    confirmModalTitle.value = '公布成绩'
    confirmModalMessage.value = message || '评分时间到，是否公布成绩并进入下一组？'
    confirmModalConfirmText.value = '公布成绩'
    confirmAction = async () => {
      // 公布成绩，进入下一组
      if (canNextTeam.value) {
        await nextTeam()
      } else {
        // 如果是最后一组，则完成答辩
        await nextStage()
      }
    }
  } else {
    confirmModalTitle.value = '进入下一环节'
    confirmModalMessage.value = message || '是否进入下一环节？'
    confirmModalConfirmText.value = '确认'
    confirmAction = async () => {
      await nextStage()
    }
  }

  showConfirmModal.value = true
}

// 执行确认操作
async function executeConfirmAction() {
  showConfirmModal.value = false
  if (confirmAction) {
    await confirmAction()
    confirmAction = null
  }
}

// 关闭确认弹窗
function closeConfirmModal() {
  showConfirmModal.value = false
  confirmAction = null
}

// 加载数据
async function loadData() {
  if (!scheduleId.value) return
  try {
    schedule.value = await defenseAPI.getSchedule(scheduleId.value)

    if (schedule.value.status === 'IN_PROGRESS' || schedule.value.status === 'PUBLISHED') {
      try {
        session.value = await defenseAPI.createSession(scheduleId.value)
      } catch (e) {
        // 现场已存在
      }
      if (session.value) {
        session.value = await defenseAPI.getSession(session.value.id)
      }
    } else if (schedule.value.status === 'FINISHED' && session.value) {
      // 答辩已结束时，仍需获取最新的 session 数据（包含最终状态）
      session.value = await defenseAPI.getSession(session.value.id)
    }

    teams.value = await defenseAPI.getTeams(scheduleId.value)
    juries.value = await defenseAPI.getJuries(scheduleId.value)

    // 根据当前阶段初始化计时器
    if (currentStage.value === 'PRESENTING') {
      currentTimerType.value = 'presenting'
    } else if (currentStage.value === 'JURY') {
      currentTimerType.value = 'scoring'
    }
  } catch (error) {
    console.error('加载数据失败:', error)
  }
}

// 返回上一页
function goBack() {
  router.push('/defense')
}

// 打开收集分数弹窗（主持人用）
function openCollectScoresModal() {
  // 初始化评委分数
  collectScores.value = {}
  juries.value.forEach(jury => {
    collectScores.value[jury.id] = { score: '', comment: '' }
  })
  showCollectScoresModal.value = true
}

// 关闭收集分数弹窗
function closeCollectScoresModal() {
  showCollectScoresModal.value = false
}

// 提交收集的分数（主持人代为提交所有评委的分数）
async function submitCollectedScores() {
  if (!session.value) return

  try {
    for (const [juryId, data] of Object.entries(collectScores.value)) {
      if (data.score) {
        await defenseAPI.submitScore(session.value.id, {
          team_id: currentTeam.value.id,
          score: parseFloat(data.score),
          comment: data.comment || ''
        })
      }
    }
    alert('分数提交成功')
    closeCollectScoresModal()
    await loadData()
  } catch (error) {
    console.error('提交分数失败:', error)
    alert('提交分数失败: ' + (error.response?.data?.detail || error.message))
  }
}

function handleSocketUpdate(data) {
  loadData()
}

// 键盘快捷键
function handleKeydown(event) {
  if (event.code === 'Space' && isHost.value) {
    event.preventDefault()
    nextStage()
  }
}

onMounted(async () => {
  // 获取当前用户信息
  try {
    const userInfo = await authAPI.getUserInfo()
    currentUser.value = userInfo
  } catch (e) {
    console.error('获取用户信息失败:', e)
  }

  connect({ classId: 0, role: 'teacher' })
  on(SocketEvents.DEFENSE_UPDATE, handleSocketUpdate)
  loadData()

  // 添加键盘监听
  window.addEventListener('keydown', handleKeydown)
})

// 监听 scheduleId 变化，重新加载数据
watch(scheduleId, async (newId, oldId) => {
  if (newId && newId !== oldId) {
    // 重置状态
    schedule.value = null
    session.value = null
    teams.value = []
    juries.value = []
    // 重新加载数据
    await loadData()
  }
})

onUnmounted(() => {
  off(SocketEvents.DEFENSE_UPDATE, handleSocketUpdate)
  if (timerInterval) clearInterval(timerInterval)
  window.removeEventListener('keydown', handleKeydown)
})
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

/* 环节状态高亮 */
.phase-card {
  border: 1px solid var(--border-color);
  transition: all 0.2s;
}
.phase-card.active {
  border: 2px solid var(--primary-blue);
  background-color: rgba(27, 99, 242, 0.04);
}
.phase-card.active .phase-icon {
  color: var(--primary-blue);
}
.phase-card:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* 列表滚动 */
.team-list-container {
  max-height: calc(100vh - 400px);
  overflow-y: auto;
}

.team-item.active {
  border-left: 4px solid var(--primary-blue);
  background: rgba(27, 99, 242, 0.04);
}

.team-item.dragging {
  opacity: 0.5;
  background: #e0e0e0;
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

/* 收集分数弹窗样式 */
.collect-scores-modal {
  max-width: 600px;
  width: 90%;
}

.scores-list {
  max-height: 400px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.score-item {
  padding: 16px;
  background: #f9fafb;
  border-radius: 12px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.jury-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.jury-name {
  font-weight: 600;
  color: #1a1a1a;
}

.score-inputs {
  display: flex;
  gap: 12px;
}

.score-input {
  width: 100px;
  flex-shrink: 0;
}

.comment-input {
  flex: 1;
}

/* 组别详情弹窗 */
.team-detail-modal {
  max-width: 500px;
  width: 90%;
}

.detail-item {
  display: flex;
  padding: 12px 0;
  border-bottom: 1px solid #eee;
}

.detail-item:last-of-type {
  border-bottom: none;
}

.detail-label {
  font-weight: 600;
  color: #666;
  width: 100px;
  flex-shrink: 0;
}

.detail-value {
  color: #1a1a1a;
  flex: 1;
}

.detail-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 24px;
}

/* 按钮样式 */
.btn-primary {
  background: #1B63F2;
  color: white;
  padding: 10px 20px;
  border-radius: 8px;
  font-weight: 600;
  border: none;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-primary:hover {
  background: #1557d6;
}

.btn-outline {
  background: white;
  color: #666;
  padding: 10px 20px;
  border-radius: 8px;
  font-weight: 600;
  border: 1px solid #e5e5e5;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-outline:hover {
  background: #f5f5f5;
}

.btn-action.collect {
  background: #fff;
  color: #1a1a1a;
  border: 2px solid #1a1a1a;
  padding: 10px 20px;
  border-radius: 8px;
  font-weight: 600;
  cursor: pointer;
}

.btn-action.collect:hover:not(:disabled) {
  background: #f5f5f5;
}

.btn-action.collect:disabled {
  background: #f5f5f5;
  color: #ccc;
  border-color: #e5e5e5;
  cursor: not-allowed;
}

/* 弹窗遮罩 */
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
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.2);
}

/* 表单输入 */
.form-input {
  padding: 10px 14px;
  border: 1px solid #e5e5e5;
  border-radius: 8px;
  font-size: 14px;
  transition: all 0.2s;
}

.form-input:focus {
  outline: none;
  border-color: #1B63F2;
  box-shadow: 0 0 0 3px rgba(27, 99, 242, 0.1);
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
