<template>
  <div class="space-y-6">
    <!-- 页面标题 -->
    <div class="flex justify-between items-center">
      <div>
        <h1 class="text-2xl font-bold text-gray-900">论文库</h1>
        <p class="mt-1 text-sm text-gray-500">管理您的学术论文</p>
      </div>
      <button 
        @click="showAddModal = true"
        class="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-indigo-600 hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500"
      >
        <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4"></path>
        </svg>
        添加论文
      </button>
    </div>

    <!-- 搜索和筛选 -->
    <div class="bg-white rounded-lg shadow p-4">
      <div class="flex flex-wrap gap-4">
        <!-- 搜索框 -->
        <div class="flex-1 min-w-64">
          <div class="relative">
            <input 
              v-model="searchQuery"
              type="text" 
              placeholder="搜索论文标题或会议..." 
              class="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
              @input="debouncedSearch"
            />
            <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
              <svg class="h-5 w-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path>
              </svg>
            </div>
          </div>
        </div>

        <!-- CCF评级筛选 -->
        <select 
          v-model="ccfFilter"
          class="px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
          @change="loadPapers"
        >
          <option value="">全部CCF</option>
          <option value="A">CCF A</option>
          <option value="B">CCF B</option>
          <option value="C">CCF C</option>
        </select>

        <!-- CORE评级筛选 -->
        <select 
          v-model="coreFilter"
          class="px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
          @change="loadPapers"
        >
          <option value="">全部CORE</option>
          <option value="A*">CORE A*</option>
          <option value="A">CORE A</option>
          <option value="B">CORE B</option>
          <option value="C">CORE C</option>
        </select>
      </div>
    </div>

    <!-- 论文列表 -->
    <div class="bg-white rounded-lg shadow overflow-hidden">
      <table class="min-w-full divide-y divide-gray-200">
        <thead class="bg-gray-50">
          <tr>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">论文标题</th>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">年份</th>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">发表场所</th>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">评级</th>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">引用数</th>
            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">作者</th>
            <th class="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">操作</th>
          </tr>
        </thead>
        <tbody class="bg-white divide-y divide-gray-200">
          <tr v-if="loading">
            <td colspan="7" class="px-6 py-12 text-center text-gray-500">
              <svg class="animate-spin h-6 w-6 mx-auto text-indigo-600" fill="none" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
              </svg>
              <p class="mt-2">加载中...</p>
            </td>
          </tr>
          <tr v-else-if="papers.length === 0">
            <td colspan="7" class="px-6 py-12 text-center text-gray-500">
              暂无论文数据
            </td>
          </tr>
          <tr 
            v-else 
            v-for="paper in papers" 
            :key="paper.id"
            class="hover:bg-gray-50 cursor-pointer"
            @click="viewCitations(paper.id)"
          >
            <td class="px-6 py-4">
              <div class="text-sm font-medium text-gray-900 max-w-md truncate" :title="paper.title">
                {{ paper.title }}
              </div>
            </td>
            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
              {{ paper.year }}
            </td>
            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
              {{ paper.venue }}
            </td>
            <td class="px-6 py-4 whitespace-nowrap">
              <div class="flex gap-1">
                <span 
                  v-if="paper.ccf_rank" 
                  :class="getCCFColor(paper.ccf_rank)"
                  class="px-2 py-1 text-xs font-medium rounded"
                >
                  CCF {{ paper.ccf_rank }}
                </span>
                <span 
                  v-if="paper.core_rank" 
                  :class="getCoreColor(paper.core_rank)"
                  class="px-2 py-1 text-xs font-medium rounded"
                >
                  CORE {{ paper.core_rank }}
                </span>
              </div>
            </td>
            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
              <span class="inline-flex items-center">
                <svg class="w-4 h-4 mr-1 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6"></path>
                </svg>
                {{ paper.citation_count }}
              </span>
            </td>
            <td class="px-6 py-4">
              <div class="flex flex-wrap gap-1 max-w-xs">
                <span 
                  v-for="(author, index) in paper.authors.slice(0, 3)" 
                  :key="author.id"
                  class="inline-flex items-center text-xs text-gray-600"
                >
                  <span v-if="author.is_big_shot" class="text-yellow-600 font-medium" :title="author.honors?.join(', ')">
                    ⭐ {{ author.name }}
                  </span>
                  <span v-else>{{ author.name }}</span>
                  <span v-if="index < Math.min(paper.authors.length, 3) - 1">, </span>
                </span>
                <span v-if="paper.authors.length > 3" class="text-xs text-gray-400">
                  +{{ paper.authors.length - 3 }} more
                </span>
              </div>
            </td>
            <td class="px-6 py-4 whitespace-nowrap text-right text-sm font-medium" @click.stop>
              <button 
                @click="viewCitations(paper.id)"
                class="text-indigo-600 hover:text-indigo-900 mr-3"
              >
                查看引用
              </button>
              <button 
                @click="deletePaper(paper.id)"
                class="text-red-600 hover:text-red-900"
              >
                删除
              </button>
            </td>
          </tr>
        </tbody>
      </table>

      <!-- 分页 -->
      <div class="bg-white px-4 py-3 flex items-center justify-between border-t border-gray-200 sm:px-6">
        <div class="flex-1 flex justify-between sm:hidden">
          <button 
            @click="prevPage"
            :disabled="page === 1"
            class="relative inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-50"
          >
            上一页
          </button>
          <button 
            @click="nextPage"
            :disabled="papers.length < pageSize"
            class="ml-3 relative inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-50"
          >
            下一页
          </button>
        </div>
        <div class="hidden sm:flex-1 sm:flex sm:items-center sm:justify-between">
          <div>
            <p class="text-sm text-gray-700">
              共 <span class="font-medium">{{ total }}</span> 篇论文
            </p>
          </div>
          <div>
            <nav class="relative z-0 inline-flex rounded-md shadow-sm -space-x-px">
              <button 
                @click="prevPage"
                :disabled="page === 1"
                class="relative inline-flex items-center px-2 py-2 rounded-l-md border border-gray-300 bg-white text-sm font-medium text-gray-500 hover:bg-gray-50 disabled:opacity-50"
              >
                上一页
              </button>
              <span class="relative inline-flex items-center px-4 py-2 border border-gray-300 bg-white text-sm font-medium text-gray-700">
                {{ page }}
              </span>
              <button 
                @click="nextPage"
                :disabled="papers.length < pageSize"
                class="relative inline-flex items-center px-2 py-2 rounded-r-md border border-gray-300 bg-white text-sm font-medium text-gray-500 hover:bg-gray-50 disabled:opacity-50"
              >
                下一页
              </button>
            </nav>
          </div>
        </div>
      </div>
    </div>

    <!-- 添加论文弹窗 -->
    <div v-if="showAddModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div class="bg-white rounded-lg p-6 w-full max-w-md">
        <h3 class="text-lg font-medium text-gray-900 mb-4">添加新论文</h3>
        <form @submit.prevent="addPaper">
          <div class="space-y-4">
            <div>
              <label class="block text-sm font-medium text-gray-700">论文标题 *</label>
              <input 
                v-model="newPaper.title"
                type="text" 
                required
                class="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>
            <div class="grid grid-cols-2 gap-4">
              <div>
                <label class="block text-sm font-medium text-gray-700">年份</label>
                <input 
                  v-model="newPaper.year"
                  type="number" 
                  class="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-500"
                />
              </div>
              <div>
                <label class="block text-sm font-medium text-gray-700">发表场所</label>
                <input 
                  v-model="newPaper.venue"
                  type="text" 
                  class="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-500"
                />
              </div>
            </div>
            <div class="grid grid-cols-2 gap-4">
              <div>
                <label class="block text-sm font-medium text-gray-700">CCF评级</label>
                <select 
                  v-model="newPaper.ccf_rank"
                  class="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-500"
                >
                  <option value="">无</option>
                  <option value="A">A</option>
                  <option value="B">B</option>
                  <option value="C">C</option>
                </select>
              </div>
              <div>
                <label class="block text-sm font-medium text-gray-700">CORE评级</label>
                <select 
                  v-model="newPaper.core_rank"
                  class="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-500"
                >
                  <option value="">无</option>
                  <option value="A*">A*</option>
                  <option value="A">A</option>
                  <option value="B">B</option>
                  <option value="C">C</option>
                </select>
              </div>
            </div>
          </div>
          <div class="mt-6 flex justify-end space-x-3">
            <button 
              type="button"
              @click="showAddModal = false"
              class="px-4 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 hover:bg-gray-50"
            >
              取消
            </button>
            <button 
              type="submit"
              class="px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-indigo-600 hover:bg-indigo-700"
            >
              添加
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getPapers, createPaper, deletePaper as deletePaperApi } from '../api'

const router = useRouter()

const papers = ref([])
const loading = ref(false)
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const searchQuery = ref('')
const ccfFilter = ref('')
const coreFilter = ref('')
const showAddModal = ref(false)

const newPaper = ref({
  title: '',
  year: new Date().getFullYear(),
  venue: '',
  ccf_rank: '',
  core_rank: ''
})

// 防抖搜索
let searchTimeout = null
const debouncedSearch = () => {
  clearTimeout(searchTimeout)
  searchTimeout = setTimeout(() => {
    page.value = 1
    loadPapers()
  }, 300)
}

// 加载论文列表
const loadPapers = async () => {
  loading.value = true
  try {
    const response = await getPapers({
      page: page.value,
      page_size: pageSize.value,
      search: searchQuery.value,
      ccf_rank: ccfFilter.value,
      core_rank: coreFilter.value
    })
    
    if (response.code === 200 && response.data) {
      papers.value = response.data.papers || []
      total.value = response.data.total || 0
    }
  } catch (error) {
    console.error('Failed to load papers:', error)
  } finally {
    loading.value = false
  }
}

// 添加论文
const addPaper = async () => {
  try {
    const response = await createPaper(newPaper.value)
    if (response.code === 201) {
      showAddModal.value = false
      newPaper.value = {
        title: '',
        year: new Date().getFullYear(),
        venue: '',
        ccf_rank: '',
        core_rank: ''
      }
      loadPapers()
    }
  } catch (error) {
    console.error('Failed to add paper:', error)
    alert('添加失败，请稍后重试')
  }
}

// 删除论文
const deletePaper = async (id) => {
  if (!confirm('确定要删除这篇论文吗？')) return
  
  try {
    await deletePaperApi(id)
    loadPapers()
  } catch (error) {
    console.error('Failed to delete paper:', error)
    alert('删除失败，请稍后重试')
  }
}

// 查看引用
const viewCitations = (paperId) => {
  router.push(`/papers/${paperId}/citations`)
}

// 分页
const prevPage = () => {
  if (page.value > 1) {
    page.value--
    loadPapers()
  }
}

const nextPage = () => {
  page.value++
  loadPapers()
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
  loadPapers()
})
</script>