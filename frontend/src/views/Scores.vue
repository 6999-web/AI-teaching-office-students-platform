<template>
  <div class="scores-page">
    <div class="ui-card mb-6">
      <div class="flex items-center space-x-6">
        <button
          type="button"
          class="text-sm font-semibold"
          :class="activeTab === 'scores' ? 'text-blue-600' : 'text-gray-500 hover:text-gray-700'"
          @click="switchTab('scores')"
        >
          成绩汇总
        </button>
        <button
          type="button"
          class="text-sm font-semibold"
          :class="activeTab === 'learning' ? 'text-blue-600' : 'text-gray-500 hover:text-gray-700'"
          @click="switchTab('learning')"
        >
          学习明细
        </button>
        <button
          type="button"
          class="text-sm font-semibold"
          :class="activeTab === 'defense' ? 'text-blue-600' : 'text-gray-500 hover:text-gray-700'"
          @click="switchTab('defense')"
        >
          答辩评分
        </button>
        <button
          v-if="!isStaff"
          type="button"
          class="text-sm font-semibold"
          :class="activeTab === 'works' ? 'text-blue-600' : 'text-gray-500 hover:text-gray-700'"
          @click="switchTab('works')"
        >
          作品得分
        </button>
      </div>
    </div>

    <template v-if="activeTab === 'scores'">
      <div v-if="isStaff" class="ui-card mb-6">
        <h3 class="text-sm font-bold mb-4">成绩算分规则配置</h3>
        <div class="flex items-end space-x-6">
          <div class="flex-1">
            <label class="block text-xs text-gray-500 mb-1">签到占比</label>
            <div class="flex items-center">
              <input
                v-model.number="scoreRule.weight_checkin"
                type="number"
                min="0"
                max="100"
                class="flex-1 px-3 py-1 border border-gray-200 rounded text-sm"
                @input="handleCheckinWeight"
              >
              <span class="ml-2 text-sm font-medium w-12">{{ scoreRule.weight_checkin }}%</span>
            </div>
          </div>
          <div class="flex-1">
            <label class="block text-xs text-gray-500 mb-1">超星任务占比</label>
            <div class="flex items-center">
              <input
                v-model.number="scoreRule.weight_cx_task"
                type="number"
                min="0"
                max="100"
                class="flex-1 px-3 py-1 border border-gray-200 rounded text-sm"
                @input="handleTaskWeight"
              >
              <span class="ml-2 text-sm font-medium w-12">{{ scoreRule.weight_cx_task }}%</span>
            </div>
          </div>
          <div class="flex-1">
            <label class="block text-xs text-gray-500 mb-1">答辩占比</label>
            <div class="flex items-center">
              <input
                v-model.number="scoreRule.weight_defense"
                type="number"
                min="0"
                max="100"
                class="flex-1 px-3 py-1 border border-gray-200 rounded text-sm"
                @input="handleDefenseWeight"
              >
              <span class="ml-2 text-sm font-medium w-12">{{ scoreRule.weight_defense }}%</span>
            </div>
          </div>
          <div class="flex-shrink-0">
            <button class="btn-black text-sm" @click="saveScoreRule">保存规则</button>
          </div>
        </div>
        <div class="mt-2 text-xs text-gray-400">
          当前占比：签到 {{ scoreRule.weight_checkin }}% + 超星任务 {{ scoreRule.weight_cx_task }}% + 答辩 {{ scoreRule.weight_defense }}% = {{ scoreRule.weight_checkin + scoreRule.weight_cx_task + scoreRule.weight_defense }}%
        </div>
      </div>

      <div v-if="isStaff" class="grid grid-cols-4 gap-6 mb-6">
        <div class="ui-card">
          <div class="text-center">
            <p class="text-2xl font-bold text-blue-600">{{ classStats?.student_count || 0 }}</p>
            <p class="text-xs text-gray-500 mt-1">学生人数</p>
          </div>
        </div>
        <div class="ui-card">
          <div class="text-center">
            <p class="text-2xl font-bold text-green-600">{{ classStats?.avg_score || '-' }}</p>
            <p class="text-xs text-gray-500 mt-1">班级平均分</p>
          </div>
        </div>
        <div class="ui-card">
          <div class="text-center">
            <p class="text-2xl font-bold text-yellow-600">{{ classStats?.pass_rate || '-' }}%</p>
            <p class="text-xs text-gray-500 mt-1">及格率</p>
          </div>
        </div>
        <div class="ui-card">
          <div class="text-center">
            <p class="text-2xl font-bold text-purple-600">{{ myScore?.computed_total ?? '-' }}</p>
            <p class="text-xs text-gray-500 mt-1">我的总评</p>
          </div>
        </div>
      </div>
      <div v-else class="grid grid-cols-4 gap-6 mb-6">
        <div class="ui-card">
          <div class="text-center">
            <p class="text-2xl font-bold text-blue-600">{{ myScore?.computed_total ?? '-' }}</p>
            <p class="text-xs text-gray-500 mt-1">我的总评</p>
          </div>
        </div>
        <div class="ui-card">
          <div class="text-center">
            <p class="text-2xl font-bold text-green-600">{{ myScore?.base_checkin_score ?? '-' }}</p>
            <p class="text-xs text-gray-500 mt-1">签到成绩</p>
          </div>
        </div>
        <div class="ui-card">
          <div class="text-center">
            <p class="text-2xl font-bold text-yellow-600">{{ myScore?.base_cx_task_score ?? '-' }}</p>
            <p class="text-xs text-gray-500 mt-1">超星任务</p>
          </div>
        </div>
        <div class="ui-card">
          <div class="text-center">
            <p class="text-2xl font-bold text-red-600">{{ myScore?.base_defense_score ?? '-' }}</p>
            <p class="text-xs text-gray-500 mt-1">答辩成绩</p>
          </div>
        </div>
      </div>

      <div class="ui-card">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-sm font-bold">{{ isStaff ? '班级成绩总表' : '我的成绩明细' }}</h3>
          <div class="flex items-center space-x-2">
            <input
              v-model="searchKeyword"
              type="text"
              placeholder="搜索姓名..."
              class="px-3 py-1 border border-gray-200 rounded text-sm"
            >
            <button v-if="isStaff" class="btn-outline text-xs">导出成绩</button>
          </div>
        </div>

        <div class="overflow-x-auto">
          <table class="w-full text-sm">
            <thead>
              <tr class="border-b">
                <th class="text-left py-3 px-4 font-semibold text-gray-600">学号</th>
                <th class="text-left py-3 px-4 font-semibold text-gray-600">姓名</th>
                <th class="text-center py-3 px-4 font-semibold text-gray-600">
                  签到成绩 ({{ scoreRule.weight_checkin }}%)
                </th>
                <th class="text-center py-3 px-4 font-semibold text-gray-600">
                  超星任务 ({{ scoreRule.weight_cx_task }}%)
                </th>
                <th class="text-center py-3 px-4 font-semibold text-gray-600">
                  答辩成绩 ({{ scoreRule.weight_defense }}%)
                </th>
                <th class="text-center py-3 px-4 font-semibold text-gray-600">总评</th>
                <th v-if="isStaff" class="text-center py-3 px-4 font-semibold text-gray-600">操作</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="record in filteredRecords"
                :key="record.record_id"
                class="border-b border-gray-50 hover:bg-gray-50"
              >
                <td class="py-3 px-4">{{ record.student_number }}</td>
                <td class="py-3 px-4">{{ record.student_name }}</td>
                <td class="py-3 px-4 text-center">
                  <span v-if="isStaff" class="text-blue-600 cursor-pointer" @click="editScore(record, 'base_checkin_score', '签到成绩', record.base_checkin_score)">{{ record.base_checkin_score }}</span>
                  <span v-else>{{ record.base_checkin_score }}</span>
                </td>
                <td class="py-3 px-4 text-center">
                  <span v-if="isStaff" class="text-blue-600 cursor-pointer" @click="editScore(record, 'base_cx_task_score', '超星任务', record.base_cx_task_score)">{{ record.base_cx_task_score }}</span>
                  <span v-else>{{ record.base_cx_task_score }}</span>
                </td>
                <td class="py-3 px-4 text-center">
                  <span v-if="isStaff" class="text-blue-600 cursor-pointer" @click="editScore(record, 'base_defense_score', '答辩成绩', record.base_defense_score)">{{ record.base_defense_score }}</span>
                  <span v-else>{{ record.base_defense_score }}</span>
                </td>
                <td class="py-3 px-4 text-center font-bold text-green-600">{{ record.computed_total }}</td>
                <td v-if="isStaff" class="py-3 px-4 text-center">
                  <button class="text-blue-600 hover:text-blue-800 text-xs">详情</button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <div class="flex items-center justify-between mt-4 pt-4 border-t">
          <div class="text-xs text-gray-400">
            共 {{ filteredRecords.length }} 条
          </div>
          <div class="flex items-center space-x-2">
            <button class="btn-outline text-xs" :disabled="currentPage === 1" @click="currentPage--">上一页</button>
            <span class="text-xs text-gray-500">第 {{ currentPage }} / {{ totalPages }} 页</span>
            <button class="btn-outline text-xs" :disabled="currentPage === totalPages" @click="currentPage++">下一页</button>
          </div>
        </div>

        <div v-if="!scoreLoading && filteredRecords.length === 0" class="text-center py-10 text-gray-400 text-sm">
          <i class="fas fa-inbox text-2xl mb-2"></i>
          <p>暂无成绩数据</p>
        </div>
      </div>

      <teleport to="body">
        <div v-if="showEditModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" @click.self="showEditModal = false">
          <div class="bg-white rounded-lg p-6 w-[400px]">
            <h3 class="text-lg font-bold mb-4">调整成绩</h3>
            <div class="mb-4">
              <label class="block text-sm font-medium mb-2">{{ editLabel }}</label>
              <input v-model.number="editValue" type="number" class="w-full px-3 py-2 border rounded" min="0" max="100">
            </div>
            <div class="flex justify-end space-x-2">
              <button class="btn-outline" @click="showEditModal = false">取消</button>
              <button class="btn-black" @click="saveEdit">保存</button>
            </div>
          </div>
        </div>
      </teleport>

    </template>

    <template v-else-if="activeTab === 'learning'">
      <div class="ui-card">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-sm font-bold">签到 / 作业 / 视频观看明细</h3>
          <div class="flex items-center space-x-2">
            <input
              v-model="searchKeyword"
              type="text"
              placeholder="搜索姓名..."
              class="px-3 py-1 border border-gray-200 rounded text-sm"
            >
            <select v-model="filterType" class="px-3 py-1 border border-gray-200 rounded text-sm">
              <option value="all">全部类型</option>
              <option value="checkin">签到</option>
              <option value="homework">作业</option>
              <option value="video">视频</option>
            </select>
          </div>
        </div>

        <div class="overflow-x-auto">
          <table class="w-full text-sm">
            <thead>
              <tr class="border-b">
                <th class="text-left py-3 px-4 font-semibold text-gray-600">学生</th>
                <th class="text-center py-3 px-4 font-semibold text-gray-600">类型</th>
                <th class="text-center py-3 px-4 font-semibold text-gray-600">任务</th>
                <th class="text-center py-3 px-4 font-semibold text-gray-600">完成情况</th>
                <th class="text-center py-3 px-4 font-semibold text-gray-600">视频时长(分钟)</th>
                <th class="text-center py-3 px-4 font-semibold text-gray-600">测验均分</th>
                <th class="text-center py-3 px-4 font-semibold text-gray-600">同步时间</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="record in filteredLearningRecords"
                :key="record.record_id"
                class="border-b border-gray-50 hover:bg-gray-50"
              >
                <td class="py-3 px-4">{{ record.student_name }}</td>
                <td class="py-3 px-4 text-center">
                  <span
                    class="px-2 py-1 text-xs rounded"
                    :class="{
                      'bg-green-100 text-green-700': record.type === 'checkin',
                      'bg-blue-100 text-blue-700': record.type === 'homework',
                      'bg-purple-100 text-purple-700': record.type === 'video'
                    }"
                  >
                    {{ record.type_name }}
                  </span>
                </td>
                <td class="py-3 px-4 text-center">{{ record.task_name }}</td>
                <td class="py-3 px-4 text-center">
                  <span v-if="record.completed" class="text-green-600">已完成</span>
                  <span v-else class="text-red-600">未完成</span>
                </td>
                <td class="py-3 px-4 text-center">{{ record.video_duration_min }}</td>
                <td class="py-3 px-4 text-center">{{ record.quiz_avg_score }}</td>
                <td class="py-3 px-4 text-center text-[11px] text-gray-500">{{ formatSyncTime(record.sync_time) }}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div v-if="!learningLoading && filteredLearningRecords.length === 0" class="text-center py-10 text-gray-400 text-sm">
          <i class="fas fa-inbox text-2xl mb-2"></i>
          <p>暂无明细数据</p>
        </div>
      </div>
    </template>

    <template v-else-if="activeTab === 'defense'">
      <div class="space-y-6">
        <div v-if="isStaff" class="ui-card">
          <h3 class="text-sm font-bold mb-4">答辩成绩权重配置</h3>
          <div class="grid grid-cols-3 gap-6">
            <div>
              <label class="block text-xs text-gray-500 mb-1">教师评审占比</label>
              <div class="flex items-center">
                <input
                  v-model.number="defenseWeights.teacher"
                  type="number"
                  min="0"
                  max="100"
                  class="flex-1 px-3 py-1 border border-gray-200 rounded text-sm"
                >
                <span class="ml-2 text-sm font-medium w-12">{{ defenseWeights.teacher }}%</span>
              </div>
            </div>
            <div>
              <label class="block text-xs text-gray-500 mb-1">学生互评占比</label>
              <div class="flex items-center">
                <input
                  v-model.number="defenseWeights.peer"
                  type="number"
                  min="0"
                  max="100"
                  class="flex-1 px-3 py-1 border border-gray-200 rounded text-sm"
                >
                <span class="ml-2 text-sm font-medium w-12">{{ defenseWeights.peer }}%</span>
              </div>
            </div>
            <div>
              <label class="block text-xs text-gray-500 mb-1">回答问题占比</label>
              <div class="flex items-center">
                <input
                  v-model.number="defenseWeights.question"
                  type="number"
                  min="0"
                  max="100"
                  class="flex-1 px-3 py-1 border border-gray-200 rounded text-sm"
                >
                <span class="ml-2 text-sm font-medium w-12">{{ defenseWeights.question }}%</span>
              </div>
            </div>
          </div>
          <div class="mt-3 flex justify-end">
            <button class="btn-black text-sm" @click="saveDefenseWeights">保存配置</button>
          </div>
        </div>

        <!-- 答辩安排列表 -->
        <div v-if="defenseSchedules.length > 0" class="ui-card">
          <div class="flex items-center justify-between mb-4">
            <h3 class="text-sm font-bold">答辩安排</h3>
          </div>
          <div class="space-y-3">
            <div 
              v-for="schedule in defenseSchedules" 
              :key="schedule.id"
              class="flex items-center justify-between p-4 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors"
            >
              <div>
                <div class="font-bold text-gray-800">{{ schedule.title }}</div>
                <div class="text-xs text-gray-500 mt-1">
                  {{ schedule.defense_date }} | {{ schedule.location || '未指定地点' }}
                  <span class="ml-2 px-2 py-0.5 rounded text-white text-xs" 
                    :class="{
                      'bg-green-500': schedule.status === 'PUBLISHED' || schedule.status === 'IN_PROGRESS',
                      'bg-yellow-500': schedule.status === 'DRAFT',
                      'bg-gray-400': schedule.status === 'FINISHED'
                    }">
                    {{ schedule.status === 'IN_PROGRESS' ? '进行中' : schedule.status === 'PUBLISHED' ? '已发布' : schedule.status === 'DRAFT' ? '草稿' : '已完成' }}
                  </span>
                </div>
              </div>
              <div class="flex items-center gap-3">
                <span class="text-xs text-gray-400">{{ schedule.team_count }}组</span>
                <button 
                  v-if="!isStaff"
                  class="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 transition-colors"
                  @click="enterDefense(schedule.id)"
                >
                  <i class="fas fa-play mr-1"></i>进入答辩
                </button>
              </div>
            </div>
          </div>
        </div>

        <div class="ui-card">
          <div class="flex items-center justify-between mb-4">
            <h3 class="text-sm font-bold">{{ isStaff ? '班级答辩成绩' : '我的答辩成绩' }}</h3>
            <button v-if="isStaff" class="btn-outline text-xs" @click="loadDefenseScores">刷新</button>
          </div>

          <div v-if="defenseLoading" class="text-center py-10 text-gray-400">
            <i class="fas fa-spinner fa-spin text-2xl"></i>
            <p class="text-sm mt-2">加载中...</p>
          </div>
          <div v-else-if="defenseScoreList.length === 0" class="text-center py-10 text-gray-400 text-sm">
            <i class="fas fa-inbox text-2xl mb-2"></i>
            <p>暂无答辩成绩</p>
          </div>
          <div v-else class="overflow-x-auto">
            <table class="w-full text-sm">
              <thead>
                <tr class="border-b">
                  <th class="text-center py-3 px-4 font-semibold text-gray-600">排名</th>
                  <th class="text-left py-3 px-4 font-semibold text-gray-600">队伍</th>
                  <th class="text-center py-3 px-4 font-semibold text-gray-600">教师评分</th>
                  <th class="text-center py-3 px-4 font-semibold text-gray-600">互评均分</th>
                  <th class="text-center py-3 px-4 font-semibold text-gray-600">问答得分</th>
                  <th class="text-center py-3 px-4 font-semibold text-gray-600">总分</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="(item, index) in defenseScoreList"
                  :key="item.team_id"
                  class="border-b border-gray-50 hover:bg-gray-50"
                >
                  <td class="py-3 px-4 text-center">
                    <span v-if="index === 0" class="inline-flex items-center justify-center w-6 h-6 bg-yellow-500 text-white text-xs font-bold rounded-full">1</span>
                    <span v-else-if="index === 1" class="inline-flex items-center justify-center w-6 h-6 bg-gray-400 text-white text-xs font-bold rounded-full">2</span>
                    <span v-else-if="index === 2" class="inline-flex items-center justify-center w-6 h-6 bg-amber-600 text-white text-xs font-bold rounded-full">3</span>
                    <span v-else class="text-gray-500">{{ index + 1 }}</span>
                  </td>
                  <td class="py-3 px-4 font-medium">{{ item.team_name }}</td>
                  <td class="py-3 px-4 text-center">{{ item.teacher_score ?? '-' }}</td>
                  <td class="py-3 px-4 text-center">{{ item.peer_score ?? '-' }}</td>
                  <td class="py-3 px-4 text-center">{{ item.question_score }}</td>
                  <td class="py-3 px-4 text-center font-bold text-blue-600">{{ item.total_score }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </template>

    <template v-else-if="activeTab === 'works'">
      <div class="ui-card">
        <div class="flex items-center justify-between mb-4">
          <div>
            <h3 class="text-sm font-bold">作品得分</h3>
            <div class="text-xs text-gray-500 mt-1">展示你在当前班级下的团队作品与个人作品最终得分</div>
          </div>
          <button class="btn-outline text-xs" type="button" :disabled="workLoading" @click="loadWorks">
            {{ workLoading ? '加载中...' : '刷新' }}
          </button>
        </div>

        <div class="flex items-center gap-2 mb-4">
          <button
            class="px-3 py-1.5 rounded text-xs border"
            :class="workActiveTab === 'TEAM' ? 'bg-black text-white border-black' : 'bg-white text-gray-700 border-gray-200 hover:bg-gray-50'"
            type="button"
            @click="workActiveTab = 'TEAM'"
          >
            团队作品（{{ teamWorks.length }}）
          </button>
          <button
            class="px-3 py-1.5 rounded text-xs border"
            :class="workActiveTab === 'INDIVIDUAL' ? 'bg-black text-white border-black' : 'bg-white text-gray-700 border-gray-200 hover:bg-gray-50'"
            type="button"
            @click="workActiveTab = 'INDIVIDUAL'"
          >
            个人作品（{{ individualWorks.length }}）
          </button>
        </div>

        <div v-if="workLoading" class="py-10 text-center text-sm text-gray-500">加载中...</div>

        <div v-else class="overflow-x-auto">
          <table class="w-full text-sm">
            <thead>
              <tr class="border-b">
                <th class="text-left py-3 px-4 font-semibold text-gray-600">标题</th>
                <th v-if="workActiveTab === 'TEAM'" class="text-left py-3 px-4 font-semibold text-gray-600">团队</th>
                <th v-else class="text-left py-3 px-4 font-semibold text-gray-600">姓名</th>
                <th scope="col" data-col="final_score" class="text-left py-3 px-4 font-semibold text-gray-600">得分</th>
                <th class="text-left py-3 px-4 font-semibold text-gray-600">归档学期</th>
                <th class="text-left py-3 px-4 font-semibold text-gray-600">归档时间</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="work in currentWorks" :key="work.id" class="border-b hover:bg-gray-50">
                <td class="py-3 px-4 text-gray-700">{{ work.title }}</td>
                <td v-if="workActiveTab === 'TEAM'" class="py-3 px-4 text-gray-500">{{ work.team_name || '-' }}</td>
                <td v-else class="py-3 px-4 text-gray-500">{{ work.uploader_name || work.team_members || '-' }}</td>
                <td data-col="final_score" class="py-3 px-4 text-gray-700 font-medium">{{ formatScore(work.final_score) }}</td>
                <td class="py-3 px-4 text-gray-500">{{ work.archive_semester || '-' }}</td>
                <td class="py-3 px-4 text-gray-500">{{ formatDate(work.archive_time) || '-' }}</td>
              </tr>
              <tr v-if="currentWorks.length === 0">
                <td class="py-8 px-4 text-center text-sm text-gray-500" :colspan="5">暂无数据</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, inject, watch, nextTick } from 'vue'
import { useUserStore } from '@/stores/user'
import { useRoute, useRouter } from 'vue-router'
import { chaoxingAPI, eduAPI, scoreAPI, defenseAPI, archiveAPI } from '@/api'
import * as echarts from 'echarts'

const router = useRouter()
const route = useRoute()

const userStore = useUserStore()
const isStaff = computed(() => userStore.currentRole === 'teacher' || userStore.currentRole === 'admin')
const currentClassId = ref(null)

const activeTab = ref('scores')
const scoreLoading = ref(false)
const learningLoading = ref(false)
const defenseLoading = ref(false)

const scoreRule = ref({
  weight_checkin: 20,
  weight_cx_task: 40,
  weight_defense: 40
})

const defenseWeights = ref({
  teacher: 40,
  peer: 30,
  question: 30
})

const records = ref([])
const filteredRecords = ref([])
const learningRecords = ref([])
const defenseScoreList = ref([])
const defenseSchedules = ref([])  // 答辩安排列表
const searchKeyword = ref('')
const filterType = ref('all')
const currentPage = ref(1)
const pageSize = 10

const showEditModal = ref(false)
const editRecord = ref(null)
const editField = ref('')
const editLabel = ref('')
const editValue = ref(0)

const myScore = ref(null)
const classStats = ref(null)

// 作品得分相关状态
const workLoading = ref(false)
const workScores = ref([])
const workActiveTab = ref('TEAM')

const teamWorks = computed(() => {
  return (workScores.value || []).filter(w => String(w.work_type).toUpperCase() === 'TEAM')
})

const individualWorks = computed(() => {
  return (workScores.value || []).filter(w => String(w.work_type).toUpperCase() === 'INDIVIDUAL')
})

const currentWorks = computed(() => {
  return workActiveTab.value === 'TEAM' ? teamWorks.value : individualWorks.value
})

const scoreChartRef = ref(null)
const pieChartRef = ref(null)
const trajectoryChartRef = ref(null)
const radarChartRef = ref(null)

let scoreChart = null
let pieChart = null
let trajectoryChart = null
let radarChart = null

function switchTab(tab) {
  activeTab.value = tab
  if (tab === 'defense') {
    loadDefenseScores()
  } else if (tab === 'works') {
    loadWorks()
  }
}

async function loadScores() {
  if (!currentClassId.value) return
  scoreLoading.value = true
  try {
    const res = await scoreAPI.getClassScore(currentClassId.value)
    records.value = res.data || []
    filterRecords()
  } catch (error) {
    console.error('加载成绩失败', error)
  } finally {
    scoreLoading.value = false
  }
}

async function loadMyScore() {
  if (!currentClassId.value) return
  try {
    const res = await scoreAPI.getMyScore(currentClassId.value)
    myScore.value = res.data
  } catch (error) {
    console.error('加载我的成绩失败', error)
  }
}

async function loadClassStats() {
  if (!currentClassId.value) return
  try {
    const res = await scoreAPI.getClassStats(currentClassId.value)
    classStats.value = res.data
  } catch (error) {
    console.error('加载班级统计失败', error)
  }
}

async function loadLearningRecords() {
  if (!currentClassId.value) return
  learningLoading.value = true
  try {
    const res = await eduAPI.getLearningRecords(currentClassId.value)
    learningRecords.value = res.data || []
  } catch (error) {
    console.error('加载学习明细失败', error)
  } finally {
    learningLoading.value = false
  }
}

// 学生进入答辩现场
function enterDefense(scheduleId) {
  window.open(`/defense/screen?schedule=${scheduleId}`, '_blank')
}

async function loadDefenseScores() {
  if (!currentClassId.value) return
  defenseLoading.value = true
  try {
    const res = await defenseAPI.getSchedules({ class_id: currentClassId.value })
    const schedules = res.data || []
    // 保存答辩安排列表
    defenseSchedules.value = schedules
    // 严格匹配：只使用当前班级的答辩安排，不使用其他场次的数据
    const schedule = schedules.find(s => s.class_id === currentClassId.value)
    if (schedule?.id) {
      const scoreRes = await defenseAPI.getFinalScores(schedule.id)
      // 使用大屏接口返回的排名数据作为得分列表
      const rankings = scoreRes?.rankings || []
      defenseScoreList.value = rankings.map(r => ({
        team_id: r.team_id,
        team_name: r.work_title,
        teacher_score: r.scores?.[0] || null,
        peer_score: r.scores?.length > 1 ? r.scores.slice(1).reduce((a, b) => a + b, 0) / (r.scores.length - 1) : null,
        question_score: null,
        total_score: r.avg_score
      }))
    } else {
      // 没有找到对应场次的答辩安排，清空得分列表
      defenseScoreList.value = []
    }
  } catch (error) {
    console.error('加载答辩成绩失败', error)
    defenseScoreList.value = []
  } finally {
    defenseLoading.value = false
  }
}

async function saveDefenseWeights() {
  if (!currentClassId.value) return
  const total = defenseWeights.value.teacher + defenseWeights.value.peer + defenseWeights.value.question
  if (total !== 100) {
    alert('各项占比总和必须等于100%')
    return
  }
  try {
    const res = await defenseAPI.getSchedules({ class_id: currentClassId.value })
    const schedules = res.data || []
    const schedule = schedules.find(s => s.class_id === currentClassId.value) || schedules[0]
    if (schedule?.id) {
      await defenseAPI.configScore(schedule.id, {
        weight_teacher: defenseWeights.value.teacher / 100,
        weight_peer: defenseWeights.value.peer / 100,
        weight_question: defenseWeights.value.question / 100
      })
      alert('配置保存成功')
    }
  } catch (error) {
    alert('配置保存失败')
  }
}

function filterRecords() {
  const kw = searchKeyword.value.toLowerCase()
  filteredRecords.value = records.value.filter(r =>
    r.student_name?.toLowerCase().includes(kw) || r.student_number?.toLowerCase().includes(kw)
  )
  currentPage.value = 1
}

const filteredLearningRecords = computed(() => {
  let list = learningRecords.value
  if (filterType.value !== 'all') {
    list = list.filter(r => r.type === filterType.value)
  }
  if (searchKeyword.value) {
    const kw = searchKeyword.value.toLowerCase()
    list = list.filter(r => r.name?.toLowerCase().includes(kw))
  }
  return list
})

const totalPages = computed(() => Math.max(1, Math.ceil(filteredRecords.value.length / pageSize)))

const paginatedRecords = computed(() => {
  const start = (currentPage.value - 1) * pageSize
  return filteredRecords.value.slice(start, start + pageSize)
})

watch(searchKeyword, filterRecords)

watch(
  () => currentClassId.value,
  () => {
    if (!isStaff.value) {
      loadWorks()
    }
  }
)

function editScore(record, field, label, value) {
  editRecord.value = record
  editField.value = field
  editLabel.value = label
  editValue.value = value
  showEditModal.value = true
}

async function saveEdit() {
  try {
    await scoreAPI.updateScore(editRecord.value.record_id, {
      [editField.value]: editValue.value
    })
    showEditModal.value = false
    loadScores()
  } catch (error) {
    alert('保存失败')
  }
}

async function saveScoreRule() {
  try {
    await scoreAPI.updateRule(currentClassId.value, scoreRule.value)
    alert('规则保存成功')
  } catch (error) {
    alert('规则保存失败')
  }
}

function handleCheckinWeight() {
  const others = scoreRule.value.weight_cx_task + scoreRule.value.weight_defense
  if (scoreRule.value.weight_checkin + others > 100) {
    scoreRule.value.weight_checkin = 100 - others
  }
}

function handleTaskWeight() {
  const others = scoreRule.value.weight_checkin + scoreRule.value.weight_defense
  if (scoreRule.value.weight_cx_task + others > 100) {
    scoreRule.value.weight_cx_task = 100 - others
  }
}

function handleDefenseWeight() {
  const others = scoreRule.value.weight_checkin + scoreRule.value.weight_cx_task
  if (scoreRule.value.weight_defense + others > 100) {
    scoreRule.value.weight_defense = 100 - others
  }
}

function formatSyncTime(time) {
  if (!time) return '-'
  const d = new Date(time)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

function formatDate(dateStr) {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  if (Number.isNaN(date.getTime())) return ''
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`
}

function formatScore(score) {
  if (score === null || score === undefined || score === '') return '-'
  const n = Number(score)
  if (Number.isNaN(n)) return String(score)
  const fixed = n % 1 === 0 ? String(n) : n.toFixed(2)
  return fixed
}

async function loadWorks() {
  if (!currentClassId.value) return
  workLoading.value = true
  try {
    const res = await archiveAPI.getMyWorks({ class_id: currentClassId.value })
    workScores.value = Array.isArray(res) ? res : (res?.items || res?.data || [])
  } catch (e) {
    workScores.value = []
    console.error('加载作品得分失败', e)
  } finally {
    workLoading.value = false
  }
}

function initCharts() {
  nextTick(() => {
    if (scoreChartRef.value) {
      scoreChart = echarts.init(scoreChartRef.value)
      scoreChart.setOption({
        tooltip: { trigger: 'axis' },
        xAxis: { type: 'category', data: ['90-100', '80-89', '70-79', '60-69', '<60'] },
        yAxis: { type: 'value' },
        series: [{ data: [12, 25, 18, 8, 3], type: 'bar', itemStyle: { color: '#3b82f6' } }]
      })
    }
    if (pieChartRef.value) {
      pieChart = echarts.init(pieChartRef.value)
      pieChart.setOption({
        tooltip: { trigger: 'item' },
        legend: { bottom: 0 },
        series: [{
          type: 'pie',
          radius: ['40%', '70%'],
          data: [
            { value: 35, name: '优秀(90+)' },
            { value: 40, name: '良好(80-89)' },
            { value: 20, name: '中等(70-79)' },
            { value: 5, name: '及格(60-69)' }
          ]
        }]
      })
    }
    if (trajectoryChartRef.value) {
      trajectoryChart = echarts.init(trajectoryChartRef.value)
      trajectoryChart.setOption({
        tooltip: { trigger: 'axis' },
        legend: { data: ['平均分', '最高分', '最低分'] },
        xAxis: { type: 'category', data: ['第1周', '第2周', '第3周', '第4周', '第5周'] },
        yAxis: { type: 'value', min: 0, max: 100 },
        series: [
          { name: '平均分', data: [75, 78, 80, 82, 85], smooth: true, type: 'line', itemStyle: { color: '#3b82f6' } },
          { name: '最高分', data: [95, 92, 96, 98, 97], smooth: true, type: 'line', itemStyle: { color: '#22c55e' } },
          { name: '最低分', data: [45, 52, 58, 62, 68], smooth: true, type: 'line', itemStyle: { color: '#ef4444' } }
        ]
      })
    }
    if (radarChartRef.value) {
      radarChart = echarts.init(radarChartRef.value)
      radarChart.setOption({
        tooltip: {},
        radar: {
          indicator: [
            { name: '签到率', max: 100 },
            { name: '作业完成', max: 100 },
            { name: '视频观看', max: 100 },
            { name: '测验成绩', max: 100 },
            { name: '项目答辩', max: 100 }
          ]
        },
        series: [{
          type: 'radar',
          data: [{
            value: [92, 85, 78, 75, 88],
            name: '班级平均'
          }]
        }]
      })
    }
  })
}

function handleResize() {
  scoreChart?.resize()
  pieChart?.resize()
  trajectoryChart?.resize()
  radarChart?.resize()
}

onMounted(() => {
  const cid = route.query.class_id || localStorage.getItem('currentClassId')
  if (cid) currentClassId.value = Number(cid)

  if (isStaff.value) {
    loadScores()
    loadClassStats()
    loadLearningRecords()
    nextTick(initCharts)
    window.addEventListener('resize', handleResize)
  } else {
    loadMyScore()
    loadWorks()
  }
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  scoreChart?.dispose()
  pieChart?.dispose()
  trajectoryChart?.dispose()
  radarChart?.dispose()
})
</script>
