/**
 * Toast 通知管理器
 * 提供全局 toast 通知功能
 * 支持消息去重（相同消息在 3 秒内只显示一次）
 */
import { createApp, h, ref } from 'vue'
import ToastNotification from '../components/ToastNotification.vue'

// Toast 容器
let toastContainer = null
let toastApp = null

// 去重缓存：记录最近显示的消息及其时间
const dedupeCache = new Map()
const DEDUPE_TTL = 3000 // 3 秒内相同消息不重复显示

/**
 * 检查消息是否应该被去重
 * @param {string} type - 消息类型
 * @param {string} message - 消息内容
 * @returns {boolean} - true 表示应该跳过（已去重）
 */
function shouldDedupe(type, message) {
  // 只对 error 和 warning 类型进行去重
  if (type !== 'error' && type !== 'warning') {
    return false
  }
  
  const key = `${type}:${message}`
  const now = Date.now()
  
  if (dedupeCache.has(key)) {
    const lastShown = dedupeCache.get(key)
    if (now - lastShown < DEDUPE_TTL) {
      return true // 应该去重
    }
  }
  
  // 更新缓存
  dedupeCache.set(key, now)
  
  // 清理过期的缓存条目
  for (const [k, v] of dedupeCache.entries()) {
    if (now - v > DEDUPE_TTL) {
      dedupeCache.delete(k)
    }
  }
  
  return false
}

// 初始化 Toast 容器
function initToastContainer() {
  if (toastContainer) return

  // 创建容器元素
  toastContainer = document.createElement('div')
  toastContainer.id = 'toast-container'
  document.body.appendChild(toastContainer)

  // 创建 Vue 应用挂载到容器
  toastApp = createApp({
    setup() {
      const toasts = ref([])
      let toastId = 0

      const add = (options) => {
        // 去重检查
        if (shouldDedupe(options.type, options.message)) {
          console.log('[Toast] 消息已去重:', options.message)
          return null
        }
        
        const id = ++toastId
        toasts.value.push({
          id,
          ...options
        })
        return id
      }

      const remove = (id) => {
        const index = toasts.value.findIndex(t => t.id === id)
        if (index > -1) {
          toasts.value.splice(index, 1)
        }
      }

      const clear = () => {
        toasts.value = []
      }

      return {
        toasts,
        add,
        remove,
        clear
      }
    },
    render() {
      return h('div', { class: 'toast-container' },
        this.toasts.map(toast =>
          h(ToastNotification, {
            key: toast.id,
            type: toast.type,
            title: toast.title,
            message: toast.message,
            duration: toast.duration,
            onClose: () => this.remove(toast.id)
          })
        )
      )
    }
  })

  toastApp.mount(toastContainer)
}

/**
 * 显示 Toast 通知
 * @param {Object} options - Toast 配置
 * @param {string} options.type - 类型: success, error, warning, info
 * @param {string} options.title - 标题
 * @param {string} options.message - 消息内容
 * @param {number} options.duration - 显示时长（毫秒）
 */
function show(options) {
  initToastContainer()
  return toastApp._instance.proxy.add(options)
}

/**
 * 显示成功通知
 */
function success(message, title = '', duration = 3000) {
  return show({ type: 'success', message, title, duration })
}

/**
 * 显示错误通知
 */
function error(message, title = '', duration = 5000) {
  return show({ type: 'error', message, title, duration })
}

/**
 * 显示警告通知
 */
function warning(message, title = '', duration = 4000) {
  return show({ type: 'warning', message, title, duration })
}

/**
 * 显示信息通知
 */
function info(message, title = '', duration = 3000) {
  return show({ type: 'info', message, title, duration })
}

/**
 * 清除所有通知
 */
function clear() {
  if (toastApp) {
    toastApp._instance.proxy.clear()
  }
}

// 导出 composable
export function useToast() {
  return {
    show,
    success,
    error,
    warning,
    info,
    clear
  }
}

// 导出单例方法（用于非组件中使用）
export const toast = {
  show,
  success,
  error,
  warning,
  info,
  clear
}

export default toast