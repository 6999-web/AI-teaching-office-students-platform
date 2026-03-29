<template>
  <div class="p-6">
    <div class="flex items-center justify-between mb-4">
      <div>
        <h2 class="text-lg font-bold">归档作品展示</h2>
        <div class="text-xs text-gray-500 mt-1">展示本人在当前班级的归档作品与最终得分</div>
      </div>
      <button class="btn-outline text-xs" type="button" :disabled="loading" @click="loadWorks">
        {{ loading ? '加载中...' : '刷新' }}
      </button>
    </div>

    <div class="bg-white rounded-lg shadow p-4">
      <div class="flex flex-wrap items-center gap-2 mb-4">
        <button
          class="px-3 py-1.5 rounded text-xs border"
          :class="activeTab === 'ARCHIVED' ? 'bg-black text-white border-black' : 'bg-white text-gray-700 border-gray-200 hover:bg-gray-50'"
          type="button"
          @click="activeTab = 'ARCHIVED'"
        >
          已归档（{{ archivedWorks.length }}）
        </button>
        <button
          class="px-3 py-1.5 rounded text-xs border"
          :class="activeTab === 'ALL' ? 'bg-black text-white border-black' : 'bg-white text-gray-700 border-gray-200 hover:bg-gray-50'"
          type="button"
          @click="activeTab = 'ALL'"
        >
          全部作品（{{ works.length }}）
        </button>
        <div class="text-xs text-gray-500 ml-auto">未归档作品不会出现在材料归档中</div>
      </div>

      <div v-if="loading" class="py-10 text-center text-sm text-gray-500">加载中...</div>

      <div v-else class="overflow-x-auto">
        <table class="w-full text-sm">
          <thead>
            <tr class="border-b">
              <th class="text-left py-3 px-4 font-semibold text-gray-600">标题</th>
              <th class="text-left py-3 px-4 font-semibold text-gray-600">类型</th>
              <th class="text-left py-3 px-4 font-semibold text-gray-600">团队/姓名</th>
              <th class="text-left py-3 px-4 font-semibold text-gray-600">得分</th>
              <th class="text-left py-3 px-4 font-semibold text-gray-600">归档学期</th>
              <th class="text-left py-3 px-4 font-semibold text-gray-600">归档时间</th>
              <th class="text-left py-3 px-4 font-semibold text-gray-600">归档状态</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="work in currentWorks" :key="work.id" class="border-b hover:bg-gray-50">
              <td class="py-3 px-4 text-gray-700">{{ work.title }}</td>
              <td class="py-3 px-4 text-gray-500">{{ formatWorkType(work.work_type) }}</td>
              <td class="py-3 px-4 text-gray-500">{{ work.team_name || work.uploader_name || work.team_members || '-' }}</td>
              <td class="py-3 px-4 text-gray-700 font-medium">{{ formatScore(work.final_score) }}</td>
              <td class="py-3 px-4 text-gray-500">{{ work.archive_semester || '-' }}</td>
              <td class="py-3 px-4 text-gray-500">{{ formatDate(work.archive_time) || '-' }}</td>
              <td class="py-3 px-4 text-gray-500">{{ work.is_archived ? '已归档' : '未归档' }}</td>
            </tr>
            <tr v-if="currentWorks.length === 0">
              <td class="py-8 px-4 text-center text-sm text-gray-500" colspan="7">暂无数据</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, inject, watch, computed } from 'vue'
import { archiveAPI } from '@/api'

const currentClassId = inject('currentClassId', ref(1))
const showToast = inject('showToast', () => {})

const loading = ref(false)
const works = ref([])
const activeTab = ref('ARCHIVED')

const archivedWorks = computed(() => {
  return (works.value || []).filter(w => Boolean(w.is_archived))
})

const currentWorks = computed(() => {
  return activeTab.value === 'ARCHIVED' ? archivedWorks.value : works.value
})

function formatWorkType(type) {
  const normalized = String(type || '').toUpperCase()
  if (normalized === 'TEAM') return '团队'
  if (normalized === 'INDIVIDUAL') return '个人'
  return type || '-'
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
  loading.value = true
  try {
    const res = await archiveAPI.getMyWorks({ class_id: currentClassId.value })
    works.value = Array.isArray(res) ? res : (res?.items || res?.data || [])
  } catch (e) {
    works.value = []
    showToast('加载归档作品失败', 'error')
    console.error('加载归档作品失败', e)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadWorks()
})

watch(
  () => currentClassId.value,
  () => {
    loadWorks()
  }
)
</script>
