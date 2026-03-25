# Release v3.0.0 - Scholar Agent

## 🎉 版本概览

**Scholar Agent v3.0.0** 是科研文献及学者关系管理系统的重要里程碑版本！本版本实现了学者-论文实体关联、跨表作者名搜索、作者识别三层漏斗策略等核心功能，大幅提升了系统的智能化水平和数据关联能力。

---

## ✨ 核心特性

### 🔗 V7.3 学者-论文实体关联

打通「学者追踪」与「本地论文库」的数据孤岛，实现动态实体关联：

```
Scholars 表 (追踪学者)
    ↓ func.lower() 忽略大小写匹配
Authors 表 (论文作者)
    ↓ PaperAuthorLink 关联
Papers 表 (本地论文库)
```

**功能亮点**：
- 学者卡片动态显示 `paper_count`（基于 Authors 表实时计算）
- 「查看论文 →」按钮跳转到论文页并自动填充搜索条件
- URL query 参数联动：`/papers?search=学者姓名`

### 🔍 V7.4 跨表作者名搜索

论文库搜索框支持作者名模糊匹配：

```python
# 搜索条件扩展
or_(
    Paper.title.ilike(search_pattern),
    Paper.venue.ilike(search_pattern),
    Author.name.ilike(search_pattern)  # 新增：作者名搜索
)
```

**技术实现**：
- `outerjoin` 关联 `PaperAuthorLink` + `Author` 表
- `distinct()` 去重防止 JOIN 产生重复记录
- `ilike` 模糊匹配，兼容 DBLP ID 后缀（如 "Xiaobo Sharon Hu 0001"）

### 👤 V7.2 作者识别三层漏斗策略

```
┌─────────────────────────────────────────┐
│  第一层：第一作者绝对物理锁定            │
│  - index == 0 (硬编码规则)              │
│  - 无需任何推断，100% 准确              │
└─────────────────┬───────────────────────┘
                  ↓ 未找到
┌─────────────────────────────────────────┐
│  第二层：PDF 首页通讯作者提取            │
│  - extract_corresponding_author()       │
│  - 从 PDF 第一页文本中识别               │
│  - 查找星号、Corresponding 字样          │
└─────────────────┬───────────────────────┘
                  ↓ 未找到
┌─────────────────────────────────────────┐
│  第三层：CS 领域降级潜规则               │
│  - 最后一位作者 (index == len - 1)       │
│  - CS 领域最后一位通常是 PI              │
└─────────────────────────────────────────┘
```

### 📄 V7.1 PDF 智能解析提取管线

PDF 上传后不再直接入库，而是走以下流程：

```
用户上传 PDF
    ↓
POST /api/papers/upload-preview
    ↓
PDFParserService 提取标题/DOI
    ↓
PaperParserService.search_with_candidates() 搜索候选
    ↓
返回候选列表给前端
    ↓
用户手动选择确认
    ↓
复用 DBLP + S2 + LLM 深度解析管线
    ↓
入库
```

### 🧹 DBLP ID 清洗

自动去除 DBLP 作者名的 4 位数字后缀：
- 输入：`Xiaotian Dai 0001`
- 输出：`Xiaotian Dai`

---

## 📊 功能模块

| 模块 | 功能描述 |
|------|----------|
| **仪表盘** | 论文统计、引用统计、最近活动、评级分布 |
| **论文库** | 论文列表、跨表搜索、PDF 上传、元数据解析 |
| **引用网络** | 可视化引用关系图、节点交互、层级展开 |
| **学者追踪** | 学者管理、动态 paper_count、论文联动 |
| **AI 研讨室** | 论文总结、流式对话、知识问答 |

---

## 🛠️ 技术栈

### 后端
- **框架**: FastAPI + Uvicorn
- **数据库**: SQLite + SQLAlchemy ORM
- **AI 引擎**: GLM-4 Plus (智谱 AI)
- **外部 API**: DBLP、Semantic Scholar、SerpApi

### 前端
- **框架**: Vue 3 Composition API
- **样式**: TailwindCSS
- **构建**: Vite

---

## 📁 项目结构

```
scholar-agent/
├── backend/
│   ├── app/
│   │   ├── routers/          # API 路由
│   │   ├── services/         # 业务逻辑
│   │   ├── scraper/          # 爬虫模块
│   │   ├── models/           # 数据模型
│   │   └── utils/            # 工具函数
│   └── data/                 # SQLite 数据库
├── frontend/
│   └── src/
│       ├── views/            # 页面组件
│       ├── components/       # 通用组件
│       ├── composables/      # 组合式函数
│       └── api/              # API 封装
├── docs/
│   └── memory_bank.md        # 项目记忆库
└── launcher/
    └── launcher.py           # 启动器
```

---

## 🚀 使用指南

### 开发模式启动

```bash
# 后端
cd backend && python -m uvicorn app.main:app --reload --host 0.0.0.0

# 前端（新终端）
cd frontend && npm run dev
```

### 生产模式启动

```bash
# 使用启动脚本
chmod +x start.sh
./start.sh
```

---

## 📝 更新日志

### v3.0.0 (2026-03-25)

#### 新增
- 🔗 学者-论文实体关联（动态 paper_count + 路由联动）
- 🔍 跨表作者名搜索（outerjoin + ilike + distinct）
- 👤 作者识别三层漏斗策略
- 📄 PDF 智能解析提取管线
- 🧹 DBLP ID 清洗功能
- 📦 新增 DBLP scraper 模块

#### 优化
- PDF 首页通讯作者提取（extract_corresponding_author）
- 第一作者绝对物理锁定（index == 0）
- CS 领域降级潜规则（最后一位作为 PI）
- Memory Bank 更新：§12 作者识别策略, §13 实体关联

#### 修复
- 引用同步降级断层修复
- 硬编码 API Key 清理
- CCF 全称字典扩容

---

## 🐛 已知问题

- 大量论文数据时引用网络渲染可能较慢
- 部分特殊字符的 PDF 解析可能失败

---

## 🔮 后续规划

- [ ] 论文全文搜索（FTS）
- [ ] 学者主页自动发现
- [ ] 引用关系图谱导出
- [ ] 移动端适配优化

---

> **Release Date**: 2026-03-25
> 
> **GitHub**: https://github.com/donotcryok/ScholarAgent