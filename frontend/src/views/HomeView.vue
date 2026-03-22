<template>
  <div class="space-y-6">
    <!-- 页面标题 -->
    <div>
      <h1 class="text-2xl font-bold text-gray-900">仪表盘</h1>
      <p class="mt-1 text-sm text-gray-500">科研文献及学者关系管理概览</p>
    </div>

    <!-- 统计卡片 -->
    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
      <!-- 论文总数 -->
      <div class="bg-white rounded-lg shadow p-6">
        <div class="flex items-center">
          <div class="p-3 rounded-full bg-indigo-100 text-indigo-600">
            <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
            </svg>
          </div>
          <div class="ml-4">
            <p class="text-sm font-medium text-gray-500">论文总数</p>
            <p class="text-2xl font-semibold text-gray-900">{{ stats.total_papers }}</p>
          </div>
        </div>
      </div>

      <!-- 总引用量 -->
      <div class="bg-white rounded-lg shadow p-6">
        <div class="flex items-center">
          <div class="p-3 rounded-full bg-green-100 text-green-600">
            <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6"></path>
            </svg>
          </div>
          <div class="ml-4">
            <p class="text-sm font-medium text-gray-500">总引用量</p>
            <p class="text-2xl font-semibold text-gray-900">{{ stats.total_citations }}</p>
          </div>
        </div>
      </div>

      <!-- 大佬引用 -->
      <div class="bg-white rounded-lg shadow p-6">
        <div class="flex items-center">
          <div class="p-3 rounded-full bg-yellow-100 text-yellow-600">
            <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11.049 2.927c.3-.921 1.603-.921 1.902 0l1.519 4.674a1 1 0 00.95.69h4.915c.969 0 1.371 1.24.588 1.81l-3.976 2.888a1 1 0 00-.363 1.118l1.518 4.674c.3.922-.755 1.688-1.538 1.118l-3.976-2.888a1 1 0 00-1.176 0l-3.976 2.888c-.783.57-1.838-.197-1.538-1.118l1.518-4.674a1 1 0 00-.363-1.118l-3.976-2.888c-.784-.57-.38-1.81.588-1.81h4.914a1 1 0 00.951-.69l1.519-4.674z"></path>
            </svg>
          </div>
          <div class="ml-4">
            <p class="text-sm font-medium text-gray-500">大佬引用</p>
            <p class="text-2xl font-semibold text-gray-900">{{ stats.big_shot_citations }}</p>
          </div>
        </div>
      </div>

      <!-- CCF A类论文 -->
      <div class="bg-white rounded-lg shadow p-6">
        <div class="flex items-center">
          <div class="p-3 rounded-full bg-red-100 text-red-600">
            <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4M7.835 4.697a3.42 3.42 0 001.946-.806 3.42 3.42 0 014.438 0 3.42 3.42 0 001.946.806 3.42 3.42 0 013.138 3.138 3.42 3.42 0 00.806 1.946 3.42 3.42 0 010 4.438 3.42 3.42 0 00-.806 1.946 3.42 3.42 0 01-3.138 3.138 3.42 3.42 0 00-1.946.806 3.42 3.42 0 01-4.438 0 3.42 3.42 0 00-1.946-.806 3.42 3.42 0 01-3.138-3.138 3.42 3.42 0 00-.806-1.946 3.42 3.42 0 010-4.438 3.42 3.42 0 00.806-1.946 3.42 3.42 0 013.138-3.138z"></path>
            </svg>
          </div>
          <div class="ml-4">
            <p class="text-sm font-medium text-gray-500">CCF A类论文</p>
            <p class="text-2xl font-semibold text-gray-900">{{ stats.ccf_a_papers }}</p>
          </div>
        </div>
      </div>
    </div>

    <!-- 评级分布 -->
    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <!-- CCF评级分布 -->
      <div class="bg-white rounded-lg shadow p-6">
        <h3 class="text-lg font-medium text-gray-900 mb-4">CCF评级分布</h3>
        <div class="space-y-4">
          <div class="flex items-center">
            <span class="w-16 text-sm font-medium text-gray-500">A类</span>
            <div class="flex-1 mx-4">
              <div class="h-4 bg-gray-200 rounded-full overflow-hidden">
                <div 
                  class="h-full bg-red-500 rounded-full" 
                  :style="{ width: ccfAWidth + '%' }"
                ></div>
              </div>
            </div>
            <span class="w-8 text-sm font-medium text-gray-900">{{ stats.ccf_a_papers }}</span>
          </div>
          <div class="flex items-center">
            <span class="w-16 text-sm font-medium text-gray-500">B类</span>
            <div class="flex-1 mx-4">
              <div class="h-4 bg-gray-200 rounded-full overflow-hidden">
                <div 
                  class="h-full bg-orange-500 rounded-full" 
                  :style="{ width: ccfBWidth + '%' }"
                ></div>
              </div>
            </div>
            <span class="w-8 text-sm font-medium text-gray-900">{{ stats.ccf_b_papers }}</span>
          </div>
          <div class="flex items-center">
            <span class="w-16 text-sm font-medium text-gray-500">C类</span>
            <div class="flex-1 mx-4">
              <div class="h-4 bg-gray-200 rounded-full overflow-hidden">
                <div 
                  class="h-full bg-yellow-500 rounded-full" 
                  :style="{ width: ccfCWidth + '%' }"
                ></div>
              </div>
            </div>
            <span class="w-8 text-sm font-medium text-gray-900">{{ stats.ccf_c_papers }}</span>
          </div>
        </div>
      </div>

      <!-- CORE评级分布 -->
      <div class="bg-white rounded-lg shadow p-6">
        <h3 class="text-lg font-medium text-gray-900 mb-4">CORE评级分布</h3>
        <div class="space-y-4">
          <div class="flex items-center">
            <span class="w-16 text-sm font-medium text-gray-500">A*类</span>
            <div class="flex-1 mx-4">
              <div class="h-4 bg-gray-200 rounded-full overflow-hidden">
                <div 
                  class="h-full bg-purple-500 rounded-full" 
                  :style="{ width: coreAStarWidth + '%' }"
                ></div>
              </div>
            </div>
            <span class="w-8 text-sm font-medium text-gray-900">{{ stats.core_a_star_papers }}</span>
          </div>
          <div class="flex items-center">
            <span class="w-16 text-sm font-medium text-gray-500">A类</span>
            <div class="flex-1 mx-4">
              <div class="h-4 bg-gray-200 rounded-full overflow-hidden">
                <div 
                  class="h-full bg-blue-500 rounded-full" 
                  :style="{ width: coreAWidth + '%' }"
                ></div>
              </div>
            </div>
            <span class="w-8 text-sm font-medium text-gray-900">{{ stats.core_a_papers }}</span>
          </div>
          <div class="flex items-center">
            <span class="w-16 text-sm font-medium text-gray-500">B类</span>
            <div class="flex-1 mx-4">
              <div class="h-4 bg-gray-200 rounded-full overflow-hidden">
                <div 
                  class="h-full bg-green-500 rounded-full" 
                  :style="{ width: coreBWidth + '%' }"
                ></div>
              </div>
            </div>
            <span class="w-8 text-sm font-medium text-gray-900">{{ stats.core_b_papers }}</span>
          </div>
        </div>
      </div>
    </div>

    <!-- 最近引用趋势 -->
    <div class="bg-white rounded-lg shadow p-6">
      <h3 class="text-lg font-medium text-gray-900 mb-4">引用趋势</h3>
      <div class="h-64 flex items-end justify-between space-x-2">
        <div 
          v-for="(item, index) in stats.recent_citations" 
          :key="index"
          class="flex-1 flex flex-col items-center"
        >
          <div 
            class="w-full bg-indigo-500 rounded-t transition-all duration-300 hover:bg-indigo-600"
            :style="{ height: getBarHeight(item.count) + 'px' }"
          ></div>
          <span class="mt-2 text-xs text-gray-500">{{ item.date }}</span>
          <span class="text-xs font-medium text-gray-700">{{ item.count }}</span>
        </div>
      </div>
    </div>

    <!-- 快捷操作 -->
    <div class="bg-white rounded-lg shadow p-6">
      <h3 class="text-lg font-medium text-gray-900 mb-4">快捷操作</h3>
      <div class="flex flex-wrap gap-4">
        <router-link 
          to="/papers" 
          class="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md text-indigo-700 bg-indigo-100 hover:bg-indigo-200 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500"
        >
          <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
          </svg>
          查看论文库
        </router-link>
        <button 
          @click="syncData"
          class="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md text-green-700 bg-green-100 hover:bg-green-200 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500"
        >
          <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path>
          </svg>
          同步数据
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { getDashboardStats, syncFromScholar } from '../api'

const stats = ref({
  total_papers: 0,
  total_citations: 0,
  big_shot_citations: 0,
  ccf_a_papers: 0,
  ccf_b_papers: 0,
  ccf_c_papers: 0,
  core_a_star_papers: 0,
  core_a_papers: 0,
  core_b_papers: 0,
  core_c_papers: 0,
  recent_citations: []
})

const loading = ref(false)

// 计算进度条宽度
const totalPapers = computed(() => stats.value.total_papers || 1)

const ccfAWidth = computed(() => (stats.value.ccf_a_papers / totalPapers.value) * 100)
const ccfBWidth = computed(() => (stats.value.ccf_b_papers / totalPapers.value) * 100)
const ccfCWidth = computed(() => (stats.value.ccf_c_papers / totalPapers.value) * 100)

const coreAStarWidth = computed(() => (stats.value.core_a_star_papers / totalPapers.value) * 100)
const coreAWidth = computed(() => (stats.value.core_a_papers / totalPapers.value) * 100)
const coreBWidth = computed(() => (stats.value.core_b_papers / totalPapers.value) * 100)

// 计算柱状图高度
const getBarHeight = (count) => {
  const maxCount = Math.max(...stats.value.recent_citations.map(item => item.count), 1)
  return (count / maxCount) * 200
}

// 加载统计数据
const loadStats = async () => {
  loading.value = true
  try {
    const response = await getDashboardStats()
    if (response.code === 200 && response.data) {
      stats.value = response.data
    }
  } catch (error) {
    console.error('Failed to load stats:', error)
  } finally {
    loading.value = false
  }
}

// 同步数据 - 仪表盘的同步功能需要指定论文标题
const syncing = ref(false)
const syncMessage = ref(null)

const syncData = async () => {
  // 仪表盘的同步按钮需要用户输入论文标题
  const paperTitle = prompt('请输入要同步的论文标题：')
  if (!paperTitle || !paperTitle.trim()) {
    alert('请输入有效的论文标题')
    return
  }
  
  syncing.value = true
  syncMessage.value = null
  
  try {
    console.log('[仪表盘同步] 开始同步论文:', paperTitle)
    const result = await syncFromScholar(paperTitle.trim())
    
    if (result.code === 200) {
      const citationsCount = result.data?.citations_count || 0
      syncMessage.value = {
        type: 'success',
        text: `同步成功！获取到 ${citationsCount} 条引用数据`
      }
      // 刷新统计数据
      await loadStats()
    } else {
      syncMessage.value = {
        type: 'error',
        text: result.message || '同步失败，请稍后重试'
      }
    }
  } catch (error) {
    console.error('[仪表盘同步] 同步失败:', error)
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
    syncMessage.value = {
      type: 'error',
      text: errorMessage
    }
  } finally {
    syncing.value = false
  }
}

onMounted(() => {
  loadStats()
})
</script>