<template>
  <div class="student-wrapper">
    <div class="student-page">
      <!-- 顶部标题栏 -->
      <div class="student-header">
        <div class="header-title-wrap">
          <i class="fas fa-graduation-cap header-icon"></i>
          <h1 class="header-title">{{ scheduleData?.title || 'AI课程答辩' }}</h1>
        </div>
        <div class="header-info">
          <div class="header-progress">
            <i class="fas fa-list-ol mr-2"></i>
            {{ progress }}
          </div>
          <div class="header-stage">
            <span class="stage-dot" :class="currentStage"></span>
            {{ stageName }}
          </div>
        </div>
      </div>

      <!-- 大字计时器 -->
      <div v-if="timerState.running || timerState.remaining > 0" class="big-timer">
        <div class="big-timer-label">{{ stageName }}剩余时间</div>
        <div class="big-timer-countdown" :class="{ warning: timerState.remaining <= 30 }">
          {{ formatTime(timerState.remaining) }}
        </div>
      </div>

      <div class="student-content">
        <!-- 主展示区 -->
        <div class="main-area">
          <!-- 答辩陈述阶段 -->
          <template v-if="currentStage === 'PRESENTING'">
            <div class="presenting-card">
              <div class="presenting-badge">
                <i class="fas fa-microphone-alt mr-2"></i>正在答辩
              </div>
              <div class="presenting-team">第 {{ currentTeam?.team_number }} 组</div>
              <h2 class="presenting-title">{{ currentTeam?.work_title }}</h2>
              <p class="presenting-members">
                <i class="fas fa-users mr-2"></i>{{ formatMembers(currentTeam?.members) }}
              </p>
            </div>
          </template>

          <!-- 评委评分阶段 -->
          <template v-else-if="currentStage === 'JURY'">
            <div class="scoring-section">
              <div class="scoring-header">
                <h3>评委评分中</h3>
                <div class="scoring-progress">
                  <div class="progress-bar">
                    <div class="progress-fill" :style="{ width: scoringProgressPercent + '%' }"></div>
                  </div>
                  <span>{{ scoringProgress.scored }} / {{ scoringProgress.total }} 评委已提交</span>
                </div>
              </div>
              <div class="current-team-score">
                <div class="team-info-block">
                  <div class="team-label">第 {{ currentTeam?.team_number }} 组</div>
                  <div class="team-name">{{ currentTeam?.work_title }}</div>
                </div>
                <div class="score-display" v-if="currentScore !== null">
                  <span class="score-value">{{ currentScore.toFixed(1) }}</span>
                  <span class="score-label">当前平均分</span>
                </div>
              </div>
            </div>
          </template>

          <!-- 完成阶段 -->
          <template v-else-if="currentStage === 'FINISHED'">
            <div class="finished-section">
              <div class="finished-badge">
                <i class="fas fa-check-circle text-5xl text-green-500 mb-3"></i>
                <div class="text-xl">本组答辩已完成</div>
              </div>
              <div class="final-score-card">
                <div class="team-label">第 {{ currentTeam?.team_number }} 组</div>
                <div class="team-name-large">{{ currentTeam?.work_title }}</div>
                <div class="final-label">最终得分</div>
                <div class="final-value">{{ currentScore?.toFixed(1) || '—' }}</div>
              </div>
            </div>
          </template>

          <!-- 没有schedule参数 -->
          <template v-if="!scheduleId">
            <div class="waiting-section">
              <i class="fas fa-clock text-5xl text-gray-400 mb-3"></i>
              <p>请使用正确的答辩链接访问</p>
            </div>
          </template>

          <!-- 等待教师开启答辩 -->
          <template v-else-if="!currentStage">
            <div class="waiting-section">
              <i class="fas fa-clock text-5xl text-gray-400 mb-3"></i>
              <p>等待教师开启答辩现场...</p>
            </div>
          </template>
        </div>

        <!-- 右侧实时排名 -->
        <div class="ranking-panel">
          <h3 class="ranking-title">
            <i class="fas fa-chart-bar mr-2"></i>
            实时排名
          </h3>
          <div class="ranking-list">
            <div 
              v-for="(item, index) in rankings" 
              :key="item.team_id"
              class="ranking-item"
              :class="{ 'is-current': item.is_current }"
            >
              <div class="ranking-rank">
                <span 
                  class="rank-badge"
                  :class="index < 3 ? ['gold', 'silver', 'bronze'][index] : ''"
                >
                  {{ index + 1 }}
                </span>
              </div>
              <div class="ranking-info">
                <div class="ranking-name">第{{ item.team_number }}组 {{ item.work_title }}</div>
                <div class="ranking-scores" v-if="item.avg_score !== null">
                  <span class="score-avg">平均 {{ item.avg_score?.toFixed(1) }}</span>
                </div>
              </div>
              <div class="ranking-total">
                {{ item.avg_score?.toFixed(1) || '—' }}
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 底部状态栏 -->
      <div class="student-footer">
        <div class="footer-time">{{ currentTime }}</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { defenseAPI } from '@/api'
import { useSocket, SocketEvents } from '@/utils/socket'

const { connect, on, off } = useSocket()

const scheduleId = ref(null)
const scheduleData = ref(null)
const sessionData = ref(null)
const currentTeam = ref(null)
const progress = ref('')
const rankings = ref([])
const scoringProgress = ref({ total: 0, scored: 0 })
const currentScore = ref(null)
const currentTime = ref('')

const timerState = ref({ running: false, endTime: null, remaining: 0 })
let timerInterval = null

const currentStage = computed(() => sessionData.value?.stage || '')

const stageName = computed(() => {
  const map = {
    'PRESENTING': '答辩陈述中',
    'JURY': '评委评分中',
    'FINISHED': '本组已完成'
  }
  return map[currentStage.value] || '等待开始'
})

const scoringProgressPercent = computed(() => {
  if (!scoringProgress.value.total) return 0
  return (scoringProgress.value.scored / scoringProgress.value.total) * 100
})

function formatMembers(members) {
  if (!members || !Array.isArray(members)) return ''
  return members.map(m => m.name || m.student_id).join('、')
}

function formatTime(seconds) {
  const m = Math.floor(seconds / 60)
  const s = seconds % 60
  return `${m}:${s.toString().padStart(2, '0')}`
}

function handleSocketUpdate(data) {
  const event = data.event
  const eventData = data.data
  if (event === 'timer_started') {
    timerState.value.running = true
    timerState.value.endTime = new Date(eventData.end_time)
    startCountdown()
  } else if (event === 'timer_stopped') {
    timerState.value.running = false
    timerState.value.endTime = null
    timerState.value.remaining = 0
    if (timerInterval) clearInterval(timerInterval)
  } else if (event === 'stage_changed' || event === 'score_submitted') {
    loadData()
  }
}

function startCountdown() {
  if (timerInterval) clearInterval(timerInterval)
  
  // Use server's remaining value directly
  const updateTimer = () => {
    if (timerState.value.running) {
      if (timerState.value.remaining > 0) {
        timerState.value.remaining--
      }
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

let refreshTimer = null

async function loadData() {
  if (!scheduleId.value) return
  try {
    const data = await defenseAPI.getScreenData(scheduleId.value)
    
    scheduleData.value = data.schedule
    sessionData.value = data.session
    currentTeam.value = data.current_team
    progress.value = data.progress || ''
    rankings.value = data.rankings || []
    scoringProgress.value = data.scoring_progress || { total: 0, scored: 0 }
    currentScore.value = data.current_score

    // 获取班级ID用于Socket连接
    const classId = data.schedule?.class_id || 0
    if (classId) {
      connect({ classId, role: 'student' })
    }

    // Timer state
    if (data.timer?.running) {
      timerState.value.running = true
      timerState.value.remaining = data.timer.remaining
      if (data.session?.presenting_end_time && currentStage.value === 'PRESENTING') {
        timerState.value.endTime = new Date(data.session.presenting_end_time)
      } else if (data.session?.scoring_end_time && currentStage.value === 'JURY') {
        timerState.value.endTime = new Date(data.session.scoring_end_time)
      }
      startCountdown()
    }
  } catch (error) {
    console.error('加载数据失败:', error)
  }
}

function updateTime() {
  const now = new Date()
  currentTime.value = now.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
}

onMounted(() => {
  // 监听Socket更新
  on(SocketEvents.DEFENSE_UPDATE, handleSocketUpdate)

  // 从URL获取schedule参数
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

<style scoped>
.student-wrapper {
  min-height: 100vh;
  background: #1e293b;
  padding: 20px;
  position: relative;
  overflow: hidden;
}

.student-wrapper::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-size: 50px 50px;
  pointer-events: none;
}

.student-page {
  max-width: 100%;
  margin: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  position: relative;
  z-index: 1;
}

/* 顶部标题栏 */
.student-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px 40px;
  background: rgba(255, 255, 255, 0.05);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.header-title-wrap {
  display: flex;
  align-items: center;
  gap: 16px;
}

.header-icon {
  font-size: 36px;
  color: #818cf8;
}

.header-title {
  font-size: 32px;
  font-weight: 700;
  color: #fff;
  letter-spacing: 2px;
  margin: 0;
}

.header-info {
  display: flex;
  align-items: center;
  gap: 24px;
  font-size: 16px;
}

.header-progress,
.header-stage {
  display: flex;
  align-items: center;
  padding: 8px 16px;
  background: rgba(255, 255, 255, 0.1);
  border-radius: 8px;
  color: rgba(255, 255, 255, 0.9);
}

.stage-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  margin-right: 8px;
  animation: pulse 2s infinite;
}

.stage-dot.PRESENTING {
  background: #3B82F6;
}

.stage-dot.JURY {
  background: #8B5CF6;
}

.stage-dot.FINISHED {
  background: #10B981;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}

/* 大字计时器 */
.big-timer {
  background: rgba(79, 70, 229, 0.2);
  border: 2px solid rgba(129, 140, 248, 0.5);
  border-radius: 20px;
  padding: 24px 48px;
  text-align: center;
  margin: 20px 40px 0;
}

.big-timer-label {
  font-size: 18px;
  color: rgba(255, 255, 255, 0.7);
  margin-bottom: 8px;
}

.big-timer-countdown {
  font-size: 72px;
  font-weight: 700;
  color: #fff;
  font-family: 'Courier New', monospace;
  letter-spacing: 4px;
}

.big-timer-countdown.warning {
  color: #EF4444;
}

/* 内容区域 */
.student-content {
  flex: 1;
  display: flex;
  gap: 24px;
  padding: 24px 40px;
  overflow: hidden;
}

.main-area {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 0;
}

/* 答辩陈述卡片 */
.presenting-card {
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 24px;
  padding: 48px;
  text-align: center;
  min-width: 520px;
  animation: fadeInUp 0.5s ease-out;
}

@keyframes fadeInUp {
  from { opacity: 0; transform: translateY(20px); }
  to { opacity: 1; transform: translateY(0); }
}

.presenting-badge {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 12px 24px;
  background: rgba(59, 130, 246, 0.2);
  border: 1px solid rgba(59, 130, 246, 0.4);
  border-radius: 999px;
  color: rgba(255, 255, 255, 0.95);
  font-weight: 700;
  margin-bottom: 24px;
  animation: pulse 2s infinite;
}

.presenting-team {
  font-size: 24px;
  color: rgba(255, 255, 255, 0.7);
  margin-bottom: 12px;
}

.presenting-title {
  font-size: 48px;
  font-weight: 900;
  color: rgba(255, 255, 255, 0.98);
  line-height: 1.2;
  margin: 0 0 16px;
}

.presenting-members {
  font-size: 18px;
  color: rgba(255, 255, 255, 0.6);
  margin: 0;
}

/* 评分阶段 */
.scoring-section {
  width: 100%;
  max-width: 760px;
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 24px;
  padding: 32px;
}

.scoring-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 32px;
}

.scoring-header h3 {
  font-size: 28px;
  font-weight: 700;
  color: rgba(255, 255, 255, 0.95);
  margin: 0;
}

.scoring-progress {
  display: flex;
  align-items: center;
  gap: 12px;
  color: rgba(255, 255, 255, 0.78);
  font-size: 14px;
  font-weight: 600;
}

.progress-bar {
  width: 200px;
  height: 8px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.12);
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  background: rgba(139, 92, 246, 0.9);
  border-radius: 999px;
  transition: width 0.3s ease;
}

.current-team-score {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 24px;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.08);
}

.team-info-block {
  flex: 1;
}

.team-label {
  font-size: 16px;
  color: rgba(255, 255, 255, 0.6);
  margin-bottom: 8px;
}

.team-name {
  font-size: 24px;
  font-weight: 700;
  color: rgba(255, 255, 255, 0.95);
}

.score-display {
  text-align: right;
}

.score-value {
  display: block;
  font-size: 56px;
  font-weight: 900;
  color: #818cf8;
  line-height: 1;
}

.score-label {
  display: block;
  margin-top: 8px;
  color: rgba(255, 255, 255, 0.6);
  font-size: 14px;
}

/* 完成阶段 */
.finished-section {
  width: 100%;
  max-width: 760px;
  text-align: center;
}

.finished-badge {
  background: rgba(16, 185, 129, 0.1);
  border: 1px solid rgba(16, 185, 129, 0.25);
  border-radius: 20px;
  padding: 32px;
  margin-bottom: 24px;
  color: rgba(255, 255, 255, 0.9);
}

.finished-badge i {
  font-size: 64px;
  margin-bottom: 16px;
  display: block;
}

.final-score-card {
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 20px;
  padding: 32px;
}

.team-name-large {
  font-size: 28px;
  font-weight: 700;
  color: rgba(255, 255, 255, 0.95);
  margin-bottom: 24px;
}

.final-label {
  font-size: 18px;
  color: rgba(255, 255, 255, 0.6);
  margin-bottom: 12px;
}

.final-value {
  font-size: 72px;
  font-weight: 900;
  color: #10B981;
}

/* 等待 */
.waiting-section {
  text-align: center;
  color: rgba(255, 255, 255, 0.6);
}

.waiting-section i {
  font-size: 64px;
  margin-bottom: 16px;
}

.waiting-section p {
  font-size: 20px;
}

/* 排名面板 */
.ranking-panel {
  width: 400px;
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 20px;
  padding: 24px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.ranking-title {
  font-size: 20px;
  font-weight: 700;
  color: rgba(255, 255, 255, 0.92);
  margin: 0 0 20px;
  padding-bottom: 16px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
  display: flex;
  align-items: center;
  gap: 10px;
}

.ranking-title i {
  color: #818cf8;
}

.ranking-list {
  flex: 1;
  overflow-y: auto;
  padding-right: 8px;
}

.ranking-list::-webkit-scrollbar {
  width: 4px;
}

.ranking-list::-webkit-scrollbar-track {
  background: rgba(255, 255, 255, 0.05);
  border-radius: 2px;
}

.ranking-list::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.2);
  border-radius: 2px;
}

.ranking-item {
  display: flex;
  align-items: center;
  padding: 16px;
  background: rgba(255, 255, 255, 0.03);
  border-radius: 12px;
  margin-bottom: 10px;
  transition: all 0.3s ease;
  border: 1px solid transparent;
}

.ranking-item:hover {
  background: rgba(255, 255, 255, 0.08);
}

.ranking-item.is-current {
  background: rgba(79, 70, 229, 0.2);
  border-color: rgba(129, 140, 248, 0.3);
}

.rank-badge {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 16px;
  margin-right: 14px;
  background: rgba(255, 255, 255, 0.1);
  color: rgba(255, 255, 255, 0.8);
}

.rank-badge.gold {
  background: rgba(234, 179, 8, 0.3);
  color: #fbbf24;
}

.rank-badge.silver {
  background: rgba(148, 163, 184, 0.3);
  color: #94a3b8;
}

.rank-badge.bronze {
  background: rgba(249, 115, 22, 0.3);
  color: #fb923c;
}

.ranking-info {
  flex: 1;
  min-width: 0;
}

.ranking-name {
  font-size: 14px;
  font-weight: 600;
  color: rgba(255, 255, 255, 0.9);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.ranking-scores {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.5);
  margin-top: 4px;
}

.score-avg {
  color: #818cf8;
}

.ranking-total {
  font-size: 24px;
  font-weight: 700;
  color: rgba(255, 255, 255, 0.95);
  margin-left: 12px;
  min-width: 50px;
  text-align: right;
}

/* 底部 */
.student-footer {
  padding: 16px 40px;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
  background: rgba(255, 255, 255, 0.04);
  display: flex;
  justify-content: flex-end;
}

.footer-time {
  color: rgba(255, 255, 255, 0.8);
  font-size: 18px;
  font-weight: 600;
}

/* 响应式 */
@media (max-width: 768px) {
  .student-header {
    flex-direction: column;
    gap: 16px;
    padding: 16px 20px;
  }

  .header-title {
    font-size: 24px;
  }

  .student-content {
    flex-direction: column;
    padding: 16px;
  }

  .ranking-panel {
    width: 100%;
  }

  .presenting-card {
    padding: 24px;
    min-width: auto;
  }

  .presenting-title {
    font-size: 32px;
  }

  .big-timer-countdown {
    font-size: 48px;
  }
}
</style>
