<template>
  <div class="confirm-modal" v-if="visible">
    <div class="modal-overlay" @click="handleConfirm"></div>
    <div class="modal-content">
      <div class="modal-header">
        <h3>{{ title }}</h3>
      </div>
      <div class="modal-body">
        <p>{{ message }}</p>
        <div class="countdown-timer">
          <div class="timer-circle">
            <span class="timer-value">{{ countdown }}</span>
            <span class="timer-label">秒后自动确认</span>
          </div>
        </div>
      </div>
      <div class="modal-footer">
        <button class="btn-cancel" @click="handleCancel" :disabled="loading">
          取消
        </button>
        <button class="btn-confirm" @click="handleConfirm" :disabled="loading">
          {{ loading ? '处理中...' : confirmText }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, onUnmounted } from 'vue'

const props = defineProps({
  visible: Boolean,
  title: {
    type: String,
    default: '操作确认'
  },
  message: {
    type: String,
    default: '是否确认执行此操作？'
  },
  confirmText: {
    type: String,
    default: '确认'
  },
  autoConfirmSeconds: {
    type: Number,
    default: 10
  }
})

const emit = defineEmits(['confirm', 'cancel'])

const countdown = ref(props.autoConfirmSeconds)
const loading = ref(false)
let timer = null

// 开始倒计时
watch(() => props.visible, (newVal) => {
  if (newVal) {
    countdown.value = props.autoConfirmSeconds
    startCountdown()
  } else {
    stopCountdown()
  }
})

function startCountdown() {
  stopCountdown() // 确保没有重复的定时器
  timer = setInterval(() => {
    if (countdown.value > 0) {
      countdown.value--
    } else {
      // 倒计时结束，自动确认
      handleConfirm()
    }
  }, 1000)
}

function stopCountdown() {
  if (timer) {
    clearInterval(timer)
    timer = null
  }
}

// 确认操作
async function handleConfirm() {
  loading.value = true
  stopCountdown()
  try {
    emit('confirm')
  } finally {
    loading.value = false
  }
}

// 取消操作
function handleCancel() {
  stopCountdown()
  emit('cancel')
}

// 组件卸载时清理定时器
onUnmounted(() => {
  stopCountdown()
})
</script>

<style scoped>
.confirm-modal {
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
  background: rgba(0, 0, 0, 0.6);
}

.modal-content {
  position: relative;
  background: white;
  border-radius: 12px;
  width: 90%;
  max-width: 400px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
  animation: modalIn 0.3s ease;
  text-align: center;
}

@keyframes modalIn {
  from {
    opacity: 0;
    transform: scale(0.95);
  }
  to {
    opacity: 1;
    transform: scale(1);
  }
}

.modal-header {
  padding: 24px;
  border-bottom: 1px solid #e5e7eb;
}

.modal-header h3 {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: #111827;
}

.modal-body {
  padding: 24px;
}

.modal-body p {
  margin: 0 0 24px;
  font-size: 16px;
  color: #4b5563;
  line-height: 1.5;
}

.countdown-timer {
  margin-bottom: 12px;
}

.timer-circle {
  width: 100px;
  height: 100px;
  border-radius: 50%;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: white;
  box-shadow: 0 10px 30px rgba(102, 126, 234, 0.4);
}

.timer-value {
  font-size: 36px;
  font-weight: 700;
  line-height: 1;
}

.timer-label {
  font-size: 12px;
  opacity: 0.9;
  margin-top: 4px;
}

.modal-footer {
  padding: 16px 24px;
  border-top: 1px solid #e5e7eb;
  display: flex;
  justify-content: center;
  gap: 16px;
}

.btn-cancel {
  padding: 10px 20px;
  border: 1px solid #d1d5db;
  border-radius: 6px;
  background: white;
  color: #374151;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  min-width: 100px;
}

.btn-cancel:hover {
  background: #f9fafb;
}

.btn-cancel:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-confirm {
  padding: 10px 20px;
  border: none;
  border-radius: 6px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  min-width: 100px;
}

.btn-confirm:hover {
  opacity: 0.9;
}

.btn-confirm:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
</style>
