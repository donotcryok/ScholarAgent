<template>
  <div class="space-y-6">
    <!-- 返回按钮 -->
    <div>
      <router-link 
        to="/papers" 
        class="inline-flex items-center text-sm text-gray-500 hover:text-gray-700"
      >
        <svg class="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7"></path>
        </svg>
        返回论文列表
      </router-link>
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

      <!-- 引用列表 -->
      <div class="bg-white rounded-lg shadow">
        <div class="px-6 py-4 border-b border-gray-200">
          <h2 class="text-lg font-medium text-gray-900">引用明细</h2>
        </div>
        <div class="divide-y divide-gray-200">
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
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { getPaperCitations } from '../api'

const route = useRoute()
const loading = ref(true)
const citationData = ref(null)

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

onMounted(() => {
  loadCitations()
})
</script>