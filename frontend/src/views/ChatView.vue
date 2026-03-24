<template>
  <div class="flex flex-col h-full bg-gray-50">
    <!-- 顶部标题栏 -->
    <div class="bg-white border-b border-gray-200 px-6 py-4">
      <div class="flex items-center justify-between">
        <div class="flex items-center">
          <button
            @click="goBack"
            class="mr-4 text-gray-400 hover:text-indigo-600 transition-colors group"
          >
            <svg class="w-5 h-5 transform group-hover:-translate-x-1 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7"></path>
            </svg>
          </button>
          <div>
            <h1 class="text-lg font-semibold text-gray-900">🤖 AI 研讨室</h1>
            <p v-if="paper" class="text-sm text-gray-500">{{ paper.title }}</p>
          </div>
        </div>
        <button
          v-if="messages.length > 0"
          @click="handleClearHistory"
          class="text-sm text-gray-500 hover:text-red-600 flex items-center"
        >
          <svg class="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path>
          </svg>
          清空对话
        </button>
      </div>
    </div>

    <!-- 加载中 -->
    <div v-if="loading" class="flex-1 flex items-center justify-center">
      <svg class="animate-spin h-8 w-8 text-indigo-600" fill="none" viewBox="0 0 24 24">
        <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
        <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
      </svg>
    </div>

    <!-- 论文不存在 -->
    <div v-else-if="!paper" class="flex-1 flex items-center justify-center">
      <div class="text-center">
        <svg class="w-16 h-16 mx-auto text-gray-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9.172 16.172a4 4 0 015.656 0M9 10h.01M15 10h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>
        </svg>
        <p class="mt-4 text-gray-500">论文不存在</p>
        <router-link to="/papers" class="mt-2 text-indigo-600 hover:text-indigo-700">
          返回论文列表
        </router-link>
      </div>
    </div>

    <!-- 对话区域 -->
    <template v-else>
      <!-- 消息列表 -->
      <div ref="messagesContainer" class="flex-1 overflow-y-auto p-6 space-y-4">
        <!-- 欢迎消息 -->
        <div v-if="messages.length === 0" class="text-center py-12">
          <div class="w-16 h-16 mx-auto bg-indigo-100 rounded-full flex items-center justify-center mb-4">
            <svg class="w-8 h-8 text-indigo-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z"></path>
            </svg>
          </div>
          <h3 class="text-lg font-medium text-gray-900 mb-2">开始与 AI 讨论这篇论文</h3>
          <p class="text-gray-500 mb-4">{{ paper.title }}</p>
          <div class="flex flex-wrap justify-center gap-2">
            <button
              v-for="suggestion in suggestions"
              :key="suggestion"
              @click="sendMessage(suggestion)"
              class="px-4 py-2 bg-white border border-gray-200 rounded-full text-sm text-gray-700 hover:bg-gray-50 hover:border-indigo-300 transition-colors"
            >
              {{ suggestion }}
            </button>
          </div>
        </div>

        <!-- 消息列表 -->
        <div
          v-for="(msg, index) in messages"
          :key="index"
          :class="[
            'flex',
            msg.role === 'user' ? 'justify-end' : 'justify-start'
          ]"
        >
          <div
            :class="[
              'max-w-[80%] rounded-lg px-4 py-3',
              msg.role === 'user'
                ? 'bg-indigo-600 text-white'
                : 'bg-white border border-gray-200 text-gray-900'
            ]"
          >
            <!-- AI 消息头像 -->
            <div v-if="msg.role === 'assistant'" class="flex items-center mb-2">
              <div class="w-6 h-6 bg-indigo-100 rounded-full flex items-center justify-center mr-2">
                <span class="text-xs">🤖</span>
              </div>
              <span class="text-xs text-gray-500 font-medium">AI 助手</span>
            </div>
            
            <!-- 消息内容 -->
            <div class="text-sm whitespace-pre-wrap break-words">{{ msg.content }}</div>
            
            <!-- 时间戳 -->
            <div
              :class="[
                'text-xs mt-2',
                msg.role === 'user' ? 'text-indigo-200' : 'text-gray-400'
              ]"
            >
              {{ formatTime(msg.created_at) }}
            </div>
          </div>
        </div>

        <!-- AI 正在输入（流式） -->
        <div v-if="sending" class="flex justify-start">
          <div class="bg-white border border-gray-200 rounded-lg px-4 py-3 max-w-[80%]">
            <div class="flex items-center mb-2">
              <div class="w-6 h-6 bg-indigo-100 rounded-full flex items-center justify-center mr-2">
                <span class="text-xs">🤖</span>
              </div>
              <span class="text-xs text-gray-500 font-medium">AI 助手</span>
              <!-- 🛑 取消按钮 -->
              <button
                @click="cancelGeneration"
                class="ml-3 px-2 py-1 text-xs bg-red-100 text-red-600 rounded hover:bg-red-200 transition-colors flex items-center"
              >
                <svg class="w-3 h-3 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 10a1 1 0 011-1h4a1 1 0 011 1v4a1 1 0 01-1 1h-4a1 1 0 01-1-1v-4z"></path>
                </svg>
                停止生成
              </button>
            </div>
            <!-- 流式内容（打字机效果） -->
            <div v-if="streamingContent" class="text-sm whitespace-pre-wrap break-words">
              {{ streamingContent }}<span class="animate-pulse">▌</span>
            </div>
            <!-- 等待开始 -->
            <div v-else class="flex space-x-1">
              <div class="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style="animation-delay: 0ms"></div>
              <div class="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style="animation-delay: 150ms"></div>
              <div class="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style="animation-delay: 300ms"></div>
            </div>
          </div>
        </div>
      </div>

      <!-- 输入区域 -->
      <div class="bg-white border-t border-gray-200 p-4">
        <div class="flex items-end space-x-3">
          <div class="flex-1">
            <textarea
              v-model="inputMessage"
              @keydown.enter.exact.prevent="sendMessage()"
              placeholder="输入你的问题..."
              rows="1"
              class="w-full border border-gray-300 rounded-lg px-4 py-3 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent resize-none"
              :disabled="sending"
            ></textarea>
          </div>
          <button
            @click="sendMessage()"
            :disabled="!inputMessage.trim() || sending"
            class="px-4 py-3 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            <svg v-if="sending" class="animate-spin h-5 w-5" fill="none" viewBox="0 0 24 24">
              <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
              <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
            <svg v-else class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8"></path>
            </svg>
          </button>
        </div>
        <p class="mt-2 text-xs text-gray-400 text-center">
          按 Enter 发送，Shift + Enter 换行 | 支持流式输出，可随时停止
        </p>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getPaper, aiChatStream, getChatHistory, clearChatHistory } from '../api'

const route = useRoute()
const router = useRouter()
const loading = ref(true)
const paper = ref(null)
const messages = ref([])
const inputMessage = ref('')
const sending = ref(false)
const messagesContainer = ref(null)
const streamingContent = ref('')

// 🛑 AbortController 用于取消请求
let abortController = null

// 建议问题
const suggestions = [
  '这篇论文的核心创新点是什么？',
  '解释一下论文中的关键技术',
  '这篇论文有什么局限性？',
  '相关领域还有哪些重要工作？'
]

// 返回论文列表
const goBack = () => {
  router.push('/papers')
}

// 加载论文信息
const loadPaper = async () => {
  try {
    const paperId = route.params.id
    const response = await getPaper(paperId)
    if (response.code === 200 && response.data) {
      paper.value = response.data
    }
  } catch (error) {
    console.error('Failed to load paper:', error)
  }
}

// 加载对话历史
const loadChatHistory = async () => {
  try {
    const paperId = route.params.id
    const response = await getChatHistory(paperId)
    if (response.code === 200 && response.data?.history) {
      messages.value = response.data.history.map(msg => ({
        role: msg.role,
        content: msg.content,
        created_at: msg.created_at
      }))
    }
  } catch (error) {
    console.error('Failed to load chat history:', error)
  }
}

// 发送消息（流式版本）
const sendMessage = async (message = null) => {
  const text = message || inputMessage.value.trim()
  if (!text || sending.value) return

  // 添加用户消息
  const userMessage = {
    role: 'user',
    content: text,
    created_at: new Date().toISOString()
  }
  messages.value.push(userMessage)
  inputMessage.value = ''
  
  // 滚动到底部
  await nextTick()
  scrollToBottom()

  // 发送请求
  sending.value = true
  streamingContent.value = ''
  
  // 🛑 创建 AbortController
  abortController = new AbortController()
  
  try {
    // 构建历史消息（不包含当前消息）
    const history = messages.value.slice(0, -1).map(msg => ({
      role: msg.role,
      content: msg.content
    }))

    // 🌊 使用流式 API
    const cancel = aiChatStream(
      route.params.id,
      text,
      {
        onChunk: (content) => {
          // 打字机效果：追加内容
          streamingContent.value += content
          // 滚动到底部
          nextTick(() => scrollToBottom())
        },
        onDone: (fullContent) => {
          // 流式完成，添加到消息列表
          messages.value.push({
            role: 'assistant',
            content: fullContent,
            created_at: new Date().toISOString()
          })
          streamingContent.value = ''
          sending.value = false
          nextTick(() => scrollToBottom())
        },
        onError: (error) => {
          console.error('Chat stream error:', error)
          messages.value.push({
            role: 'assistant',
            content: `抱歉，发生了错误：${error}`,
            created_at: new Date().toISOString()
          })
          streamingContent.value = ''
          sending.value = false
        }
      },
      abortController.signal
    )
    
    // 保存取消函数
    abortController.cancel = cancel
    
  } catch (error) {
    console.error('Chat error:', error)
    messages.value.push({
      role: 'assistant',
      content: `抱歉，发生了错误：${error.response?.data?.detail || error.message}`,
      created_at: new Date().toISOString()
    })
    sending.value = false
    streamingContent.value = ''
  }
}

// 🛑 取消生成
const cancelGeneration = () => {
  if (abortController) {
    abortController.abort()
    abortController = null
    
    // 如果有部分内容，保存它
    if (streamingContent.value.trim()) {
      messages.value.push({
        role: 'assistant',
        content: streamingContent.value + '\n\n[已取消]',
        created_at: new Date().toISOString()
      })
    }
    
    streamingContent.value = ''
    sending.value = false
    
    // 显示提示
    console.log('✅ 已安全取消生成')
  }
}

// 清空对话历史
const handleClearHistory = async () => {
  if (!confirm('确定要清空所有对话记录吗？')) return
  
  try {
    await clearChatHistory(route.params.id)
    messages.value = []
  } catch (error) {
    console.error('Failed to clear history:', error)
  }
}

// 滚动到底部
const scrollToBottom = () => {
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
  }
}

// 格式化时间
const formatTime = (dateStr) => {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
}

// 组件卸载时清理
onUnmounted(() => {
  if (abortController) {
    abortController.abort()
  }
})

onMounted(async () => {
  await loadPaper()
  await loadChatHistory()
  loading.value = false
})
</script>