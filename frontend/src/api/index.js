import axios from 'axios'

// 创建axios实例
const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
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
 * 更新论文
 * @param {number} id - 论文ID
 * @param {Object} data - 更新数据
 */
export const updatePaper = (id, data) => {
  return api.put(`/papers/${id}`, data)
}

/**
 * 删除论文
 * @param {number} id - 论文ID
 */
export const deletePaper = (id) => {
  return api.delete(`/papers/${id}`)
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
 */
export const syncFromScholar = () => {
  return api.post('/sync/scholar')
}

/**
 * 从个人主页同步学者信息
 * @param {string} url - 个人主页URL
 */
export const syncFromHomepage = (url) => {
  return api.post('/sync/homepage', null, { params: { url } })
}

export default api