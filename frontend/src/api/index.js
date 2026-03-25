import axios from 'axios'

// 创建axios实例
const api = axios.create({
  baseURL: '/api',
  timeout: 120000,  // 120秒超时，适配 AI 大模型响应
  headers: {
    'Content-Type': 'application/json'
  }
})

// 响应拦截器
api.interceptors.response.use(
  response => {
    return response.data
  },
  error => {
    console.error('API Error:', error)
    return Promise.reject(error)
  }
)

// ==================== 论文相关API ====================

/**
 * 获取论文列表
 * @param {Object} params - 查询参数
 * @param {number} params.page - 页码
 * @param {number} params.page_size - 每页数量
 * @param {string} params.search - 搜索关键词
 * @param {string} params.ccf_rank - CCF评级筛选
 * @param {string} params.core_rank - CORE评级筛选
 * @param {number} params.year - 年份筛选
 */
export const getPapers = (params = {}) => {
  return api.get('/papers', { params })
}

/**
 * 搜索论文（用于 Command Palette 快捷搜索）
 * @param {string} query - 搜索关键词
 * @param {number} limit - 返回数量限制
 */
export const searchPapers = (query, limit = 10) => {
  return api.get('/papers', { params: { search: query, page_size: limit } })
}

/**
 * 获取作者统计信息（用于侧边栏导航）
 */
export const getAuthorStats = () => {
  return api.get('/papers/author-stats')
}

/**
 * 获取单篇论文详情
 * @param {number} id - 论文ID
 */
export const getPaper = (id) => {
  return api.get(`/papers/${id}`)
}

/**
 * 创建论文
 * @param {Object} data - 论文数据
 */
export const createPaper = (data) => {
  return api.post('/papers', data)
}

/**
 * 自动解析创建论文（v3.0.0）
 * @param {Object} data - { title: string, auto_parse: boolean }
 */
export const createPaperAuto = (data) => {
  return api.post('/papers/auto-parse', data)
}

/**
 * 解析论文元数据（预览）
 * @param {Object} data - { title: string }
 * @param {AbortSignal} signal - 可选的 AbortSignal 用于取消请求
 */
export const parsePaper = (data, signal = null) => {
  const config = signal ? { signal } : {}
  return api.post('/papers/parse', data, config)
}

/**
 * 搜索论文候选列表
 * 支持标题、DOI、arXiv ID、URL 等多种输入格式
 * @param {Object} data - { title: string }
 * @param {number} maxResults - 最大返回结果数
 * @param {AbortSignal} signal - 可选的 AbortSignal 用于取消请求
 */
export const searchPaperCandidates = (data, maxResults = 5, signal = null) => {
  const config = {
    params: { max_results: maxResults },
    ...(signal ? { signal } : {})
  }
  return api.post('/papers/search-candidates', data, config)
}

/**
 * 从预览数据创建论文（强制预览-确认-添加流程）
 * 用户必须先预览解析结果，确认后再调用此接口创建论文
 * @param {Object} data - 预览数据（包含 title, year, venue, authors 等）
 */
export const createPaperFromPreview = (data) => {
  return api.post('/papers/create-from-preview', data)
}

/**
 * 更新论文
 * @param {number} id - 论文ID
 * @param {Object} data - 更新数据
 */
export const updatePaper = (id, data) => {
  return api.put(`/papers/${id}`, data)
}

/**
 * 人工覆写论文元数据
 * 支持完整元数据编辑和作者角色调整
 * @param {number} id - 论文ID
 * @param {Object} data - 覆写数据
 * @param {string} data.title - 论文标题
 * @param {number} data.year - 发表年份
 * @param {string} data.venue - 发表会议/期刊
 * @param {string} data.ccf_rank - CCF评级 (手动覆写)
 * @param {string} data.core_rank - CORE评级 (手动覆写)
 * @param {string} data.abstract - 摘要
 * @param {string} data.doi - DOI
 * @param {Array} data.authors_roles - 作者角色更新列表
 * @param {boolean} data.override_venue_rank - 是否覆写 venue 自动匹配的评级
 */
export const manualOverridePaper = (id, data) => {
  return api.put(`/papers/${id}/manual-override`, data)
}

/**
 * 删除论文
 * @param {number} id - 论文ID
 */
export const deletePaper = (id) => {
  return api.delete(`/papers/${id}`)
}

/**
 * 上传 PDF 文件并解析创建论文
 * @param {FileList|Array<File>} files - PDF 文件列表
 * @param {Function} onProgress - 上传进度回调
 */
export const uploadPdfFiles = async (files, onProgress = null) => {
  const formData = new FormData()
  for (const file of files) {
    formData.append('files', file)
  }
  
  const config = {
    headers: {
      'Content-Type': 'multipart/form-data'
    },
    timeout: 120000 // 2分钟超时，PDF解析可能较慢
  }
  
  if (onProgress) {
    config.onUploadProgress = (progressEvent) => {
      const percentCompleted = Math.round((progressEvent.loaded * 100) / progressEvent.total)
      onProgress(percentCompleted)
    }
  }
  
  return api.post('/papers/upload-files', formData, config)
}

/**
 * 预览 PDF 上传解析结果（不保存）
 * @param {FileList|Array<File>} files - PDF 文件列表
 * @param {Function} onProgress - 上传进度回调
 */
export const previewPdfUpload = async (files, onProgress = null) => {
  const formData = new FormData()
  for (const file of files) {
    formData.append('files', file)
  }
  
  const config = {
    headers: {
      'Content-Type': 'multipart/form-data'
    },
    timeout: 120000
  }
  
  if (onProgress) {
    config.onUploadProgress = (progressEvent) => {
      const percentCompleted = Math.round((progressEvent.loaded * 100) / progressEvent.total)
      onProgress(percentCompleted)
    }
  }
  
  return api.post('/papers/upload-preview', formData, config)
}

// ==================== 分类相关API ====================

/**
 * 获取分类列表（树形结构）
 * @param {boolean} includeCount - 是否包含论文数量
 */
export const getCategories = (includeCount = true) => {
  return api.get('/categories', { params: { include_count: includeCount } })
}

/**
 * 获取分类列表（扁平列表）
 */
export const getCategoriesFlat = () => {
  return api.get('/categories/flat')
}

/**
 * 创建分类
 * @param {Object} data - { name: string, parent_id?: number, icon?: string }
 */
export const createCategory = (data) => {
  return api.post('/categories', data)
}

/**
 * 更新分类
 * @param {number} id - 分类ID
 * @param {Object} data - 更新数据
 */
export const updateCategory = (id, data) => {
  return api.put(`/categories/${id}`, data)
}

/**
 * 删除分类
 * @param {number} id - 分类ID
 * @param {number} moveTo - 将论文移动到目标分类ID
 */
export const deleteCategory = (id, moveTo = null) => {
  return api.delete(`/categories/${id}`, { params: { move_to: moveTo } })
}

/**
 * 将论文添加到分类
 * @param {number} categoryId - 分类ID
 * @param {number} paperId - 论文ID
 */
export const addPaperToCategory = (categoryId, paperId) => {
  return api.post(`/categories/${categoryId}/papers/${paperId}`)
}

/**
 * 从分类中移除论文
 * @param {number} categoryId - 分类ID
 * @param {number} paperId - 论文ID
 */
export const removePaperFromCategory = (categoryId, paperId) => {
  return api.delete(`/categories/${categoryId}/papers/${paperId}`)
}

/**
 * 获取分类下的论文
 * @param {number} categoryId - 分类ID
 * @param {Object} params - 分页参数
 */
export const getPapersByCategory = (categoryId, params = {}) => {
  return api.get(`/categories/${categoryId}/papers`, { params })
}

// ==================== 导出相关API ====================

/**
 * 导出论文为 CSV
 * @param {Object} params - 筛选参数
 */
export const exportPapersCSV = (params = {}) => {
  const queryString = new URLSearchParams(
    Object.entries(params).filter(([_, v]) => v !== null && v !== undefined)
  ).toString()
  return `/api/export/papers/csv?${queryString}`
}

/**
 * 导出论文为 PDF
 * @param {Object} params - 筛选参数
 */
export const exportPapersPDF = (params = {}) => {
  const queryString = new URLSearchParams(
    Object.entries(params).filter(([_, v]) => v !== null && v !== undefined)
  ).toString()
  return `/api/export/papers/pdf?${queryString}`
}

/**
 * 导出论文为 BibTeX
 * @param {string} paperIds - 论文ID列表（逗号分隔）
 */
export const exportPapersBibTeX = (paperIds = null) => {
  const params = paperIds ? `?paper_ids=${paperIds}` : ''
  return `/api/export/papers/bibtex${params}`
}

/**
 * 获取单篇论文的 BibTeX 格式（用于一键复制）
 * @param {number} paperId - 论文ID
 */
export const getPaperBibTeX = (paperId) => {
  return api.get(`/export/paper/${paperId}/bibtex`)
}

/**
 * 导出论文为 JSON
 * @param {Object} params - 筛选参数
 */
export const exportPapersJSON = (params = {}) => {
  const queryString = new URLSearchParams(
    Object.entries(params).filter(([_, v]) => v !== null && v !== undefined)
  ).toString()
  return `/api/export/papers/json?${queryString}`
}

/**
 * 导出引用为 CSV
 * @param {number} paperId - 论文ID（可选）
 */
export const exportCitationsCSV = (paperId = null) => {
  const params = paperId ? `?paper_id=${paperId}` : ''
  return `/api/export/citations/csv${params}`
}

/**
 * 导出学者为 CSV
 */
export const exportScholarsCSV = () => {
  return `/api/export/scholars/csv`
}

// ==================== 引用相关API ====================

/**
 * 获取论文引用明细
 * @param {number} paperId - 论文ID
 */
export const getPaperCitations = (paperId) => {
  return api.get(`/citations/paper/${paperId}`)
}

/**
 * 获取引用统计
 */
export const getCitationStats = () => {
  return api.get('/citations/stats')
}

// ==================== 仪表盘相关API ====================

/**
 * 获取仪表盘统计数据
 */
export const getDashboardStats = () => {
  return api.get('/dashboard/stats')
}

/**
 * 获取最近引用记录
 * @param {number} limit - 数量限制
 */
export const getRecentCitations = (limit = 10) => {
  return api.get('/dashboard/recent-citations', { params: { limit } })
}

/**
 * 获取大佬作者列表
 */
export const getBigShotAuthors = () => {
  return api.get('/dashboard/big-shot-authors')
}

// ==================== 同步相关API ====================

/**
 * 从Google Scholar同步数据
 * @param {string} paperTitle - 论文标题（必填）
 * @param {number} maxResults - 最大结果数（可选，默认10）
 */
export const syncFromScholar = (paperTitle, maxResults = 10) => {
  return api.post('/sync/scholar', {
    paper_title: paperTitle,
    max_results: maxResults
  })
}

/**
 * 从个人主页同步学者信息
 * @param {string} url - 个人主页URL
 */
export const syncFromHomepage = (url) => {
  return api.post('/sync/homepage', null, { params: { url } })
}

/**
 * 获取同步状态
 */
export const getSyncStatus = () => {
  return api.get('/sync/status')
}

// ==================== AI Agent API ====================

/**
 * AI 智能总结论文（非流式版本）
 * @param {number} paperId - 论文ID
 * @param {AbortSignal} signal - 可选的 AbortSignal 用于取消请求
 * @returns {Promise} 包含 keywords, one_line_summary, detailed_analysis
 */
export const aiSummarizePaper = (paperId, signal = null) => {
  const config = signal ? { signal } : {}
  return api.post(`/ai/summarize-paper/${paperId}`, {}, config)
}

/**
 * AI 智能总结论文（流式版本 SSE）
 * 🌊 实时输出分析结果，消灭"读条假死"
 *
 * @param {number} paperId - 论文ID
 * @param {Function} onChunk - 收到数据块的回调 (content: string) => void
 * @param {Function} onDone - 完成的回调 (fullContent: string) => void
 * @param {Function} onError - 错误回调 (error: string) => void
 * @param {AbortSignal} signal - 用于取消请求
 * @returns {Function} 取消函数
 */
export const aiSummarizePaperStream = (paperId, { onChunk, onDone, onError }, signal = null) => {
  const url = `/api/ai/summarize-paper/${paperId}/stream`
  
  // 使用 fetch API 处理 SSE
  const controller = new AbortController()
  const combinedSignal = signal
    ? combineSignals(signal, controller.signal)
    : controller.signal
  
  fetch(url, { signal: combinedSignal })
    .then(response => {
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`)
      }
      
      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      
      const readChunk = () => {
        reader.read().then(({ done, value }) => {
          if (done) {
            if (buffer.trim()) {
              processSSELine(buffer, onChunk, onDone, onError)
            }
            return
          }
          
          buffer += decoder.decode(value, { stream: true })
          const lines = buffer.split('\n')
          buffer = lines.pop() || ''
          
          for (const line of lines) {
            if (line.trim()) {
              processSSELine(line, onChunk, onDone, onError)
            }
          }
          
          readChunk()
        }).catch(err => {
          if (err.name !== 'AbortError') {
            onError?.(err.message)
          }
        })
      }
      
      readChunk()
    })
    .catch(err => {
      if (err.name !== 'AbortError') {
        onError?.(err.message)
      }
    })
  
  return () => controller.abort()
}

/**
 * 获取 AI 服务状态
 */
export const getAIStatus = () => {
  return api.get('/ai/status')
}

// ==================== 系统设置 API ====================

/**
 * 获取所有系统设置
 */
export const getSettings = () => {
  return api.get('/settings')
}

/**
 * 获取单个设置项
 * @param {string} key - 设置键名
 */
export const getSetting = (key) => {
  return api.get(`/settings/${key}`)
}

/**
 * 更新单个设置项
 * @param {string} key - 设置键名
 * @param {string} value - 设置值
 */
export const updateSetting = (key, value) => {
  return api.put(`/settings/${key}`, null, { params: { value } })
}

/**
 * 批量更新设置
 * @param {Object} settings - 设置对象 { key: value, ... }
 */
export const batchUpdateSettings = (settings) => {
  return api.post('/settings/batch', settings)
}

/**
 * 删除设置项
 * @param {string} key - 设置键名
 */
export const deleteSetting = (key) => {
  return api.delete(`/settings/${key}`)
}

/**
 * 检查 API 配置状态
 */
export const checkApiStatus = () => {
  return api.get('/settings/status/check')
}

/**
 * 清理测试脏数据
 */
export const cleanGarbageData = () => {
  return api.post('/papers/clean-garbage')
}

/**
 * 重置数据库 - 删除所有数据
 * ⚠️ 危险操作
 */
export const resetDatabase = () => {
  return api.post('/papers/reset-database')
}

// ==================== AI Chat API ====================

/**
 * AI 多轮对话（非流式版本）
 * @param {number} paperId - 论文ID
 * @param {string} message - 用户消息
 * @param {Array} history - 消息历史 [{ role: 'user'|'assistant', content: '...' }]
 * @param {AbortSignal} signal - 可选的 AbortSignal 用于取消请求
 */
export const aiChat = (paperId, message, history = [], signal = null) => {
  const config = signal ? { signal } : {}
  return api.post(`/ai/chat/${paperId}`, { message, history }, config)
}

/**
 * AI 多轮对话（流式版本 SSE）
 * 🌊 打字机体验，实时输出回复
 * 🛡️ 支持安全中断
 *
 * @param {number} paperId - 论文ID
 * @param {string} message - 用户消息
 * @param {Object} callbacks - 回调函数
 * @param {Function} callbacks.onChunk - 收到数据块的回调 (content: string) => void
 * @param {Function} callbacks.onDone - 完成的回调 (fullContent: string) => void
 * @param {Function} callbacks.onError - 错误回调 (error: string) => void
 * @param {AbortSignal} signal - 用于取消请求
 * @returns {Function} 取消函数
 */
export const aiChatStream = (paperId, message, { onChunk, onDone, onError }, signal = null) => {
  const url = `/api/ai/chat/${paperId}/stream?message=${encodeURIComponent(message)}`
  
  const controller = new AbortController()
  const combinedSignal = signal
    ? combineSignals(signal, controller.signal)
    : controller.signal
  
  fetch(url, { signal: combinedSignal })
    .then(response => {
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`)
      }
      
      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      
      const readChunk = () => {
        reader.read().then(({ done, value }) => {
          if (done) {
            if (buffer.trim()) {
              processSSELine(buffer, onChunk, onDone, onError)
            }
            return
          }
          
          buffer += decoder.decode(value, { stream: true })
          const lines = buffer.split('\n')
          buffer = lines.pop() || ''
          
          for (const line of lines) {
            if (line.trim()) {
              processSSELine(line, onChunk, onDone, onError)
            }
          }
          
          readChunk()
        }).catch(err => {
          if (err.name !== 'AbortError') {
            onError?.(err.message)
          }
        })
      }
      
      readChunk()
    })
    .catch(err => {
      if (err.name !== 'AbortError') {
        onError?.(err.message)
      }
    })
  
  return () => controller.abort()
}

/**
 * 获取论文对话历史
 * @param {number} paperId - 论文ID
 * @param {number} limit - 返回消息数量限制
 */
export const getChatHistory = (paperId, limit = 20) => {
  return api.get(`/ai/chat/${paperId}/history`, { params: { limit } })
}

/**
 * 清空论文对话历史
 * @param {number} paperId - 论文ID
 */
export const clearChatHistory = (paperId) => {
  return api.delete(`/ai/chat/${paperId}/history`)
}

// ==================== SSE 辅助函数 ====================

/**
 * 处理 SSE 数据行
 */
function processSSELine(line, onChunk, onDone, onError) {
  if (!line.startsWith('data: ')) return
  
  const dataStr = line.slice(6).trim()
  if (!dataStr) return
  
  try {
    const data = JSON.parse(dataStr)
    
    if (data.error) {
      onError?.(data.error)
      return
    }
    
    if (data.cancelled) {
      onError?.('用户取消了操作')
      return
    }
    
    if (data.content) {
      onChunk?.(data.content)
    }
    
    if (data.done && data.full_content !== undefined) {
      onDone?.(data.full_content)
    }
  } catch (e) {
    console.warn('SSE parse error:', e, dataStr)
  }
}

/**
 * 合并多个 AbortSignal
 */
function combineSignals(...signals) {
  const controller = new AbortController()
  
  for (const signal of signals) {
    if (!signal) continue
    
    if (signal.aborted) {
      controller.abort()
      break
    }
    
    signal.addEventListener('abort', () => controller.abort())
  }
  
  return controller.signal
}

// ==================== 学者相关 API ====================

/**
 * 获取学者列表
 * @param {Object} params - 查询参数
 */
export const getScholars = (params = {}) => {
  return api.get('/scholars', { params })
}

/**
 * 获取学者详情
 * @param {number} id - 学者ID
 */
export const getScholar = (id) => {
  return api.get(`/scholars/${id}`)
}

/**
 * 创建学者
 * @param {Object} data - 学者数据
 */
export const createScholar = (data) => {
  return api.post('/scholars', data)
}

/**
 * 更新学者
 * @param {number} id - 学者ID
 * @param {Object} data - 更新数据
 */
export const updateScholar = (id, data) => {
  return api.put(`/scholars/${id}`, data)
}

/**
 * 删除学者
 * @param {number} id - 学者ID
 */
export const deleteScholar = (id) => {
  return api.delete(`/scholars/${id}`)
}

/**
 * 获取学者洞察画像 (AI 分析)
 * @param {string} name - 学者姓名
 */
export const getScholarInsights = (name) => {
  return api.get('/scholars/insights', { params: { name } })
}

// ==================== 标签和分类 API ====================

/**
 * 获取所有标签
 */
export const getTags = () => {
  return api.get('/scholars/tags/all')
}

/**
 * 创建标签
 * @param {Object} data - 标签数据 { name, color }
 */
export const createTag = (data) => {
  return api.post('/scholars/tags', data)
}

/**
 * 更新标签
 * @param {number} id - 标签ID
 * @param {Object} data - 更新数据
 */
export const updateTag = (id, data) => {
  return api.put(`/scholars/tags/${id}`, data)
}

/**
 * 删除标签
 * @param {number} id - 标签ID
 */
export const deleteTag = (id) => {
  return api.delete(`/scholars/tags/${id}`)
}

export default api