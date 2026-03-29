<template>
  <div class="score-modal" v-if="visible">
    <div class="modal-overlay" @click="handleClose"></div>
    <div class="modal-content">
      <div class="modal-header">
        <h3>提交评分</h3>
        <button class="btn-close" @click="handleClose">×</button>
      </div>
      <div class="modal-body">
        <div class="team-info" v-if="team">
          <div class="team-label">第 {{ team.team_number }} 组</div>
          <div class="team-name">{{ team.work_title }}</div>
        </div>
        
        <div class="form-group">
          <label>评分</label>
          <div class="score-input">
            <input 
              type="number" 
              v-model.number="score" 
              min="0" 
              max="100" 
              step="0.1" 
              placeholder="0.0-100.0"
            >
            <span class="score-suffix">分</span>
          </div>
        </div>
        
        <div class="form-group">
          <label>评语（可选）</label>
          <textarea 
            v-model="comment" 
            rows="3" 
            placeholder="请输入评语..."
          ></textarea>
        </div>
      </div>
      <div class="modal-footer">
        <button class="btn-cancel" @click="handleClose">取消</button>
        <button class="btn-submit" @click="handleSubmit" :disabled="loading">
          {{ loading ? '提交中...' : '提交评分' }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'

const props = defineProps({
  visible: Boolean,
  team: Object,
  sessionId: Number
})

const emit = defineEmits(['close', 'submit'])

const score = ref(null)
const comment = ref('')
const loading = ref(false)

// 重置表单
watch(() => props.visible, (newVal) => {
  if (newVal) {
    score.value = null
    comment.value = ''
  }
})

// 关闭弹窗
function handleClose() {
  emit('close')
}

// 提交评分
async function handleSubmit() {
  if (!score.value && score.value !== 0) {
    alert('请输入评分')
    return
  }
  
  if (score.value < 0 || score.value > 100) {
    alert('评分范围应为0-100')
    return
  }
  
  loading.value = true
  
  try {
    emit('submit', {
      team_id: props.team?.id,
      score: score.value,
      comment: comment.value
    })
    handleClose()
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.score-modal {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
}

.modal-content {
  position: relative;
  background: white;
  border-radius: 12px;
  width: 90%;
  max-width: 500px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
  animation: modalIn 0.3s ease;
}

@keyframes modalIn {
  from {
    opacity: 0;
    transform: translateY(-20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.modal-header {
  padding: 20px 24px;
  border-bottom: 1px solid #e5e7eb;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.modal-header h3 {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: #111827;
}

.btn-close {
  background: none;
  border: none;
  font-size: 24px;
  color: #9ca3af;
  cursor: pointer;
  padding: 0;
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.btn-close:hover {
  color: #374151;
}

.modal-body {
  padding: 24px;
}

.team-info {
  background: #f9fafb;
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 24px;
}

.team-label {
  font-size: 14px;
  color: #6b7280;
  margin-bottom: 4px;
}

.team-name {
  font-size: 16px;
  font-weight: 600;
  color: #111827;
}

.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: block;
  margin-bottom: 8px;
  font-size: 14px;
  font-weight: 500;
  color: #374151;
}

.score-input {
  display: flex;
  align-items: center;
  gap: 8px;
}

.score-input input {
  flex: 1;
  padding: 10px 12px;
  border: 1px solid #d1d5db;
  border-radius: 6px;
  font-size: 16px;
}

.score-input input:focus {
  outline: none;
  border-color: #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
}

.score-suffix {
  color: #6b7280;
  font-size: 14px;
}

textarea {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid #d1d5db;
  border-radius: 6px;
  font-size: 14px;
  resize: vertical;
}

textarea:focus {
  outline: none;
  border-color: #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
}

.modal-footer {
  padding: 16px 24px;
  border-top: 1px solid #e5e7eb;
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

.btn-cancel {
  padding: 8px 16px;
  border: 1px solid #d1d5db;
  border-radius: 6px;
  background: white;
  color: #374151;
  font-size: 14px;
  cursor: pointer;
}

.btn-cancel:hover {
  background: #f9fafb;
}

.btn-submit {
  padding: 8px 16px;
  border: none;
  border-radius: 6px;
  background: #3b82f6;
  color: white;
  font-size: 14px;
  cursor: pointer;
  min-width: 100px;
}

.btn-submit:hover {
  background: #2563eb;
}

.btn-submit:disabled {
  background: #93c5fd;
  cursor: not-allowed;
}
</style>
