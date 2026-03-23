<template>
  <div class="min-h-screen bg-gray-50 p-6">
    <div class="max-w-4xl mx-auto">
      <!-- 页面标题 -->
      <div class="mb-8">
        <h1 class="text-3xl font-bold text-gray-900">⚙️ 系统设置</h1>
        <p class="mt-2 text-gray-600">配置 API 密钥和系统参数，修改后立即生效</p>
      </div>

      <!-- API 状态卡片 -->
      <div class="bg-white rounded-xl shadow-sm border border-gray-200 p-6 mb-6">
        <h2 class="text-lg font-semibold text-gray-900 mb-4">📊 API 状态检查</h2>
        <div v-if="apiStatus" class="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div v-for="(info, key) in apiStatus.status" :key="key"
               class="p-4 rounded-lg border"
               :class="info.configured ? 'bg-green-50 border-green-200' : 'bg-yellow-50 border-yellow-200'">
            <div class="flex items-center justify-between">
              <span class="font-medium text-gray-900">{{ info.name }}</span>
              <span v-if="info.configured" class="text-green-600 text-sm">✅ 已配置</span>
              <span v-else class="text-yellow-600 text-sm">⚠️ 未配置</span>
            </div>
            <p class="text-sm text-gray-500 mt-1">{{ info.description }}</p>
            <span v-if="info.required" class="text-xs text-red-500 mt-1 inline-block">* 必填</span>
          </div>
        </div>
      </div>

      <!-- API 密钥配置 -->
      <div class="bg-white rounded-xl shadow-sm border border-gray-200 p-6 mb-6">
        <h2 class="text-lg font-semibold text-gray-900 mb-4">🔑 API 密钥配置</h2>
        
        <div class="space-y-6">
          <!-- SerpApi -->
          <div class="border-b pb-6">
            <label class="block text-sm font-medium text-gray-700 mb-2">
              SerpApi Key
              <span class="text-gray-400 font-normal">(Google Scholar 爬虫)</span>
            </label>
            <div class="flex gap-3">
              <div class="relative flex-1">
                <input 
                  :type="showKeys.serpapi ? 'text' : 'password'"
                  v-model="settings.SERPAPI_KEY"
                  class="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                  placeholder="输入 SerpApi Key (可选)"
                />
                <button @click="showKeys.serpapi = !showKeys.serpapi"
                        class="absolute right-2 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600">
                  {{ showKeys.serpapi ? '🙈' : '👁️' }}
                </button>
              </div>
              <button @click="saveSetting('SERPAPI_KEY', settings.SERPAPI_KEY)"
                      class="px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 transition">
                保存
              </button>
            </div>
            <p class="text-xs text-gray-500 mt-2">
              获取地址: <a href="https://serpapi.com/" target="_blank" class="text-indigo-600 hover:underline">https://serpapi.com/</a>
            </p>
          </div>

          <!-- GLM API -->
          <div class="border-b pb-6">
            <label class="block text-sm font-medium text-gray-700 mb-2">
              GLM-5 API Key
              <span class="text-red-500">*</span>
              <span class="text-gray-400 font-normal">(AI 智能分析功能)</span>
            </label>
            <div class="flex gap-3">
              <div class="relative flex-1">
                <input 
                  :type="showKeys.glm ? 'text' : 'password'"
                  v-model="settings.GLM_API_KEY"
                  class="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                  placeholder="输入 GLM-5 API Key (必填)"
                />
                <button @click="showKeys.glm = !showKeys.glm"
                        class="absolute right-2 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600">
                  {{ showKeys.glm ? '🙈' : '👁️' }}
                </button>
              </div>
              <button @click="saveSetting('GLM_API_KEY', settings.GLM_API_KEY)"
                      class="px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 transition">
                保存
              </button>
            </div>
          </div>

          <!-- GLM Base URL -->
          <div class="border-b pb-6">
            <label class="block text-sm font-medium text-gray-700 mb-2">
              GLM-5 API Base URL
              <span class="text-gray-400 font-normal">(API 端点地址)</span>
            </label>
            <div class="flex gap-3">
              <input 
                type="text"
                v-model="settings.GLM_BASE_URL"
                class="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                placeholder="https://aihub.arcsysu.cn/v1"
              />
              <button @click="saveSetting('GLM_BASE_URL', settings.GLM_BASE_URL)"
                      class="px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 transition">
                保存
              </button>
            </div>
          </div>

          <!-- GLM Model -->
          <div class="border-b pb-6">
            <label class="block text-sm font-medium text-gray-700 mb-2">
              GLM-5 模型名称
            </label>
            <div class="flex gap-3">
              <input 
                type="text"
                v-model="settings.GLM_MODEL"
                class="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                placeholder="glm-5"
              />
              <button @click="saveSetting('GLM_MODEL', settings.GLM_MODEL)"
                      class="px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 transition">
                保存
              </button>
            </div>
          </div>

          <!-- Semantic Scholar -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">
              Semantic Scholar API Key
              <span class="text-gray-400 font-normal">(可选，免费 API 无需配置)</span>
            </label>
            <div class="flex gap-3">
              <div class="relative flex-1">
                <input 
                  :type="showKeys.semantic ? 'text' : 'password'"
                  v-model="settings.SEMANTIC_SCHOLAR_KEY"
                  class="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                  placeholder="输入 Semantic Scholar Key (可选)"
                />
                <button @click="showKeys.semantic = !showKeys.semantic"
                        class="absolute right-2 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600">
                  {{ showKeys.semantic ? '🙈' : '👁️' }}
                </button>
              </div>
              <button @click="saveSetting('SEMANTIC_SCHOLAR_KEY', settings.SEMANTIC_SCHOLAR_KEY)"
                      class="px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 transition">
                保存
              </button>
            </div>
            <p class="text-xs text-gray-500 mt-2">
              获取地址: <a href="https://www.semanticscholar.org/product/api" target="_blank" class="text-indigo-600 hover:underline">Semantic Scholar API</a>
            </p>
          </div>
        </div>
      </div>

      <!-- 批量保存 -->
      <div class="bg-white rounded-xl shadow-sm border border-gray-200 p-6 mb-6">
        <div class="flex items-center justify-between">
          <div>
            <h2 class="text-lg font-semibold text-gray-900">💾 批量保存</h2>
            <p class="text-sm text-gray-500">一次性保存所有修改的设置</p>
          </div>
          <button @click="saveAllSettings"
                  :disabled="saving"
                  class="px-6 py-3 bg-gradient-to-r from-indigo-600 to-purple-600 text-white rounded-lg hover:from-indigo-700 hover:to-purple-700 transition disabled:opacity-50">
            {{ saving ? '保存中...' : '保存所有设置' }}
          </button>
        </div>
      </div>

      <!-- 数据管理 -->
      <div class="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
        <h2 class="text-lg font-semibold text-gray-900 mb-4">🧹 数据管理</h2>
        <div class="space-y-4">
          <div class="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
            <div>
              <h3 class="font-medium text-gray-900">清理测试数据</h3>
              <p class="text-sm text-gray-500">删除自动化测试产生的垃圾数据</p>
            </div>
            <button @click="cleanTestData"
                    :disabled="cleaning"
                    class="px-4 py-2 bg-orange-500 text-white rounded-lg hover:bg-orange-600 transition disabled:opacity-50">
              {{ cleaning ? '清理中...' : '清理数据' }}
            </button>
          </div>
          
          <div class="flex items-center justify-between p-4 bg-red-50 rounded-lg">
            <div>
              <h3 class="font-medium text-gray-900">重置数据库</h3>
              <p class="text-sm text-red-600">⚠️ 此操作将删除所有数据，不可恢复！</p>
            </div>
            <button @click="confirmReset"
                    class="px-4 py-2 bg-red-500 text-white rounded-lg hover:bg-red-600 transition">
              重置数据库
            </button>
          </div>
        </div>
      </div>

      <!-- Toast 提示 -->
      <div v-if="toast.show"
           class="fixed bottom-6 right-6 px-6 py-3 rounded-lg shadow-lg transition-all"
           :class="toast.type === 'success' ? 'bg-green-500 text-white' : 'bg-red-500 text-white'">
        {{ toast.message }}
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import {
  getSettings,
  updateSetting,
  batchUpdateSettings,
  checkApiStatus,
  cleanGarbageData,
  resetDatabase
} from '../api'

// 设置数据
const settings = reactive({
  SERPAPI_KEY: '',
  GLM_API_KEY: '',
  GLM_BASE_URL: 'https://aihub.arcsysu.cn/v1',
  GLM_MODEL: 'glm-5',
  SEMANTIC_SCHOLAR_KEY: ''
})

// 显示密钥
const showKeys = reactive({
  serpapi: false,
  glm: false,
  semantic: false
})

// API 状态
const apiStatus = ref(null)

// 加载状态
const saving = ref(false)
const cleaning = ref(false)

// Toast 提示
const toast = reactive({
  show: false,
  message: '',
  type: 'success'
})

// 显示提示
function showToast(message, type = 'success') {
  toast.message = message
  toast.type = type
  toast.show = true
  setTimeout(() => {
    toast.show = false
  }, 3000)
}

// 加载设置
async function loadSettings() {
  try {
    const response = await getSettings()
    if (response.code === 200) {
      response.data.settings.forEach(item => {
        if (settings.hasOwnProperty(item.key)) {
          settings[item.key] = item.value || ''
        }
      })
    }
  } catch (error) {
    console.error('加载设置失败:', error)
  }
}

// 加载 API 状态
async function loadApiStatus() {
  try {
    const response = await checkApiStatus()
    if (response.code === 200) {
      apiStatus.value = response.data
    }
  } catch (error) {
    console.error('加载 API 状态失败:', error)
  }
}

// 保存单个设置
async function saveSetting(key, value) {
  try {
    const response = await updateSetting(key, value)
    if (response.code === 200) {
      showToast(`${key} 保存成功`)
      loadApiStatus()
    } else {
      showToast(response.message || '保存失败', 'error')
    }
  } catch (error) {
    showToast('保存失败: ' + error.message, 'error')
  }
}

// 批量保存设置
async function saveAllSettings() {
  saving.value = true
  try {
    const response = await batchUpdateSettings({ settings: { ...settings } })
    if (response.code === 200) {
      showToast('所有设置保存成功')
      loadApiStatus()
    } else {
      showToast(response.message || '保存失败', 'error')
    }
  } catch (error) {
    showToast('保存失败: ' + error.message, 'error')
  } finally {
    saving.value = false
  }
}

// 清理测试数据
async function cleanTestData() {
  if (!confirm('确定要清理测试数据吗？此操作不可恢复。')) {
    return
  }
  
  cleaning.value = true
  try {
    const response = await cleanGarbageData()
    if (response.code === 200) {
      showToast(`清理完成，删除了 ${response.data.deleted_count || 0} 条数据`)
    } else {
      showToast(response.message || '清理失败', 'error')
    }
  } catch (error) {
    showToast('清理失败: ' + error.message, 'error')
  } finally {
    cleaning.value = false
  }
}

// 确认重置
async function confirmReset() {
  if (confirm('⚠️ 确定要重置数据库吗？所有数据将被删除，此操作不可恢复！')) {
    if (confirm('再次确认：您真的要删除所有数据吗？')) {
      try {
        const response = await resetDatabase()
        if (response.code === 200) {
          showToast('数据库已重置，所有数据已删除')
        } else {
          showToast(response.message || '重置失败', 'error')
        }
      } catch (error) {
        showToast('重置失败: ' + error.message, 'error')
      }
    }
  }
}

onMounted(() => {
  loadSettings()
  loadApiStatus()
})
</script>