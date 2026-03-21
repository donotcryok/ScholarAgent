# Release v1.0.0 - Scholar Agent

## 🎉 版本概览

**Scholar Agent v1.0.0** 是科研文献及学者关系管理系统的首个正式发布版本！经过多轮开发、调试和打包测试，我们终于完成了基础架构搭建与可执行程序交付。

本版本实现了核心的论文管理、引用网络可视化、仪表盘统计等功能，并提供开箱即用的可执行程序，无需配置开发环境即可运行。

---

## ✨ 核心特性

### 🏗️ 系统架构
- **前后端分离架构**：后端采用 FastAPI + SQLite，前端采用 Vue 3 + TailwindCSS
- **本地数据管理**：SQLite 轻量级数据库，无需额外安装数据库服务
- **多线程进程内启动**：FastAPI 服务在主进程后台线程中运行，无需独立启动后端服务

### 📊 功能模块
| 模块 | 功能描述 |
|------|----------|
| **仪表盘** | 论文统计、引用统计、最近活动一览 |
| **论文库** | 论文列表展示、搜索、筛选、详情查看 |
| **引用网络** | 可视化引用关系图、节点交互、层级展开 |

### 🖥️ 用户界面
- 现代化响应式设计，支持多种屏幕尺寸
- 加载动画启动器，提升用户体验
- 深色/浅色主题支持（规划中）

### 📦 打包与部署
- **Linux x64** 可执行程序打包
- 一键启动脚本 `start.sh`
- PyInstaller 单文件打包，无需 Python 环境即可运行

---

## 🚀 使用指南

### 下载与安装

1. **下载发布包**
   - 前往 [Releases 页面](https://github.com/donotcryok/Scholar-Agent/releases)
   - 下载 `ScholarAgent-linux-x64.zip`

2. **解压文件**
   ```bash
   unzip ScholarAgent-linux-x64.zip -d ScholarAgent
   cd ScholarAgent
   ```

3. **运行程序**
   ```bash
   # 方式一：使用启动脚本（推荐）
   chmod +x start.sh
   ./start.sh
   
   # 方式二：直接运行可执行文件
   chmod +x ScholarAgent
   ./ScholarAgent
   ```

### 首次运行

程序启动后会自动：
1. 在后台启动 FastAPI 服务（默认端口 8000）
2. 启动前端静态文件服务（默认端口 5173）
3. 自动打开浏览器访问系统界面

### 停止程序

在终端按 `Ctrl + C` 即可停止所有服务。

---

## 📋 系统要求

| 项目 | 要求 |
|------|------|
| 操作系统 | Linux x64 (Ubuntu 20.04+ / CentOS 8+ / Debian 11+) |
| 内存 | 最低 512MB，推荐 1GB+ |
| 磁盘 | 最低 100MB 可用空间 |
| 浏览器 | Chrome 90+ / Firefox 88+ / Edge 90+ |

---

## 🐛 已知问题

- 首次启动可能需要等待 3-5 秒后端初始化
- 大量论文数据时引用网络渲染可能较慢

---

## 📝 更新日志

### v1.0.0 (2026-03-21)

#### 新增
- 论文管理基础功能（增删改查）
- 引用网络可视化
- 仪表盘统计面板
- 一键启动脚本
- PyInstaller 打包配置

#### 修复
- PyInstaller 打包时后端模块丢失问题
- launcher.py 启动器 AttributeError 崩溃
- start.sh 启动脚本环境兼容性
- 主进程退出导致 daemon 线程终止

---

## 📞 反馈与支持

如遇问题或有功能建议，请在 [Issues](https://github.com/donotcryok/Scholar-Agent/issues) 页面提交。

---

**感谢使用 Scholar Agent！** 🎓