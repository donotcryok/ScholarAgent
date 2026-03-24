<template>
  <div class="skeleton-loader">
    <!-- 表格骨架 -->
    <div v-if="type === 'table'" class="space-y-3">
      <!-- 表头 -->
      <div class="flex gap-4 pb-3 border-b border-gray-200">
        <div v-for="i in columns" :key="i" class="skeleton-line h-4" :style="{ width: getColumnWidth(i) }"></div>
      </div>
      <!-- 行 -->
      <div v-for="row in rows" :key="row" class="flex gap-4 py-3">
        <div v-for="col in columns" :key="col" class="skeleton-line h-4" :style="{ width: getColumnWidth(col) }"></div>
      </div>
    </div>

    <!-- 卡片骨架 -->
    <div v-else-if="type === 'card'" class="skeleton-card">
      <div class="flex items-start gap-4">
        <div class="skeleton-avatar flex-shrink-0"></div>
        <div class="flex-1 space-y-3">
          <div class="skeleton-line h-5 w-3/4"></div>
          <div class="skeleton-line h-4 w-1/2"></div>
          <div class="skeleton-line h-4 w-2/3"></div>
        </div>
      </div>
    </div>

    <!-- 列表骨架 -->
    <div v-else-if="type === 'list'" class="space-y-4">
      <div v-for="i in rows" :key="i" class="flex items-center gap-4 p-4 bg-white rounded-lg shadow-sm">
        <div class="skeleton-avatar"></div>
        <div class="flex-1 space-y-2">
          <div class="skeleton-line h-4 w-3/4"></div>
          <div class="skeleton-line h-3 w-1/2"></div>
        </div>
        <div class="skeleton-line h-8 w-20 rounded-lg"></div>
      </div>
    </div>

    <!-- 统计卡片骨架 -->
    <div v-else-if="type === 'stats'" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
      <div v-for="i in 4" :key="i" class="bg-white rounded-lg shadow-sm p-6">
        <div class="flex items-center justify-between">
          <div class="space-y-3 flex-1">
            <div class="skeleton-line h-4 w-1/2"></div>
            <div class="skeleton-line h-8 w-3/4"></div>
          </div>
          <div class="skeleton-avatar w-12 h-12"></div>
        </div>
      </div>
    </div>

    <!-- 详情页骨架 -->
    <div v-else-if="type === 'detail'" class="space-y-6">
      <!-- 标题区 -->
      <div class="bg-white rounded-lg shadow-sm p-6">
        <div class="skeleton-line h-8 w-2/3 mb-4"></div>
        <div class="flex gap-4">
          <div class="skeleton-line h-4 w-24"></div>
          <div class="skeleton-line h-4 w-32"></div>
          <div class="skeleton-line h-4 w-20"></div>
        </div>
      </div>
      <!-- 内容区 -->
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div class="lg:col-span-2 bg-white rounded-lg shadow-sm p-6 space-y-4">
          <div class="skeleton-line h-6 w-1/3"></div>
          <div class="skeleton-line h-4"></div>
          <div class="skeleton-line h-4 w-5/6"></div>
          <div class="skeleton-line h-4 w-4/5"></div>
        </div>
        <div class="bg-white rounded-lg shadow-sm p-6 space-y-4">
          <div class="skeleton-line h-6 w-1/2"></div>
          <div v-for="i in 5" :key="i" class="flex items-center gap-3">
            <div class="skeleton-avatar w-8 h-8"></div>
            <div class="skeleton-line h-4 flex-1"></div>
          </div>
        </div>
      </div>
    </div>

    <!-- 文本骨架 -->
    <div v-else-if="type === 'text'" class="space-y-2">
      <div v-for="i in rows" :key="i" class="skeleton-line h-4" :style="{ width: `${100 - (i - 1) * 15}%` }"></div>
    </div>

    <!-- 论文卡片骨架 -->
    <div v-else-if="type === 'paper-card'" class="space-y-4">
      <div v-for="i in rows" :key="i" class="bg-white rounded-xl shadow-sm border border-gray-100 p-5">
        <!-- 标题区 -->
        <div class="flex justify-between items-start gap-4 mb-3">
          <div class="flex-1 space-y-2">
            <div class="skeleton-line h-6 w-4/5"></div>
            <div class="skeleton-line h-4 w-1/3"></div>
          </div>
          <div class="flex gap-2">
            <div class="skeleton-line h-8 w-20 rounded-lg"></div>
            <div class="skeleton-line h-8 w-20 rounded-lg"></div>
          </div>
        </div>
        <!-- 作者行 -->
        <div class="flex gap-2 mb-3">
          <div class="skeleton-line h-4 w-16"></div>
          <div class="skeleton-line h-4 w-20"></div>
          <div class="skeleton-line h-4 w-14"></div>
          <div class="skeleton-line h-4 w-18"></div>
        </div>
        <!-- 摘要 -->
        <div class="space-y-2 mb-4">
          <div class="skeleton-line h-3 w-full"></div>
          <div class="skeleton-line h-3 w-5/6"></div>
        </div>
        <!-- 底部标签 -->
        <div class="flex justify-between items-center pt-3 border-t border-gray-100">
          <div class="flex gap-2">
            <div class="skeleton-line h-6 w-16 rounded-full"></div>
            <div class="skeleton-line h-6 w-20 rounded-full"></div>
            <div class="skeleton-line h-6 w-14 rounded-full"></div>
          </div>
          <div class="skeleton-line h-6 w-24 rounded-full"></div>
        </div>
      </div>
    </div>

    <!-- 默认骨架 -->
    <div v-else class="space-y-3">
      <div class="skeleton-line h-4 w-3/4"></div>
      <div class="skeleton-line h-4 w-1/2"></div>
      <div class="skeleton-line h-4 w-5/6"></div>
    </div>
  </div>
</template>

<script setup>
const props = defineProps({
  type: {
    type: String,
    default: 'default',
    validator: (value) => ['default', 'table', 'card', 'list', 'stats', 'detail', 'text', 'paper-card'].includes(value)
  },
  rows: {
    type: Number,
    default: 5
  },
  columns: {
    type: Number,
    default: 5
  }
})

const getColumnWidth = (index) => {
  const widths = ['25%', '10%', '20%', '15%', '20%', '10%', '15%', '20%']
  return widths[(index - 1) % widths.length]
}
</script>

<style scoped>
.skeleton-line {
  @apply h-4 bg-gradient-to-r from-gray-200 via-gray-100 to-gray-200 rounded;
  background-size: 200% 100%;
  animation: shimmer 1.5s infinite;
}

@keyframes shimmer {
  0% {
    background-position: -200% 0;
  }
  100% {
    background-position: 200% 0;
  }
}

.skeleton-avatar {
  @apply bg-gradient-to-r from-gray-200 via-gray-100 to-gray-200 rounded-full;
  background-size: 200% 100%;
  animation: shimmer 1.5s infinite;
}
</style>