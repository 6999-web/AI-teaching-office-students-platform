import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { authAPI, eduAPI } from '@/api'

export const useUserStore = defineStore('user', () => {
  const userInfo = ref(null)
  try {
    userInfo.value = JSON.parse(localStorage.getItem('userInfo') || 'null')
  } catch {
    userInfo.value = null
  }
  const token = ref(localStorage.getItem('token') || '')
  const currentRole = ref(localStorage.getItem('role') || 'student') // student | teacher | admin
  const currentCourse = ref(null)
  const semesters = ref([])
  const courses = ref([])

  const isLoggedIn = computed(() => !!token.value)

  function normalizeRole(role) {
    if (!role) return 'student'
    const upper = String(role).toUpperCase()
    if (upper === 'STUDENT') return 'student'
    if (upper === 'TEACHER') return 'teacher'
    if (upper === 'ADMIN') return 'admin'
    const lower = String(role).toLowerCase()
    if (lower === 'student' || lower === 'teacher' || lower === 'admin') return lower
    return 'student'
  }

  async function fetchUserInfo() {
    try {
      const data = await authAPI.getUserInfo()
      const role = normalizeRole(data?.role)
      const merged = { ...data, role }
      userInfo.value = merged
      currentRole.value = role
      localStorage.setItem('role', role)
      localStorage.setItem('userInfo', JSON.stringify(merged))
    } catch (error) {
      console.error('获取用户信息失败', error)
    }
  }

  async function updateUserInfo(payload) {
    const data = await authAPI.updateUserInfo(payload)
    const role = normalizeRole(data?.role)
    const merged = { ...data, role }
    userInfo.value = merged
    currentRole.value = role
    localStorage.setItem('role', role)
    localStorage.setItem('userInfo', JSON.stringify(merged))
    return merged
  }

  async function fetchSemesters() {
    try {
      const data = await eduAPI.getSemesters()
      semesters.value = data.items
    } catch (error) {
      console.error('获取学期列表失败', error)
    }
  }

  async function fetchCourses() {
    try {
      const currentSemester = semesters.value.find(s => s.is_current)
      const data = await eduAPI.getCourses(currentSemester?.id)
      courses.value = data.items
      if (courses.value.length > 0) {
        currentCourse.value = courses.value[0]
      }
    } catch (error) {
      console.error('获取课程列表失败', error)
    }
  }

  function setRole(role) {
    currentRole.value = role
    localStorage.setItem('role', role)
  }

  function setToken(newToken) {
    token.value = newToken
    localStorage.setItem('token', newToken)
  }

  function setUser(user) {
    const role = normalizeRole(user?.role)
    const merged = { ...user, role }
    userInfo.value = merged
    currentRole.value = role
    localStorage.setItem('role', role)
    localStorage.setItem('userInfo', JSON.stringify(merged))
  }

  function logout() {
    token.value = ''
    userInfo.value = null
    currentRole.value = 'student'
    localStorage.removeItem('token')
    localStorage.removeItem('role')
    localStorage.removeItem('userInfo')
  }

  async function login({ username, password, expectedRole }) {
    const tokenRes = await authAPI.login({ username, password })
    const accessToken = tokenRes?.access_token || ''
    setToken(accessToken)
    await fetchUserInfo()
    const allow =
      !expectedRole ||
      currentRole.value === expectedRole ||
      (expectedRole === 'teacher' && currentRole.value === 'admin')
    if (!allow) {
      logout()
      throw new Error('ROLE_MISMATCH')
    }
  }

  return {
    userInfo,
    token,
    currentRole,
    currentCourse,
    semesters,
    courses,
    isLoggedIn,
    fetchUserInfo,
    updateUserInfo,
    fetchSemesters,
    fetchCourses,
    setRole,
    setToken,
    setUser,
    logout,
    login
  }
})
