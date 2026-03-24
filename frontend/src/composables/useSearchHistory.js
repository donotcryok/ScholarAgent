/**
 * 搜索历史记录 composable
 * 使用 localStorage 持久化存储
 */

const STORAGE_KEY = 'scholar_search_history'
const MAX_HISTORY = 10

// 全局状态（单例模式）
let searchHistory = null

function getStoredHistory() {
  try {
    const stored = localStorage.getItem(STORAGE_KEY)
    return stored ? JSON.parse(stored) : []
  } catch {
    return []
  }
}

function saveHistory(history) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(history))
  } catch (e) {
    console.warn('Failed to save search history:', e)
  }
}

/**
 * 搜索历史记录管理
 */
export function useSearchHistory() {
  // 初始化全局状态（只初始化一次）
  if (searchHistory === null) {
    searchHistory = getStoredHistory()
  }

  /**
   * 添加搜索记录
   * @param {string} query - 搜索关键词
   */
  const addSearchQuery = (query) => {
    if (!query || !query.trim()) return
    
    const trimmedQuery = query.trim()
    
    // 移除重复项
    const filtered = searchHistory.filter(item => item !== trimmedQuery)
    
    // 添加到开头
    searchHistory = [trimmedQuery, ...filtered].slice(0, MAX_HISTORY)
    
    // 保存到 localStorage
    saveHistory(searchHistory)
  }

  /**
   * 清空搜索历史
   */
  const clearHistory = () => {
    searchHistory = []
    saveHistory(searchHistory)
  }

  /**
   * 删除单条记录
   * @param {string} query - 要删除的关键词
   */
  const removeQuery = (query) => {
    searchHistory = searchHistory.filter(item => item !== query)
    saveHistory(searchHistory)
  }

  /**
   * 获取搜索历史列表
   * @returns {string[]} 搜索历史数组
   */
  const getHistory = () => {
    return [...searchHistory]
  }

  return {
    addSearchQuery,
    clearHistory,
    removeQuery,
    getHistory
  }
}