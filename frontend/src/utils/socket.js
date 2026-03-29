import { io } from 'socket.io-client'
import { ref } from 'vue'

const SOCKET_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

class SocketService {
  constructor() {
    this.socket = null
    this.isConnected = ref(false)
    this.listeners = new Map() // event -> Set of callbacks
    this.reconnectAttempts = 0
    this.maxReconnectAttempts = 5
    this.pendingClassId = null
  }

  connect(options = {}) {
    if (this.socket?.connected) {
      if (options.classId) {
        this.pendingClassId = options.classId
        this.joinClass(options.classId)
      }
      return this.socket
    }

    const token = localStorage.getItem('token')
    const userInfo = JSON.parse(localStorage.getItem('userInfo') || '{}')

    if (options.classId) {
      this.pendingClassId = options.classId
    }

    this.socket = io(SOCKET_URL, {
      path: '/socket.io',
      auth: {
        user_id: userInfo.id || options.userId,
        class_id: options.classId || 1,
        role: userInfo.role || options.role || 'student'
      },
      transports: ['websocket', 'polling'],
      reconnection: false,
      reconnectionAttempts: 0,
      timeout: 10000,
      forceNew: true
    })

    this.setupEventHandlers()

    return this.socket
  }

  setupEventHandlers() {
    this.socket.on('connect', () => {
      console.log('[Socket] Connected:', this.socket.id)
      this.isConnected.value = true
      this.reconnectAttempts = 0

      if (this.pendingClassId) {
        this.joinClass(this.pendingClassId)
      }

      const token = localStorage.getItem('token')
      if (token) {
        this.authenticate()
      }
    })

    this.socket.on('disconnect', (reason) => {
      console.log('[Socket] Disconnected:', reason)
      this.isConnected.value = false
    })

    this.socket.on('connect_error', (error) => {
      console.warn('[Socket] Connection error (non-critical):', error.message)
      this.reconnectAttempts++
    })

    this.socket.on('reconnect', (attemptNumber) => {
      console.log('[Socket] Reconnected after', attemptNumber, 'attempts')
      this.isConnected.value = true
    })

    this.socket.on('reconnect_failed', () => {
      console.error('[Socket] Reconnection failed after max attempts')
    })

    this.socket.io.on('reconnect_attempt', (attemptNumber) => {
      console.log('[Socket] Reconnection attempt:', attemptNumber)
    })
  }

  authenticate() {
    const token = localStorage.getItem('token')
    if (token) {
      this.socket.emit('auth', { token })
    }
  }

  joinClass(classId) {
    if (this.socket?.connected) {
      this.socket.emit('join_class', { class_id: classId })
    }
  }

  leaveClass(classId) {
    if (this.socket?.connected) {
      this.socket.emit('leave_class', { class_id: classId })
    }
  }

  on(event, callback) {
    if (this.socket) {
      this.socket.on(event, callback)
      if (!this.listeners.has(event)) {
        this.listeners.set(event, new Set())
      }
      this.listeners.get(event).add(callback)
    }
  }

  off(event, callback) {
    if (this.socket) {
      if (callback) {
        this.socket.off(event, callback)
        if (this.listeners.has(event)) {
          this.listeners.get(event).delete(callback)
        }
      } else if (this.listeners.has(event)) {
        // 如果没传 callback，移除该事件的所有监听器
        this.listeners.get(event).forEach(cb => {
          this.socket.off(event, cb)
        })
        this.listeners.delete(event)
      }
    }
  }

  emitLocal(event, data) {
    if (this.listeners.has(event)) {
      this.listeners.get(event).forEach(cb => cb(data))
    }
  }

  offAll() {
    if (this.socket) {
      this.listeners.forEach((callback, event) => {
        this.socket.off(event, callback)
      })
      this.listeners.clear()
    }
  }

  disconnect() {
    if (this.socket) {
      this.socket.disconnect()
      this.socket = null
      this.isConnected.value = false
    }
  }

  getSocket() {
    return this.socket
  }

  getConnectionStatus() {
    return this.isConnected
  }
}

const socketService = new SocketService()

export const useSocket = () => {
  return {
    socket: socketService.getSocket(),
    isConnected: socketService.getConnectionStatus(),
    connect: (options) => socketService.connect(options),
    disconnect: () => socketService.disconnect(),
    joinClass: (classId) => socketService.joinClass(classId),
    leaveClass: (classId) => socketService.leaveClass(classId),
    on: (event, callback) => socketService.on(event, callback),
    off: (event, callback) => socketService.off(event, callback),
    emitLocal: (event, data) => socketService.emitLocal(event, data),
    offAll: () => socketService.offAll()
  }
}

export const SocketEvents = {
  NEW_POST: 'new_post',
  NEW_REPLY: 'new_reply',
  POST_AUDITED: 'post_audited',
  WORK_AUDITED: 'work_audited',
  DEFENSE_UPDATE: 'defense_update',
  SCORE_PUBLISHED: 'score_published',
  NOTIFICATION: 'notification'
}

export default socketService
