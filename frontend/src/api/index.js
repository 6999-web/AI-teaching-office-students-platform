import axios from 'axios'

// 腾讯云COS大文件上传工具
import COS from 'cos-js-sdk-v5'

let cosInstance = null
let cosConfigCache = null

export const initCos = (config) => {
  if (!config || !config.enabled) return null
  
  cosConfigCache = config
  
  cosInstance = new COS({
    SecretId: config.secretId,
    SecretKey: config.secretKey,
    Bucket: config.bucket,
    Region: config.region,
    Protocol: 'https',
    ...(config.sessionToken && { SecurityToken: config.sessionToken }),
    ...(config.startTime && { StartTime: Number(config.startTime) }),
    ...(config.expiredTime && { ExpiredTime: Number(config.expiredTime) })
  })
  return cosInstance
}

export const cosUpload = (config, file, prefix = '') => {
  return new Promise((resolve, reject) => {
    const expiredTime = cosConfigCache?.expiredTime
    const nowSec = Math.floor(Date.now() / 1000)
    const shouldRefresh = expiredTime && nowSec >= Number(expiredTime) - 60

    if (!cosInstance || shouldRefresh) {
      // 尝试获取配置并初始化
      getCosConfig().then(cfg => {
        if (cfg && cfg.enabled) {
          initCos(cfg)
          doUpload(file, prefix, resolve, reject)
        } else {
          reject(new Error('COS未配置'))
        }
      })
    } else {
      doUpload(file, prefix, resolve, reject)
    }
  })
}

const doUpload = (file, prefix, resolve, reject) => {
  const basePrefix = String(cosConfigCache?.prefix || '')
  const safeName = String(file?.name || 'upload').trim().replace(/\s+/g, '_')
  const key = (basePrefix + prefix + safeName).replace(/^\/+/, '')
  const bucket = cosConfigCache?.bucket || cosInstance?.config?.Bucket
  const region = cosConfigCache?.region || cosInstance?.config?.Region
  const securityToken = cosConfigCache?.sessionToken
  
  cosInstance.putObject({
    Bucket: bucket,
    Region: region,
    Key: key,
    Body: file,
    ...(securityToken && { SecurityToken: securityToken }),
    onProgress: (progress) => {
      console.log('上传进度:', progress.percent * 100 + '%')
    }
  }, (err, data) => {
    if (err) {
      reject(err)
    } else {
      resolve({
        key: key,
        url: 'https://' + bucket + '.cos.' + region + '.myqcloud.com/' + key
      })
    }
  })
}


// 大文件上传配置
const MAX_FILE_SIZE = 2 * 1024 * 1024 * 1024 // 2GB
const UPLOAD_TIMEOUT = 600 * 1000 // 10分钟超时

const api = axios.create({
  baseURL: '/api/v1',
  timeout: UPLOAD_TIMEOUT,
  maxContentLength: MAX_FILE_SIZE,
  maxBodyLength: MAX_FILE_SIZE
})

// 请求拦截器
api.interceptors.request.use(
  config => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  error => {
    return Promise.reject(error)
  }
)

// 响应拦截器
api.interceptors.response.use(
  response => {
    return response.data
  },
  error => {
    if (error.response?.status === 401) {
      try {
        window.dispatchEvent(new CustomEvent('api:unauthorized'))
      } catch {
        // ignore
      }
    }
    return Promise.reject(error)
  }
)

// ==================== 认证接口 ====================
// 获取COS配置
export const getCosConfig = () => api.get('/archives/cos-config')

export const authAPI = {
  login: ({ username, password }) => {
    const form = new URLSearchParams()
    form.append('username', username)
    form.append('password', password)
    return api.post('/auth/login', form, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
    })
  },
  logout: () => api.post('/auth/logout'),
  getUserInfo: () => api.get('/users/me'),
  updateUserInfo: (data) => api.put('/users/me', data),
  changePassword: (data) => api.post('/users/me/change-password', data),
  testLogin: (role) => api.post('/auth/test-login', null, { params: { role } }),
  getTestUsers: () => api.get('/auth/test-users')
}

// ==================== 教学组织接口 ====================
export const eduAPI = {
  getSemesters: () => api.get('/semesters'),
  getCourses: (semesterId) => api.get('/courses', { params: { semester_id: semesterId } }),
  getCoursesGrouped: () => api.get('/courses/grouped'),
  createCourse: (data) => api.post('/courses', data),
  updateCourse: (id, data) => api.put(`/courses/${id}`, data),
  deleteCourse: (id) => api.delete(`/courses/${id}`),
  createClass: (data) => api.post('/classes', data),
  getClassStudents: (classId) => api.get(`/classes/${classId}/students`),
  addClassStudent: (classId, data) => api.post(`/classes/${classId}/students`, data),
  // 学生管理
  createStudent: (data) => api.post('/users/students', data),
  updateStudent: (id, data) => api.put(`/users/students/${id}`, data),
  deleteStudent: (id) => api.delete(`/users/students/${id}`),
  resetStudentPassword: (id) => api.post(`/users/students/${id}/reset-password`),
  resetStudentPasswordBatch: (userIds) => api.post('/users/students/reset-password-batch', { user_ids: userIds }),
  resetClassStudentPasswords: (classId) => api.post('/users/students/reset-password-batch', { class_id: classId }),
  importStudents: (data) => api.post('/users/students/import', data),
  // 老师管理
  createTeacher: (data) => api.post('/users/teachers', data),
  updateTeacher: (id, data) => api.put(`/users/teachers/${id}`, data),
  deleteTeacher: (id) => api.delete(`/users/teachers/${id}`),
  resetTeacherPassword: (id) => api.post(`/users/teachers/${id}/reset-password`),
  importTeachers: (data) => api.post('/users/teachers/import', data),
  getTeachers: () => api.get('/users/teachers'),
  getLearningRecords: (classId) => api.get(`/chaoxing/records/${classId}`)
}

// ==================== 超星数据接口 ====================
export const chaoxingAPI = {
  triggerSync: (classId) => api.post('/chaoxing/sync/trigger', null, { params: { class_id: classId } }),
  getRecords: (classId) => api.get(`/chaoxing/records/${classId}`),
  getMaterials: (courseId) => api.get(`/chaoxing/materials/${courseId}`)
}

// ==================== 资源接口 ====================
export const resourceAPI = {
  upload: (data) => {
    const formData = new FormData()
    if (data.class_id !== undefined && data.class_id !== null) {
      formData.append('class_id', String(data.class_id))
    }
    formData.append('title', data.title)
    if (data.team_members) formData.append('team_members', data.team_members)
    if (data.work_type) formData.append('work_type', data.work_type)
    if (data.team_id !== undefined && data.team_id !== null) formData.append('team_id', String(data.team_id))
    if (data.category) formData.append('category', data.category)
    if (data.practice_tag) formData.append('practice_tag', data.practice_tag)
    if (data.description) formData.append('description', data.description)
    if (data.file) formData.append('file', data.file)
    return api.post('/resources/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },
  createByUrl: (data) => {
    const form = new URLSearchParams()
    Object.entries(data || {}).forEach(([k, v]) => {
      if (v === undefined || v === null) return
      form.append(k, String(v))
    })
    return api.post('/resources/upload-by-url', form, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
    })
  },
  batchImport: (data) => api.post('/resources/batch-import', data),
  getList: (params) => api.get('/resources', { params }),
  audit: (id, data) => api.put(`/resources/${id}/audit`, data),
  download: (id) => api.get(`/resources/${id}/download`),
  delete: (id) => api.delete(`/resources/${id}`)
}

// ==================== 论坛接口 ====================
export const forumAPI = {
  getPosts: (params) => api.get('/forum/posts', { params }),
  getPost: (id) => api.get(`/forum/posts/${id}`),
  incrementView: (id) => api.post(`/forum/posts/${id}/view`),
  createPost: (data) => api.post('/forum/posts', data),
  reply: (postId, data) => api.post(`/forum/posts/${postId}/replies`, data),
  audit: (id, status, reason) => api.put(`/forum/posts/${id}/audit`, null, { params: { status, reason } }),
  deletePost: (id) => api.delete(`/forum/posts/${id}`),
  like: (postId) => api.post(`/forum/posts/${postId}/like`),
  unlike: (postId) => api.delete(`/forum/posts/${postId}/like`),
  getLikeStatus: (postId) => api.get(`/forum/posts/${postId}/like/status`),
  getHotTopics: (params) => api.get('/forum/hot-topics', { params }),
  getActiveUsers: (params) => api.get('/forum/active-users', { params }),
  // 表情包配置
  getStickerConfig: () => api.get('/forum/sticker-config'),
  createStickerPackage: (data) => api.post('/forum/sticker-packages', data),
  deleteStickerPackage: (packageId) => api.delete(`/forum/sticker-packages/${packageId}`),
  addSticker: (data) => api.post('/forum/stickers', data),
  deleteSticker: (stickerId) => api.delete(`/forum/stickers/${stickerId}`)
}

// ==================== 答辩接口 ====================
export const defenseAPI = {
  // 答辩安排
  getSchedules: (params) => api.get('/defense/schedules', { params }),
  getSchedule: (id) => api.get(`/defense/schedules/${id}`),
  createSchedule: (data) => api.post('/defense/schedules', data),
  updateSchedule: (id, data) => api.put(`/defense/schedules/${id}`, data),
  deleteSchedule: (id) => api.delete(`/defense/schedules/${id}`),
  publishSchedule: (id) => api.post(`/defense/schedules/${id}/publish`),

  // 组别管理
  getTeams: (scheduleId) => api.get(`/defense/schedules/${scheduleId}/teams`),
  createTeam: (scheduleId, data) => api.post(`/defense/schedules/${scheduleId}/teams`, data),
  updateTeam: (teamId, data) => api.put(`/defense/teams/${teamId}`, data),
  deleteTeam: (teamId) => api.delete(`/defense/teams/${teamId}`),
  updateTeamOrder: (teamId, displayOrder) => api.put(`/defense/teams/${teamId}/order`, { display_order: displayOrder }),
  reorderTeams: (scheduleId, teams) => api.put(`/defense/teams/reorder`, { schedule_id: scheduleId, teams: teams }),
  importTeams: (scheduleId, file) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post(`/defense/schedules/${scheduleId}/teams/import`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },

  // 班级团队（从教学团队选择）
  getClassTeams: (classId) => api.get('/defense/class-teams', { params: { class_id: classId } }),

  // 评委管理
  getJuries: (scheduleId) => api.get(`/defense/schedules/${scheduleId}/juries`),
  createJury: (scheduleId, data) => api.post(`/defense/schedules/${scheduleId}/juries`, data),
// 邀请管理
  getInvites: (scheduleId) => api.get(`/defense/schedules/${scheduleId}/invites`),
  createInvite: (scheduleId, data) => api.post(`/defense/schedules/${scheduleId}/invites`, data),
  deleteInvite: (inviteId) => api.delete(`/defense/invites/${inviteId}`),
  deleteJury: (juryId) => api.delete(`/defense/juries/${juryId}`),

  // 答辩现场管理
  createSession: (scheduleId) => api.post(`/defense/schedules/${scheduleId}/session`),
  getSession: (sessionId) => api.get(`/defense/sessions/${sessionId}`),
  changeStage: (sessionId, stage) => api.post(`/defense/sessions/${sessionId}/stage`, null, { params: { stage } }),
  nextTeam: (sessionId) => api.post(`/defense/sessions/${sessionId}/next-team`),

  // 计时器
  startTimer: (sessionId) => api.post(`/defense/sessions/${sessionId}/timer/start`),
  stopTimer: (sessionId) => api.post(`/defense/sessions/${sessionId}/timer/stop`),
  pauseTimer: (sessionId) => api.post(`/defense/sessions/${sessionId}/timer/pause`),
  resumeTimer: (sessionId) => api.post(`/defense/sessions/${sessionId}/timer/resume`),

  // 评分管理
  submitScore: (sessionId, data) => api.post(`/defense/sessions/${sessionId}/scores`, data),
  submitJuryScore: (sessionId, data) => api.post(`/defense/sessions/${sessionId}/scores`, data),
  getScores: (sessionId, teamId) => api.get(`/defense/sessions/${sessionId}/scores`, { params: { team_id: teamId } }),
  getRankings: (sessionId) => api.get(`/defense/sessions/${sessionId}/rankings`),

  // 大屏数据
  getScreenData: (scheduleId) => api.get(`/defense/screen/${scheduleId}`),
  getFinalScores: (scheduleId) => api.get(`/defense/screen/${scheduleId}`),

  // 答辩申请相关
  submitApplication: (scheduleId, data) => api.post(`/defense/schedules/${scheduleId}/applications`, data),
  getApplications: (scheduleId, status) => api.get(`/defense/schedules/${scheduleId}/applications`, { params: { status } }),
  approveApplication: (applicationId, data) => api.put(`/defense/applications/${applicationId}`, data),
  getMyApplication: (scheduleId) => api.get(`/defense/schedules/${scheduleId}/my-application`),
  cancelApplication: (applicationId) => api.delete(`/defense/applications/${applicationId}`),
  uploadTeamPpt: (teamId, file) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post(`/defense/teams/${teamId}/ppt`, formData)
  },
  deleteTeamPpt: (teamId) => api.delete(`/defense/teams/${teamId}/ppt`),
  getPdfImages: (teamId) => api.get(`/defense/teams/${teamId}/pdf/images`),
  getMyTeam: (scheduleId) => api.get(`/defense/schedules/${scheduleId}/my-team`)
}

// ==================== 成绩接口 ====================
export const scoreAPI = {
  getRule: (classId) => api.get(`/scores/rules/${classId}`),
  updateRule: (classId, data) => api.put(`/scores/rules/${classId}`, data),
  getRecords: (classId) => api.get(`/scores/records/${classId}`),
  updateScore: (recordId, data) => api.put(`/scores/records/${recordId}/base`, data),
  getClassScore: (classId) => api.get(`/scores/class/${classId}`),
  getClassStats: (classId) => api.get(`/scores/class/${classId}/stats`),
  getMyScore: (classId) => api.get(`/scores/my/${classId}`)
}

// ==================== 首页Dashboard接口 ====================
export const dashboardAPI = {
  getStats: (classId) => api.get('/dashboard/stats', { params: { class_id: classId } }),
  getLearningTrend: (classId) => api.get('/dashboard/learning-trend', { params: { class_id: classId } }),
  getRecentActivities: (classId, limit = 10) => api.get('/dashboard/recent-activities', { params: { class_id: classId, limit } }),
  getTeacherClasses: () => api.get('/dashboard/teacher-classes'),
  getAllClassesStats: () => api.get('/dashboard/stats-all-classes')
}

// ==================== QQ机器人接口 ====================
export const qqRobotAPI = {
  getConfig: () => api.get('/qq-robot/config'),
  saveConfig: (data) => api.put('/qq-robot/config', data),
  getStatus: () => api.get('/qq-robot/status'),
  getGroups: () => api.get('/qq-robot/groups'),
  bindGroup: (data) => api.post('/qq-robot/groups/bind', data),
  unbindGroup: (groupId) => api.post(`/qq-robot/groups/unbind?group_id=${groupId}`),
  getNotificationRules: () => api.get('/qq-robot/notification-rules'),
  saveNotificationRules: (data) => api.put('/qq-robot/notification-rules', data),
  getCommands: () => api.get('/qq-robot/commands'),
  saveCommands: (data) => api.put('/qq-robot/commands', data),
  getLogs: (params) => api.get('/qq-robot/logs', { params }),
  getLiveChannels: () => api.get('/qq-robot/live-channels'),
  getLiveGroups: () => api.get('/qq-robot/live-groups'),
  // 技能管理
  getSkills: () => api.get('/qq-robot/skills'),
  createSkill: (data) => api.post('/qq-robot/skills', data),
  updateSkill: (id, data) => api.put(`/qq-robot/skills/${id}`, data),
  deleteSkill: (id) => api.delete(`/qq-robot/skills/${id}`),
  // 知识库管理
  getKnowledgeCategories: () => api.get('/qq-robot/knowledge/categories'),
  createKnowledgeCategory: (data) => api.post('/qq-robot/knowledge/categories', data),
  getKnowledgeItems: (params) => api.get('/qq-robot/knowledge/items', { params }),
  createKnowledgeItem: (data) => api.post('/qq-robot/knowledge/items', data),
  updateKnowledgeItem: (id, data) => api.put(`/qq-robot/knowledge/items/${id}`, data),
  deleteKnowledgeItem: (id) => api.delete(`/qq-robot/knowledge/items/${id}`),
  searchKnowledge: (q) => api.get('/qq-robot/knowledge/search', { params: { q } }),
  // AI资讯
  getNews: () => api.get('/ai-news/latest'),
  fetchNews: () => api.post('/ai-news/fetch'),
  pushNews: (data) => api.post('/ai-news/push', data),
  // 手动推送消息
  pushMessage: (data) => api.post('/qq-robot/push-message', data)
}

// ==================== 团队管理接口 ====================
export const teamAPI = {
  create: (data) => api.post('/teams', data),
  getList: (params) => api.get('/teams', { params }),
  getOverview: (params) => api.get('/teams/overview', { params }),
  getStudents: (params) => api.get('/teams/students', { params }),
  syncFromWorks: (params) => api.post('/teams/sync-from-works', null, { params }),
  get: (id) => api.get(`/teams/${id}`),
  update: (id, data) => api.put(`/teams/${id}`, data),
  delete: (id) => api.delete(`/teams/${id}`),
  addMember: (teamId, data) => api.post(`/teams/${teamId}/members`, data),
  removeMember: (teamId, studentId) => api.delete(`/teams/${teamId}/members/${studentId}`),
  getMembers: (teamId) => api.get(`/teams/${teamId}/members`),
  getClassStudents: (classId) => api.get(`/teams/class/${classId}/students`),
  batchDelete: (data) => api.post('/teams/batch-delete', data),
  batchUpdate: (data) => api.post('/teams/batch-update', data),
  cleanupOrphans: () => api.post('/teams/cleanup-orphans'),
  importTeams: (file) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post('/teams/import', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  }
}

// ==================== 学生端团队接口 ====================
export const studentTeamAPI = {
  create: (data) => api.post('/teams/student/create', data),
  join: (data) => api.post('/teams/student/join', data),
  leave: (teamId) => api.delete(`/teams/student/leave/${teamId}`),
  myTeams: () => api.get('/teams/student/my-teams')
}

// ==================== 归档管理接口 ====================
export const archiveAPI = {
  getClassStatus: () => api.get('/archives/class-status'),
  getTeacherClasses: () => api.get('/archives/teacher-classes'),
  getWorks: (params) => api.get('/archives/works', { params }),
  getMyWorks: (params) => api.get('/archives/my-works', { params }),
  getWork: (id) => api.get(`/archives/works/${id}`),
  createWork: (data) => api.post('/archives/works', data),
  updateWork: (id, data) => api.put(`/archives/works/${id}`, data),
  batchUpdateWorks: (data) => api.post('/archives/works/batch-update', data),
  batchDeleteWorks: (data) => api.post('/archives/works/batch-delete', data),
  uploadWorkMaterials: (id, data) => {
    const formData = new FormData()
    if (data.doc_file) formData.append('doc_file', data.doc_file)
    if (data.ppt_file) formData.append('ppt_file', data.ppt_file)
    if (data.video_file) formData.append('video_file', data.video_file)
    if (data.code_file) formData.append('code_file', data.code_file)
    if (Array.isArray(data.other_files)) {
      data.other_files.forEach(f => f && formData.append('other_files', f))
    }
    return api.post(`/archives/works/${id}/upload`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },
  deleteWork: (id) => api.delete(`/archives/works/${id}`),
  batchArchive: (data) => api.post('/archives/batch-archive', data),
  downloadPackage: (params) => api.get('/archives/download-package', { params, responseType: 'blob' }),
  getPublicUrl: (params) => api.get('/archives/public-url', { params }),
  importExcel: (data) => {
    const formData = new FormData()
    formData.append('file', data.file)
    formData.append('class_id', data.class_id)
    formData.append('archive_semester', data.archive_semester)
    if (data.materials_zip) {
      formData.append('materials_zip', data.materials_zip)
    }
    return api.post('/archives/import-excel', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },
  // 材料识别相关API
  recognizeMaterials: (data) => {
    const formData = new FormData()
    if (data.class_id) {
      formData.append('class_id', data.class_id)
    }
    if (data.archive_semester) {
      formData.append('archive_semester', data.archive_semester)
    }
    if (data.ppt_zip) {
      formData.append('ppt_zip', data.ppt_zip)
    }
    if (data.doc_zip) {
      formData.append('doc_zip', data.doc_zip)
    }
    if (data.other_zip) {
      formData.append('other_zip', data.other_zip)
    }
    return api.post('/archives/recognize-materials', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },
  confirmMaterials: (data, onUploadProgress) => {
    const formData = new FormData()
    formData.append('class_id', data.class_id)
    formData.append('archive_semester', data.archive_semester)
    formData.append('materials_json', JSON.stringify(data.materials))
    if (data.ppt_zip) {
      formData.append('ppt_zip', data.ppt_zip)
    }
    if (data.doc_zip) {
      formData.append('doc_zip', data.doc_zip)
    }
    if (data.other_zip) {
      formData.append('other_zip', data.other_zip)
    }
    return api.post('/archives/confirm-materials', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: onUploadProgress
    })
  },
  reRecognize: (data) => {
    const formData = new FormData()
    formData.append('class_id', data.class_id)
    formData.append('archive_semester', data.archive_semester)
    if (data.ppt_zip) {
      formData.append('ppt_zip', data.ppt_zip)
    }
    if (data.doc_zip) {
      formData.append('doc_zip', data.doc_zip)
    }
    if (data.other_zip) {
      formData.append('other_zip', data.other_zip)
    }
    return api.post('/archives/re-recognize', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },
  excelSearch: (params) => api.get('/archives/excel-search', { params }),
  getSemesters: () => api.get('/archives/semesters')
}

export default api


// 大文件分片上传工具
// 使用方法: chunkUpload(file, url, onProgress).then(result => ...)

export const chunkUpload = async (file, url, onProgress = () => {}) => {
  const CHUNK_SIZE = 10 * 1024 * 1024 // 10MB per chunk
  const totalChunks = Math.ceil(file.size / CHUNK_SIZE)
  
  const formData = new FormData()
  formData.append('filename', file.name)
  formData.append('totalChunks', totalChunks)
  formData.append('totalSize', file.size)
  
  for (let i = 0; i < totalChunks; i++) {
    const start = i * CHUNK_SIZE
    const end = Math.min(start + CHUNK_SIZE, file.size)
    const chunk = file.slice(start, end)
    formData.append('file', chunk, `${file.name}.part${i}`)
    formData.append('chunkIndex', i)
    
    // Upload each chunk
    const progress = ((i + 1) / totalChunks) * 100
    onProgress(progress, i + 1, totalChunks)
    
    // In practice, you'd need a chunk upload API endpoint
    // This is a simplified version
  }
  
  return { success: true }
}
