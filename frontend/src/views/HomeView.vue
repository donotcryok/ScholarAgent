<template>
  <div class="min-h-[calc(100vh-4rem)] flex items-center justify-center bg-gradient-to-br from-slate-50 to-slate-100">
    <div class="max-w-4xl mx-auto px-4 py-12">
      <!-- 欢迎标题 -->
      <div class="text-center mb-12">
        <h1 class="text-4xl font-bold text-gray-900 mb-4">
          Scholar Agent
        </h1>
        <p class="text-lg text-gray-500">科研文献及学者关系管理系统</p>
      </div>

      <!-- 导航卡片网格 -->
      <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
        <!-- 论文库 -->
        <router-link
          to="/papers"
          class="group bg-white rounded-2xl shadow-sm hover:shadow-lg transition-all duration-300 p-8 border border-gray-100 hover:border-indigo-200"
        >
          <div class="flex items-start space-x-4">
            <div class="p-3 bg-indigo-100 rounded-xl group-hover:bg-indigo-200 transition-colors">
              <svg class="w-8 h-8 text-indigo-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253"></path>
              </svg>
            </div>
            <div class="flex-1">
              <h3 class="text-xl font-semibold text-gray-900 group-hover:text-indigo-600 transition-colors">论文库</h3>
              <p class="text-gray-500 mt-1">管理您的学术文献收藏</p>
              <div class="mt-3 flex items-center text-sm text-indigo-600">
                <span>{{ stats.total_papers }} 篇论文</span>
              </div>
            </div>
          </div>
        </router-link>

        <!-- 数据看板 -->
        <router-link
          to="/dashboard"
          class="group bg-white rounded-2xl shadow-sm hover:shadow-lg transition-all duration-300 p-8 border border-gray-100 hover:border-green-200"
        >
          <div class="flex items-start space-x-4">
            <div class="p-3 bg-green-100 rounded-xl group-hover:bg-green-200 transition-colors">
              <svg class="w-8 h-8 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"></path>
              </svg>
            </div>
            <div class="flex-1">
              <h3 class="text-xl font-semibold text-gray-900 group-hover:text-green-600 transition-colors">数据看板</h3>
              <p class="text-gray-500 mt-1">统计概览与数据分析</p>
              <div class="mt-3 flex items-center text-sm text-green-600">
                <span>{{ stats.total_citations }} 次引用</span>
              </div>
            </div>
          </div>
        </router-link>

        <!-- 学者图谱 -->
        <router-link
          to="/scholars"
          class="group bg-white rounded-2xl shadow-sm hover:shadow-lg transition-all duration-300 p-8 border border-gray-100 hover:border-purple-200"
        >
          <div class="flex items-start space-x-4">
            <div class="p-3 bg-purple-100 rounded-xl group-hover:bg-purple-200 transition-colors">
              <svg class="w-8 h-8 text-purple-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z"></path>
              </svg>
            </div>
            <div class="flex-1">
              <h3 class="text-xl font-semibold text-gray-900 group-hover:text-purple-600 transition-colors">学者图谱</h3>
              <p class="text-gray-500 mt-1">追踪学术大佬与合作网络</p>
              <div class="mt-3 flex items-center text-sm text-purple-600">
                <span>{{ stats.total_authors }} 位学者</span>
              </div>
            </div>
          </div>
        </router-link>

        <!-- 系统设置 -->
        <router-link
          to="/settings"
          class="group bg-white rounded-2xl shadow-sm hover:shadow-lg transition-all duration-300 p-8 border border-gray-100 hover:border-orange-200"
        >
          <div class="flex items-start space-x-4">
            <div class="p-3 bg-orange-100 rounded-xl group-hover:bg-orange-200 transition-colors">
              <svg class="w-8 h-8 text-orange-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"></path>
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"></path>
              </svg>
            </div>
            <div class="flex-1">
              <h3 class="text-xl font-semibold text-gray-900 group-hover:text-orange-600 transition-colors">系统设置</h3>
              <p class="text-gray-500 mt-1">API 配置与系统参数</p>
              <div class="mt-3 flex items-center text-sm text-orange-600">
                <span>配置管理</span>
              </div>
            </div>
          </div>
        </router-link>
      </div>

      <!-- 快速操作 -->
      <div class="mt-8 flex justify-center space-x-4">
        <button
          @click="quickAddPaper"
          class="inline-flex items-center px-6 py-3 bg-indigo-600 hover:bg-indigo-700 text-white font-medium rounded-xl transition-colors shadow-sm hover:shadow-md"
        >
          <svg class="w-5 h-5 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4"></path>
          </svg>
          添加论文
        </button>
        <button
          @click="quickSync"
          class="inline-flex items-center px-6 py-3 bg-white hover:bg-gray-50 text-gray-700 font-medium rounded-xl transition-colors shadow-sm hover:shadow-md border border-gray-200"
        >
          <svg class="w-5 h-5 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path>
          </svg>
          同步数据
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getDashboardStats, syncFromScholar } from '@/api'

const router = useRouter()
const stats = ref({
  total_papers: 0,
  total_citations: 0,
  total_authors: 0
})

const loadStats = async () => {
  try {
    const response = await getDashboardStats()
    if (response.code === 200 && response.data) {
      stats.value = {
        total_papers: response.data.total_papers || 0,
        total_citations: response.data.total_citations || 0,
        total_authors: response.data.total_authors || 0
      }
    }
  } catch (error) {
    console.error('Failed to load stats:', error)
  }
}

const quickAddPaper = () => {
  router.push('/papers')
}

const quickSync = async () => {
  try {
    await syncFromScholar('', 5)
    loadStats()
  } catch (error) {
    console.error('Sync failed:', error)
  }
}

onMounted(() => {
  loadStats()
})
</script>