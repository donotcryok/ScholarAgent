<template>
  <div class="space-y-6">
    <!-- 返回按钮 -->
    <div class="flex justify-between items-center">
      <button
        @click="goBack"
        class="inline-flex items-center text-sm text-gray-500 hover:text-indigo-600 transition-colors group"
      >
        <svg class="w-4 h-4 mr-1 transform group-hover:-translate-x-1 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7"></path>
        </svg>
        返回论文列表
      </button>
      
      <!-- 同步数据按钮 - 右上角紫色按钮 -->
      <button
        @click="handleSync"
        :disabled="syncing"
        class="inline-flex items-center px-4 py-2 bg-purple-600 text-white text-sm font-medium rounded-md hover:bg-purple-700 focus:outline-none focus:ring-2 focus:ring-purple-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
      >
        <svg v-if="syncing" class="animate-spin -ml-1 mr-2 h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
          <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
          <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
        </svg>
        <svg v-else class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path>
        </svg>
        {{ syncing ? '同步中...' : '同步数据' }}
      </button>
    </div>

    <!-- 同步结果提示 -->
    <div v-if="syncResult" class="rounded-md p-4" :class="syncResult.success ? 'bg-green-50' : 'bg-red-50'">
      <div class="flex">
        <div class="flex-shrink-0">
          <svg v-if="syncResult.success" class="h-5 w-5 text-green-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <svg v-else class="h-5 w-5 text-red-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        </div>
        <div class="ml-3">
          <p :class="syncResult.success ? 'text-green-800' : 'text-red-800'" class="text-sm font-medium">
            {{ syncResult.message }}
          </p>
        </div>
        <div class="ml-auto pl-3">
          <button @click="syncResult = null" class="text-gray-400 hover:text-gray-500">
            <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
      </div>
    </div>

    <!-- 加载中 -->
    <div v-if="loading" class="flex justify-center items-center py-12">
      <svg class="animate-spin h-8 w-8 text-indigo-600" fill="none" viewBox="0 0 24 24">
        <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
        <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
      </svg>
    </div>

    <template v-else-if="citationData">
      <!-- 论文信息 -->
      <div class="bg-white rounded-lg shadow p-6">
        <h1 class="text-2xl font-bold text-gray-900">{{ citationData.paper.title }}</h1>
        <div class="mt-4 flex flex-wrap gap-4 text-sm text-gray-500">
          <span v-if="citationData.paper.year">
            <svg class="w-4 h-4 inline mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"></path>
            </svg>
            {{ citationData.paper.year }}
          </span>
          <span v-if="citationData.paper.venue">
            <svg class="w-4 h-4 inline mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4"></path>
            </svg>
            {{ citationData.paper.venue }}
          </span>
          <span>
            <svg class="w-4 h-4 inline mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6"></path>
            </svg>
            {{ citationData.paper.citation_count }} 次引用
          </span>
        </div>
        
        <!-- 评级标签 -->
        <div class="mt-4 flex gap-2">
          <span 
            v-if="citationData.paper.ccf_rank" 
            :class="getCCFColor(citationData.paper.ccf_rank)"
            class="px-3 py-1 text-sm font-medium rounded-full"
          >
            CCF {{ citationData.paper.ccf_rank }}
          </span>
          <span 
            v-if="citationData.paper.core_rank" 
            :class="getCoreColor(citationData.paper.core_rank)"
            class="px-3 py-1 text-sm font-medium rounded-full"
          >
            CORE {{ citationData.paper.core_rank }}
          </span>
        </div>

        <!-- 作者 -->
        <div class="mt-4">
          <h3 class="text-sm font-medium text-gray-700 mb-2">作者</h3>
          <div class="flex flex-wrap gap-2">
            <span 
              v-for="author in citationData.paper.authors" 
              :key="author.id"
              class="inline-flex items-center px-3 py-1 rounded-full text-sm"
              :class="author.is_big_shot ? 'bg-yellow-100 text-yellow-800' : 'bg-gray-100 text-gray-800'"
            >
              <span v-if="author.is_big_shot" class="mr-1">⭐</span>
              {{ author.name }}
              <span v-if="author.institution" class="ml-1 text-gray-500">({{ author.institution }})</span>
            </span>
          </div>
        </div>
      </div>

      <!-- 引用统计 -->
      <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div class="bg-white rounded-lg shadow p-4">
          <div class="text-sm text-gray-500">总引用次数</div>
          <div class="text-2xl font-bold text-gray-900">{{ citationData.total_citations }}</div>
        </div>
        <div class="bg-white rounded-lg shadow p-4">
          <div class="text-sm text-gray-500">大佬引用</div>
          <div class="text-2xl font-bold text-yellow-600">{{ citationData.big_shot_citations }}</div>
        </div>
        <div class="bg-white rounded-lg shadow p-4">
          <div class="text-sm text-gray-500">大佬引用占比</div>
          <div class="text-2xl font-bold text-indigo-600">
            {{ citationData.total_citations > 0 ? Math.round(citationData.big_shot_citations / citationData.total_citations * 100) : 0 }}%
          </div>
        </div>
      </div>

      <!-- Tab 切换 -->
      <div class="bg-white rounded-lg shadow">
        <div class="border-b border-gray-200">
          <nav class="flex -mb-px">
            <button
              @click="activeTab = 'list'"
              :class="activeTab === 'list' ? 'border-indigo-500 text-indigo-600' : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'"
              class="py-4 px-6 text-center border-b-2 font-medium text-sm flex items-center"
            >
              <svg class="w-5 h-5 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 10h16M4 14h16M4 18h16"></path>
              </svg>
              引用明细
            </button>
            <button
              @click="activeTab = 'graph'"
              :class="activeTab === 'graph' ? 'border-indigo-500 text-indigo-600' : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'"
              class="py-4 px-6 text-center border-b-2 font-medium text-sm flex items-center"
            >
              <svg class="w-5 h-5 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1"></path>
              </svg>
              📊 引用图谱
            </button>
          </nav>
        </div>

        <!-- 引用列表 Tab -->
        <div v-show="activeTab === 'list'" class="divide-y divide-gray-200">
          <div 
            v-for="citation in citationData.citations" 
            :key="citation.id"
            class="p-6 hover:bg-gray-50"
          >
            <div class="flex justify-between items-start">
              <div class="flex-1">
                <h3 class="text-lg font-medium text-gray-900">{{ citation.citing_paper_title }}</h3>
                <div class="mt-1 flex flex-wrap gap-2 text-sm text-gray-500">
                  <span v-if="citation.citing_paper_venue">
                    <svg class="w-4 h-4 inline mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4"></path>
                    </svg>
                    {{ citation.citing_paper_venue }}
                  </span>
                  <span v-if="citation.citing_year">
                    <svg class="w-4 h-4 inline mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"></path>
                    </svg>
                    {{ citation.citing_year }}
                  </span>
                </div>
              </div>
              <span 
                v-if="hasBigShotAuthor(citation.authors)"
                class="ml-4 px-3 py-1 bg-yellow-100 text-yellow-800 text-sm font-medium rounded-full"
              >
                ⭐ 大佬引用
              </span>
            </div>

            <!-- 引用作者 -->
            <div class="mt-4">
              <h4 class="text-sm font-medium text-gray-700 mb-2">引用作者</h4>
              <div class="flex flex-wrap gap-2">
                <div 
                  v-for="author in citation.authors" 
                  :key="author.id"
                  class="inline-flex items-center px-3 py-1 rounded-full text-sm"
                  :class="author.is_big_shot ? 'bg-yellow-100 text-yellow-800 ring-2 ring-yellow-400' : 'bg-gray-100 text-gray-800'"
                >
                  <span v-if="author.is_big_shot" class="mr-1">⭐</span>
                  {{ author.name }}
                  <span v-if="author.institution" class="ml-1 text-gray-500">({{ author.institution }})</span>
                  
                  <!-- 荣誉标签 -->
                  <span 
                    v-for="honor in author.honors" 
                    :key="honor"
                    class="ml-2 px-1.5 py-0.5 bg-indigo-100 text-indigo-700 text-xs rounded"
                  >
                    {{ honor }}
                  </span>
                </div>
              </div>
            </div>
          </div>

          <!-- 无引用数据 -->
          <div v-if="citationData.citations.length === 0" class="p-12 text-center text-gray-500">
            <svg class="w-12 h-12 mx-auto text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
            </svg>
            <p class="mt-2">暂无引用数据</p>
          </div>
        </div>

        <!-- 引用图谱 Tab -->
        <div v-show="activeTab === 'graph'" class="p-6">
          <!-- 图例说明 -->
          <div class="mb-4 flex flex-wrap gap-4 text-sm">
            <div class="flex items-center">
              <span class="w-4 h-4 rounded-full bg-indigo-600 mr-2"></span>
              <span class="text-gray-600">我的论文</span>
            </div>
            <div class="flex items-center">
              <span class="w-4 h-4 rounded-full bg-blue-400 mr-2"></span>
              <span class="text-gray-600">引用论文</span>
            </div>
            <div class="flex items-center">
              <span class="w-4 h-4 rounded-full bg-gray-400 mr-2"></span>
              <span class="text-gray-600">普通作者</span>
            </div>
            <div class="flex items-center">
              <span class="w-4 h-4 rounded-full bg-yellow-500 mr-2 ring-2 ring-yellow-400"></span>
              <span class="text-gray-600">⭐ 大佬作者</span>
            </div>
          </div>
          
          <!-- ECharts 图表容器 -->
          <div ref="chartContainer" class="w-full" style="height: 600px;"></div>
          
          <!-- 无数据提示 -->
          <div v-if="!hasGraphData" class="text-center py-12 text-gray-500">
            <svg class="w-12 h-12 mx-auto text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1"></path>
            </svg>
            <p class="mt-2">暂无引用图谱数据，请先同步数据</p>
          </div>
        </div>
      </div>
    </template>

    <!-- 错误状态 -->
    <div v-else class="text-center py-12">
      <p class="text-gray-500">加载失败，请稍后重试</p>
      <button 
        @click="loadCitations"
        class="mt-4 px-4 py-2 bg-indigo-600 text-white rounded-md hover:bg-indigo-700"
      >
        重试
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch, nextTick, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getPaperCitations, syncFromScholar } from '../api'
import * as echarts from 'echarts'

const route = useRoute()
const router = useRouter()
const loading = ref(true)
const citationData = ref(null)
const syncing = ref(false)
const syncResult = ref(null)
const activeTab = ref('list')
const chartContainer = ref(null)
let chartInstance = null

// 计算是否有图谱数据
const hasGraphData = computed(() => {
  return citationData.value && 
         citationData.value.citations && 
         citationData.value.citations.length > 0
})

// 返回论文列表
const goBack = () => {
  router.push('/papers')
}

// 加载引用数据
const loadCitations = async () => {
  loading.value = true
  try {
    const paperId = route.params.id
    const response = await getPaperCitations(paperId)
    
    if (response.code === 200 && response.data) {
      citationData.value = response.data
    }
  } catch (error) {
    console.error('Failed to load citations:', error)
  } finally {
    loading.value = false
  }
}

// 同步数据 - 从 Google Scholar 获取引用
const handleSync = async () => {
  // 检查是否有论文数据
  if (!citationData.value || !citationData.value.paper) {
    syncResult.value = {
      success: false,
      message: '无法获取论文信息，请刷新页面重试'
    }
    return
  }
  
  const paperTitle = citationData.value.paper.title
  if (!paperTitle) {
    syncResult.value = {
      success: false,
      message: '论文标题为空，无法同步'
    }
    return
  }
  
  syncing.value = true
  syncResult.value = null
  
  try {
    console.log('[同步] 开始同步论文:', paperTitle)
    const response = await syncFromScholar(paperTitle)
    
    if (response.code === 200) {
      const citationsCount = response.data?.citations_count || 0
      const dbSaved = response.data?.db_saved ?? citationsCount
      const apiUsed = response.data?.api_used || 'API'
      
      // 根据实际保存数量显示不同消息
      if (dbSaved > 0) {
        syncResult.value = {
          success: true,
          message: `✅ 同步成功！保存了 ${dbSaved} 条新引用 (via ${apiUsed})`
        }
      } else if (citationsCount > 0) {
        syncResult.value = {
          success: true,
          message: `ℹ️ 获取到 ${citationsCount} 条数据，但无新增（可能已存在）`
        }
      } else {
        syncResult.value = {
          success: true,
          message: `ℹ️ 同步完成，未找到引用数据`
        }
      }
      
      // 重新加载引用数据
      console.log('[同步] 刷新引用列表...')
      await loadCitations()
      console.log('[同步] 引用列表刷新完成')
    } else {
      syncResult.value = {
        success: false,
        message: response.message || '同步失败，请稍后重试'
      }
    }
  } catch (error) {
    console.error('[同步] 同步失败:', error)
    // 更友好的错误信息
    let errorMessage = '同步失败，请稍后重试'
    if (error.response) {
      // 服务器返回了错误响应
      if (error.response.status === 422) {
        errorMessage = '请求参数错误 (422)，请联系开发者修复'
      } else if (error.response.status === 500) {
        errorMessage = '服务器内部错误，请检查 API Key 配置'
      } else if (error.response.data?.detail) {
        errorMessage = error.response.data.detail
      }
    } else if (error.message) {
      errorMessage = error.message
    }
    syncResult.value = {
      success: false,
      message: errorMessage
    }
  } finally {
    syncing.value = false
  }
}

// 检查是否有大佬作者
const hasBigShotAuthor = (authors) => {
  return authors.some(author => author.is_big_shot)
}

// 获取CCF评级颜色
const getCCFColor = (rank) => {
  const colors = {
    'A': 'bg-red-100 text-red-800',
    'B': 'bg-orange-100 text-orange-800',
    'C': 'bg-yellow-100 text-yellow-800'
  }
  return colors[rank] || 'bg-gray-100 text-gray-800'
}

// 获取CORE评级颜色
const getCoreColor = (rank) => {
  const colors = {
    'A*': 'bg-purple-100 text-purple-800',
    'A': 'bg-blue-100 text-blue-800',
    'B': 'bg-green-100 text-green-800',
    'C': 'bg-gray-100 text-gray-800'
  }
  return colors[rank] || 'bg-gray-100 text-gray-800'
}

// 构建 ECharts 图谱数据
const buildGraphData = () => {
  if (!citationData.value || !citationData.value.citations) {
    return { nodes: [], links: [] }
  }

  const nodes = []
  const links = []
  const nodeMap = new Map()
  
  // 中心节点：我的论文
  const centerNodeId = 'paper-center'
  nodes.push({
    id: centerNodeId,
    name: citationData.value.paper.title.length > 30 
      ? citationData.value.paper.title.substring(0, 30) + '...' 
      : citationData.value.paper.title,
    fullName: citationData.value.paper.title,
    category: 0,
    symbolSize: 60,
    itemStyle: {
      color: '#4F46E5' // indigo-600
    },
    label: {
      show: true,
      fontSize: 14,
      fontWeight: 'bold'
    }
  })
  nodeMap.set(centerNodeId, true)

  // 遍历引用论文
  citationData.value.citations.forEach((citation, index) => {
    // 引用论文节点
    const citingPaperId = `citing-${index}`
    const citingPaperName = citation.citing_paper_title.length > 25
      ? citation.citing_paper_title.substring(0, 25) + '...'
      : citation.citing_paper_title
    
    const hasBigShot = hasBigShotAuthor(citation.authors)
    
    nodes.push({
      id: citingPaperId,
      name: citingPaperName,
      fullName: citation.citing_paper_title,
      category: 1,
      symbolSize: hasBigShot ? 40 : 30,
      itemStyle: {
        color: hasBigShot ? '#F59E0B' : '#60A5FA' // yellow-500 or blue-400
      },
      label: {
        show: true,
        fontSize: hasBigShot ? 12 : 10,
        fontWeight: hasBigShot ? 'bold' : 'normal'
      }
    })
    nodeMap.set(citingPaperId, true)

    // 连接：我的论文 -> 引用论文
    links.push({
      source: centerNodeId,
      target: citingPaperId,
      value: 1
    })

    // 遍历引用作者
    citation.authors.forEach((author, authorIndex) => {
      const authorId = `author-${index}-${authorIndex}`
      const authorName = author.name
      
      // 检查是否已存在同名作者节点（避免重复）
      let existingAuthorId = null
      for (const [id, nodeData] of nodeMap.entries()) {
        if (id.startsWith('author-') && nodeData.name === authorName) {
          existingAuthorId = id
          break
        }
      }

      if (existingAuthorId) {
        // 已存在同名作者，只添加连接
        links.push({
          source: citingPaperId,
          target: existingAuthorId,
          value: 1
        })
      } else {
        // 创建新作者节点
        nodes.push({
          id: authorId,
          name: author.is_big_shot ? `⭐ ${authorName}` : authorName,
          realName: authorName,
          category: author.is_big_shot ? 3 : 2,
          symbolSize: author.is_big_shot ? 35 : 20,
          itemStyle: {
            color: author.is_big_shot ? '#EAB308' : '#9CA3AF', // yellow-500 or gray-400
            borderColor: author.is_big_shot ? '#FCD34D' : undefined,
            borderWidth: author.is_big_shot ? 3 : 0
          },
          label: {
            show: true,
            fontSize: author.is_big_shot ? 12 : 9,
            fontWeight: author.is_big_shot ? 'bold' : 'normal',
            color: author.is_big_shot ? '#92400E' : '#4B5563'
          }
        })
        nodeMap.set(authorId, { name: authorName })

        // 连接：引用论文 -> 作者
        links.push({
          source: citingPaperId,
          target: authorId,
          value: 1
        })
      }
    })
  })

  return { nodes, links }
}

// 初始化 ECharts 图表
const initChart = () => {
  if (!chartContainer.value || !hasGraphData.value) return

  // 销毁旧实例
  if (chartInstance) {
    chartInstance.dispose()
  }

  chartInstance = echarts.init(chartContainer.value)
  
  const { nodes, links } = buildGraphData()

  const option = {
    title: {
      text: '引用关系图谱',
      left: 'center',
      top: 10,
      textStyle: {
        fontSize: 16,
        fontWeight: 'bold',
        color: '#1F2937'
      }
    },
    tooltip: {
      trigger: 'item',
      formatter: (params) => {
        if (params.dataType === 'node') {
          const fullName = params.data.fullName || params.data.realName || params.data.name
          const category = params.data.category
          let categoryText = ''
          switch (category) {
            case 0: categoryText = '我的论文'; break
            case 1: categoryText = '引用论文'; break
            case 2: categoryText = '作者'; break
            case 3: categoryText = '⭐ 大佬作者'; break
          }
          return `<div style="max-width: 300px;">
            <div style="font-weight: bold; margin-bottom: 4px;">${fullName}</div>
            <div style="color: #6B7280; font-size: 12px;">类型: ${categoryText}</div>
          </div>`
        } else if (params.dataType === 'edge') {
          return '引用关系'
        }
        return ''
      }
    },
    legend: [{
      data: ['我的论文', '引用论文', '作者', '⭐ 大佬作者'],
      orient: 'vertical',
      right: 10,
      top: 50,
      itemGap: 10,
      textStyle: {
        fontSize: 12
      }
    }],
    series: [{
      type: 'graph',
      layout: 'force',
      data: nodes,
      links: links,
      categories: [
        { name: '我的论文' },
        { name: '引用论文' },
        { name: '作者' },
        { name: '⭐ 大佬作者' }
      ],
      roam: true,
      draggable: true,
      label: {
        position: 'right',
        formatter: '{b}'
      },
      labelLayout: {
        hideOverlap: true
      },
      scaleLimit: {
        min: 0.4,
        max: 2
      },
      lineStyle: {
        color: '#D1D5DB',
        curveness: 0.1,
        width: 1.5
      },
      emphasis: {
        focus: 'adjacency',
        lineStyle: {
          width: 3
        }
      },
      force: {
        repulsion: 300,
        gravity: 0.1,
        edgeLength: [50, 150],
        layoutAnimation: true
      }
    }]
  }

  chartInstance.setOption(option)
}

// 监听 Tab 切换，延迟初始化图表
watch(activeTab, async (newTab) => {
  if (newTab === 'graph') {
    await nextTick()
    setTimeout(() => {
      initChart()
    }, 100)
  }
})

// 监听数据变化，更新图表
watch(citationData, async () => {
  if (activeTab.value === 'graph') {
    await nextTick()
    setTimeout(() => {
      initChart()
    }, 100)
  }
}, { deep: true })

// 窗口大小变化时重新调整图表
const handleResize = () => {
  if (chartInstance) {
    chartInstance.resize()
  }
}

onMounted(() => {
  loadCitations()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  if (chartInstance) {
    chartInstance.dispose()
  }
})
</script>