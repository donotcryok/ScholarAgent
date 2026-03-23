/**
 * 前端 API 错误处理工具
 * 统一处理 API 错误，提供友好的错误提示
 */
import { toast } from '../composables/useToast'

/**
 * 错误类型枚举
 */
export const ErrorType = {
  NETWORK: 'NETWORK',
  AUTH: 'AUTH',
  NOT_FOUND: 'NOT_FOUND',
  VALIDATION: 'VALIDATION',
  RATE_LIMIT: 'RATE_LIMIT',
  SERVER: 'SERVER',
  UNKNOWN: 'UNKNOWN'
}

/**
 * 错误消息映射
 */
const ErrorMessages = {
  [ErrorType.NETWORK]: '网络连接失败，请检查网络设置',
  [ErrorType.AUTH]: '认证失败，请重新登录',
  [ErrorType.NOT_FOUND]: '请求的资源不存在',
  [ErrorType.VALIDATION]: '输入数据验证失败',
  [ErrorType.RATE_LIMIT]: '请求过于频繁，请稍后再试',
  [ErrorType.SERVER]: '服务器错误，请稍后再试',
  [ErrorType.UNKNOWN]: '发生未知错误'
}

/**
 * HTTP 状态码到错误类型的映射
 */
const HttpStatusMap = {
  400: ErrorType.VALIDATION,
  401: ErrorType.AUTH,
  403: ErrorType.AUTH,
  404: ErrorType.NOT_FOUND,
  422: ErrorType.VALIDATION,
  429: ErrorType.RATE_LIMIT,
  500: ErrorType.SERVER,
  502: ErrorType.SERVER,
  503: ErrorType.SERVER,
  504: ErrorType.SERVER
}

/**
 * API 错误类
 */
export class APIError extends Error {
  constructor(type, message, details = {}) {
    super(message)
    this.type = type
    this.details = details
    this.name = 'APIError'
  }
}

/**
 * 解析 API 错误
 * @param {Error} error - 原始错误对象
 * @returns {APIError} - 标准化的 API 错误
 */
export function parseAPIError(error) {
  // 网络错误
  if (!error.response) {
    return new APIError(
      ErrorType.NETWORK,
      '网络连接失败，请检查网络设置',
      { originalError: error.message }
    )
  }

  const { status, data } = error.response
  
  // 获取错误类型
  const type = HttpStatusMap[status] || ErrorType.UNKNOWN
  
  // 获取错误消息
  let message = data?.message || data?.detail || ErrorMessages[type]
  
  // 特殊处理速率限制
  if (status === 429) {
    const retryAfter = data?.retry_after || data?.detail?.retry_after || 60
    message = `请求过于频繁，请 ${retryAfter} 秒后再试`
  }

  return new APIError(type, message, {
    status,
    data,
    originalError: error
  })
}

/**
 * 处理 API 错误
 * @param {Error} error - 错误对象
 * @param {Object} options - 配置选项
 * @param {boolean} options.showToast - 是否显示 Toast 提示
 * @param {string} options.fallbackMessage - 默认错误消息
 * @returns {APIError} - 标准化的错误对象
 */
export function handleAPIError(error, options = {}) {
  const { showToast = true, fallbackMessage = '操作失败' } = options
  
  // 解析错误
  const apiError = error instanceof APIError 
    ? error 
    : parseAPIError(error)
  
  // 显示 Toast
  if (showToast) {
    const toastType = apiError.type === ErrorType.RATE_LIMIT ? 'warning' : 'error'
    toast[toastType](apiError.message || fallbackMessage)
  }
  
  // 记录错误（开发环境）
  if (import.meta.env.DEV) {
    console.error('[API Error]', {
      type: apiError.type,
      message: apiError.message,
      details: apiError.details
    })
  }
  
  return apiError
}

/**
 * 创建带错误处理的 API 调用包装器
 * @param {Function} apiCall - API 调用函数
 * @param {Object} options - 配置选项
 * @returns {Promise} - 包装后的 Promise
 */
export function withErrorHandling(apiCall, options = {}) {
  return async (...args) => {
    try {
      return await apiCall(...args)
    } catch (error) {
      throw handleAPIError(error, options)
    }
  }
}

/**
 * 全局错误处理器（用于 Vue 全局错误捕获）
 * @param {Error} error - 错误对象
 * @param {Object} vm - Vue 实例
 * @param {string} info - 错误信息
 */
export function globalErrorHandler(error, vm, info) {
  console.error('[Vue Error]', error, info)
  
  // API 错误
  if (error.response || error.type) {
    handleAPIError(error)
    return
  }
  
  // 其他错误
  toast.error('发生错误，请刷新页面重试')
}

/**
 * 设置 Axios 拦截器
 * @param {Object} axios - Axios 实例
 */
export function setupAxiosInterceptors(axios) {
  // 请求拦截器
  axios.interceptors.request.use(
    (config) => {
      // 可以在这里添加 token 等
      return config
    },
    (error) => {
      return Promise.reject(error)
    }
  )
  
  // 响应拦截器
  axios.interceptors.response.use(
    (response) => {
      // 检查业务错误
      if (response.data?.success === false) {
        const error = new APIError(
          ErrorType.SERVER,
          response.data.message || '操作失败',
          response.data
        )
        return Promise.reject(error)
      }
      return response
    },
    (error) => {
      const apiError = parseAPIError(error)
      return Promise.reject(apiError)
    }
  )
}

/**
 * 重试机制
 * @param {Function} fn - 要重试的函数
 * @param {number} retries - 重试次数
 * @param {number} delay - 重试间隔（毫秒）
 * @returns {Promise}
 */
export async function withRetry(fn, retries = 3, delay = 1000) {
  for (let i = 0; i < retries; i++) {
    try {
      return await fn()
    } catch (error) {
      // 速率限制错误不重试
      if (error.type === ErrorType.RATE_LIMIT) {
        throw error
      }
      
      // 最后一次重试失败
      if (i === retries - 1) {
        throw error
      }
      
      // 等待后重试
      await new Promise(resolve => setTimeout(resolve, delay * (i + 1)))
      
      if (import.meta.env.DEV) {
        console.log(`[Retry] 第 ${i + 1} 次重试...`)
      }
    }
  }
}

export default {
  ErrorType,
  APIError,
  parseAPIError,
  handleAPIError,
  withErrorHandling,
  globalErrorHandler,
  setupAxiosInterceptors,
  withRetry
}