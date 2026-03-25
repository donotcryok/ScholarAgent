<template>
  <div class="flex flex-col lg:flex-row gap-4 lg:gap-6">
    <!-- 移动端作者筛选按钮 -->
    <button
      @click="showMobileSidebar = true"
      class="lg:hidden fixed bottom-6 right-6 z-40 w-14 h-14 bg-indigo-600 text-white rounded-full shadow-lg flex items-center justify-center hover:bg-indigo-700 transition-colors"
    >
      <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z"></path>
      </svg>
      <span v-if="selectedAuthorId" class="absolute -top-1 -right-1 w-5 h-5 bg-red-500 text-white text-xs rounded-full flex items-center justify-center">1</span>
    </button>

    <!-- 移动端侧边栏遮罩 -->
    <Transition name="fade">
      <div
        v-if="showMobileSidebar"
        class="lg:hidden fixed inset-0 bg-black/50 z-40"
        @click="showMobileSidebar = false"
      ></div>
    </Transition>

    <!-- 左侧作者导航侧边栏 -->
    <Transition name="slide">
      <div
        v-show="showMobileSidebar || true"
        :class="[
          'fixed lg:relative inset-y-0 left-0 z-50 lg:z-auto w-72 lg:w-64 flex-shrink-0 transform lg:transform-none transition-transform lg:transition-none duration-300 ease-in-out',
          showMobileSidebar ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        ]"
      >
        <div class="bg-white rounded-lg shadow p-4 sticky top-6 h-full lg:h-auto overflow-y-auto">
          <div class="flex items-center justify-between mb-3">
            <h3 class="text-sm font-semibold text-gray-900 flex items-center">
              <span class="mr-2">👥</span>
              作者视图
            </h3>
            <button
              @click="showMobileSidebar = false"
              class="lg:hidden p-1 text-gray-400 hover:text-gray-600"
            >
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
              </svg>
            </button>
          </div>
          
          <!-- 全部论文 -->
          <button
            @click="filterByAuthor(null); showMobileSidebar = false"
            class="w-full text-left px-3 py-2 rounded-lg text-sm transition-colors mb-1"
            :class="selectedAuthorId === null ? 'bg-indigo-100 text-indigo-700 font-medium' : 'hover:bg-gray-100 text-gray-700'"
          >
            <span class="flex items-center justify-between">
              <span>全部论文</span>
              <span class="text-xs text-gray-500">{{ total }}</span>
            </span>
          </button>
          
          <!-- 作者列表 -->
          <div v-if="authorStats.length > 0" class="mt-2 max-h-96 overflow-y-auto">
            <button
              v-for="author in authorStats"
              :key="author.id"
              @click="filterByAuthor(author.id); showMobileSidebar = false"
              class="w-full text-left px-3 py-2 rounded-lg text-sm transition-colors mb-1"
              :class="selectedAuthorId === author.id ? 'bg-indigo-100 text-indigo-700 font-medium' : 'hover:bg-gray-100 text-gray-700'"
            >
              <span class="flex items-center justify-between">
                <span class="flex items-center gap-1">
                  <span v-if="author.is_big_shot" class="text-yellow-500">⭐</span>
                  <span class="truncate">{{ author.name }}</span>
                </span>
                <span class="text-xs text-gray-500">{{ author.paper_count }}篇</span>
              </span>
            </button>
          </div>
          
          <div v-else-if="!loading" class="text-center text-gray-400 text-sm py-4">
            暂无作者数据
          </div>
        </div>
      </div>
    </Transition>
    
    <!-- 右侧主内容区 -->
    <div class="flex-1 space-y-4 lg:space-y-6 min-w-0">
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
        <div class="flex-1 min-w-64 relative">
          <div class="relative">
            <input
              v-model="searchQuery"
              type="text"
              placeholder="搜索论文标题或会议..."
              class="w-full pl-10 pr-10 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
              @input="debouncedSearch"
              @focus="showSearchHistory = true"
              @blur="hideSearchHistory"
              @keydown.enter="handleSearchSubmit"
            />
            <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
              <svg class="h-5 w-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path>
              </svg>
            </div>
            <!-- 清除按钮 -->
            <button
              v-if="searchQuery"
              @click="clearSearch"
              class="absolute inset-y-0 right-0 pr-3 flex items-center text-gray-400 hover:text-gray-600"
            >
              <svg class="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
              </svg>
            </button>
          </div>
          
          <!-- 搜索历史下拉 -->
          <Transition name="dropdown">
            <div
              v-if="showSearchHistory && searchHistory.length > 0 && !searchQuery"
              class="absolute top-full left-0 right-0 mt-1 bg-white border border-gray-200 rounded-lg shadow-lg z-10 max-h-64 overflow-y-auto"
            >
              <div class="px-3 py-2 flex items-center justify-between border-b border-gray-100">
                <span class="text-xs text-gray-500 font-medium">搜索历史</span>
                <button
                  @click="clearSearchHistory"
                  class="text-xs text-gray-400 hover:text-red-500 transition-colors"
                >
                  清空
                </button>
              </div>
              <div class="py-1">
                <div
                  v-for="(item, index) in searchHistory"
                  :key="index"
                  @mousedown.prevent="applyHistorySearch(item)"
                  class="w-full px-3 py-2 text-left text-sm text-gray-700 hover:bg-indigo-50 hover:text-indigo-700 flex items-center justify-between group transition-colors cursor-pointer"
                >
                  <span class="flex items-center">
                    <svg class="w-4 h-4 mr-2 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"></path>
                    </svg>
                    {{ item }}
                  </span>
                  <span
                    @mousedown.stop="removeHistoryItem(item)"
                    class="opacity-0 group-hover:opacity-100 text-gray-400 hover:text-red-500 transition-all cursor-pointer"
                  >
                    <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
                    </svg>
                  </span>
                </div>
              </div>
            </div>
          </Transition>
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

    <!-- 📁 PDF 上传区域 -->
    <div class="bg-white rounded-lg shadow overflow-hidden">
      <div
        @dragover.prevent="isDragging = true"
        @dragleave.prevent="isDragging = false"
        @drop.prevent="handleDrop"
        @click="$refs.fileInput.click()"
        :class="[
          'border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-all duration-200',
          isDragging ? 'border-indigo-500 bg-indigo-50' : 'border-gray-300 hover:border-indigo-400'
        ]"
      >
        <!-- 上传图标 -->
        <div class="mx-auto flex items-center justify-center h-16 w-16 rounded-full bg-gradient-to-r from-indigo-100 to-purple-100 mb-4">
          <svg class="h-8 w-8 text-indigo-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"></path>
          </svg>
        </div>
        
        <!-- 标题和描述 -->
        <h3 class="text-lg font-medium text-gray-900 mb-2">📁 上传 PDF / 批量导入</h3>
        <p class="text-sm text-gray-500 mb-4">
          拖拽 PDF 文件到此处，或点击选择文件
          <span class="block text-xs text-gray-400 mt-1">支持单个文件或多个文件上传 · 自动解析元数据</span>
        </p>
        
        <!-- 上传按钮 -->
        <div class="flex justify-center gap-3">
          <button
            @click.stop
            @click="$refs.fileInput.click()"
            class="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-700 hover:to-purple-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 shadow-sm hover:shadow-md transition-all duration-200"
          >
            <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12"></path>
            </svg>
            选择文件
          </button>
          <button
            @click.stop="$refs.folderInput.click()"
            class="inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 transition-all duration-200"
          >
            <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z"></path>
            </svg>
            选择文件夹
          </button>
        </div>
        
        <!-- 隐藏的文件输入 -->
        <input
          ref="fileInput"
          type="file"
          accept=".pdf"
          multiple
          class="hidden"
          @change="handleFileSelect"
        />
        <input
          ref="folderInput"
          type="file"
          accept=".pdf"
          multiple
          webkitdirectory
          class="hidden"
          @change="handleFileSelect"
        />
      </div>
      
      <!-- 上传进度 -->
      <div v-if="uploadProgress > 0 || uploading" class="px-4 py-3 bg-gray-50 border-t border-gray-200">
        <div class="flex items-center justify-between mb-2">
          <span class="text-sm font-medium text-gray-700">
            {{ uploading ? '正在解析 PDF...' : '上传进度' }}
          </span>
          <span class="text-sm text-gray-500">{{ uploadProgress }}%</span>
        </div>
        <div class="w-full bg-gray-200 rounded-full h-2">
          <div
            class="bg-gradient-to-r from-indigo-500 to-purple-500 h-2 rounded-full transition-all duration-300"
            :style="{ width: uploadProgress + '%' }"
          ></div>
        </div>
        <p v-if="uploading" class="text-xs text-gray-500 mt-1">
          系统正在使用 AI 解析 PDF 元数据，请稍候...
        </p>
      </div>
      
      <!-- 上传结果 -->
      <div v-if="uploadResults.length > 0" class="px-4 py-3 bg-green-50 border-t border-green-200">
        <div class="flex items-center">
          <svg class="h-5 w-5 text-green-500 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path>
          </svg>
          <span class="text-sm text-green-800">
            成功导入 {{ uploadResults.length }} 篇论文
          </span>
        </div>
        <div class="mt-2 space-y-1">
          <div v-for="(result, index) in uploadResults.slice(0, 3)" :key="index" class="text-xs text-green-700 truncate">
            ✓ {{ result.title }}
          </div>
          <div v-if="uploadResults.length > 3" class="text-xs text-green-600">
            ... 还有 {{ uploadResults.length - 3 }} 篇
          </div>
        </div>
      </div>
      
      <!-- 上传错误 -->
      <div v-if="uploadErrors.length > 0" class="px-4 py-3 bg-red-50 border-t border-red-200">
        <div class="flex items-center">
          <svg class="h-5 w-5 text-red-500 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>
          </svg>
          <span class="text-sm text-red-800">
            上传失败 ({{ uploadErrors.length }})
          </span>
        </div>
        <div class="mt-2 space-y-1">
          <div v-for="(error, index) in uploadErrors.slice(0, 2)" :key="index" class="text-xs text-red-700 truncate">
            ✗ {{ error.filename }}: {{ error.message }}
          </div>
          <div v-if="uploadErrors.length > 2" class="text-xs text-red-600">
            ... 还有 {{ uploadErrors.length - 2 }} 个错误
          </div>
        </div>
      </div>
    </div>

    <!-- 论文卡片列表 -->
    <div class="space-y-4">
      <!-- 加载状态 - 骨架屏 -->
      <SkeletonLoader v-if="loading" type="paper-card" :rows="5" />

      <!-- 空状态 -->
      <!-- 空状态 -->
      <div v-else-if="papers.length === 0" class="bg-white rounded-xl shadow-sm border border-gray-100 p-12">
        <EmptyState
          :type="searchQuery ? 'search' : 'papers'"
          :title="searchQuery ? '未找到匹配的论文' : '暂无论文数据'"
          :description="searchQuery ? `没有找到与「${searchQuery}」相关的论文，尝试其他关键词` : '您的论文库是空的，开始添加第一篇论文吧'"
          :show-action="!searchQuery"
          action-text="添加论文"
          @action="showAddModal = true"
        >
          <template #icon>
            <div class="w-24 h-24 mx-auto mb-6 flex items-center justify-center rounded-full" :class="searchQuery ? 'bg-gray-100' : 'bg-indigo-50'">
              <svg v-if="searchQuery" class="w-12 h-12 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path>
              </svg>
              <svg v-else class="w-12 h-12 text-indigo-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253"></path>
              </svg>
            </div>
          </template>
          <template v-if="!searchQuery" #action>
            <div class="flex flex-col sm:flex-row gap-3 justify-center mt-6">
              <button
                @click="showAddModal = true"
                class="inline-flex items-center justify-center px-5 py-2.5 text-sm font-medium rounded-lg text-white bg-indigo-600 hover:bg-indigo-700 transition-colors shadow-sm"
              >
                <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4"></path>
                </svg>
                添加论文
              </button>
              <label
                class="inline-flex items-center justify-center px-5 py-2.5 text-sm font-medium rounded-lg text-indigo-600 bg-indigo-50 hover:bg-indigo-100 transition-colors cursor-pointer"
              >
                <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"></path>
                </svg>
                上传 PDF
                <input
                  type="file"
                  accept=".pdf"
                  multiple
                  class="hidden"
                  @change="handleFileSelect"
                />
              </label>
            </div>
            <p class="text-xs text-gray-400 mt-4">💡 提示：也可以直接拖拽 PDF 文件到页面中</p>
          </template>
        </EmptyState>
      </div>

      <!-- 论文卡片 -->
      <div
        v-else
        v-for="paper in papers"
        :key="paper.id"
        class="bg-white rounded-xl shadow-sm hover:shadow-lg transition-all duration-300 border border-gray-100 overflow-hidden group"
      >
        <div class="p-5">
          <!-- 卡片头部：标题 + 操作按钮 -->
          <div class="flex justify-between items-start gap-4 mb-2">
            <!-- 标题区域 -->
            <div class="flex-1 min-w-0">
              <h3
                class="text-xl font-semibold text-indigo-800 hover:text-indigo-600 cursor-pointer transition-colors line-clamp-2 break-words leading-snug"
                :title="paper.title"
                @click="viewCitations(paper.id)"
              >
                {{ paper.title }}
              </h3>
            </div>
            
            <!-- 操作按钮组 -->
            <div class="flex-shrink-0 flex items-center gap-2 opacity-60 group-hover:opacity-100 transition-opacity">
              <!-- ✨ AI 总结按钮 -->
              <button
                @click.stop="handleAISummarize(paper)"
                :disabled="aiLoadingId === paper.id"
                class="inline-flex items-center px-3 py-1.5 text-xs font-medium rounded-lg text-white bg-gradient-to-r from-purple-500 to-pink-500 hover:from-purple-600 hover:to-pink-600 disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 shadow-sm hover:shadow-md"
              >
                <svg v-if="aiLoadingId === paper.id" class="animate-spin -ml-0.5 mr-1.5 h-3.5 w-3.5 text-white" fill="none" viewBox="0 0 24 24">
                  <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                  <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                <span v-else class="mr-1.5">✨</span>
                {{ aiLoadingId === paper.id ? '分析中' : 'AI总结' }}
              </button>
              <!-- 🤖 AI 研讨室按钮 -->
              <router-link
                :to="`/papers/${paper.id}/chat`"
                @click.stop
                class="inline-flex items-center px-3 py-1.5 text-xs font-medium rounded-lg text-white bg-gradient-to-r from-indigo-500 to-blue-500 hover:from-indigo-600 hover:to-blue-600 transition-all duration-200 shadow-sm hover:shadow-md"
              >
                <span class="mr-1.5">🤖</span>
                AI研讨
              </router-link>
              <!-- 更多操作下拉 -->
              <div class="relative dropdown-container" @click.stop>
                <button
                  @click="toggleDropdown(paper.id)"
                  class="p-1.5 rounded-lg text-gray-400 hover:text-gray-600 hover:bg-gray-100 transition-colors"
                >
                  <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 5v.01M12 12v.01M12 19v.01M12 6a1 1 0 110-2 1 1 0 010 2zm0 7a1 1 0 110-2 1 1 0 010 2zm0 7a1 1 0 110-2 1 1 0 010 2z"></path>
                  </svg>
                </button>
                <!-- 下拉菜单 -->
                <div
                  v-if="activeDropdown === paper.id"
                  class="absolute right-0 mt-1 w-36 bg-white rounded-lg shadow-lg border border-gray-100 py-1 z-10"
                >
                  <button
                    @click="openEditDrawer(paper); activeDropdown = null"
                    class="w-full text-left px-4 py-2 text-sm text-gray-700 hover:bg-indigo-50 hover:text-indigo-600 transition-colors"
                  >
                    ✏️ 编辑
                  </button>
                  <button
                    @click="copyBibTeX(paper); activeDropdown = null"
                    :disabled="bibtexLoadingId === paper.id"
                    class="w-full text-left px-4 py-2 text-sm text-gray-700 hover:bg-indigo-50 hover:text-indigo-600 transition-colors disabled:opacity-50"
                  >
                    {{ bibtexLoadingId === paper.id ? '复制中...' : '📋 复制 BibTeX' }}
                  </button>
                  <!-- 分隔线 -->
                  <div class="border-t border-gray-100 my-1"></div>
                  <button
                    @click="confirmDeletePaper(paper.id)"
                    class="w-full text-left px-4 py-2 text-sm text-red-600 hover:bg-red-50 transition-colors"
                  >
                    🗑️ 删除
                  </button>
                </div>
              </div>
            </div>
          </div>

          <!-- 作者行 - V7.1: 全量展示，自动换行 -->
          <div class="flex flex-wrap items-center gap-x-2 gap-y-1 mb-3">
            <template v-for="(author, index) in paper.authors" :key="author.id">
              <!-- 一作标签 -->
              <span
                v-if="author.is_first_author"
                class="inline-flex items-center px-2 py-0.5 text-xs font-semibold rounded-full bg-amber-100 text-amber-700 border border-amber-200"
                title="第一作者"
              >
                <span class="mr-1">👤</span>
                First
              </span>
              <!-- 通讯作者标签 -->
              <span
                v-if="author.is_corresponding_author"
                class="inline-flex items-center px-2 py-0.5 text-xs font-semibold rounded-full bg-violet-100 text-violet-700 border border-violet-200"
                title="通讯作者"
              >
                <span class="mr-1">✉️</span>
                Corr
              </span>
              <!-- 作者名称 - 左键跳转学者库，右键上下文菜单 -->
              <span
                class="text-sm text-gray-600 cursor-pointer hover:text-indigo-600 hover:underline transition-colors relative"
                :class="author.is_big_shot ? 'text-amber-600 font-semibold' : ''"
                :title="author.is_big_shot ? author.honors?.join(', ') : '左键：跳转学者库 | 右键：更多操作'"
                @click.left.stop="handleAuthorLeftClick(author)"
                @contextmenu.prevent.stop="handleAuthorRightClick($event, author, paper)"
              >
                {{ author.is_big_shot ? '⭐ ' : '' }}{{ cleanAuthorName(author.name) }}
              </span>
              <span v-if="index < paper.authors.length - 1" class="text-gray-300">·</span>
            </template>
          </div>

          <!-- 摘要预览 (2行截断) -->
          <p
            v-if="paper.abstract"
            class="text-sm text-gray-500 line-clamp-2 mb-4 leading-relaxed"
            :title="paper.abstract"
          >
            {{ paper.abstract }}
          </p>

          <!-- 底部数据面板 -->
          <div class="flex flex-wrap items-center justify-between gap-3 pt-3 border-t border-gray-100">
            <!-- 左侧：年份、发表场所、评级标签 -->
            <div class="flex flex-wrap items-center gap-2">
              <!-- 年份 -->
              <span class="inline-flex items-center text-sm text-gray-500">
                <svg class="w-4 h-4 mr-1 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"></path>
                </svg>
                {{ paper.year || '未知年份' }}
              </span>
              
              <!-- 发表场所 -->
              <span
                v-if="paper.venue"
                class="inline-flex items-center text-sm text-gray-500"
                :title="paper.venue"
              >
                <svg class="w-4 h-4 mr-1 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4"></path>
                </svg>
                <span class="max-w-[150px] truncate">{{ paper.venue }}</span>
              </span>

              <!-- CCF 评级镂空标签 -->
              <span
                v-if="paper.ccf_rank"
                :class="getCCFOutlinedStyle(paper.ccf_rank)"
                class="inline-flex items-center px-2.5 py-1 text-xs font-bold rounded-full border-2"
              >
                CCF {{ paper.ccf_rank }}
              </span>
              <!-- CCF 未定级兜底 -->
              <span
                v-else
                class="inline-flex items-center px-2.5 py-1 text-xs font-medium rounded-full border border-gray-300 text-gray-500 bg-gray-50"
              >
                CCF 未定级
              </span>

              <!-- CORE 评级镂空标签 -->
              <span
                v-if="paper.core_rank"
                :class="getCoreOutlinedStyle(paper.core_rank)"
                class="inline-flex items-center px-2.5 py-1 text-xs font-bold rounded-full border-2"
              >
                CORE {{ paper.core_rank }}
              </span>
            </div>

            <!-- 右侧：引用数 + DOI 链接 -->
            <div class="flex items-center gap-3">
              <!-- DOI 快捷链接 -->
              <a
                v-if="paper.doi"
                :href="`https://doi.org/${paper.doi}`"
                target="_blank"
                rel="noopener noreferrer"
                @click.stop
                class="inline-flex items-center text-sm text-gray-500 hover:text-indigo-600 transition-colors"
                title="点击访问 DOI 链接"
              >
                <svg class="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"></path>
                </svg>
                DOI
              </a>
              <!-- 引用数 -->
              <span class="inline-flex items-center text-sm font-medium text-gray-600 bg-gray-50 px-3 py-1 rounded-full">
                <svg class="w-4 h-4 mr-1.5 text-indigo-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6"></path>
                </svg>
                {{ paper.citation_count || 0 }} 引用
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- 分页 -->
      <div class="bg-white rounded-lg shadow px-4 py-3 flex items-center justify-between border border-gray-100 sm:px-6">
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

      <!-- 快捷键提示 -->
      <div class="mt-4 flex items-center justify-center gap-4 text-xs text-gray-400 flex-wrap">
        <span class="inline-flex items-center gap-1.5 px-2 py-1 bg-gray-50 rounded-md">
          <kbd class="px-1.5 py-0.5 bg-white rounded border border-gray-200 shadow-sm font-mono text-gray-600">←</kbd>
          <kbd class="px-1.5 py-0.5 bg-white rounded border border-gray-200 shadow-sm font-mono text-gray-600">→</kbd>
          <span class="text-gray-500">翻页</span>
        </span>
        <span class="inline-flex items-center gap-1.5 px-2 py-1 bg-gray-50 rounded-md">
          <kbd class="px-1.5 py-0.5 bg-white rounded border border-gray-200 shadow-sm font-mono text-gray-600">/</kbd>
          <span class="text-gray-500">搜索</span>
        </span>
        <span class="inline-flex items-center gap-1.5 px-2 py-1 bg-indigo-50 rounded-md">
          <kbd class="px-1.5 py-0.5 bg-white rounded border border-indigo-200 shadow-sm font-mono text-indigo-600">Ctrl</kbd>
          <kbd class="px-1.5 py-0.5 bg-white rounded border border-indigo-200 shadow-sm font-mono text-indigo-600">K</kbd>
          <span class="text-indigo-500">快捷搜索</span>
        </span>
        <span class="inline-flex items-center gap-1.5 px-2 py-1 bg-gray-50 rounded-md">
          <kbd class="px-1.5 py-0.5 bg-white rounded border border-gray-200 shadow-sm font-mono text-gray-600">Esc</kbd>
          <span class="text-gray-500">关闭</span>
        </span>
      </div>
    </div>

    <!-- 添加论文弹窗 -->
    <div v-if="showAddModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div class="bg-white rounded-lg p-6 w-full max-w-2xl max-h-[90vh] overflow-y-auto">
        <h3 class="text-lg font-medium text-gray-900 mb-4">添加新论文</h3>
        
        <!-- 模式切换 -->
        <div class="flex border-b border-gray-200 mb-4">
          <button
            @click="addMode = 'auto'"
            :class="['px-4 py-2 text-sm font-medium border-b-2 transition-colors',
                     addMode === 'auto' ? 'border-indigo-500 text-indigo-600' : 'border-transparent text-gray-500 hover:text-gray-700']"
          >
            🤖 自动解析
          </button>
          <button
            @click="addMode = 'manual'"
            :class="['px-4 py-2 text-sm font-medium border-b-2 transition-colors',
                     addMode === 'manual' ? 'border-indigo-500 text-indigo-600' : 'border-transparent text-gray-500 hover:text-gray-700']"
          >
            ✏️ 手动输入
          </button>
        </div>

        <!-- 自动解析模式 -->
        <div v-if="addMode === 'auto'" class="space-y-4">
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">
              论文标题 <span class="text-red-500">*</span>
            </label>
            <div class="flex gap-2">
              <div class="flex-1 relative">
                <input
                  v-model="autoPaperTitle"
                  type="text"
                  placeholder="输入论文标题，系统将自动获取元数据..."
                  :class="['w-full px-3 py-2 border rounded-md focus:outline-none focus:ring-2 transition-colors',
                           autoPaperTitleError ? 'border-red-300 focus:ring-red-500 focus:border-red-500' : 'border-gray-300 focus:ring-indigo-500 focus:border-indigo-500']"
                  @blur="validateAutoTitle"
                  @input="autoPaperTitleError = ''"
                />
                <p v-if="autoPaperTitleError" class="text-xs text-red-500 mt-1 flex items-center">
                  <svg class="w-3 h-3 mr-1" fill="currentColor" viewBox="0 0 20 20">
                    <path fill-rule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z" clip-rule="evenodd"/>
                  </svg>
                  {{ autoPaperTitleError }}
                </p>
              </div>
              <button
                @click="previewParse"
                :disabled="!autoPaperTitle || parsing"
                class="px-4 py-2 bg-gradient-to-r from-indigo-500 to-purple-500 text-white rounded-md hover:from-indigo-600 hover:to-purple-600 disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 flex items-center"
              >
                <svg v-if="parsing" class="animate-spin -ml-1 mr-2 h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
                  <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                  <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                {{ parsing ? '解析中' : '预览' }}
              </button>
            </div>
            <p class="text-xs text-gray-500 mt-1 flex items-center">
              <svg class="w-3 h-3 mr-1 text-indigo-500" fill="currentColor" viewBox="0 0 20 20">
                <path fill-rule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clip-rule="evenodd"/>
              </svg>
              系统将从 Semantic Scholar / DBLP / Google Scholar 获取论文信息
            </p>
            
            <!-- 解析进度提示 -->
            <div v-if="parsing" class="mt-3 p-3 bg-indigo-50 rounded-lg border border-indigo-100">
              <div class="flex items-center gap-3">
                <div class="flex-shrink-0">
                  <svg class="animate-spin h-5 w-5 text-indigo-600" fill="none" viewBox="0 0 24 24">
                    <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                    <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                  </svg>
                </div>
                <div class="flex-1">
                  <p class="text-sm font-medium text-indigo-900">正在解析论文元数据...</p>
                  <p class="text-xs text-indigo-600 mt-0.5">
                    🔍 查询 Semantic Scholar → 📚 DBLP 交叉验证 → 🎯 CCF 定级
                  </p>
                </div>
              </div>
            </div>
          </div>

          <!-- 解析预览结果 -->
          <div v-if="parsePreview" class="bg-gray-50 rounded-lg p-4 space-y-3">
            <div class="flex items-center justify-between">
              <h4 class="font-medium text-gray-900">解析结果预览</h4>
              <span v-if="parsePreview.confidence"
                    :class="['text-xs px-2 py-1 rounded',
                             parsePreview.confidence >= 80 ? 'bg-green-100 text-green-800' :
                             parsePreview.confidence >= 50 ? 'bg-yellow-100 text-yellow-800' : 'bg-red-100 text-red-800']">
                置信度: {{ parsePreview.confidence }}%
              </span>
            </div>
            
            <div class="grid grid-cols-2 gap-3 text-sm">
              <div>
                <span class="text-gray-500">标题:</span>
                <span class="ml-2 text-gray-900">{{ parsePreview.title || '-' }}</span>
              </div>
              <div>
                <span class="text-gray-500">年份:</span>
                <span class="ml-2 text-gray-900">{{ parsePreview.year || '-' }}</span>
              </div>
              <div>
                <span class="text-gray-500">发表场所:</span>
                <span class="ml-2 text-gray-900">{{ parsePreview.venue || '-' }}</span>
              </div>
              <div>
                <span class="text-gray-500">引用数:</span>
                <span class="ml-2 text-gray-900">{{ parsePreview.citation_count || 0 }}</span>
              </div>
              <div>
                <span class="text-gray-500">CCF评级:</span>
                <span class="ml-2">
                  <span v-if="parsePreview.ccf_rank"
                        :class="['px-2 py-0.5 rounded text-xs font-medium',
                                 parsePreview.ccf_rank === 'A' ? 'bg-red-100 text-red-800' :
                                 parsePreview.ccf_rank === 'B' ? 'bg-orange-100 text-orange-800' : 'bg-yellow-100 text-yellow-800']">
                    CCF {{ parsePreview.ccf_rank }}
                  </span>
                  <span v-else class="text-gray-400">未识别</span>
                </span>
              </div>
              <div>
                <span class="text-gray-500">CORE评级:</span>
                <span class="ml-2">
                  <span v-if="parsePreview.core_rank"
                        :class="['px-2 py-0.5 rounded text-xs font-medium',
                                 parsePreview.core_rank === 'A*' ? 'bg-purple-100 text-purple-800' :
                                 parsePreview.core_rank === 'A' ? 'bg-blue-100 text-blue-800' :
                                 parsePreview.core_rank === 'B' ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-800']">
                    CORE {{ parsePreview.core_rank }}
                  </span>
                  <span v-else class="text-gray-400">未识别</span>
                </span>
              </div>
            </div>
            
            <div v-if="parsePreview.authors && parsePreview.authors.length" class="text-sm">
              <span class="text-gray-500">作者:</span>
              <span class="ml-2 text-gray-900">{{ formatAuthors(parsePreview.authors) }}{{ parsePreview.authors.length > 5 ? ' 等' : '' }}</span>
            </div>
            
            <div v-if="parsePreview.research_fields && parsePreview.research_fields.length" class="text-sm">
              <span class="text-gray-500">研究领域:</span>
              <span class="ml-2 flex flex-wrap gap-1 mt-1">
                <span v-for="field in parsePreview.research_fields" :key="field"
                      class="px-2 py-0.5 bg-indigo-100 text-indigo-800 rounded text-xs">
                  {{ field }}
                </span>
              </span>
            </div>
            
            <div v-if="parsePreview.abstract" class="text-sm">
              <span class="text-gray-500">摘要:</span>
              <p class="mt-1 text-gray-700 text-xs leading-relaxed">{{ parsePreview.abstract.slice(0, 300) }}{{ parsePreview.abstract.length > 300 ? '...' : '' }}</p>
            </div>
          </div>
        </div>

        <!-- 手动输入模式 -->
        <form v-else @submit.prevent="addPaper">
          <div class="space-y-4">
            <div>
              <label class="block text-sm font-medium text-gray-700">
                论文标题 <span class="text-red-500">*</span>
              </label>
              <div class="mt-1 relative">
                <input
                  v-model="newPaper.title"
                  type="text"
                  required
                  :class="['block w-full px-3 py-2 border rounded-md focus:outline-none focus:ring-2 transition-colors',
                           manualTitleError ? 'border-red-300 focus:ring-red-500 focus:border-red-500' : 'border-gray-300 focus:ring-indigo-500 focus:border-indigo-500']"
                  @blur="validateManualTitle"
                  @input="manualTitleError = ''"
                />
                <p v-if="manualTitleError" class="text-xs text-red-500 mt-1 flex items-center">
                  <svg class="w-3 h-3 mr-1" fill="currentColor" viewBox="0 0 20 20">
                    <path fill-rule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z" clip-rule="evenodd"/>
                  </svg>
                  {{ manualTitleError }}
                </p>
              </div>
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
        </form>

        <div class="mt-6 flex justify-end space-x-3">
          <button
            type="button"
            @click="closeAddModal"
            class="px-4 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 hover:bg-gray-50"
          >
            取消
          </button>
          <button
            v-if="addMode === 'auto'"
            @click="confirmAutoAdd"
            :disabled="!parsePreview || adding"
            class="px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-700 hover:to-purple-700 disabled:opacity-50"
          >
            {{ adding ? '添加中...' : '确认添加' }}
          </button>
          <button
            v-else
            @click="addPaper"
            :disabled="adding"
            class="px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50"
          >
            {{ adding ? '添加中...' : '添加' }}
          </button>
        </div>
      </div>
    </div>

    <!-- 候选列表选择弹窗 -->
    <div v-if="showCandidatesModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div class="bg-white rounded-lg p-6 w-full max-w-3xl max-h-[80vh] overflow-y-auto">
        <h3 class="text-lg font-medium text-gray-900 mb-4">选择要添加的论文</h3>
        <p class="text-sm text-gray-500 mb-4">找到 {{ candidates.length }} 个匹配结果，请选择正确的论文：</p>
        
        <div class="space-y-3">
          <div
            v-for="(candidate, index) in candidates"
            :key="index"
            @click="selectCandidate(candidate)"
            class="p-4 border border-gray-200 rounded-lg hover:border-indigo-500 hover:bg-indigo-50 cursor-pointer transition-all"
          >
            <div class="flex justify-between items-start">
              <div class="flex-1">
                <h4 class="font-medium text-gray-900">{{ candidate.title }}</h4>
                <div class="mt-1 text-sm text-gray-500">
                  <span v-if="candidate.year">{{ candidate.year }}</span>
                  <span v-if="candidate.venue"> · {{ candidate.venue }}</span>
                </div>
                <div class="mt-1 text-sm text-gray-600">
                  {{ formatAuthors(candidate.authors) }}
                </div>
              </div>
              <div class="text-right">
                <span class="text-xs text-gray-400">引用: {{ candidate.citation_count || 0 }}</span>
              </div>
            </div>
          </div>
        </div>
        
        <div class="mt-6 flex justify-end">
          <button
            @click="showCandidatesModal = false"
            class="px-4 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 hover:bg-gray-50"
          >
            取消
          </button>
        </div>
      </div>
    </div>

    <!-- ✨ AI 总结结果弹窗 -->
    <div
      v-if="showAIModal"
      class="fixed inset-0 z-50 overflow-y-auto"
      @click.self="closeAIModal"
    >
      <div class="flex items-center justify-center min-h-screen px-4 pt-4 pb-20 text-center sm:p-0">
        <!-- 背景遮罩 -->
        <div class="fixed inset-0 transition-opacity bg-gray-500 bg-opacity-75" @click="closeAIModal"></div>
        
        <!-- 弹窗内容 -->
        <div class="relative inline-block w-full max-w-lg p-6 my-8 overflow-hidden text-left align-middle transition-all transform bg-white shadow-xl rounded-2xl">
          <!-- 关闭按钮 -->
          <button
            @click="closeAIModal"
            class="absolute top-4 right-4 text-gray-400 hover:text-gray-600"
          >
            <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
            </svg>
          </button>
          
          <!-- 错误状态 -->
          <div v-if="aiError" class="text-center py-8">
            <div class="mx-auto flex items-center justify-center h-16 w-16 rounded-full bg-red-100 mb-4">
              <svg class="h-8 w-8 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"></path>
              </svg>
            </div>
            <h3 class="text-lg font-medium text-gray-900 mb-2">AI 分析失败</h3>
            <p class="text-sm text-red-600 bg-red-50 p-3 rounded-lg">{{ aiError }}</p>
          </div>
          
          <!-- 成功状态 -->
          <div v-else-if="aiResult">
            <!-- 标题 -->
            <div class="flex items-center mb-4">
              <div class="flex-shrink-0 w-10 h-10 bg-gradient-to-r from-purple-500 to-pink-500 rounded-lg flex items-center justify-center">
                <span class="text-white text-lg">✨</span>
              </div>
              <div class="ml-3">
                <h3 class="text-lg font-medium text-gray-900">AI 智能分析</h3>
                <p class="text-sm text-gray-500">{{ aiResult.paperTitle?.substring(0, 40) }}...</p>
              </div>
            </div>
            
            <!-- 关键词 -->
            <div class="mb-4">
              <h4 class="text-sm font-medium text-gray-700 mb-2">🏷️ 核心关键词</h4>
              <div class="flex flex-wrap gap-2">
                <span
                  v-for="(keyword, index) in aiResult.keywords"
                  :key="index"
                  class="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium bg-gradient-to-r from-blue-50 to-indigo-50 text-indigo-700 border border-indigo-200"
                >
                  {{ keyword }}
                </span>
                <span v-if="!aiResult.keywords?.length" class="text-sm text-gray-400">暂无关键词</span>
              </div>
            </div>
            
            <!-- 一句话总结 -->
            <div class="mb-4">
              <h4 class="text-sm font-medium text-gray-700 mb-2">📝 一句话总结</h4>
              <p class="text-sm text-gray-600 bg-gray-50 p-3 rounded-lg border border-gray-200">
                {{ aiResult.oneLineSummary || '暂无总结' }}
              </p>
            </div>
            
            <!-- 详细分析 -->
            <div class="mb-4">
              <h4 class="text-sm font-medium text-gray-700 mb-2">🔍 学术价值分析</h4>
              <p class="text-sm text-gray-600 bg-gradient-to-r from-purple-50 to-pink-50 p-3 rounded-lg border border-purple-200">
                {{ aiResult.detailedAnalysis || '暂无分析' }}
              </p>
            </div>
            
            <!-- 底部提示 -->
            <div class="text-center text-xs text-gray-400 mt-4 pt-4 border-t border-gray-100">
              由 GLM-5 大模型提供支持 · 仅供参考
            </div>
          </div>
        </div>
      </div>
    </div>
    </div>
    
    <!-- 作者右键上下文菜单 -->
    <div
      v-if="showContextMenu"
      class="fixed z-50 bg-white rounded-lg shadow-xl border border-gray-200 py-2 min-w-[200px]"
      :style="{ left: contextMenuX + 'px', top: contextMenuY + 'px' }"
      @click.stop
    >
      <div class="px-3 py-2 text-sm font-semibold text-gray-700 border-b border-gray-100">
        {{ contextMenuAuthor?.name }}
      </div>
      
      <!-- 添加到学者库 -->
      <button
        class="w-full px-3 py-2 text-left text-sm text-gray-700 hover:bg-indigo-50 hover:text-indigo-700 flex items-center gap-2"
        @click="handleContextAddToScholars"
      >
        <span>➕</span>
        <span>添加到学者追踪库</span>
      </button>
      
      <!-- 搜索最新论文 -->
      <button
        class="w-full px-3 py-2 text-left text-sm text-gray-700 hover:bg-indigo-50 hover:text-indigo-700 flex items-center gap-2"
        @click="handleContextSearchPapers"
      >
        <span>🔍</span>
        <span>搜索最新论文 (Top 10)</span>
      </button>
      
      <!-- 深度分析该学者 (基于本地库) -->
      <button
        class="w-full px-3 py-2 text-left text-sm text-gray-700 hover:bg-indigo-50 hover:text-indigo-700 flex items-center gap-2"
        @click="handleContextScholarInsights"
      >
        <span>🤖</span>
        <span>深度分析该学者 (基于本地库)</span>
      </button>
      
      <!-- 跳转学者库 -->
      <button
        class="w-full px-3 py-2 text-left text-sm text-gray-700 hover:bg-indigo-50 hover:text-indigo-700 flex items-center gap-2"
        @click="handleContextGoToScholars"
      >
        <span>📚</span>
        <span>查看学者库</span>
      </button>
    </div>
    
    <!-- 学者论文搜索结果弹窗 -->
    <div
      v-if="showScholarPapersModal"
      class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50"
      @click="showScholarPapersModal = false"
    >
      <div
        class="bg-white rounded-xl shadow-2xl max-w-2xl w-full max-h-[80vh] overflow-hidden"
        @click.stop
      >
        <div class="p-4 border-b border-gray-200 flex items-center justify-between">
          <h3 class="text-lg font-semibold text-gray-800">
            🔍 {{ scholarPapersAuthor }} 的最新论文
          </h3>
          <button
            class="text-gray-400 hover:text-gray-600"
            @click="showScholarPapersModal = false"
          >
            ✕
          </button>
        </div>
        
        <div class="p-4 overflow-y-auto max-h-[60vh]">
          <div v-if="loadingScholarPapers" class="text-center py-8">
            <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600 mx-auto"></div>
            <p class="text-gray-500 mt-2">正在搜索...</p>
          </div>
          
          <div v-else-if="scholarPapers.length === 0" class="text-center py-8 text-gray-500">
            未找到相关论文
          </div>
          
          <div v-else class="space-y-3">
            <div
              v-for="(paper, index) in scholarPapers"
              :key="index"
              class="p-3 bg-gray-50 rounded-lg border border-gray-200 hover:border-indigo-300 transition-colors"
            >
              <h4 class="font-medium text-gray-800 text-sm mb-1">{{ paper.title }}</h4>
              <div class="flex items-center gap-3 text-xs text-gray-500">
                <span v-if="paper.year">📅 {{ paper.year }}</span>
                <span v-if="paper.venue">🏛️ {{ paper.venue }}</span>
                <span v-if="paper.citationCount">📊 {{ paper.citationCount }} 引用</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
    
    <!-- 学者洞察画像弹窗 -->
    <div
      v-if="showInsightsModal"
      class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50"
      @click="showInsightsModal = false"
    >
      <div
        class="bg-white rounded-xl shadow-2xl max-w-3xl w-full max-h-[85vh] overflow-hidden"
        @click.stop
      >
        <div class="p-5 border-b border-gray-200 flex items-center justify-between bg-gradient-to-r from-indigo-50 to-purple-50">
          <div class="flex items-center gap-3">
            <span class="text-2xl">🤖</span>
            <div>
              <h3 class="text-lg font-bold text-gray-800">学者洞察画像</h3>
              <p class="text-sm text-gray-500">{{ insightsAuthor }}</p>
            </div>
          </div>
          <button
            class="text-gray-400 hover:text-gray-600 p-1"
            @click="showInsightsModal = false"
          >
            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
            </svg>
          </button>
        </div>
        
        <div class="p-5 overflow-y-auto max-h-[65vh]">
          <!-- 加载中 -->
          <div v-if="loadingInsights" class="text-center py-12">
            <div class="animate-spin rounded-full h-12 w-12 border-b-2 border-indigo-600 mx-auto"></div>
            <p class="text-gray-500 mt-4">AI 正在分析学者画像...</p>
            <p class="text-gray-400 text-sm mt-1">这可能需要 10-30 秒</p>
          </div>
          
          <div v-else-if="insightsData">
            <!-- 综合评价 -->
            <div class="mb-6 p-4 bg-gradient-to-r from-indigo-50 to-blue-50 rounded-lg border border-indigo-100">
              <h4 class="font-semibold text-indigo-800 mb-2 flex items-center gap-2">
                <span>📝</span> 综合评价
              </h4>
              <p class="text-gray-700 leading-relaxed">{{ insightsData.summary }}</p>
            </div>
            
            <!-- 研究方向 -->
            <div v-if="insightsData.research_fields?.length" class="mb-6">
              <h4 class="font-semibold text-gray-800 mb-3 flex items-center gap-2">
                <span>🎯</span> 研究方向
              </h4>
              <div class="flex flex-wrap gap-2">
                <span
                  v-for="field in insightsData.research_fields"
                  :key="field"
                  class="px-3 py-1.5 bg-blue-100 text-blue-700 rounded-full text-sm font-medium"
                >
                  {{ field }}
                </span>
              </div>
            </div>
            
            <!-- 关键词 -->
            <div v-if="insightsData.keywords?.length" class="mb-6">
              <h4 class="font-semibold text-gray-800 mb-3 flex items-center gap-2">
                <span>🏷️</span> 核心关键词
              </h4>
              <div class="flex flex-wrap gap-2">
                <span
                  v-for="keyword in insightsData.keywords"
                  :key="keyword"
                  class="px-2.5 py-1 bg-gray-100 text-gray-700 rounded text-sm"
                >
                  #{{ keyword }}
                </span>
              </div>
            </div>
            
            <!-- 代表作 -->
            <div v-if="insightsData.papers?.length">
              <h4 class="font-semibold text-gray-800 mb-3 flex items-center gap-2">
                <span>📚</span> 代表作 (Top {{ insightsData.papers.length }})
              </h4>
              <div class="space-y-3">
                <div
                  v-for="(paper, index) in insightsData.papers"
                  :key="index"
                  class="p-3 bg-gray-50 rounded-lg border border-gray-200 hover:border-indigo-200 transition-colors"
                >
                  <h5 class="font-medium text-gray-800 text-sm mb-1">
                    {{ index + 1 }}. {{ paper.title }}
                  </h5>
                  <p class="text-gray-600 text-sm">{{ paper.brief }}</p>
                </div>
              </div>
            </div>
            
            <!-- 空状态 -->
            <div v-if="!insightsData.papers?.length && !insightsData.keywords?.length && !insightsData.research_fields?.length" class="text-center py-8 text-gray-500">
              暂无分析数据
            </div>
          </div>
        </div>
        
        <div class="p-4 border-t border-gray-200 flex justify-between items-center bg-gray-50">
          <span class="text-xs text-gray-400">由 GLM-5 大模型驱动</span>
          <button
            @click="showInsightsModal = false"
            class="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50"
          >
            关闭
          </button>
        </div>
      </div>
    </div>
  </div>

  <!-- 删除确认对话框 -->
  <ConfirmDialog
    v-model="showDeleteConfirm"
    type="danger"
    title="删除论文"
    message="确定要删除这篇论文吗？此操作不可撤销。"
    confirm-text="删除"
    cancel-text="取消"
    @confirm="handleDeleteConfirm"
  />

  <!-- 编辑论文抽屉 -->
  <Transition name="drawer">
    <div v-if="showEditDrawer" class="fixed inset-0 z-50 overflow-hidden">
      <!-- 遮罩层 -->
      <div class="absolute inset-0 bg-black/50" @click="closeEditDrawer"></div>
      
      <!-- 抽屉主体 -->
      <div class="absolute right-0 top-0 h-full w-full max-w-xl bg-white shadow-2xl flex flex-col">
        <!-- 头部 -->
        <div class="flex items-center justify-between px-6 py-4 border-b border-gray-200 bg-gray-50">
          <h3 class="text-lg font-semibold text-gray-900 flex items-center gap-2">
            <span class="text-indigo-500">✏️</span>
            编辑论文
          </h3>
          <button
            @click="closeEditDrawer"
            class="p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
          >
            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
            </svg>
          </button>
        </div>
        
        <!-- 内容区 -->
        <div class="flex-1 overflow-y-auto p-6 space-y-6">
          <!-- 标题 -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">论文标题</label>
            <input
              v-model="editForm.title"
              type="text"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition-colors"
              placeholder="输入论文标题"
            />
          </div>
          
          <!-- 年份 -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">发表年份</label>
            <input
              v-model.number="editForm.year"
              type="number"
              min="1900"
              max="2100"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition-colors"
              placeholder="如 2024"
            />
          </div>
          
          <!-- Venue -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">
              发表会议/期刊
              <span class="text-xs text-gray-400 font-normal ml-1">(修改后将自动重新匹配评级)</span>
            </label>
            <input
              v-model="editForm.venue"
              type="text"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition-colors"
              placeholder="如 ICCAD, DAC, TC"
            />
          </div>
          
          <!-- 评级覆写 -->
          <div class="bg-gray-50 rounded-lg p-4 space-y-4">
            <div class="flex items-center justify-between">
              <label class="text-sm font-medium text-gray-700">手动覆写评级</label>
              <label class="relative inline-flex items-center cursor-pointer">
                <input type="checkbox" v-model="editForm.override_venue_rank" class="sr-only peer">
                <div class="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-indigo-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-indigo-600"></div>
              </label>
            </div>
            
            <div v-if="editForm.override_venue_rank" class="grid grid-cols-2 gap-4">
              <div>
                <label class="block text-xs font-medium text-gray-600 mb-1">CCF 评级</label>
                <select
                  v-model="editForm.ccf_rank"
                  class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition-colors"
                >
                  <option :value="null">自动匹配</option>
                  <option value="A">A</option>
                  <option value="B">B</option>
                  <option value="C">C</option>
                </select>
              </div>
              <div>
                <label class="block text-xs font-medium text-gray-600 mb-1">CORE 评级</label>
                <select
                  v-model="editForm.core_rank"
                  class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition-colors"
                >
                  <option :value="null">自动匹配</option>
                  <option value="A*">A*</option>
                  <option value="A">A</option>
                  <option value="B">B</option>
                  <option value="C">C</option>
                </select>
              </div>
            </div>
            <p v-else class="text-xs text-gray-500">开启后可手动指定 CCF/CORE 评级，跳过自动匹配</p>
          </div>
          
          <!-- DOI -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">DOI</label>
            <input
              v-model="editForm.doi"
              type="text"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition-colors"
              placeholder="如 10.1145/123456"
            />
          </div>
          
          <!-- 摘要 -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">摘要</label>
            <textarea
              v-model="editForm.abstract"
              rows="4"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition-colors resize-none"
              placeholder="论文摘要..."
            ></textarea>
          </div>
          
          <!-- 作者角色调整 -->
          <div v-if="editForm.authors && editForm.authors.length > 0">
            <label class="block text-sm font-medium text-gray-700 mb-2">作者角色</label>
            <div class="space-y-2 max-h-48 overflow-y-auto">
              <div
                v-for="(author, index) in editForm.authors"
                :key="author.id"
                class="flex items-center justify-between px-3 py-2 bg-gray-50 rounded-lg"
              >
                <span class="text-sm text-gray-700">
                  <span class="text-gray-400 mr-2">{{ index + 1 }}.</span>
                  {{ author.name }}
                </span>
                <div class="flex items-center gap-3">
                  <label class="inline-flex items-center cursor-pointer">
                    <input
                      type="checkbox"
                      :checked="author.is_first_author"
                      @change="toggleFirstAuthor(index)"
                      class="sr-only peer"
                    />
                    <span
                      :class="[
                        'px-2 py-1 text-xs font-medium rounded-full transition-colors',
                        author.is_first_author
                          ? 'bg-amber-100 text-amber-700 border border-amber-200'
                          : 'bg-gray-100 text-gray-400 border border-gray-200'
                      ]"
                    >
                      First
                    </span>
                  </label>
                  <label class="inline-flex items-center cursor-pointer">
                    <input
                      type="checkbox"
                      :checked="author.is_corresponding_author"
                      @change="author.is_corresponding_author = !author.is_corresponding_author"
                      class="sr-only peer"
                    />
                    <span
                      :class="[
                        'px-2 py-1 text-xs font-medium rounded-full transition-colors',
                        author.is_corresponding_author
                          ? 'bg-blue-100 text-blue-700 border border-blue-200'
                          : 'bg-gray-100 text-gray-400 border border-gray-200'
                      ]"
                    >
                      通讯
                    </span>
                  </label>
                </div>
              </div>
            </div>
          </div>
        </div>
        
        <!-- 底部操作栏 -->
        <div class="flex items-center justify-end gap-3 px-6 py-4 border-t border-gray-200 bg-gray-50">
          <button
            @click="closeEditDrawer"
            class="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
          >
            取消
          </button>
          <button
            @click="saveEdit"
            :disabled="editSaving"
            class="px-4 py-2 text-sm font-medium text-white bg-indigo-600 rounded-lg hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center gap-2"
          >
            <svg v-if="editSaving" class="animate-spin h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
              <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
              <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
            {{ editSaving ? '保存中...' : '保存修改' }}
          </button>
        </div>
      </div>
    </div>
  </Transition>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { getPapers, createPaper, createPaperAuto, createPaperFromPreview, parsePaper, searchPaperCandidates, deletePaper as deletePaperApi, aiSummarizePaper, getAuthorStats, uploadPdfFiles, previewPdfUpload, createScholar, getScholarInsights, getPaperBibTeX, manualOverridePaper } from '../api'
import { toast } from '../composables/useToast'
import { useSearchHistory } from '../composables/useSearchHistory'
import SkeletonLoader from '../components/SkeletonLoader.vue'
import EmptyState from '../components/EmptyState.vue'
import ConfirmDialog from '../components/ConfirmDialog.vue'

const router = useRouter()
const route = useRoute()

// 搜索历史
const { addSearchQuery, clearHistory: clearSearchHistoryStore, removeQuery, getHistory } = useSearchHistory()
const searchHistory = ref([])
const showSearchHistory = ref(false)

const papers = ref([])
const loading = ref(false)
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const searchQuery = ref('')
const ccfFilter = ref('')
const coreFilter = ref('')
const showAddModal = ref(false)
const showMobileSidebar = ref(false)

// 作者侧边栏相关状态
const authorStats = ref([])
const selectedAuthorId = ref(null)

// PDF 上传相关状态
const isDragging = ref(false)

// BibTeX 复制状态
const bibtexLoadingId = ref(null)
const uploading = ref(false)

// 删除确认对话框状态
const showDeleteConfirm = ref(false)
const paperToDelete = ref(null)

// 编辑抽屉状态
const showEditDrawer = ref(false)
const editSaving = ref(false)
const editForm = ref({
  id: null,
  title: '',
  year: null,
  venue: '',
  ccf_rank: null,
  core_rank: null,
  abstract: '',
  doi: '',
  override_venue_rank: false,
  authors: []
})
const uploadProgress = ref(0)
const uploadResults = ref([])
const uploadErrors = ref([])

// 添加模式：auto 或 manual
const addMode = ref('auto')

// 自动解析相关状态
const autoPaperTitle = ref('')
const autoPaperTitleError = ref('')
const parsePreview = ref(null)
const parsing = ref(false)
const adding = ref(false)

// 表单验证函数
const validateAutoTitle = () => {
  if (!autoPaperTitle.value || !autoPaperTitle.value.trim()) {
    autoPaperTitleError.value = '请输入论文标题'
    return false
  }
  if (autoPaperTitle.value.trim().length < 3) {
    autoPaperTitleError.value = '论文标题至少需要3个字符'
    return false
  }
  autoPaperTitleError.value = ''
  return true
}

// 手动输入表单验证
const manualTitleError = ref('')
const validateManualTitle = () => {
  if (!newPaper.value.title || !newPaper.value.title.trim()) {
    manualTitleError.value = '请输入论文标题'
    return false
  }
  if (newPaper.value.title.trim().length < 3) {
    manualTitleError.value = '论文标题至少需要3个字符'
    return false
  }
  manualTitleError.value = ''
  return true
}

// AbortController 用于取消请求
const abortController = ref(null)
const searchAbortController = ref(null)

// 候选列表相关状态
const showCandidatesModal = ref(false)
const candidates = ref([])
const selectedCandidate = ref(null)
const searchingCandidates = ref(false)
// V7.1: PDF 上传预览结果
const currentPdfResult = ref(null)

// AI 总结相关状态
const aiLoadingId = ref(null)
const showAIModal = ref(false)
const aiResult = ref(null)
const aiError = ref(null)

// 右键上下文菜单相关状态
const showContextMenu = ref(false)
const contextMenuX = ref(0)
const contextMenuY = ref(0)
const contextMenuAuthor = ref(null)
const contextMenuPaper = ref(null)

// 学者论文搜索相关状态
const showScholarPapersModal = ref(false)
const scholarPapersAuthor = ref('')
const scholarPapers = ref([])
const loadingScholarPapers = ref(false)

// 下拉菜单状态
const activeDropdown = ref(null)

// 学者洞察画像弹窗状态
const showInsightsModal = ref(false)
const insightsAuthor = ref('')
const insightsData = ref(null)
const loadingInsights = ref(false)

// 切换下拉菜单
const toggleDropdown = (paperId) => {
  activeDropdown.value = activeDropdown.value === paperId ? null : paperId
}

const newPaper = ref({
  title: '',
  year: new Date().getFullYear(),
  venue: '',
  ccf_rank: '',
  core_rank: ''
})

// 清洗作者名 - 去除 DBLP ID (如 "Xiaotian Dai 0001" -> "Xiaotian Dai")
const cleanAuthorName = (name) => {
  if (!name) return ''
  // 去除末尾的 4 位数字（DBLP 唯一标识符）
  return name.replace(/\s+\d{4}$/, '').trim()
}

// 格式化作者显示 - 处理对象数组或字符串数组
const formatAuthors = (authors) => {
  if (!authors || !Array.isArray(authors)) return ''
  return authors.slice(0, 5).map(author => {
    if (typeof author === 'string') return cleanAuthorName(author)
    if (typeof author === 'object' && author !== null) return cleanAuthorName(author.name) || 'Unknown'
    return 'Unknown'
  }).join(', ')
}

// 防抖搜索
let searchTimeout = null
const debouncedSearch = () => {
  clearTimeout(searchTimeout)
  searchTimeout = setTimeout(() => {
    page.value = 1
    loadPapers()
  }, 300)
}

// 搜索历史相关方法
const hideSearchHistory = () => {
  // 延迟隐藏，以便点击事件可以触发
  setTimeout(() => {
    showSearchHistory.value = false
  }, 200)
}

const applyHistorySearch = (query) => {
  searchQuery.value = query
  showSearchHistory.value = false
  page.value = 1
  loadPapers()
}

const clearSearch = () => {
  searchQuery.value = ''
  page.value = 1
  loadPapers()
}

const handleSearchSubmit = () => {
  if (searchQuery.value.trim()) {
    addSearchQuery(searchQuery.value.trim())
    searchHistory.value = getHistory()
  }
  showSearchHistory.value = false
  page.value = 1
  loadPapers()
}

const clearSearchHistory = () => {
  clearSearchHistoryStore()
  searchHistory.value = []
  toast.success('搜索历史已清空')
}

const removeHistoryItem = (item) => {
  removeQuery(item)
  searchHistory.value = getHistory()
}

// 加载论文列表
const loadPapers = async () => {
  loading.value = true
  try {
    const params = {
      page: page.value,
      page_size: pageSize.value,
      search: searchQuery.value,
      ccf_rank: ccfFilter.value,
      core_rank: coreFilter.value
    }
    
    // 如果选择了作者，添加作者筛选
    if (selectedAuthorId.value) {
      params.author_id = selectedAuthorId.value
    }
    
    const response = await getPapers(params)
    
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

// 加载作者统计
const loadAuthorStats = async () => {
  try {
    const response = await getAuthorStats()
    if (response.code === 200 && response.data) {
      authorStats.value = response.data.authors || []
    }
  } catch (error) {
    console.error('Failed to load author stats:', error)
  }
}

// 按作者筛选
const filterByAuthor = (authorId) => {
  selectedAuthorId.value = authorId
  page.value = 1
  loadPapers()
}

// 清洗评级字段 - 将无效值转为 null
const cleanRankValue = (value) => {
  if (!value) return null
  const invalidValues = ['', '未识别', 'unknown', 'Unknown', 'N/A', 'n/a', 'null', 'None', 'none', '-', 'undefined', '待定']
  if (invalidValues.includes(value)) return null
  // 检查是否包含无效关键词
  const invalidKeywords = ['未识别', 'unknown', '待定', 'tbd']
  for (const keyword of invalidKeywords) {
    if (value.toLowerCase().includes(keyword.toLowerCase())) return null
  }
  // 有效值
  const validValues = ['A', 'B', 'C', 'A*']
  return validValues.includes(value) ? value : null
}

// 清洗论文数据
const cleanPaperData = (data) => {
  return {
    ...data,
    ccf_rank: cleanRankValue(data.ccf_rank),
    core_rank: cleanRankValue(data.core_rank)
  }
}

// 添加论文（手动模式）
const addPaper = async () => {
  // 验证表单
  if (!validateManualTitle()) {
    return
  }
  
  adding.value = true
  try {
    // 清洗数据后再发送
    const cleanedData = cleanPaperData(newPaper.value)
    const response = await createPaper(cleanedData)
    if (response.code === 201) {
      showAddModal.value = false
      newPaper.value = {
        title: '',
        year: new Date().getFullYear(),
        venue: '',
        ccf_rank: '',
        core_rank: ''
      }
      manualTitleError.value = ''
      loadPapers()
      loadAuthorStats()
      toast.success('论文添加成功')
    }
  } catch (error) {
    console.error('Failed to add paper:', error)
    toast.error('添加失败，请稍后重试')
  } finally {
    adding.value = false
  }
}

// 取消当前请求
const cancelCurrentRequest = () => {
  if (searchAbortController.value) {
    searchAbortController.value.abort()
    searchAbortController.value = null
  }
  if (abortController.value) {
    abortController.value.abort()
    abortController.value = null
  }
  searchingCandidates.value = false
  parsing.value = false
}

// 预览解析 - 先搜索候选列表
const previewParse = async () => {
  // 验证输入
  if (!validateAutoTitle()) return
  
  // 取消之前的请求
  cancelCurrentRequest()
  
  searchingCandidates.value = true
  candidates.value = []
  selectedCandidate.value = null
  
  // 创建新的 AbortController
  searchAbortController.value = new AbortController()
  
  try {
    const response = await searchPaperCandidates(
      { title: autoPaperTitle.value },
      5,
      searchAbortController.value.signal
    )
    if (response.code === 200 && response.data?.candidates?.length > 0) {
      candidates.value = response.data.candidates
      
      // 🚨 修复：无论有多少候选，都必须让用户手动选择确认
      // 绝不自动取 candidates[0] 入库！
      showCandidatesModal.value = true
    } else {
      // 没有候选，尝试直接解析
      await directParse()
    }
  } catch (error) {
    // 如果是用户主动取消，不显示错误
    if (error.name === 'CanceledError' || error.code === 'ERR_CANCELED') {
      console.log('请求已取消')
      return
    }
    console.error('Failed to search candidates:', error)
    // 搜索失败，尝试直接解析
    await directParse()
  } finally {
    searchingCandidates.value = false
    searchAbortController.value = null
  }
}

// 直接解析（无候选列表）
const directParse = async () => {
  // 取消之前的请求
  if (abortController.value) {
    abortController.value.abort()
  }
  
  parsing.value = true
  parsePreview.value = null
  
  // 创建新的 AbortController
  abortController.value = new AbortController()
  
  try {
    const response = await parsePaper(
      { title: autoPaperTitle.value },
      abortController.value.signal
    )
    if (response.code === 200 && response.data) {
      parsePreview.value = response.data
    } else {
      alert(response.message || '解析失败，请检查论文标题')
    }
  } catch (error) {
    // 如果是用户主动取消，不显示错误
    if (error.name === 'CanceledError' || error.code === 'ERR_CANCELED') {
      console.log('请求已取消')
      return
    }
    console.error('Failed to parse paper:', error)
    alert('解析失败，请稍后重试')
  } finally {
    parsing.value = false
    abortController.value = null
  }
}

// 选择候选论文
const selectCandidate = async (candidate) => {
  showCandidatesModal.value = false
  parsing.value = true
  parsePreview.value = null
  
  try {
    // 用选中的标题进行精确解析
    const response = await parsePaper({ title: candidate.title })
    if (response.code === 200 && response.data) {
      parsePreview.value = response.data
    } else {
      // 解析失败，使用候选数据
      parsePreview.value = {
        title: candidate.title,
        year: candidate.year,
        venue: candidate.venue,
        authors: candidate.authors,
        citation_count: candidate.citation_count,
        ccf_rank: null,
        core_rank: null,
        confidence: 30,
      }
    }
  } catch (error) {
    console.error('Failed to parse selected candidate:', error)
    // 使用候选数据
    parsePreview.value = {
      title: candidate.title,
      year: candidate.year,
      venue: candidate.venue,
      authors: candidate.authors,
      citation_count: candidate.citation_count,
      ccf_rank: null,
      core_rank: null,
      confidence: 30,
    }
  } finally {
    parsing.value = false
  }
}

// 确认自动添加 - 使用预览数据直接创建（强制预览-确认-添加流程）
const confirmAutoAdd = async () => {
  if (!parsePreview.value) return
  
  adding.value = true
  try {
    // 直接使用预览数据创建论文，避免二次解析
    // v5.0.0 全息数据入库 - 传递所有解析结果字段
    const response = await createPaperFromPreview({
      title: parsePreview.value.title,
      year: parsePreview.value.year,
      venue: parsePreview.value.venue,
      ccf_rank: parsePreview.value.ccf_rank,
      core_rank: parsePreview.value.core_rank,
      abstract: parsePreview.value.abstract,
      doi: parsePreview.value.doi,
      citation_count: parsePreview.value.citation_count || 0,
      authors: parsePreview.value.authors || [],
      research_fields: parsePreview.value.research_fields || [],
      source_url: parsePreview.value.url,
      confidence: parsePreview.value.confidence,
      // v5.0.0 新增字段
      s2_paper_id: parsePreview.value.paper_id || null,
      publisher: parsePreview.value.publisher || null,
      keywords: parsePreview.value.keywords || [],
      data_source: parsePreview.value.source || null
    })
    if (response.code === 201) {
      closeAddModal()
      // 刷新论文列表和作者统计
      loadPapers()
      loadAuthorStats()
    } else {
      alert(response.message || '添加失败')
    }
  } catch (error) {
    console.error('Failed to add paper from preview:', error)
    alert('添加失败，请稍后重试')
  } finally {
    adding.value = false
  }
}

// 关闭添加弹窗
const closeAddModal = () => {
  // 取消正在进行的请求
  cancelCurrentRequest()
  
  showAddModal.value = false
  autoPaperTitle.value = ''
  parsePreview.value = null
  addMode.value = 'auto'
  newPaper.value = {
    title: '',
    year: new Date().getFullYear(),
    venue: '',
    ccf_rank: '',
    core_rank: ''
  }
}

// 编辑抽屉相关函数
const openEditDrawer = (paper) => {
  editForm.value = {
    id: paper.id,
    title: paper.title || '',
    year: paper.year || null,
    venue: paper.venue || '',
    ccf_rank: paper.ccf_rank || null,
    core_rank: paper.core_rank || null,
    abstract: paper.abstract || '',
    doi: paper.doi || '',
    override_venue_rank: false,
    authors: (paper.authors || []).map(a => ({
      id: a.id,
      name: a.name,
      is_first_author: a.is_first_author || false,
      is_corresponding_author: a.is_corresponding_author || false
    }))
  }
  showEditDrawer.value = true
}

const closeEditDrawer = () => {
  showEditDrawer.value = false
  editForm.value = {
    id: null,
    title: '',
    year: null,
    venue: '',
    ccf_rank: null,
    core_rank: null,
    abstract: '',
    doi: '',
    override_venue_rank: false,
    authors: []
  }
}

const toggleFirstAuthor = (index) => {
  // 如果要设置为第一作者，先取消其他人的第一作者标记
  if (!editForm.value.authors[index].is_first_author) {
    editForm.value.authors.forEach((a, i) => {
      if (i !== index) {
        a.is_first_author = false
      }
    })
  }
  editForm.value.authors[index].is_first_author = !editForm.value.authors[index].is_first_author
}

const saveEdit = async () => {
  if (!editForm.value.id) return
  
  editSaving.value = true
  try {
    // 构建请求数据
    const payload = {
      title: editForm.value.title || undefined,
      year: editForm.value.year || undefined,
      venue: editForm.value.venue || undefined,
      abstract: editForm.value.abstract || undefined,
      doi: editForm.value.doi || undefined,
      override_venue_rank: editForm.value.override
    }
    
    // 如果启用手动覆写，添加评级字段
    if (editForm.value.override) {
      payload.ccf_rank = editForm.value.ccf_rank || undefined
      payload.core_rank = editForm.value.core_rank || undefined
    }
    
    // 如果有作者角色变更，添加作者角色数据
    if (editForm.value.authors.length > 0) {
      payload.authors_roles = editForm.value.authors.map(a => ({
        author_id: a.id,
        is_first_author: a.is_first_author,
        is_corresponding_author: a.is_corresponding_author
      }))
    }
    
    // 移除 undefined 字段
    Object.keys(payload).forEach(key => {
      if (payload[key] === undefined) {
        delete payload[key]
      }
    })
    
    const response = await manualOverridePaper(editForm.value.id, payload)
    
    if (response.code === 200) {
      toast.success('论文信息已更新')
      closeEditDrawer()
      loadPapers()
    } else {
      toast.error(response.message || '更新失败')
    }
  } catch (error) {
    console.error('Failed to save edit:', error)
    toast.error('保存失败，请稍后重试')
  } finally {
    editSaving.value = false
  }
}

// 删除论文
const confirmDeletePaper = (id) => {
  paperToDelete.value = id
  showDeleteConfirm.value = true
  activeDropdown.value = null
}

const handleDeleteConfirm = async () => {
  if (!paperToDelete.value) return
  
  try {
    await deletePaperApi(paperToDelete.value)
    toast.success('论文已删除')
    loadPapers()
  } catch (error) {
    console.error('Failed to delete paper:', error)
    toast.error('删除失败，请稍后重试')
  } finally {
    paperToDelete.value = null
  }
}

// 添加作者到学者库
const handleAddAuthorToScholars = async (author, paper) => {
  // 如果是大佬作者，不弹出确认框（已有荣誉信息）
  const confirmMsg = author.is_big_shot
    ? `「${author.name}」已是知名学者，是否仍要添加到学者追踪库？`
    : `是否将「${author.name}」添加到我的学者追踪库？`
  
  if (!confirm(confirmMsg)) return
  
  try {
    const response = await createScholar({
      name: author.name,
      institution: author.institution || null,
      is_big_shot: author.is_big_shot || false,
      honors: author.honors?.join(', ') || null
    })
    
    if (response.code === 201 || response.code === 200) {
      alert(`✅ 成功添加「${author.name}」到学者库！`)
    } else if (response.message?.includes('已存在')) {
      alert(`⚠️ 「${author.name}」已在学者库中`)
    } else {
      alert(response.message || '添加失败，请稍后重试')
    }
  } catch (error) {
    console.error('Failed to add author to scholars:', error)
    // 检查是否是重复错误
    if (error.response?.data?.message?.includes('已存在')) {
      alert(`⚠️ 「${author.name}」已在学者库中`)
    } else {
      alert('添加失败，请稍后重试')
    }
  }
}

// 左键点击作者 - 跳转学者库
const handleAuthorLeftClick = (author) => {
  // 跳转到学者库页面，并自动过滤该学者
  router.push(`/scholars?name=${encodeURIComponent(author.name)}`)
}

// 右键点击作者 - 显示上下文菜单
const handleAuthorRightClick = (event, author, paper) => {
  contextMenuAuthor.value = author
  contextMenuPaper.value = paper
  contextMenuX.value = event.clientX
  contextMenuY.value = event.clientY
  showContextMenu.value = true
}

// 点击其他地方关闭菜单
const closeContextMenu = () => {
  showContextMenu.value = false
}

// 上下文菜单：添加到学者库
const handleContextAddToScholars = async () => {
  showContextMenu.value = false
  if (contextMenuAuthor.value) {
    await handleAddAuthorToScholars(contextMenuAuthor.value, contextMenuPaper.value)
  }
}

// 上下文菜单：搜索最新论文
const handleContextSearchPapers = async () => {
  showContextMenu.value = false
  if (!contextMenuAuthor.value) return
  
  scholarPapersAuthor.value = contextMenuAuthor.value.name
  scholarPapers.value = []
  loadingScholarPapers.value = true
  showScholarPapersModal.value = true
  
  try {
    // 调用后端 API 搜索学者论文
    const response = await fetch(`/api/sync/scholar/search?query=${encodeURIComponent(contextMenuAuthor.value.name)}&max_results=10`)
    const data = await response.json()
    
    if (data.code === 200 && data.data?.papers) {
      scholarPapers.value = data.data.papers
    } else {
      scholarPapers.value = []
    }
  } catch (error) {
    console.error('Failed to search scholar papers:', error)
    scholarPapers.value = []
  } finally {
    loadingScholarPapers.value = false
  }
}

// 上下文菜单：跳转学者库
const handleContextGoToScholars = () => {
  showContextMenu.value = false
  if (contextMenuAuthor.value) {
    router.push(`/scholars?name=${encodeURIComponent(contextMenuAuthor.value.name)}`)
  }
}

// 上下文菜单：学者洞察画像
const handleContextScholarInsights = async () => {
  showContextMenu.value = false
  if (!contextMenuAuthor.value) return
  
  insightsAuthor.value = contextMenuAuthor.value.name
  insightsData.value = null
  showInsightsModal.value = true
  loadingInsights.value = true
  
  try {
    const response = await getScholarInsights(contextMenuAuthor.value.name)
    if (response.code === 200 && response.data) {
      insightsData.value = response.data
    }
  } catch (error) {
    console.error('Failed to get scholar insights:', error)
    insightsData.value = {
      summary: '分析失败，请稍后重试',
      papers: [],
      research_fields: [],
      keywords: []
    }
  } finally {
    loadingInsights.value = false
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

// 获取CCF评级镂空标签样式
const getCCFOutlinedStyle = (rank) => {
  const styles = {
    'A': 'border-red-500 text-red-600 bg-red-50',
    'B': 'border-orange-500 text-orange-600 bg-orange-50',
    'C': 'border-yellow-500 text-yellow-600 bg-yellow-50'
  }
  return styles[rank] || 'border-gray-400 text-gray-600 bg-gray-50'
}

// 获取CORE评级镂空标签样式
const getCoreOutlinedStyle = (rank) => {
  const styles = {
    'A*': 'border-purple-500 text-purple-600 bg-purple-50',
    'A': 'border-blue-500 text-blue-600 bg-blue-50',
    'B': 'border-green-500 text-green-600 bg-green-50',
    'C': 'border-gray-400 text-gray-600 bg-gray-50'
  }
  return styles[rank] || 'border-gray-400 text-gray-600 bg-gray-50'
}

// 复制 BibTeX 到剪贴板
const copyBibTeX = async (paper) => {
  bibtexLoadingId.value = paper.id
  
  try {
    const response = await getPaperBibTeX(paper.id)
    
    if (response.code === 200 && response.data?.bibtex) {
      // 复制到剪贴板
      await navigator.clipboard.writeText(response.data.bibtex)
      toast.success('BibTeX 已复制到剪贴板')
    } else {
      toast.error('获取 BibTeX 失败')
    }
  } catch (error) {
    console.error('[BibTeX] 复制失败:', error)
    toast.error('复制失败，请稍后重试')
  } finally {
    bibtexLoadingId.value = null
  }
}

// AI 智能总结论文
const handleAISummarize = async (paper) => {
  aiLoadingId.value = paper.id
  aiError.value = null
  aiResult.value = null
  
  try {
    console.log('[AI总结] 开始分析论文:', paper.title)
    const response = await aiSummarizePaper(paper.id)
    
    if (response.code === 200 && response.data) {
      aiResult.value = {
        paperTitle: paper.title,
        keywords: response.data.keywords || [],
        oneLineSummary: response.data.one_line_summary || '',
        detailedAnalysis: response.data.detailed_analysis || ''
      }
      showAIModal.value = true
      console.log('[AI总结] 分析完成:', aiResult.value)
    } else {
      aiError.value = response.message || 'AI 分析失败'
    }
  } catch (error) {
    console.error('[AI总结] 请求失败:', error)
    // 提取错误信息
    let errorMessage = 'AI 服务暂时不可用，请稍后重试'
    if (error.response?.data?.detail) {
      errorMessage = error.response.data.detail
    } else if (error.message) {
      errorMessage = error.message
    }
    aiError.value = errorMessage
    showAIModal.value = true  // 显示错误弹窗
  } finally {
    aiLoadingId.value = null
  }
}

// 关闭 AI 结果弹窗
const closeAIModal = () => {
  showAIModal.value = false
  aiResult.value = null
  aiError.value = null
}

// ==================== PDF 上传相关函数 ====================

// 处理文件选择
const handleFileSelect = (event) => {
  const files = event.target.files
  if (files && files.length > 0) {
    uploadFiles(files)
  }
  // 重置 input 以允许重复选择相同文件
  event.target.value = ''
}

// 处理拖拽上传
const handleDrop = (event) => {
  isDragging.value = false
  const files = event.dataTransfer.files
  if (files && files.length > 0) {
    // 过滤出 PDF 文件
    const pdfFiles = Array.from(files).filter(file =>
      file.type === 'application/pdf' || file.name.toLowerCase().endsWith('.pdf')
    )
    if (pdfFiles.length > 0) {
      uploadFiles(pdfFiles)
    } else {
      alert('请上传 PDF 文件')
    }
  }
}

// 上传文件 - V7.1 升级：PDF 智能解析提取管线
const uploadFiles = async (files) => {
  // 重置所有状态
  uploading.value = true
  uploadProgress.value = 0
  uploadResults.value = []
  uploadErrors.value = []
  
  // 文件前置校验
  const validFiles = Array.from(files).filter(file => {
    const isPdf = file.type === 'application/pdf' || file.name.toLowerCase().endsWith('.pdf')
    const isValidSize = file.size <= 50 * 1024 * 1024 // 50MB
    if (!isPdf) {
      uploadErrors.value.push({
        filename: file.name,
        message: '不是 PDF 文件'
      })
    }
    if (!isValidSize) {
      uploadErrors.value.push({
        filename: file.name,
        message: '文件过大（最大 50MB）'
      })
    }
    return isPdf && isValidSize
  })
  
  if (validFiles.length === 0) {
    uploading.value = false
    uploadProgress.value = 0
    return
  }
  
  try {
    // V7.1: 使用预览 API，获取候选列表供用户确认
    const response = await previewPdfUpload(validFiles, (progress) => {
      uploadProgress.value = progress
    })
    
    if (response.code === 200 && response.data) {
      const results = response.data.results || []
      
      // 处理每个 PDF 的结果
      for (const result of results) {
        if (result.success && result.candidates && result.candidates.length > 0) {
          // 有候选论文，展示给用户选择
          candidates.value = result.candidates
          showCandidatesModal.value = true
          
          // 记录当前处理的 PDF 信息
          currentPdfResult.value = {
            filename: result.filename,
            extractedTitle: result.extracted_title,
            extractedDoi: result.extracted_doi,
            metadata: result.metadata
          }
          
          toast.info(`📄 ${result.filename}`, `提取到标题: ${result.extracted_title?.slice(0, 50)}...`)
        } else if (result.success && result.extracted_title) {
          // 提取成功但无候选，提示用户手动输入
          toast.warning(`📄 ${result.filename}`, '未找到匹配论文，请手动搜索添加')
          // 自动填入搜索框
          searchQuery.value = result.extracted_title
        } else {
          // 提取失败
          uploadErrors.value.push({
            filename: result.filename,
            message: result.error || 'PDF 解析失败'
          })
        }
      }
      
      // 刷新论文列表（如果有成功入库的）
      loadPapers()
      loadAuthorStats()
    } else {
      throw new Error(response.message || '上传失败')
    }
  } catch (error) {
    console.error('PDF upload failed:', error)
    
    // 重置进度条
    uploadProgress.value = 0
    
    // 提取错误信息
    let errorMessage = '网络错误，请稍后重试'
    if (error.response?.data?.detail) {
      errorMessage = error.response.data.detail
    } else if (error.message) {
      errorMessage = error.message
    }
    
    uploadErrors.value = [...uploadErrors.value, {
      filename: '上传错误',
      message: errorMessage
    }]
  } finally {
    uploading.value = false
    uploadProgress.value = 0
  }
}

// 键盘导航处理
const handleKeyboardNavigation = (e) => {
  // 如果正在输入框中，不处理快捷键
  if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') {
    return
  }
  
  switch (e.key) {
    case 'ArrowLeft':
      // 上一页
      if (page.value > 1) {
        e.preventDefault()
        prevPage()
      }
      break
    case 'ArrowRight':
      // 下一页
      if (papers.value.length === pageSize.value) {
        e.preventDefault()
        nextPage()
      }
      break
    case '/':
      // 聚焦搜索框
      e.preventDefault()
      document.querySelector('input[type="text"]')?.focus()
      break
    case 'Escape':
      // 关闭所有弹窗
      showContextMenu.value = false
      showScholarPapersModal.value = false
      showAddModal.value = false
      showAIModal.value = false
      activeDropdown.value = null
      break
  }
}

onMounted(() => {
  // V7.3: 检查 URL query 参数，支持从学者追踪跳转
  const searchParam = route.query.search
  if (searchParam && typeof searchParam === 'string') {
    searchQuery.value = searchParam.trim()
  }
  
  loadPapers()
  loadAuthorStats()
  
  // 初始化搜索历史
  searchHistory.value = getHistory()
  
  // 添加全局点击事件监听器，用于关闭下拉菜单和右键菜单
  document.addEventListener('click', (e) => {
    if (!e.target.closest('.dropdown-container')) {
      activeDropdown.value = null
    }
    // 关闭右键上下文菜单
    if (showContextMenu.value && !e.target.closest('.context-menu')) {
      showContextMenu.value = false
    }
  })
  
  // 键盘导航
  document.addEventListener('keydown', handleKeyboardNavigation)
})

onUnmounted(() => {
  document.removeEventListener('keydown', handleKeyboardNavigation)
})
</script>

<style scoped>
/* 搜索历史下拉动画 */
.dropdown-enter-active,
.dropdown-leave-active {
  transition: all 0.2s ease;
}

.dropdown-enter-from,
.dropdown-leave-to {
  opacity: 0;
  transform: translateY(-8px);
}

/* 移动端侧边栏动画 */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

.slide-enter-active,
.slide-leave-active {
  transition: transform 0.3s ease;
}

@media (min-width: 1024px) {
  .slide-enter-active,
  .slide-leave-active {
    transition: none;
  }
}

/* 抽屉动画 */
.drawer-enter-active,
.drawer-leave-active {
  transition: opacity 0.3s ease;
}

.drawer-enter-active .absolute.right-0,
.drawer-leave-active .absolute.right-0 {
  transition: transform 0.3s ease;
}

.drawer-enter-from,
.drawer-leave-to {
  opacity: 0;
}

.drawer-enter-from .absolute.right-0,
.drawer-leave-to .absolute.right-0 {
  transform: translateX(100%);
}
</style>