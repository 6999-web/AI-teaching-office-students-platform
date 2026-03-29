<template>
  <div class="login-page">
    <!-- 页头 -->
    <header class="page-header">
      <div class="logo-box">
        <div class="logo-circle">
          <i class="fas fa-shield-alt"></i>
        </div>
        <div class="flex flex-col">
          <span class="text-sm font-bold text-[#1F2329] leading-tight">广西警察学院</span>
          <span class="text-[10px] text-[#8F959E] uppercase tracking-tighter">AI Police Education</span>
        </div>
      </div>
    </header>

    <!-- 主体内容 -->
    <main class="main-wrapper">
      <div class="login-card">
        <!-- 左侧：扫码区 -->
        <section class="qr-section">
          <div class="qr-title">扫码登录</div>
          <div class="qr-box">
            <img src="https://api.qrserver.com/v1/create-qr-code/?size=160x160&data=SmartPoliceLogin" alt="QR Code">
          </div>
          <div class="qr-tip">
            <p class="text-sm text-[#1F2329] font-medium mb-1">使用 <span class="text-blue-600">学习通 APP</span> 扫码</p>
            <p class="text-[12px] text-[#8F959E]">安全登录，无需输入密码</p>
          </div>

          <div class="mt-12 flex items-center gap-4 opacity-40">
            <i class="fas fa-mobile-alt text-2xl"></i>
            <i class="fas fa-exchange-alt text-sm"></i>
            <i class="fas fa-laptop text-2xl"></i>
          </div>
        </section>

        <!-- 右侧：账号区 -->
        <section class="account-section">
          <div class="tab-nav">
            <div
              class="tab-item"
              :class="{ active: loginType === 'student' }"
              @click="switchLoginType('student')"
            >
              学警登录
            </div>
            <div
              class="tab-item"
              :class="{ active: loginType === 'teacher' }"
              @click="switchLoginType('teacher')"
            >
              教工与管理员登录入口
            </div>
          </div>

          <form @submit.prevent="handleLogin">
            <div class="input-group">
              <input
                v-model="account"
                type="text"
                class="input-control"
                :placeholder="loginType === 'student' ? '学号 / 手机号' : '教工号 / 手机号'"
                required
              >
            </div>
            <div class="input-group">
              <input
                v-model="password"
                type="password"
                class="input-control"
                placeholder="请输入登录密码"
                required
              >
            </div>

            <div class="flex justify-between items-center mb-6 text-xs text-[#646A73]">
              <label class="flex items-center cursor-pointer">
                <input v-model="autoLogin" type="checkbox" class="mr-1"> 自动登录
              </label>
              <a href="#" class="hover:text-blue-600">找回密码</a>
            </div>

            <button type="submit" class="btn-login">立 即 登 录</button>

            <!-- 一键登录（测试用） -->
            <div class="quick-login mt-4 pt-4 border-t border-gray-100">
              <p class="text-[11px] text-gray-400 text-center mb-3">一键登录（测试用）</p>
              <div class="flex gap-2">
                <button
                  type="button"
                  class="flex-1 py-2 text-xs bg-green-50 text-green-600 border border-green-200 rounded hover:bg-green-100 transition-colors"
                  @click="quickLogin('student')"
                >
                  <i class="fas fa-user-graduate mr-1"></i>学生
                </button>
                <button
                  type="button"
                  class="flex-1 py-2 text-xs bg-blue-50 text-blue-600 border border-blue-200 rounded hover:bg-blue-100 transition-colors"
                  @click="quickLogin('teacher')"
                >
                  <i class="fas fa-chalkboard-teacher mr-1"></i>教师
                </button>
                <button
                  type="button"
                  class="flex-1 py-2 text-xs bg-purple-50 text-purple-600 border border-purple-200 rounded hover:bg-purple-100 transition-colors"
                  @click="quickLogin('admin')"
                >
                  <i class="fas fa-user-cog mr-1"></i>管理员
                </button>
              </div>
            </div>
          </form>

          <div class="external-footer">
            <div class="divider">其他登录方式</div>
            <button class="btn-sync" @click="syncAccount">
              <i class="fas fa-sync-alt text-blue-500"></i>
              <span>同步超星学习通账号数据</span>
            </button>
          </div>
        </section>
      </div>
    </main>

    <!-- 页脚 -->
    <footer class="page-footer">
      <div class="w-full flex flex-col items-start pl-[200px]">
        <div class="motto-tag">德才兼备 · 文武双全</div>
        <div class="flex gap-8 mb-4 text-xs text-[#646A73]">
          <a href="#" class="hover:text-blue-600">关于平台</a>
          <a href="#" class="hover:text-blue-600">使用协议</a>
          <a href="#" class="hover:text-blue-600">隐私权政策</a>
          <a href="#" class="hover:text-blue-600">技术支持</a>
        </div>
        <p class="text-[11px] text-[#8F959E] text-left">
          广西警察学院 信息技术中心 版权所有 © 2023-2024<br>
          桂ICP备XXXXXXXX号-1 | 演示版本 v2.5.0
        </p>
      </div>
    </footer>
  </div>
</template>

<script setup>
import { ref, inject } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { authAPI } from '@/api'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()
const showToast = inject('showToast', () => {})

// 登录类型
const loginType = ref('student')
const account = ref('')
const password = ref('')
const autoLogin = ref(false)

function switchLoginType(type) {
  loginType.value = type
}

async function doLogin({ username, password: pwd, expectedRole }) {
  await userStore.login({ username, password: pwd, expectedRole })
  const redirect = route.query.redirect || '/home'
  router.push(redirect)
}

function showLoginError(error) {
  const msg = String(error?.message || '')
  if (msg === 'ROLE_MISMATCH') {
    showToast('账号身份不匹配：请切换“学生/教师”入口再登录', 'warning')
    return
  }
  showToast('账号或密码错误', 'error')
}

async function handleLogin() {
  try {
    await doLogin({ username: account.value, password: password.value, expectedRole: loginType.value })
  } catch (error) {
    showLoginError(error)
  }
}

function syncAccount() {
  showToast('正在同步超星学习通账号数据...', 'info')
}

// 一键登录（测试用）
async function quickLogin(role) {
  try {
    const res = await authAPI.testLogin(role)
    const { access_token, user } = res
    
    // 直接存储
    localStorage.setItem('token', access_token)
    localStorage.setItem('role', user.role.toLowerCase())
    localStorage.setItem('userInfo', JSON.stringify(user))
    
    // 刷新页面让store重新加载
    window.location.href = '/home'
  } catch (e) {
    showToast('一键登录失败', 'error')
  }
}
</script>

<style scoped>
:root {
  --primary-blue: #1B63F2;
  --text-main: #1F2329;
  --text-second: #646A73;
  --bg-body: #F5F7FA;
}

.login-page {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background-color: var(--bg-body);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "PingFang SC", sans-serif;
}

/* 极简页头 */
.page-header {
  height: 64px;
  background: #fff;
  display: flex;
  align-items: center;
  padding: 0 40px;
  border-bottom: 1px solid #E5E6EB;
}

.logo-box {
  display: flex;
  align-items: center;
  gap: 12px;
}

.logo-circle {
  width: 32px;
  height: 32px;
  background: var(--primary-blue);
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
}

/* 主体内容区 */
.main-wrapper {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  background: radial-gradient(circle at 50% 50%, #EBF1FF 0%, #F5F7FA 100%);
  padding: 20px;
}

/* 宽版并排登录容器 */
.login-card {
  width: 860px;
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 12px 48px rgba(31, 35, 41, 0.08);
  display: flex;
  overflow: hidden;
  z-index: 10;
}

/* 左侧：二维码扫码区 */
.qr-section {
  flex: 1;
  background: #FAFAFB;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 48px;
  border-right: 1px solid #F2F3F5;
}

.qr-title {
  font-size: 18px;
  font-weight: 600;
  color: var(--text-main);
  margin-bottom: 24px;
}

.qr-box {
  width: 180px;
  height: 180px;
  background: #fff;
  padding: 12px;
  border: 1px solid #E5E6EB;
  border-radius: 4px;
  position: relative;
}

.qr-box img {
  width: 100%;
  height: 100%;
}

.qr-tip {
  margin-top: 20px;
  text-align: center;
}

/* 右侧：账号密码区 */
.account-section {
  flex: 1.2;
  padding: 48px 60px;
  display: flex;
  flex-direction: column;
}

.tab-nav {
  display: flex;
  gap: 32px;
  margin-bottom: 32px;
  border-bottom: 1px solid #F2F3F5;
}

.tab-item {
  padding-bottom: 12px;
  font-size: 16px;
  color: var(--text-second);
  cursor: pointer;
  position: relative;
}

.tab-item.active {
  color: var(--primary-blue);
  font-weight: 600;
}

.tab-item.active::after {
  content: '';
  position: absolute;
  bottom: -1px;
  left: 0;
  width: 100%;
  height: 2px;
  background: var(--primary-blue);
}

/* 表单控件 */
.input-group {
  margin-bottom: 20px;
}

.input-control {
  width: 100%;
  height: 48px;
  padding: 0 16px;
  border: 1px solid #DCDFE6;
  border-radius: 4px;
  font-size: 14px;
  outline: none;
  transition: all 0.2s;
  box-sizing: border-box;
}

.input-control:focus {
  border-color: var(--primary-blue);
  box-shadow: 0 0 0 3px rgba(27, 99, 242, 0.1);
}

.btn-login {
  width: 100%;
  height: 48px;
  background: var(--primary-blue);
  color: white;
  border: none;
  border-radius: 4px;
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
  margin-top: 10px;
  transition: background 0.2s;
}

.btn-login:hover {
  background: #1656D1;
}

/* 第三方同步区 */
.external-footer {
  margin-top: auto;
  padding-top: 32px;
}

.divider {
  display: flex;
  align-items: center;
  color: #8F959E;
  font-size: 12px;
  margin-bottom: 20px;
}

.divider::before, .divider::after {
  content: '';
  flex: 1;
  height: 1px;
  background: #F2F3F5;
}

.divider::before { margin-right: 12px; }
.divider::after { margin-left: 12px; }

.btn-sync {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  width: 100%;
  height: 40px;
  background: #fff;
  border: 1px solid #DCDFE6;
  border-radius: 4px;
  color: var(--text-main);
  font-size: 14px;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-sync:hover {
  border-color: var(--primary-blue);
  color: var(--primary-blue);
}

/* 页脚 */
.page-footer {
  background: #fff;
  padding: 32px 0;
  border-top: 1px solid #E5E6EB;
}

.motto-tag {
  display: inline-block;
  margin-bottom: 12px;
  padding: 4px 12px;
  background: #F2F3F5;
  color: #8F959E;
  font-size: 12px;
  border-radius: 20px;
  letter-spacing: 2px;
}
</style>
