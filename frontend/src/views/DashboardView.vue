<template>
  <div class="space-y-6">
    <!-- 页面标题 -->
    <div>
      <h1 class="text-2xl font-bold text-gray-900">数据看板</h1>
      <p class="mt-1 text-sm text-gray-500">科研文献及学者关系管理概览</p>
    </div>

    <!-- 统计卡片 -->
    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
      <!-- 论文总数 -->
      <div class="bg-white rounded-lg shadow p-6 transform hover:scale-105 hover:shadow-lg transition-all duration-300 cursor-pointer group">
        <div class="flex items-center">
          <div class="p-3 rounded-full bg-indigo-100 text-indigo-600 group-hover:scale-110 transition-transform duration-300">
            <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
            </svg>
          </div>
          <div class="ml-4">
            <p class="text-sm font-medium text-gray-500">论文总数</p>
            <p class="text-2xl font-semibold text-gray-900 tabular-nums">{{ animatedStats.total_papers }}</p>
          </div>
        </div>
      </div>

      <!-- 总引用量 -->
      <div class="bg-white rounded-lg shadow p-6 transform hover:scale-105 hover:shadow-lg transition-all duration-300 cursor-pointer group">
        <div class="flex items-center">
          <div class="p-3 rounded-full bg-green-100 text-green-600 group-hover:scale-110 transition-transform duration-300">
            <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6"></path>
            </svg>
          </div>
          <div class="ml-4">
            <p class="text-sm font-medium text-gray-500">总引用量</p>
            <p class="text-2xl font-semibold text-gray-900 tabular-nums">{{ animatedStats.total_citations }}</p>
          </div>
        </div>
      </div>

      <!-- 学者数量 -->
      <div class="bg-white rounded-lg shadow p-6 transform hover:scale-105 hover:shadow-lg transition-all duration-300 cursor-pointer group">
        <div class="flex items-center">
          <div class="p-3 rounded-full bg-purple-100 text-purple-600 group-hover:scale-110 transition-transform duration-300">
            <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z"></path>
            </svg>
          </div>
          <div class="ml-4">
            <p class="text-sm font-medium text-gray-500">学者数量</p>
            <p class="text-2xl font-semibold text-gray-900 tabular-nums">{{ animatedStats.total_authors }}</p>
          </div>
        </div>
      </div>

      <!-- 大佬学者 -->
      <div class="bg-white rounded-lg shadow p-6 transform hover:scale-105 hover:shadow-lg transition-all duration-300 cursor-pointer group">
        <div class="flex items-center">
          <div class="p-3 rounded-full bg-yellow-100 text-yellow-600 group-hover:scale-110 transition-transform duration-300">
            <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11.049 2.927c.3-.921 1.603-.921 1.902 0l1.519 4.674a1 1 0 00.95.69h4.915c.969 0 1.371 1.24.588 1.81l-3.976 2.888a1 1 0 00-.363 1.118l1.518 4.674c.3.922-.755 1.688-1.538 1.118l-3.976-2.888a1 1 0 00-1.176 0l-3.976 2.888c-.783.57-1.838-.197-1.538-1.118l1.518-4.674a1 1 0 00-.363-1.118l-3.976-2.888c-.784-.57-.38-1.81.588-1.81h4.914a1 1 0 00.951-.69l1.519-4.674z"></path>
            </svg>
          </div>
          <div class="ml-4">
            <p class="text-sm font-medium text-gray-500">大佬学者</p>
            <p class="text-2xl font-semibold text-gray-900 tabular-nums">{{ animatedStats.big_shot_authors }}</p>
          </div>
        </div>
      </div>
    </div>

    <!-- CCF/CORE 评级分布 -->
    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <!-- CCF 评级分布 -->
      <div class="bg-white rounded-lg shadow p-6">
        <h3 class="text-lg font-medium text-gray-900 mb-4">CCF 评级分布</h3>
        <div class="space-y-3">
          <div class="flex items-center">
            <span class="w-16 text-sm font-medium text-red-600">CCF A</span>
            <div class="flex-1 mx-3 bg-gray-200 rounded-full h-4 overflow-hidden">
              <div
                class="bg-gradient-to-r from-red-400 to-red-500 h-full rounded-full transition-all duration-500"
                :style="{ width: `${stats.total_papers ? (stats.ccf_a_papers / stats.total_papers * 100) : 0}%` }"
              ></div>
            </div>
            <span class="w-12 text-sm text-gray-600 text-right">{{ stats.ccf_a_papers }}</span>
          </div>
          <div class="flex items-center">
            <span class="w-16 text-sm font-medium text-blue-600">CCF B</span>
            <div class="flex-1 mx-3 bg-gray-200 rounded-full h-4 overflow-hidden">
              <div
                class="bg-gradient-to-r from-blue-400 to-blue-500 h-full rounded-full transition-all duration-500"
                :style="{ width: `${stats.total_papers ? (stats.ccf_b_papers / stats.total_papers * 100) : 0}%` }"
              ></div>
            </div>
            <span class="w-12 text-sm text-gray-600 text-right">{{ stats.ccf_b_papers }}</span>
          </div>
          <div class="flex items-center">
            <span class="w-16 text-sm font-medium text-green-600">CCF C</span>
            <div class="flex-1 mx-3 bg-gray-200 rounded-full h-4 overflow-hidden">
              <div
                class="bg-gradient-to-r from-green-400 to-green-500 h-full rounded-full transition-all duration-500"
                :style="{ width: `${stats.total_papers ? (stats.ccf_c_papers / stats.total_papers * 100) : 0}%` }"
              ></div>
            </div>
            <span class="w-12 text-sm text-gray-600 text-right">{{ stats.ccf_c_papers }}</span>
          </div>
          <div class="flex items-center">
            <span class="w-16 text-sm font-medium text-gray-500">未定级</span>
            <div class="flex-1 mx-3 bg-gray-200 rounded-full h-4 overflow-hidden">
              <div
                class="bg-gray-400 h-full rounded-full transition-all duration-500"
                :style="{ width: `${stats.total_papers ? ((stats.total_papers - stats.ccf_a_papers - stats.ccf_b_papers - stats.ccf_c_papers) / stats.total_papers * 100) : 0}%` }"
              ></div>
            </div>
            <span class="w-12 text-sm text-gray-600 text-right">{{ stats.total_papers - stats.ccf_a_papers - stats.ccf_b_papers - stats.ccf_c_papers }}</span>
          </div>
        </div>
      </div>

      <!-- CORE 评级分布 -->
      <div class="bg-white rounded-lg shadow p-6">
        <h3 class="text-lg font-medium text-gray-900 mb-4">CORE 评级分布</h3>
        <div class="space-y-3">
          <div class="flex items-center">
            <span class="w-16 text-sm font-medium text-pink-600">A*</span>
            <div class="flex-1 mx-3 bg-gray-200 rounded-full h-4 overflow-hidden">
              <div
                class="bg-gradient-to-r from-pink-400 to-pink-500 h-full rounded-full transition-all duration-500"
                :style="{ width: `${stats.total_papers ? (stats.core_a_star_papers / stats.total_papers * 100) : 0}%` }"
              ></div>
            </div>
            <span class="w-12 text-sm text-gray-600 text-right">{{ stats.core_a_star_papers }}</span>
          </div>
          <div class="flex items-center">
            <span class="w-16 text-sm font-medium text-purple-600">A</span>
            <div class="flex-1 mx-3 bg-gray-200 rounded-full h-4 overflow-hidden">
              <div
                class="bg-gradient-to-r from-purple-400 to-purple-500 h-full rounded-full transition-all duration-500"
                :style="{ width: `${stats.total_papers ? (stats.core_a_papers / stats.total_papers * 100) : 0}%` }"
              ></div>
            </div>
            <span class="w-12 text-sm text-gray-600 text-right">{{ stats.core_a_papers }}</span>
          </div>
          <div class="flex items-center">
            <span class="w-16 text-sm font-medium text-indigo-600">B</span>
            <div class="flex-1 mx-3 bg-gray-200 rounded-full h-4 overflow-hidden">
              <div
                class="bg-gradient-to-r from-indigo-400 to-indigo-500 h-full rounded-full transition-all duration-500"
                :style="{ width: `${stats.total_papers ? (stats.core_b_papers / stats.total_papers * 100) : 0}%` }"
              ></div>
            </div>
            <span class="w-12 text-sm text-gray-600 text-right">{{ stats.core_b_papers }}</span>
          </div>
          <div class="flex items-center">
            <span class="w-16 text-sm font-medium text-cyan-600">C</span>
            <div class="flex-1 mx-3 bg-gray-200 rounded-full h-4 overflow-hidden">
              <div
                class="bg-gradient-to-r from-cyan-400 to-cyan-500 h-full rounded-full transition-all duration-500"
                :style="{ width: `${stats.total_papers ? (stats.core_c_papers / stats.total_papers * 100) : 0}%` }"
              ></div>
            </div>
            <span class="w-12 text-sm text-gray-600 text-right">{{ stats.core_c_papers }}</span>
          </div>
        </div>
      </div>
    </div>

    <!-- 最近引用 -->
    <div class="bg-white rounded-lg shadow">
      <div class="px-6 py-4 border-b border-gray-200">
        <h3 class="text-lg font-medium text-gray-900">最近引用</h3>
      </div>
      <div class="divide-y divide-gray-200">
        <div v-if="loading" class="p-6 text-center text-gray-500">
          加载中...
        </div>
        <div v-else-if="recentCitations.length === 0" class="p-6">
          <EmptyState
            type="citations"
            title="引用网络还是一片宁静 🌙"
            description="暂无引用数据，添加论文后点击「同步数据」获取引用信息"
          />
        </div>
        <div 
          v-else
          v-for="citation in recentCitations" 
          :key="citation.id"
          class="px-6 py-4 hover:bg-gray-50"
        >
          <div class="flex items-center justify-between">
            <div class="flex-1 min-w-0">
              <p class="text-sm font-medium text-gray-900 truncate">{{ citation.title }}</p>
              <p class="text-sm text-gray-500">{{ citation.venue }} · {{ citation.year }}</p>
            </div>
            <div class="ml-4 flex items-center space-x-2">
              <span class="text-sm text-gray-500">{{ citation.citation_count }} 次引用</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 大佬学者列表 -->
    <div class="bg-white rounded-lg shadow">
      <div class="px-6 py-4 border-b border-gray-200">
        <h3 class="text-lg font-medium text-gray-900">大佬学者</h3>
      </div>
      <div class="divide-y divide-gray-200">
        <div v-if="loading" class="p-6 text-center text-gray-500">
          加载中...
        </div>
        <div v-else-if="bigShotAuthors.length === 0" class="p-6">
          <EmptyState
            type="scholars"
            title="尚未发现学术大佬 🔭"
            description="大佬学者会在这里展示，您可以在学者库中标记重要学者"
          />
        </div>
        <div 
          v-else
          v-for="author in bigShotAuthors" 
          :key="author.id"
          class="px-6 py-4 hover:bg-gray-50"
        >
          <div class="flex items-center justify-between">
            <div class="flex items-center">
              <div class="w-10 h-10 bg-yellow-100 rounded-full flex items-center justify-center">
                <span class="text-yellow-600 font-medium">{{ author.name.charAt(0) }}</span>
              </div>
              <div class="ml-4">
                <p class="text-sm font-medium text-gray-900">{{ author.name }}</p>
                <p class="text-sm text-gray-500">{{ author.paper_count }} 篇论文</p>
              </div>
            </div>
            <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800">
              大佬
            </span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed, watch } from 'vue'
import { getDashboardStats, getRecentCitations, getBigShotAuthors } from '@/api'
import EmptyState from '../components/EmptyState.vue'

const loading = ref(true)
const stats = ref({
  total_papers: 0,
  total_citations: 0,
  total_authors: 0,
  big_shot_authors: 0
})
const recentCitations = ref([])
const bigShotAuthors = ref([])

// 动画数字
const animatedStats = ref({
  total_papers: 0,
  total_citations: 0,
  total_authors: 0,
  big_shot_authors: 0
})

// 数字动画函数
const animateNumber = (target, key, endValue, duration = 1000) => {
  const startValue = animatedStats.value[key]
  const startTime = performance.now()
  const diff = endValue - startValue
  
  const animate = (currentTime) => {
    const elapsed = currentTime - startTime
    const progress = Math.min(elapsed / duration, 1)
    
    // 使用 easeOutQuart 缓动函数
    const easeProgress = 1 - Math.pow(1 - progress, 4)
    animatedStats.value[key] = Math.round(startValue + diff * easeProgress)
    
    if (progress < 1) {
      requestAnimationFrame(animate)
    }
  }
  
  requestAnimationFrame(animate)
}

// 监听 stats 变化，触发动画
watch(() => stats.value.total_papers, (newVal) => {
  animateNumber(animatedStats, 'total_papers', newVal)
})
watch(() => stats.value.total_citations, (newVal) => {
  animateNumber(animatedStats, 'total_citations', newVal)
})
watch(() => stats.value.total_authors, (newVal) => {
  animateNumber(animatedStats, 'total_authors', newVal)
})
watch(() => stats.value.big_shot_authors, (newVal) => {
  animateNumber(animatedStats, 'big_shot_authors', newVal)
})

const loadData = async () => {
  loading.value = true
  try {
    // 加载统计数据
    const statsResponse = await getDashboardStats()
    if (statsResponse.code === 200 && statsResponse.data) {
      stats.value = {
        total_papers: statsResponse.data.total_papers || 0,
        total_citations: statsResponse.data.total_citations || 0,
        total_authors: statsResponse.data.total_authors || 0,
        big_shot_authors: statsResponse.data.big_shot_authors || 0
      }
    }

    // 加载最近引用
    const citationsResponse = await getRecentCitations(10)
    if (citationsResponse.code === 200 && citationsResponse.data) {
      recentCitations.value = citationsResponse.data.citations || []
    }

    // 加载大佬学者
    const authorsResponse = await getBigShotAuthors()
    if (authorsResponse.code === 200 && authorsResponse.data) {
      bigShotAuthors.value = authorsResponse.data.authors || []
    }
  } catch (error) {
    console.error('Failed to load dashboard data:', error)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadData()
})
</script>