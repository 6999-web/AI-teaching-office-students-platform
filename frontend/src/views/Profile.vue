<template>
  <div class="flex gap-6">
    <aside class="w-60 shrink-0 bg-white border border-gray-200 rounded-lg p-3 h-fit">
      <button
        type="button"
        class="w-full flex items-center gap-3 px-3 py-2 rounded text-sm text-blue-600 bg-blue-50 font-semibold"
      >
        <i class="fas fa-user-circle w-5 text-center"></i>
        <span>基本信息</span>
      </button>
      <button
        type="button"
        class="w-full mt-1 flex items-center gap-3 px-3 py-2 rounded text-sm text-gray-600 hover:bg-gray-50 disabled:opacity-60"
        :disabled="changingPassword"
        @click="openPasswordDialog"
      >
        <i class="fas fa-key w-5 text-center"></i>
        <span>修改密码</span>
      </button>
      <button
        type="button"
        class="w-full mt-1 flex items-center gap-3 px-3 py-2 rounded text-sm text-gray-600 hover:bg-gray-50"
        @click="toastSoon"
      >
        <i class="fas fa-shield-alt w-5 text-center"></i>
        <span>安全设置</span>
      </button>
      <button
        type="button"
        class="w-full mt-1 flex items-center gap-3 px-3 py-2 rounded text-sm text-gray-600 hover:bg-gray-50"
        @click="toastSoon"
      >
        <i class="fas fa-bell w-5 text-center"></i>
        <span>通知偏好</span>
      </button>
      <button
        type="button"
        class="w-full mt-1 flex items-center gap-3 px-3 py-2 rounded text-sm text-gray-600 hover:bg-gray-50"
        @click="toastSoon"
      >
        <i class="fas fa-link w-5 text-center"></i>
        <span>三方绑定</span>
      </button>
    </aside>

    <main class="flex-1">
      <div class="ui-card">
        <div class="flex items-center justify-between mb-6">
          <h2 class="text-base font-bold">基本信息</h2>
          <div class="flex items-center gap-2">
            <button
              type="button"
              class="px-3 py-2 text-xs border border-gray-200 rounded hover:bg-gray-50 transition-colors"
              :disabled="saving"
              @click="resetForm"
            >
              重置
            </button>
            <button
              type="button"
              class="px-4 py-2 text-xs bg-blue-600 text-white rounded hover:bg-blue-700 transition-colors disabled:opacity-60"
              :disabled="saving"
              @click="save"
            >
              <span v-if="!saving">保存更改</span>
              <span v-else>保存中...</span>
            </button>
          </div>
        </div>

        <div class="flex items-center gap-5 mb-8">
          <div class="relative w-24 h-24 rounded-full overflow-hidden border border-gray-200 bg-gray-100 group">
            <img :src="avatarPreview" alt="avatar" class="w-full h-full object-cover">
            <button
              type="button"
              class="absolute inset-0 bg-black/40 text-white text-xs flex flex-col items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity"
              @click="triggerAvatarPick"
            >
              <i class="fas fa-camera mb-1"></i>
              <span>更换头像</span>
            </button>
            <input ref="avatarInput" type="file" accept="image/*" class="hidden" @change="onAvatarPicked">
          </div>
          <div class="min-w-0">
            <div class="text-sm font-semibold truncate">
              {{ userStore.userInfo?.real_name || userStore.userInfo?.username || '-' }}
            </div>
            <div class="text-xs text-gray-500 truncate">
              {{ userStore.userInfo?.username || '-' }} · {{ roleLabel }}
            </div>
            <div class="mt-2 flex flex-wrap gap-2">
              <button
                type="button"
                class="px-3 py-1.5 text-xs border border-gray-200 rounded hover:bg-gray-50 transition-colors"
                :disabled="saving"
                @click="clearAvatar"
              >
                清除头像
              </button>
              <button
                type="button"
                class="px-3 py-1.5 text-xs border border-gray-200 rounded hover:bg-gray-50 transition-colors"
                :disabled="saving"
                @click="useDefaultAvatar"
              >
                使用默认
              </button>
            </div>
          </div>
        </div>

        <div class="grid grid-cols-2 gap-6">
          <div>
            <label class="block text-xs font-semibold mb-2">
              真实姓名
              <span class="ml-1 text-green-600"><i class="fas fa-lock"></i> 绑定信息不可修改</span>
            </label>
            <input v-model="form.real_name" type="text" disabled class="w-full h-10 px-3 border rounded text-sm bg-gray-50 text-gray-400">
          </div>
          <div>
            <label class="block text-xs font-semibold mb-2">
              学号/工号
              <span class="ml-1 text-green-600"><i class="fas fa-lock"></i> 绑定信息不可修改</span>
            </label>
            <input :value="form.username" type="text" disabled class="w-full h-10 px-3 border rounded text-sm bg-gray-50 text-gray-400">
          </div>
          <div>
            <label class="block text-xs font-semibold mb-2">
              所属学院
              <span class="ml-1 text-green-600"><i class="fas fa-lock"></i> 绑定信息不可修改</span>
            </label>
            <select v-model="form.college" disabled class="w-full h-10 px-3 border rounded text-sm bg-gray-50 text-gray-400">
              <option value="">{{ form.college || '未设置' }}</option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-semibold mb-2">手机号码</label>
            <input v-model="form.phone" type="tel" class="w-full h-10 px-3 border rounded text-sm focus:outline-none focus:ring-2 focus:ring-blue-100 focus:border-blue-500">
          </div>
          <div class="col-span-2">
            <label class="block text-xs font-semibold mb-2">电子邮箱</label>
            <input v-model="form.email" type="email" class="w-full h-10 px-3 border rounded text-sm focus:outline-none focus:ring-2 focus:ring-blue-100 focus:border-blue-500">
          </div>
          <div class="col-span-2">
            <label class="block text-xs font-semibold mb-2">个性签名 / 简介</label>
            <textarea v-model="form.bio" rows="4" class="w-full px-3 py-2 border rounded text-sm resize-none focus:outline-none focus:ring-2 focus:ring-blue-100 focus:border-blue-500"></textarea>
          </div>
        </div>

        <div class="mt-8 p-4 bg-blue-50 rounded-lg flex items-center justify-between gap-4">
          <div class="flex items-center gap-3 min-w-0">
            <div class="w-10 h-10 bg-white rounded flex items-center justify-center shrink-0">
              <img src="https://api.dicebear.com/7.x/initials/svg?seed=CX" class="w-6 h-6" alt="cx">
            </div>
            <div class="min-w-0">
              <p class="text-sm font-bold text-blue-900">超星学习通数据状态</p>
              <p class="text-xs text-blue-700 opacity-80 truncate">
                {{ cxStatusText }}
              </p>
            </div>
          </div>
          <button
            type="button"
            class="text-blue-600 text-sm font-semibold hover:underline disabled:opacity-60 disabled:no-underline"
            :disabled="!canTriggerSync || syncing"
            @click="triggerSync"
          >
            <span v-if="!syncing">重新同步</span>
            <span v-else>同步中...</span>
          </button>
        </div>
      </div>
    </main>
  </div>

  <teleport to="body">
    <div v-if="showPasswordDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="closePasswordDialog">
      <div class="bg-white rounded-lg w-[520px] p-6">
        <h3 class="text-lg font-bold mb-4">修改密码</h3>
        <div class="grid grid-cols-2 gap-4">
          <div class="col-span-2">
            <label class="block text-xs font-semibold mb-2">原密码</label>
            <input v-model="passwordForm.oldPassword" type="password" class="w-full h-10 px-3 border rounded text-sm focus:outline-none focus:ring-2 focus:ring-blue-100 focus:border-blue-500" placeholder="请输入原密码">
          </div>
          <div>
            <label class="block text-xs font-semibold mb-2">新密码</label>
            <input v-model="passwordForm.newPassword" type="password" class="w-full h-10 px-3 border rounded text-sm focus:outline-none focus:ring-2 focus:ring-blue-100 focus:border-blue-500" placeholder="请输入新密码（至少6位）">
          </div>
          <div>
            <label class="block text-xs font-semibold mb-2">确认新密码</label>
            <input v-model="passwordForm.confirmPassword" type="password" class="w-full h-10 px-3 border rounded text-sm focus:outline-none focus:ring-2 focus:ring-blue-100 focus:border-blue-500" placeholder="请再次输入新密码">
          </div>
        </div>
        <div class="flex justify-end space-x-3 mt-6">
          <button class="btn-outline" type="button" :disabled="changingPassword" @click="closePasswordDialog">取消</button>
          <button class="btn-black" type="button" :disabled="changingPassword" @click="changePassword">
            <span v-if="!changingPassword">修改密码</span>
            <span v-else>修改中...</span>
          </button>
        </div>
      </div>
    </div>
  </teleport>
</template>

<script setup>
import { ref, computed, onMounted, inject } from 'vue'
import { useUserStore } from '@/stores/user'
import { chaoxingAPI, authAPI } from '@/api'

const userStore = useUserStore()
const showToast = inject('showToast', () => {})

const saving = ref(false)
const syncing = ref(false)
const changingPassword = ref(false)
const avatarInput = ref(null)
const showPasswordDialog = ref(false)

const passwordForm = ref({
  oldPassword: '',
  newPassword: '',
  confirmPassword: ''
})

const roleLabel = computed(() => {
  const labels = { student: '学生', teacher: '教师', admin: '管理员' }
  return labels[userStore.currentRole || userStore.userInfo?.role || 'student']
})

const defaultAvatarUrl = computed(() => {
  const role = userStore.currentRole || userStore.userInfo?.role || 'student'
  const seeds = { student: 'Felix', teacher: 'Alice', admin: 'Bob' }
  return `https://api.dicebear.com/7.x/avataaars/svg?seed=${seeds[role] || 'Felix'}`
})

const form = ref({
  real_name: '',
  username: '',
  college: '',
  phone: '',
  email: '',
  bio: '',
  avatar_url: ''
})

const original = ref(null)

const avatarPreview = computed(() => {
  return form.value.avatar_url || defaultAvatarUrl.value
})

const canTriggerSync = computed(() => {
  const role = userStore.currentRole || userStore.userInfo?.role || 'student'
  return role === 'teacher' || role === 'admin'
})

const cxStatusText = computed(() => {
  if (!canTriggerSync.value) return '学生账号：由系统自动同步（教师可手动触发）'
  return '可手动触发同步（模拟接口）'
})

function hydrateFormFromUser() {
  const u = userStore.userInfo || {}
  form.value = {
    real_name: u.real_name || '',
    username: u.username || '',
    college: u.college || '',
    phone: u.phone || '',
    email: u.email || '',
    bio: u.bio || '',
    avatar_url: u.avatar_url || ''
  }
  original.value = JSON.parse(JSON.stringify(form.value))
}

function resetForm() {
  if (!original.value) return
  form.value = JSON.parse(JSON.stringify(original.value))
  showToast('已重置', 'info')
}

function toastSoon() {
  showToast('该功能暂未开放', 'info')
}

function triggerAvatarPick() {
  if (saving.value) return
  avatarInput.value?.click()
}

function onAvatarPicked(e) {
  const file = e.target.files?.[0]
  if (!file) return
  const reader = new FileReader()
  reader.onload = () => {
    form.value.avatar_url = String(reader.result || '')
  }
  reader.readAsDataURL(file)
  e.target.value = ''
}

function clearAvatar() {
  form.value.avatar_url = ''
}

function useDefaultAvatar() {
  form.value.avatar_url = defaultAvatarUrl.value
}

async function save() {
  if (saving.value) return
  saving.value = true
  try {
    await userStore.updateUserInfo({
      phone: form.value.phone,
      email: form.value.email,
      bio: form.value.bio,
      avatar_url: form.value.avatar_url
    })
    hydrateFormFromUser()
    showToast('个人资料更新成功', 'success')
  } catch (e) {
    showToast('保存失败，请稍后重试', 'error')
  } finally {
    saving.value = false
  }
}

async function changePassword() {
  if (!passwordForm.value.oldPassword) {
    showToast('请输入原密码', 'warning')
    return
  }
  if (!passwordForm.value.newPassword) {
    showToast('请输入新密码', 'warning')
    return
  }
  if (passwordForm.value.newPassword.length < 6) {
    showToast('新密码长度不能少于6位', 'warning')
    return
  }
  if (passwordForm.value.newPassword !== passwordForm.value.confirmPassword) {
    showToast('两次输入的密码不一致', 'warning')
    return
  }
  
  changingPassword.value = true
  try {
    await authAPI.changePassword({
      old_password: passwordForm.value.oldPassword,
      new_password: passwordForm.value.newPassword
    })
    showToast('密码修改成功', 'success')
    passwordForm.value = { oldPassword: '', newPassword: '', confirmPassword: '' }
    showPasswordDialog.value = false
  } catch (e) {
    showToast(e.response?.data?.detail || '密码修改失败', 'error')
  } finally {
    changingPassword.value = false
  }
}

function openPasswordDialog() {
  showPasswordDialog.value = true
  passwordForm.value = { oldPassword: '', newPassword: '', confirmPassword: '' }
}

function closePasswordDialog() {
  if (changingPassword.value) return
  showPasswordDialog.value = false
}

async function triggerSync() {
  if (!canTriggerSync.value || syncing.value) return
  syncing.value = true
  try {
    const classId = 1
    const res = await chaoxingAPI.triggerSync(classId)
    showToast(res?.message || '同步完成', 'success')
  } catch (e) {
    showToast('同步失败', 'error')
  } finally {
    syncing.value = false
  }
}

onMounted(async () => {
  if (!userStore.userInfo) {
    await userStore.fetchUserInfo()
  }
  hydrateFormFromUser()
})
</script>
