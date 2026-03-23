<template>
  <div class="space-y-6">
    <!-- 页面标题 -->
    <div class="flex justify-between items-center">
      <div>
        <h1 class="text-2xl font-bold text-gray-900">👥 学者追踪</h1>
        <p class="mt-1 text-sm text-gray-500">管理您关注的学者和研究方向</p>
      </div>
      <div class="flex gap-2">
        <button
          @click="showTagModal = true"
          class="inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50"
        >
          <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z"></path>
          </svg>
          管理标签
        </button>
        <button
          @click="showAddModal = true"
          class="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-indigo-600 hover:bg-indigo-700"
        >
          <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4"></path>
          </svg>
          添加学者
        </button>
      </div>
    </div>

    <!-- 搜索和筛选 -->
    <div class="bg-white rounded-lg shadow p-4">
      <div class="flex flex-wrap gap-4">
        <div class="flex-1 min-w-64">
          <input
            v-model="searchQuery"
            type="text"
            placeholder="搜索学者姓名或机构..."
            class="w-full px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-500"
            @input="debouncedSearch"
          />
        </div>
        <select
          v-model="bigShotFilter"
          class="px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-500"
          @change="loadScholars"
        >
          <option value="">全部学者</option>
          <option value="true">⭐ 大佬学者</option>
          <option value="false">普通学者</option>
        </select>
      </div>
    </div>

    <!-- 标签筛选 -->
    <div v-if="tags.length > 0" class="flex flex-wrap gap-2">
      <button
        @click="selectedTagId = null"
        :class="selectedTagId === null ? 'bg-indigo-100 text-indigo-700 border-indigo-300' : 'bg-gray-100 text-gray-700 border-gray-200'"
        class="px-3 py-1 text-sm rounded-full border hover:bg-gray-200"
      >
        全部
      </button>
      <button
        v-for="tag in tags"
        :key="tag.id"
        @click="selectedTagId = tag.id"
        :class="selectedTagId === tag.id ? 'ring-2 ring-offset-1' : ''"
        :style="{ backgroundColor: tag.color + '20', color: tag.color, borderColor: tag.color }"
        class="px-3 py-1 text-sm rounded-full border hover:opacity-80"
      >
        {{ tag.name }} ({{ tag.scholar_count || 0 }})
      </button>
    </div>

    <!-- 加载中 -->
    <div v-if="loading" class="flex justify-center items-center py-12">
      <svg class="animate-spin h-8 w-8 text-indigo-600" fill="none" viewBox="0 0 24 24">
        <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
        <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
      </svg>
    </div>

    <!-- 学者列表 -->
    <div v-else class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      <div
        v-for="scholar in scholars"
        :key="scholar.id"
        class="bg-white rounded-lg shadow hover:shadow-md transition-shadow p-6"
      >
        <div class="flex items-start justify-between">
          <div class="flex items-center">
            <div class="w-12 h-12 bg-indigo-100 rounded-full flex items-center justify-center">
              <span class="text-xl">{{ scholar.is_big_shot ? '⭐' : '👤' }}</span>
            </div>
            <div class="ml-3">
              <h3 class="text-lg font-semibold text-gray-900">{{ scholar.name }}</h3>
              <p v-if="scholar.institution" class="text-sm text-gray-500">{{ scholar.institution }}</p>
            </div>
          </div>
          <div class="flex gap-1">
            <button
              @click="editScholar(scholar)"
              class="p-1 text-gray-400 hover:text-indigo-600"
            >
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"></path>
              </svg>
            </button>
            <button
              @click="deleteScholar(scholar.id)"
              class="p-1 text-gray-400 hover:text-red-600"
            >
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path>
              </svg>
            </button>
          </div>
        </div>

        <!-- 荣誉标签 -->
        <div v-if="scholar.honors && scholar.honors.length > 0" class="mt-3 flex flex-wrap gap-1">
          <span
            v-for="honor in scholar.honors"
            :key="honor"
            class="px-2 py-0.5 bg-yellow-100 text-yellow-800 text-xs rounded"
          >
            {{ honor }}
          </span>
        </div>

        <!-- 研究兴趣 -->
        <p v-if="scholar.research_interests" class="mt-3 text-sm text-gray-600 line-clamp-2">
          {{ scholar.research_interests }}
        </p>

        <!-- 统计 -->
        <div class="mt-4 flex items-center justify-between text-sm text-gray-500">
          <span class="flex items-center">
            <svg class="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
            </svg>
            {{ scholar.paper_count || 0 }} 篇论文
          </span>
          <button
            @click="viewScholarPapers(scholar)"
            class="text-indigo-600 hover:text-indigo-700 font-medium"
          >
            查看论文 →
          </button>
        </div>
      </div>

      <!-- 空状态 -->
      <div v-if="scholars.length === 0" class="col-span-full text-center py-12">
        <svg class="w-16 h-16 mx-auto text-gray-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z"></path>
        </svg>
        <p class="mt-4 text-gray-500">暂无学者数据</p>
        <button
          @click="showAddModal = true"
          class="mt-2 text-indigo-600 hover:text-indigo-700"
        >
          添加第一位学者
        </button>
      </div>
    </div>

    <!-- 分页 -->
    <div v-if="totalPages > 1" class="flex justify-center items-center gap-2">
      <button
        @click="prevPage"
        :disabled="page === 1"
        class="px-4 py-2 border border-gray-300 rounded-md text-sm disabled:opacity-50"
      >
        上一页
      </button>
      <span class="text-sm text-gray-600">第 {{ page }} / {{ totalPages }} 页</span>
      <button
        @click="nextPage"
        :disabled="page === totalPages"
        class="px-4 py-2 border border-gray-300 rounded-md text-sm disabled:opacity-50"
      >
        下一页
      </button>
    </div>

    <!-- 添加/编辑学者弹窗 -->
    <div v-if="showAddModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div class="bg-white rounded-lg shadow-xl w-full max-w-md mx-4">
        <div class="px-6 py-4 border-b border-gray-200">
          <h3 class="text-lg font-semibold text-gray-900">
            {{ editingScholar ? '编辑学者' : '添加学者' }}
          </h3>
        </div>
        <div class="p-6 space-y-4">
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">姓名 *</label>
            <input
              v-model="formData.name"
              type="text"
              class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-500"
              placeholder="学者姓名"
            />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">机构</label>
            <input
              v-model="formData.institution"
              type="text"
              class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-500"
              placeholder="所属机构"
            />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">个人主页</label>
            <input
              v-model="formData.profile_url"
              type="url"
              class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-500"
              placeholder="https://..."
            />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">研究兴趣</label>
            <textarea
              v-model="formData.research_interests"
              rows="2"
              class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-500"
              placeholder="研究方向、兴趣领域..."
            ></textarea>
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">荣誉头衔</label>
            <input
              v-model="formData.honors"
              type="text"
              class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-500"
              placeholder="IEEE Fellow, ACM Fellow... (逗号分隔)"
            />
          </div>
          <div class="flex items-center">
            <input
              v-model="formData.is_big_shot"
              type="checkbox"
              id="is_big_shot"
              class="h-4 w-4 text-indigo-600 focus:ring-indigo-500 border-gray-300 rounded"
            />
            <label for="is_big_shot" class="ml-2 text-sm text-gray-700">
              ⭐ 标记为大佬学者
            </label>
          </div>
        </div>
        <div class="px-6 py-4 border-t border-gray-200 flex justify-end gap-3">
          <button
            @click="closeAddModal"
            class="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50"
          >
            取消
          </button>
          <button
            @click="saveScholar"
            :disabled="!formData.name.trim()"
            class="px-4 py-2 text-sm font-medium text-white bg-indigo-600 rounded-md hover:bg-indigo-700 disabled:opacity-50"
          >
            {{ editingScholar ? '保存' : '添加' }}
          </button>
        </div>
      </div>
    </div>

    <!-- 标签管理弹窗 -->
    <div v-if="showTagModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div class="bg-white rounded-lg shadow-xl w-full max-w-md mx-4">
        <div class="px-6 py-4 border-b border-gray-200 flex justify-between items-center">
          <h3 class="text-lg font-semibold text-gray-900">管理标签</h3>
          <button @click="showTagModal = false" class="text-gray-400 hover:text-gray-600">
            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
            </svg>
          </button>
        </div>
        <div class="p-6">
          <!-- 添加新标签 -->
          <div class="flex gap-2 mb-4">
            <input
              v-model="newTagName"
              type="text"
              class="flex-1 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-500"
              placeholder="新标签名称"
            />
            <input
              v-model="newTagColor"
              type="color"
              class="w-10 h-10 border border-gray-300 rounded-md cursor-pointer"
            />
            <button
              @click="createTag"
              :disabled="!newTagName.trim()"
              class="px-4 py-2 bg-indigo-600 text-white rounded-md hover:bg-indigo-700 disabled:opacity-50"
            >
              添加
            </button>
          </div>
          
          <!-- 标签列表 -->
          <div class="space-y-2">
            <div
              v-for="tag in tags"
              :key="tag.id"
              class="flex items-center justify-between p-2 bg-gray-50 rounded-md"
            >
              <div class="flex items-center">
                <span
                  class="w-4 h-4 rounded-full mr-2"
                  :style="{ backgroundColor: tag.color }"
                ></span>
                <span class="text-sm text-gray-700">{{ tag.name }}</span>
              </div>
              <button
                @click="deleteTag(tag.id)"
                class="text-gray-400 hover:text-red-600"
              >
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path>
                </svg>
              </button>
            </div>
            <p v-if="tags.length === 0" class="text-center text-gray-500 text-sm py-4">
              暂无标签
            </p>
          </div>
        </div>
      </div>
    </div>

    <!-- 学者论文弹窗 -->
    <div v-if="showPapersModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div class="bg-white rounded-lg shadow-xl w-full max-w-4xl mx-4 max-h-[80vh] overflow-hidden flex flex-col">
        <div class="px-6 py-4 border-b border-gray-200 flex justify-between items-center">
          <h3 class="text-lg font-semibold text-gray-900">
            📚 {{ selectedScholar?.name }} 的论文列表
          </h3>
          <button @click="closePapersModal" class="text-gray-400 hover:text-gray-600">
            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
            </svg>
          </button>
        </div>
        <div class="p-6 overflow-y-auto flex-1">
          <!-- 加载中 -->
          <div v-if="loadingPapers" class="flex justify-center items-center py-12">
            <svg class="animate-spin h-8 w-8 text-indigo-600" fill="none" viewBox="0 0 24 24">
              <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
              <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
          </div>
          
          <!-- 论文列表 -->
          <div v-else-if="scholarPapers.length > 0" class="space-y-4">
            <div
              v-for="paper in scholarPapers"
              :key="paper.id"
              class="p-4 border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors"
            >
              <div class="flex items-start justify-between">
                <div class="flex-1">
                  <h4 class="font-medium text-gray-900 line-clamp-2">{{ paper.title }}</h4>
                  <div class="mt-2 flex flex-wrap items-center gap-2 text-sm text-gray-500">
                    <span v-if="paper.year" class="flex items-center">
                      <svg class="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"></path>
                      </svg>
                      {{ paper.year }}
                    </span>
                    <span v-if="paper.venue" class="flex items-center">
                      <svg class="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 20H5a2 2 0 01-2-2V6a2 2 0 012-2h10a2 2 0 012 2v1m2 13a2 2 0 01-2-2V7m2 13a2 2 0 002-2V9a2 2 0 00-2-2h-2m-4-3H9M7 16h6M7 8h6v4H7V8z"></path>
                      </svg>
                      {{ paper.venue }}
                    </span>
                    <span v-if="paper.citation_count" class="flex items-center">
                      <svg class="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"></path>
                      </svg>
                      {{ paper.citation_count }} 引用
                    </span>
                  </div>
                </div>
                <div class="flex gap-2 ml-4">
                  <span v-if="paper.ccf_rank" :class="getCcfRankColor(paper.ccf_rank)" class="px-2 py-1 text-xs font-medium rounded">
                    CCF {{ paper.ccf_rank }}
                  </span>
                  <span v-if="paper.core_rank" class="px-2 py-1 text-xs font-medium rounded bg-blue-100 text-blue-700">
                    CORE {{ paper.core_rank }}
                  </span>
                </div>
              </div>
            </div>
          </div>
          
          <!-- 空状态 -->
          <div v-else class="text-center py-12">
            <svg class="w-16 h-16 mx-auto text-gray-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
            </svg>
            <p class="mt-4 text-gray-500">暂无论文数据</p>
            <p class="mt-1 text-sm text-gray-400">该学者的论文尚未录入系统</p>
          </div>
        </div>
        <div class="px-6 py-4 border-t border-gray-200 flex justify-between items-center">
          <span class="text-sm text-gray-500">共 {{ scholarPapers.length }} 篇论文</span>
          <button
            @click="closePapersModal"
            class="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50"
          >
            关闭
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { getScholars, createScholar, updateScholar, deleteScholar as apiDeleteScholar, getTags, createTag as apiCreateTag, deleteTag as apiDeleteTag, getPapers } from '../api'

const loading = ref(true)
const scholars = ref([])
const tags = ref([])
const page = ref(1)
const pageSize = ref(12)
const total = ref(0)
const searchQuery = ref('')
const bigShotFilter = ref('')
const selectedTagId = ref(null)

// 弹窗状态
const showAddModal = ref(false)
const showTagModal = ref(false)
const editingScholar = ref(null)

// 学者论文弹窗状态
const showPapersModal = ref(false)
const selectedScholar = ref(null)
const scholarPapers = ref([])
const loadingPapers = ref(false)

// 表单数据
const formData = ref({
  name: '',
  institution: '',
  profile_url: '',
  research_interests: '',
  honors: '',
  is_big_shot: false
})

// 新标签数据
const newTagName = ref('')
const newTagColor = ref('#6366F1')

// 计算总页数
const totalPages = computed(() => Math.ceil(total.value / pageSize.value))

// 加载学者列表
const loadScholars = async () => {
  loading.value = true
  try {
    const params = {
      page: page.value,
      page_size: pageSize.value
    }
    if (searchQuery.value) params.search = searchQuery.value
    if (bigShotFilter.value) params.is_big_shot = bigShotFilter.value === 'true'
    
    const response = await getScholars(params)
    if (response.code === 200 && response.data) {
      scholars.value = response.data.scholars || []
      total.value = response.data.total || 0
    }
  } catch (error) {
    console.error('Failed to load scholars:', error)
  } finally {
    loading.value = false
  }
}

// 加载标签
const loadTags = async () => {
  try {
    const response = await getTags()
    if (response.code === 200 && Array.isArray(response.data)) {
      tags.value = response.data
    }
  } catch (error) {
    console.error('Failed to load tags:', error)
  }
}

// 防抖搜索
let searchTimeout = null
const debouncedSearch = () => {
  clearTimeout(searchTimeout)
  searchTimeout = setTimeout(() => {
    page.value = 1
    loadScholars()
  }, 300)
}

// 分页
const prevPage = () => {
  if (page.value > 1) {
    page.value--
    loadScholars()
  }
}

const nextPage = () => {
  if (page.value < totalPages.value) {
    page.value++
    loadScholars()
  }
}

// 编辑学者
const editScholar = (scholar) => {
  editingScholar.value = scholar
  formData.value = {
    name: scholar.name,
    institution: scholar.institution || '',
    profile_url: scholar.profile_url || '',
    research_interests: scholar.research_interests || '',
    honors: (scholar.honors || []).join(', '),
    is_big_shot: scholar.is_big_shot
  }
  showAddModal.value = true
}

// 保存学者
const saveScholar = async () => {
  try {
    const data = {
      name: formData.value.name,
      institution: formData.value.institution || null,
      profile_url: formData.value.profile_url || null,
      research_interests: formData.value.research_interests || null,
      honors: formData.value.honors || null,
      is_big_shot: formData.value.is_big_shot
    }
    
    if (editingScholar.value) {
      await updateScholar(editingScholar.value.id, data)
    } else {
      await createScholar(data)
    }
    
    closeAddModal()
    loadScholars()
  } catch (error) {
    console.error('Failed to save scholar:', error)
    alert(error.response?.data?.detail || '保存失败')
  }
}

// 删除学者
const deleteScholar = async (id) => {
  if (!confirm('确定要删除这位学者吗？')) return
  
  try {
    await apiDeleteScholar(id)
    loadScholars()
  } catch (error) {
    console.error('Failed to delete scholar:', error)
  }
}

// 关闭弹窗
const closeAddModal = () => {
  showAddModal.value = false
  editingScholar.value = null
  formData.value = {
    name: '',
    institution: '',
    profile_url: '',
    research_interests: '',
    honors: '',
    is_big_shot: false
  }
}

// 创建标签
const createTag = async () => {
  if (!newTagName.value.trim()) return
  
  try {
    await apiCreateTag({ name: newTagName.value, color: newTagColor.value })
    newTagName.value = ''
    newTagColor.value = '#6366F1'
    loadTags()
  } catch (error) {
    console.error('Failed to create tag:', error)
    alert(error.response?.data?.detail || '创建失败')
  }
}

// 删除标签
const deleteTag = async (id) => {
  if (!confirm('确定要删除这个标签吗？')) return
  
  try {
    await apiDeleteTag(id)
    loadTags()
  } catch (error) {
    console.error('Failed to delete tag:', error)
  }
}

// 查看学者论文
const viewScholarPapers = async (scholar) => {
  selectedScholar.value = scholar
  showPapersModal.value = true
  loadingPapers.value = true
  scholarPapers.value = []
  
  try {
    const response = await getPapers({ author_name: scholar.name, page: 1, page_size: 50 })
    if (response.code === 200 && response.data) {
      scholarPapers.value = response.data.papers || []
    }
  } catch (error) {
    console.error('Failed to load scholar papers:', error)
  } finally {
    loadingPapers.value = false
  }
}

// 关闭论文弹窗
const closePapersModal = () => {
  showPapersModal.value = false
  selectedScholar.value = null
  scholarPapers.value = []
}

// 获取CCF等级颜色
const getCcfRankColor = (rank) => {
  if (!rank) return 'bg-gray-100 text-gray-600'
  const colors = {
    'A': 'bg-red-100 text-red-700',
    'B': 'bg-orange-100 text-orange-700',
    'C': 'bg-yellow-100 text-yellow-700'
  }
  return colors[rank] || 'bg-gray-100 text-gray-600'
}

onMounted(() => {
  loadScholars()
  loadTags()
})
</script>