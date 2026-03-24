<template>
  <Teleport to="body">
    <Transition name="fade">
      <div
        v-if="isVisible"
        class="fixed inset-0 z-50 flex items-start justify-center pt-[15vh] bg-black/50 backdrop-blur-sm"
        @click.self="close"
      >
        <div
          class="w-full max-w-xl bg-white rounded-xl shadow-2xl overflow-hidden"
          @click.stop
        >
          <!-- 搜索输入框 -->
          <div class="flex items-center border-b border-gray-200 px-4">
            <svg class="w-5 h-5 text-gray-400 mr-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
            <input
              ref="searchInput"
              v-model="searchQuery"
              type="text"
              placeholder="搜索论文标题..."
              class="flex-1 py-4 text-lg outline-none bg-transparent"
              @keydown.esc="close"
              @keydown.enter="selectFirst"
              @keydown.up.prevent="moveUp"
              @keydown.down.prevent="moveDown"
            />
            <kbd class="px-2 py-1 text-xs text-gray-400 bg-gray-100 rounded">ESC</kbd>
          </div>

          <!-- 搜索结果 -->
          <div class="max-h-[60vh] overflow-y-auto">
            <!-- 加载中 -->
            <div v-if="loading" class="py-8 text-center text-gray-500">
              <svg class="animate-spin w-6 h-6 mx-auto mb-2" fill="none" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
              </svg>
              搜索中...
            </div>

            <!-- 无结果 -->
            <div v-else-if="searchQuery && !loading && results.length === 0" class="py-8 text-center text-gray-500">
              未找到匹配的论文
            </div>

            <!-- 结果列表 -->
            <div v-else-if="results.length > 0">
              <div
                v-for="(paper, index) in results"
                :key="paper.id"
                :class="[
                  'flex items-center px-4 py-3 cursor-pointer transition-colors',
                  selectedIndex === index ? 'bg-blue-50' : 'hover:bg-gray-50'
                ]"
                @click="selectPaper(paper)"
                @mouseenter="selectedIndex = index"
              >
                <!-- 论文信息 -->
                <div class="flex-1 min-w-0">
                  <div class="font-medium text-gray-900 truncate">{{ paper.title }}</div>
                  <div class="flex items-center gap-2 mt-1 text-sm text-gray-500">
                    <span v-if="paper.year">{{ paper.year }}</span>
                    <span v-if="paper.venue" class="truncate max-w-[200px]">{{ paper.venue }}</span>
                    <span v-if="paper.ccf_rank" :class="getRankClass(paper.ccf_rank)">
                      CCF {{ paper.ccf_rank }}
                    </span>
                  </div>
                </div>
                <!-- 快捷操作提示 -->
                <div class="flex items-center gap-2 ml-4 text-xs text-gray-400">
                  <span>回车打开</span>
                </div>
              </div>
            </div>

            <!-- 初始提示 -->
            <div v-else class="py-8 text-center text-gray-500">
              <svg class="w-12 h-12 mx-auto mb-3 text-gray-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              输入关键词搜索论文库
            </div>
          </div>

          <!-- 底部快捷键提示 -->
          <div class="flex items-center justify-between px-4 py-2 text-xs text-gray-400 bg-gray-50 border-t">
            <div class="flex items-center gap-4">
              <span><kbd class="px-1.5 py-0.5 bg-white rounded border">↑↓</kbd> 导航</span>
              <span><kbd class="px-1.5 py-0.5 bg-white rounded border">Enter</kbd> 打开</span>
              <span><kbd class="px-1.5 py-0.5 bg-white rounded border">Esc</kbd> 关闭</span>
            </div>
            <span>{{ results.length }} 篇论文</span>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, watch, onMounted, onUnmounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { searchPapers } from '@/api'

const props = defineProps({
  visible: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['close'])

const router = useRouter()
const isVisible = ref(props.visible)
const searchInput = ref(null)
const searchQuery = ref('')
const results = ref([])
const loading = ref(false)
const selectedIndex = ref(0)
let searchTimeout = null

// 监听 visible 属性变化
watch(() => props.visible, (val) => {
  isVisible.value = val
  if (val) {
    nextTick(() => {
      searchInput.value?.focus()
    })
  } else {
    searchQuery.value = ''
    results.value = []
    selectedIndex.value = 0
  }
})

// 防抖搜索
watch(searchQuery, (query) => {
  clearTimeout(searchTimeout)
  if (!query.trim()) {
    results.value = []
    loading.value = false
    return
  }
  
  loading.value = true
  searchTimeout = setTimeout(async () => {
    try {
      const response = await searchPapers(query, 10)
      if (response.data?.code === 200) {
        results.value = response.data.data?.papers || []
        selectedIndex.value = 0
      }
    } catch (error) {
      console.error('搜索失败:', error)
      results.value = []
    } finally {
      loading.value = false
    }
  }, 200)
})

// 键盘导航
function moveUp() {
  if (selectedIndex.value > 0) {
    selectedIndex.value--
  }
}

function moveDown() {
  if (selectedIndex.value < results.value.length - 1) {
    selectedIndex.value++
  }
}

function selectFirst() {
  if (results.value.length > 0) {
    selectPaper(results.value[selectedIndex.value])
  }
}

function selectPaper(paper) {
  close()
  // 跳转到 AI 研讨室
  router.push({ name: 'chat', params: { id: paper.id } })
}

function close() {
  isVisible.value = false
  emit('close')
}

// 获取评级样式
function getRankClass(rank) {
  const classes = {
    'A': 'px-1.5 py-0.5 text-xs font-medium rounded bg-red-100 text-red-700',
    'B': 'px-1.5 py-0.5 text-xs font-medium rounded bg-blue-100 text-blue-700',
    'C': 'px-1.5 py-0.5 text-xs font-medium rounded bg-green-100 text-green-700'
  }
  return classes[rank] || ''
}

// 全局快捷键监听
function handleGlobalKeydown(e) {
  // Ctrl+K 或 Cmd+K
  if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
    e.preventDefault()
    isVisible.value = !isVisible.value
    if (isVisible.value) {
      nextTick(() => {
        searchInput.value?.focus()
      })
    } else {
      emit('close')
    }
  }
}

onMounted(() => {
  document.addEventListener('keydown', handleGlobalKeydown)
})

onUnmounted(() => {
  document.removeEventListener('keydown', handleGlobalKeydown)
})
</script>

<style scoped>
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.15s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

.fade-enter-active .bg-white,
.fade-leave-active .bg-white {
  transition: transform 0.15s ease, opacity 0.15s ease;
}

.fade-enter-from .bg-white {
  transform: scale(0.95) translateY(-10px);
  opacity: 0;
}

.fade-leave-to .bg-white {
  transform: scale(0.95) translateY(-10px);
  opacity: 0;
}
</style>