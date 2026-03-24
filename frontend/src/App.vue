<template>
  <div class="min-h-screen bg-gray-50">
    <!-- 顶部导航栏 -->
    <header class="bg-white shadow-sm border-b border-gray-200">
      <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div class="flex justify-between items-center h-16">
          <!-- Logo -->
          <div class="flex items-center">
            <router-link to="/" class="flex items-center space-x-3">
              <div class="w-8 h-8 bg-indigo-600 rounded-lg flex items-center justify-center">
                <svg class="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253"></path>
                </svg>
              </div>
              <span class="text-xl font-bold text-gray-900">Scholar Agent</span>
            </router-link>
          </div>

          <!-- 导航链接 -->
          <nav class="hidden md:flex space-x-8">
            <router-link
              to="/"
              class="text-gray-600 hover:text-indigo-600 px-3 py-2 text-sm font-medium transition-colors"
              :class="{ 'text-indigo-600': $route.path === '/' }"
            >
              🏠 首页
            </router-link>
            <router-link
              to="/dashboard"
              class="text-gray-600 hover:text-indigo-600 px-3 py-2 text-sm font-medium transition-colors"
              :class="{ 'text-indigo-600': $route.path === '/dashboard' }"
            >
              📊 数据看板
            </router-link>
            <router-link
              to="/papers"
              class="text-gray-600 hover:text-indigo-600 px-3 py-2 text-sm font-medium transition-colors"
              :class="{ 'text-indigo-600': $route.path === '/papers' }"
            >
              📚 论文库
            </router-link>
            <router-link
              to="/scholars"
              class="text-gray-600 hover:text-indigo-600 px-3 py-2 text-sm font-medium transition-colors"
              :class="{ 'text-indigo-600': $route.path === '/scholars' }"
            >
              👥 学者
            </router-link>
            <router-link
              to="/settings"
              class="text-gray-600 hover:text-indigo-600 px-3 py-2 text-sm font-medium transition-colors"
              :class="{ 'text-indigo-600': $route.path === '/settings' }"
            >
              ⚙️ 设置
            </router-link>
          </nav>

          <!-- 快捷搜索按钮 + 同步按钮 -->
          <div class="flex items-center space-x-3">
            <!-- Command Palette 触发按钮 -->
            <button
              @click="showCommandPalette = true"
              class="hidden md:flex items-center px-3 py-1.5 text-sm text-gray-500 bg-gray-100 hover:bg-gray-200 rounded-lg transition-colors"
              title="快捷搜索 (Ctrl+K)"
            >
              <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
              </svg>
              <span>搜索论文</span>
              <kbd class="ml-2 px-1.5 py-0.5 text-xs bg-white rounded border">⌘K</kbd>
            </button>
            
            <button
              @click="syncData"
              :disabled="syncing"
              class="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-indigo-600 hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              <svg v-if="syncing" class="animate-spin -ml-1 mr-2 h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
              </svg>
              {{ syncing ? '同步中...' : '同步数据' }}
            </button>
          </div>
        </div>
      </div>
    </header>

    <!-- 主内容区 -->
    <main class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <router-view />
    </main>

    <!-- 页脚 -->
    <footer class="bg-white border-t border-gray-200 mt-auto">
      <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
        <p class="text-center text-sm text-gray-500">
          Scholar Agent - 科研文献及学者关系管理系统 © 2024
        </p>
      </div>
    </footer>

    <!-- Command Palette 全局快捷搜索 -->
    <CommandPalette
      :visible="showCommandPalette"
      @close="showCommandPalette = false"
    />
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { syncFromScholar } from './api'
import CommandPalette from './components/CommandPalette.vue'

const showCommandPalette = ref(false)

const syncing = ref(false)
const syncMessage = ref(null)

const syncData = async () => {
  // 需要用户输入论文标题
  const paperTitle = prompt('请输入要同步的论文标题：')
  if (!paperTitle || !paperTitle.trim()) {
    alert('请输入有效的论文标题')
    return
  }
  
  syncing.value = true
  syncMessage.value = null
  
  try {
    console.log('[App同步] 开始同步论文:', paperTitle)
    const result = await syncFromScholar(paperTitle.trim())
    
    if (result.code === 200) {
      const citationsCount = result.data?.citations_count || 0
      syncMessage.value = { type: 'success', text: `同步成功！获取到 ${citationsCount} 条引用数据` }
      alert(`同步成功！获取到 ${citationsCount} 条引用数据`)
    } else {
      syncMessage.value = { type: 'error', text: result.message || '同步失败' }
      alert(result.message || '同步失败')
    }
  } catch (error) {
    console.error('[App同步] 同步失败:', error)
    let errorMessage = '同步失败，请稍后重试'
    if (error.response) {
      if (error.response.status === 422) {
        errorMessage = '请求参数错误 (422)，请检查论文标题'
      } else if (error.response.status === 500) {
        errorMessage = '服务器内部错误，请检查 API Key 配置'
      } else if (error.response.data?.detail) {
        errorMessage = error.response.data.detail
      }
    } else if (error.message) {
      errorMessage = error.message
    }
    syncMessage.value = { type: 'error', text: errorMessage }
    alert(errorMessage)
  } finally {
    syncing.value = false
  }
}
</script>