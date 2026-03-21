/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{vue,js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // CCF评级颜色
        'ccf-a': '#ef4444',  // 红色
        'ccf-b': '#f97316',  // 橙色
        'ccf-c': '#eab308',  // 黄色
        // CORE评级颜色
        'core-a-star': '#8b5cf6',  // 紫色
        'core-a': '#3b82f6',       // 蓝色
        'core-b': '#22c55e',       // 绿色
        'core-c': '#6b7280',       // 灰色
      }
    },
  },
  plugins: [],
}