<template>
  <div class="empty-state">
    <!-- 图标 -->
    <div class="empty-state-icon">
      <slot name="icon">
        <svg v-if="type === 'papers'" class="w-full h-full" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
        </svg>
        <svg v-else-if="type === 'search'" class="w-full h-full" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path>
        </svg>
        <svg v-else-if="type === 'citations'" class="w-full h-full" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1"></path>
        </svg>
        <svg v-else-if="type === 'scholars'" class="w-full h-full" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z"></path>
        </svg>
        <svg v-else-if="type === 'error'" class="w-full h-full text-red-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"></path>
        </svg>
        <svg v-else-if="type === 'success'" class="w-full h-full text-green-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path>
        </svg>
        <svg v-else class="w-full h-full" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M20 13V6a2 2 0 00-2-2H6a2 2 0 00-2 2v7m16 0v5a2 2 0 01-2 2H6a2 2 0 01-2-2v-5m16 0h-2.586a1 1 0 00-.707.293l-2.414 2.414a1 1 0 01-.707.293h-3.172a1 1 0 01-.707-.293l-2.414-2.414A1 1 0 006.586 13H4"></path>
        </svg>
      </slot>
    </div>
    
    <!-- 标题 -->
    <h3 class="empty-state-title">
      <slot name="title">{{ defaultTitle }}</slot>
    </h3>
    
    <!-- 描述 -->
    <p class="empty-state-description">
      <slot name="description">{{ defaultDescription }}</slot>
    </p>
    
    <!-- 操作按钮 -->
    <div v-if="showAction" class="empty-state-action">
      <slot name="action">
        <button
          @click="$emit('action')"
          class="btn-primary"
        >
          <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4"></path>
          </svg>
          {{ actionText }}
        </button>
      </slot>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  type: {
    type: String,
    default: 'default',
    validator: (value) => ['default', 'papers', 'search', 'citations', 'scholars', 'error', 'success'].includes(value)
  },
  title: {
    type: String,
    default: ''
  },
  description: {
    type: String,
    default: ''
  },
  showAction: {
    type: Boolean,
    default: false
  },
  actionText: {
    type: String,
    default: '添加'
  }
})

defineEmits(['action'])

const defaultTitle = computed(() => {
  if (props.title) return props.title
  const titles = {
    papers: '暂无论文',
    search: '未找到匹配结果',
    citations: '暂无引用数据',
    scholars: '暂无学者信息',
    error: '出错了',
    success: '操作成功',
    default: '暂无数据'
  }
  return titles[props.type] || titles.default
})

const defaultDescription = computed(() => {
  if (props.description) return props.description
  const descriptions = {
    papers: '您的论文库是空的，点击下方按钮添加第一篇论文吧',
    search: '尝试使用其他关键词进行搜索',
    citations: '该论文暂无引用记录，稍后同步数据',
    scholars: '暂无学者信息，添加论文后系统会自动识别',
    error: '抱歉，发生了一些错误，请稍后重试',
    success: '操作已成功完成',
    default: '这里还没有任何内容'
  }
  return descriptions[props.type] || descriptions.default
})
</script>