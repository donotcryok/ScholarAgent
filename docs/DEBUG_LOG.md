# Bug修复日志

## 修复日期
2026-03-21

---

## 第二轮修复：PyInstaller打包模块丢失问题

### 问题3: PyInstaller打包时丢失后端模块

**错误现象:**
```
ERROR: Hidden import 'app.models.models' not found
ERROR: Hidden import 'app.routers.papers' not found
ERROR: Hidden import 'app.scraper.homepage' not found
```
运行 `./ScholarAgent` 时应用卡住死锁，后端服务无法启动。

**原因分析:**
1. `standalone.spec` 中 `pathex=[]` 为空，PyInstaller无法找到 `backend` 目录下的 `app` 模块
2. `launcher.py` 将后端进程的 stderr 重定向到 `/dev/null`，导致错误被静默，无法调试

**修复方案:**

#### 1. 修改 `launcher/standalone.spec`

添加 `pathex` 搜索路径：
```python
a = Analysis(
    ['launcher.py'],
    pathex=[
        str(project_root),  # 项目根目录
        backend_path,       # backend目录 - 关键！让PyInstaller能找到app模块
        backend_app,        # backend/app目录
    ],
    ...
)
```

扩展 `hiddenimports` 列表，添加更多必要的模块：
```python
hiddenimports=[
    # ... 原有模块 ...
    # App modules - 关键！必须显式声明
    'app',
    'app.config',
    'app.database',
    'app.main',
    'app.models',
    'app.models.models',
    'app.schemas',
    'app.schemas.schemas',
    'app.routers',
    'app.routers.papers',
    'app.routers.citations',
    'app.routers.dashboard',
    'app.routers.sync',
    'app.scraper',
    'app.scraper.base',
    'app.scraper.google_scholar',
    'app.scraper.homepage',
]
```

#### 2. 修改 `launcher/launcher.py`

添加日志系统，捕获并显示后端启动错误：

```python
# 日志文件路径
LOG_DIR = Path(tempfile.gettempdir()) / "scholar-agent"
LOG_FILE = LOG_DIR / "launcher.log"

def log_message(message: str, level: str = "INFO"):
    """写入日志"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_line = f"[{timestamp}] [{level}] {message}\n"
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(log_line)
```

修改后端启动逻辑，将stderr重定向到日志文件：
```python
# 创建日志文件用于捕获stderr
backend_log = LOG_DIR / "backend.log"

# 启动uvicorn - 关键修改：捕获stderr以便调试
with open(backend_log, "w", encoding="utf-8") as log_f:
    process = subprocess.Popen(
        cmd,
        cwd=str(backend_path),
        stdout=log_f,
        stderr=subprocess.STDOUT,  # 合并stderr到stdout
        env=env
    )
```

添加进程状态检查，检测后端是否异常退出：
```python
# 检查进程是否已退出
if backend_process.poll() is not None:
    # 后端进程已退出，读取错误日志
    error_log = read_backend_log()
    log_message(f"后端进程异常退出，返回码: {backend_process.returncode}", "ERROR")
    window.update_status(f"❌ 后端启动失败，请查看日志")
    return
```

**日志文件位置:**
- Linux/Mac: `/tmp/scholar-agent/launcher.log` 和 `/tmp/scholar-agent/backend.log`
- Windows: `%TEMP%\scholar-agent\launcher.log`

---

## 第一轮修复：启动脚本和状态变量问题

### 问题1: launcher.py 启动器 AttributeError 崩溃

**错误现象:**
```
Traceback (most recent call last):
  File "launcher.py", line 398, in <module>
  File "launcher.py", line 286, in main
  File "launcher.py", line 230, in __init__
  File "launcher.py", line 247, in animate_loading
AttributeError: 'LoadingWindow' object has no attribute 'running'
```

**原因分析:**
`LoadingWindow` 类的 `__init__` 方法中，`self.running = True` 在第242行才被定义，但 `animate_loading()` 方法在第230行就被调用了。当 `animate_loading()` 尝试访问 `self.running` 时，该属性尚未存在，导致 `AttributeError`。

**修复方案:**
将所有状态变量的初始化移动到 `__init__` 方法的最前面，确保在任何方法调用之前完成初始化：

```python
def __init__(self):
    # ========== 关键修复：在最前面初始化所有状态变量 ==========
    self.running = True
    self.animation_frame = 0
    self.animation_labels = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
    
    # ... 后续UI初始化代码 ...
    
    # ========== 在所有初始化完成后启动动画 ==========
    self.animate_loading()
```

**额外改进:**
- 在 `animate_loading()` 方法中添加 `try-except` 捕获 `tk.TclError`，防止窗口关闭后的异常
- 在 `update_status()` 方法中也添加异常处理

---

### 问题2: start.sh 启动脚本缺失环境且命令不兼容

**错误现象:**
```bash
./start.sh: line 8: venv/bin/activate: No such file or directory
./start.sh: line 9: python: command not found
./start.sh: line 18: python: command not found
```

**原因分析:**
1. 脚本直接尝试 `source venv/bin/activate`，但没有检查虚拟环境是否存在
2. Ubuntu 22.04 默认 Python 命令是 `python3` 而非 `python`
3. 脚本缺乏错误阻断机制，命令失败后仍输出"启动成功"

**修复方案:**
完全重写 `start.sh`，包含以下改进：

1. **添加 `set -e`** - 任何命令失败时立即退出
2. **替换命令** - 所有 `python` 改为 `python3`，`pip` 改为 `pip3`
3. **环境检查与创建** - 检查 venv 是否存在，不存在则自动创建
4. **依赖安装检查** - 检查依赖是否已安装，未安装则执行安装
5. **数据库初始化检查** - 检查数据库是否存在，不存在则初始化
6. **前端构建检查** - 检查前端是否已构建，未构建则执行构建
7. **端口占用检查** - 启动前检查端口是否被占用
8. **后端就绪检查** - 等待后端服务真正就绪后才继续
9. **彩色输出** - 添加彩色日志输出，便于区分信息类型
10. **信号捕获** - 捕获 Ctrl+C 信号，优雅停止服务

**关键代码片段:**
```bash
set -e  # 任何命令失败时立即退出

# 检查Python3
check_python() {
    if ! command -v python3 &> /dev/null; then
        print_error "未找到 python3，请先安装 Python 3.9+"
        exit 1
    fi
}

# 检查并创建虚拟环境
setup_venv() {
    if [ ! -d "backend/venv" ]; then
        python3 -m venv venv || exit 1
    fi
}

# 等待后端启动
for i in {1..30}; do
    if curl -s http://localhost:8000/health &> /dev/null; then
        break
    fi
    if [ $i -eq 30 ]; then
        print_error "后端启动超时"
        exit 1
    fi
    sleep 1
done
```

---

### 问题3: build.sh 打包脚本同样的问题

**修复方案:**
同步修复 `build.sh`，应用与 `start.sh` 相同的改进：
- 添加 `set -e`
- 使用 `python3` 和 `pip3`
- 添加环境检查和自动创建
- 添加彩色输出
- 添加错误处理

---

## 修改的文件列表

| 文件 | 修改类型 | 说明 |
|------|----------|------|
| `launcher/launcher.py` | Bug修复 | 修复状态变量初始化顺序问题 |
| `start.sh` | 完全重写 | 添加完整的环境检查和错误处理 |
| `build.sh` | 完全重写 | 添加完整的环境检查和错误处理 |

---

## 测试建议

1. **测试 launcher.py:**
   ```bash
   cd launcher
   source ../backend/venv/bin/activate
   pyinstaller --clean standalone.spec
   ./dist/ScholarAgent
   ```

2. **测试 start.sh:**
   ```bash
   # 在全新环境下测试
   rm -rf backend/venv backend/data/scholar.db frontend/dist
   ./start.sh
   ```

3. **测试 build.sh:**
   ```bash
   rm -rf release
   ./build.sh
   ```

---

## 第三轮修复：进程内启动FastAPI（关键修复）

### 问题4: 打包后的exe无法通过subprocess启动uvicorn

**错误现象:**
```
[INFO] 启动命令: /root/proj/scholar-agent/launcher/dist/ScholarAgent -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```
后端服务无法启动，进程卡住或立即退出。

**原因分析:**
1. PyInstaller打包后的exe不是Python解释器，无法作为`python -m uvicorn`使用
2. 使用subprocess启动`./ScholarAgent -m uvicorn`会失败，因为exe不识别`-m`参数
3. 必须在进程内直接运行FastAPI应用

**修复方案:**

#### 修改 `launcher/launcher.py` - 进程内启动uvicorn

新增函数 `run_backend_in_thread()`，在后台线程中直接运行FastAPI：

```python
def run_backend_in_thread(base_path: Path):
    """在后台线程中运行后端服务"""
    backend_path = base_path / "backend"
    
    # 添加backend路径到sys.path
    if str(backend_path) not in sys.path:
        sys.path.insert(0, str(backend_path))
    
    try:
        import uvicorn
        from app.main import app
        
        log_message("成功导入app.main，正在启动uvicorn...")
        
        # 在当前进程中运行uvicorn
        config = uvicorn.Config(
            app,
            host="0.0.0.0",
            port=BACKEND_PORT,
            log_level="info"
        )
        server = uvicorn.Server(config)
        server.run()
        
    except ImportError as e:
        log_message(f"导入模块失败: {e}", "ERROR")
    except Exception as e:
        log_message(f"启动后端失败: {e}", "ERROR")
```

修改主函数中的后端启动逻辑：

```python
# 启动后端（在后台线程中）
backend_thread = threading.Thread(
    target=run_backend_in_thread,
    args=(base_path,),
    daemon=True
)
backend_thread.start()
```

### 问题5: 主进程退出导致daemon线程终止

**错误现象:**
启动完成后，后端服务立即停止，因为主进程退出了。

**原因分析:**
1. 后端线程是daemon线程
2. 主进程退出时，所有daemon线程会被强制终止
3. 原代码在启动完成后直接退出main()函数

**修复方案:**

在main()函数末尾添加主进程保持运行的逻辑：

```python
# 保持主进程运行，直到用户手动停止
if HAS_TK:
    # GUI模式：主进程需要保持运行以维持daemon线程
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        log_message("收到停止信号，正在退出...")
else:
    # 无GUI模式：已经在循环中等待
    pass

# 清理进程
if frontend_process:
    frontend_process.terminate()

log_message("启动器退出")
```

---

## 测试结果

### 打包测试成功

```bash
cd launcher
. ../backend/venv/bin/activate
pyinstaller --clean standalone.spec
./dist/ScholarAgent
```

### 日志输出确认

```
[2026-03-21 13:29:41] [INFO] Scholar Agent 启动器开始运行
[2026-03-21 13:29:41] [INFO] 基础路径: /tmp/_MEIAlD6gP
[2026-03-21 13:29:41] [INFO] 状态: 正在启动后端服务...
[2026-03-21 13:29:41] [INFO] 在进程内启动后端服务...
[2026-03-21 13:29:42] [INFO] 成功导入app.main，正在启动uvicorn...
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
[2026-03-21 13:29:43] [INFO] 状态: 正在启动前端服务...
[2026-03-21 13:29:44] [INFO] 状态: ✅ 启动完成！
```

### API测试成功

```bash
curl http://localhost:8000/health
{"status":"healthy"}

curl http://localhost:8000/api/dashboard/stats
{"total_papers":0,"total_citations":0,...}
```

---

## 修改的文件列表（更新）

| 文件 | 修改类型 | 说明 |
|------|----------|------|
| `launcher/launcher.py` | Bug修复 | 修复状态变量初始化顺序问题 |
| `launcher/launcher.py` | 架构修改 | 改为进程内启动uvicorn（关键修复） |
| `launcher/launcher.py` | Bug修复 | 添加主进程保持运行逻辑 |
| `launcher/standalone.spec` | 配置修改 | 添加pathex和hiddenimports |
| `start.sh` | 完全重写 | 添加完整的环境检查和错误处理 |
| `build.sh` | 完全重写 | 添加完整的环境检查和错误处理 |

---

## 注意事项

1. 在 Ubuntu/Debian 系统中，默认 Python 命令是 `python3`
2. 虚拟环境需要在使用前检查是否存在
3. 所有脚本都应该使用 `set -e` 或显式错误处理
4. 状态变量必须在方法调用前完成初始化
5. **PyInstaller打包的exe不能作为Python解释器使用subprocess**
6. **daemon线程需要主进程保持运行才能持续工作**

---

## 修复日期: 2026-03-21 (北京时间) - Phase 2 联调 Bug 修复

### 问题1: 422 Unprocessable Entity 错误

**现象**: 用户在前端"引用详情页"点击"同步数据"按钮时，前端弹出"同步失败"，后端报错 `POST /api/sync/scholar HTTP/1.1" 422 Unprocessable Entity`

**根本原因**: 前后端数据契约不一致
- 后端 `ScholarSyncRequest` 模型要求 `paper_title` 字段（必填）
- 前端 `syncFromScholar()` 函数没有传递任何参数，直接调用 `api.post('/sync/scholar')`

**修复方案**:

1. **修改前端 API 封装** (`frontend/src/api/index.js`):
```javascript
// 修复前
export const syncFromScholar = () => {
  return api.post('/sync/scholar')
}

// 修复后
export const syncFromScholar = (paperTitle, maxResults = 10) => {
  return api.post('/sync/scholar', {
    paper_title: paperTitle,
    max_results: maxResults
  })
}
```

2. **修改前端视图组件** (`frontend/src/views/CitationsView.vue`):
- 添加右上角紫色"同步数据"按钮
- 实现同步功能，从当前论文数据中提取标题传递给 API
- 添加友好的错误处理和状态提示

### 问题2: 测试数据污染开发数据库

**现象**: 用户的"论文库"列表中出现了自动化测试留下的垃圾数据（XSS 注入测试文本、超长字符等）

**根本原因**: 自动化测试直接操作了开发数据库 `backend/data/scholar.db`

**修复方案**:

1. **创建数据清理脚本** (`backend/scripts/clean_dev_db.py`):
- 支持扫描并删除垃圾数据（XSS、SQL注入、超长字符串等）
- 支持完全重置数据库
- 支持预览模式（dry-run）

2. **修改测试配置** (`qa_automation/tests/conftest.py`):
```python
# 设置测试环境变量 - 使用独立的测试数据库
test_db_path = PROJECT_ROOT / "qa_automation" / "test.db"
env["DATABASE_URL"] = f"sqlite:///{test_db_path}"
```

3. **修改数据库模块** (`backend/app/database.py`):
- 支持通过环境变量 `DATABASE_URL` 指定数据库路径
- 测试时使用独立数据库，开发时使用默认数据库

### 修改的文件列表

| 文件 | 修改类型 | 说明 |
|------|----------|------|
| `frontend/src/api/index.js` | Bug修复 | 修复 `syncFromScholar` 函数，添加 `paperTitle` 参数 |
| `frontend/src/views/CitationsView.vue` | 功能添加 | 添加"同步数据"按钮和同步功能 |
| `backend/scripts/clean_dev_db.py` | 新增 | 数据库清理脚本 |
| `backend/app/database.py` | 功能增强 | 支持环境变量指定数据库路径 |
| `qa_automation/tests/conftest.py` | Bug修复 | 使用独立的测试数据库 |

### 测试验证

```bash
# 1. 清理垃圾数据
cd backend
python scripts/clean_dev_db.py

# 2. 运行自动化测试（使用独立数据库）
cd qa_automation
./run_tests.sh

# 3. 验证开发数据库未被污染
ls -la backend/data/scholar.db
ls -la qa_automation/test.db  # 测试数据库
```

---

## 修复日期: 2026-03-21 (北京时间) - 深度联调 Debug：查杀"幽灵异常"

### 问题现象

用户在前端点击"同步数据"按钮时，遇到"幽灵异常"：
1. 前端同时弹出两个提示：底层是绿色的 `同步成功！获取到 0 条引用数据`，表层是黑色的 `同步失败，请稍后重试` 错误模态框
2. 后端终端（FastAPI）和前端终端（Vite）**完全没有**打印任何 4xx 或 5xx 的错误日志

### Root Cause 分析

**根本原因：后端"过度容错"吞掉了第三方 API 错误**

1. **后端问题** (`backend/app/scraper/google_scholar.py`):
   - `get_citations_by_paper_title` 方法（第141-149行）捕获所有异常并返回空数组 `[]`
   - `search_papers` 方法（第402-404行）同样捕获异常返回空数组
   - 这导致后端返回 `code=200` 和空数据，前端误以为成功

2. **前端问题**:
   - `HomeView.vue` 第262行调用 `syncFromScholar()` 未传递 `paperTitle` 参数
   - `App.vue` 第80行同样未传递参数
   - 这导致 422 错误，但被后端 try-except 吞掉

### 修复方案

#### 1. 后端：让错误诚实地透传

**修改 `backend/app/scraper/google_scholar.py`**:

```python
# 修复前：吞掉异常，返回空数组
async def get_citations_by_paper_title(self, title: str, max_results: int = 10):
    try:
        # ... API 调用 ...
    except SerpApiError as e:
        logger.error(f"SerpApi error for '{title}': {e}")
        return []  # ❌ 问题：吞掉错误
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return []  # ❌ 问题：吞掉错误

# 修复后：让异常透传
async def get_citations_by_paper_title(self, title: str, max_results: int = 10):
    if not self.api_key:
        error_msg = "SerpApi key not configured. Please set SERPAPI_KEY in .env file."
        logger.error(error_msg)
        raise SerpApiError(error_msg)  # ✅ 抛出异常
    
    # API 调用 - 不再捕获异常
    data = await self._call_serpapi(params)
    # ...
```

#### 2. 前端：正确传递参数并处理错误

**修改 `frontend/src/views/HomeView.vue`**:

```javascript
// 修复前：未传递 paperTitle
const syncData = async () => {
  const result = await syncFromScholar()  // ❌ 缺少参数
}

// 修复后：提示用户输入论文标题
const syncData = async () => {
  const paperTitle = prompt('请输入要同步的论文标题：')
  if (!paperTitle || !paperTitle.trim()) {
    alert('请输入有效的论文标题')
    return
  }
  const result = await syncFromScholar(paperTitle.trim())  // ✅ 传递参数
}
```

### 修改的文件列表

| 文件 | 修改类型 | 说明 |
|------|----------|------|
| `backend/app/scraper/google_scholar.py` | Bug修复 | 移除异常捕获，让错误透传 |
| `frontend/src/views/HomeView.vue` | Bug修复 | 添加论文标题输入，正确传递参数 |
| `frontend/src/App.vue` | Bug修复 | 同上 |

### ⚠️ API 状态警告

如果修复后仍然出现错误，可能是以下原因：

1. **SerpApi 额度耗尽**：错误信息会显示 `"Account limits reached"`
2. **SerpApi Key 无效**：错误信息会显示 `"Invalid API key"`
3. **GLM-5 API 问题**：错误信息会显示具体的 GLM API 错误

**解决方法**：检查 `backend/.env` 文件中的 `SERPAPI_KEY` 和 `GLM_API_KEY` 配置。

---

## 问题5: 环境变量未注入导致 API Key 无法读取

### 问题现象

用户已在 `backend/.env` 中填入真实 API Key，但程序运行时提示 "No API key configured"。

### Root Cause 分析

1. **终端环境隔离**：VSCode 终端可能未继承 `.env` 文件的环境变量
2. **Pydantic Settings 加载顺序**：`config.py` 在 `main.py` 导入前就已读取环境变量，此时 `.env` 尚未加载

### 解决方案

#### 1. 强制加载 dotenv（在 main.py 最顶部）

```python
# backend/app/main.py
# 🔧 强制加载 .env 环境变量（必须在所有其他引用之前）
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
# ... 其他导入
```

#### 2. 日志审计（在爬虫 __init__ 中）

```python
# backend/app/scraper/google_scholar.py
def __init__(self, timeout: int = 30, api_key: Optional[str] = None):
    # ...
    # 🔧 日志审计：显示 API Key 状态（前4位+后4位，中间打码）
    if self.api_key and len(self.api_key) > 8:
        masked_key = f"{self.api_key[:4]}****{self.api_key[-4:]}"
        logger.info(f"✅ GoogleScholarScraper initialized (SerpApi mode, key={masked_key})")
    else:
        logger.error("❌ GoogleScholarScraper initialized WITHOUT API KEY - will raise error on use")
```

#### 3. 诚实型异常处理（sync.py）

```python
# backend/app/routers/sync.py
# 🔧 诚实型错误处理：如果没有获取到数据，必须告诉用户原因
if not citations:
    # 情况1：两个 API 都未配置
    if not settings.SEMANTIC_SCHOLAR_API_KEY and not settings.SERPAPI_KEY:
        raise HTTPException(
            status_code=500,
            detail="❌ 未配置 API Key。请在 .env 文件中设置 SEMANTIC_SCHOLAR_API_KEY 或 SERPAPI_KEY。"
        )
    # 情况2：配置了但调用失败
    if last_error:
        raise HTTPException(
            status_code=500,
            detail=f"❌ {last_error}"
        )
```

### 修改的文件列表

| 文件 | 修改类型 | 说明 |
|------|----------|------|
| `backend/app/main.py` | 环境修复 | 添加 `dotenv.load_dotenv()` 强制加载 |
| `backend/app/scraper/google_scholar.py` | 日志审计 | 显示 API Key 状态（打码） |
| `backend/app/scraper/homepage.py` | 日志审计 | 显示 GLM API Key 状态 |
| `backend/app/scraper/semantic_scholar.py` | 日志审计 | 显示 Semantic Scholar Key 状态 |
| `backend/app/routers/sync.py` | 异常处理 | 诚实型错误透传，不再静默失败 |

### 验证方法

启动后端后，观察终端日志：

```
✅ SemanticScholarScraper initialized (key=your****here)
✅ HomepageCrawler initialized (GLM-5 mode, model=glm-5, key=sk-N****8Kyg)
```

如果看到 `❌ ... WITHOUT API KEY`，说明 `.env` 文件未正确加载或 Key 未配置。

---

## 问题6: "同步数据不落地" - 严重的虚假成功 Bug

### 问题现象

用户在前端触发"同步数据"后：
1. UI 弹窗显示"同步成功！获取到 10 条引用数据"
2. SerpApi 额度已正常扣除（说明 API 调用成功）
3. **但界面下方的引用明细和统计卡片依然显示为 0**
4. 数据库中没有任何新记录

### Root Cause Analysis (RCA)

**核心问题：`sync_from_scholar` 函数完全没有数据库写入逻辑！**

```python
# 修复前的代码（严重 Bug）
@router.post("/scholar")
async def sync_from_scholar(request, db: Session = Depends(get_db)):
    # 从 API 获取数据
    citations = await scraper.get_citations_by_paper_title(...)
    
    # ❌ 直接返回，完全没有 db.add() 和 db.commit()
    return ApiResponse(
        code=200,
        message="success",
        data={"citations": citations}  # 数据只存在于内存中！
    )
```

**数据流断裂点**：
1. API 返回数据 → 存入 `citations` 变量 ✅
2. `citations` 变量 → 返回给前端 ✅
3. `citations` 变量 → 写入数据库 ❌ **缺失！**
4. 前端 `loadCitations()` → 从数据库读取 → 空结果 ❌

### 修复方案

#### 1. 后端：完整的数据持久化逻辑

```python
# backend/app/routers/sync.py

# 导入数据库模型
from app.models.models import Paper, Citation, Author, CitationAuthor

@router.post("/scholar")
async def sync_from_scholar(request, db: Session = Depends(get_db)):
    # 第一步：查找对应的论文记录
    paper = db.query(Paper).filter(Paper.title == request.paper_title).first()
    if not paper:
        raise HTTPException(status_code=404, detail="未找到论文")
    
    # 第二步：从 API 获取数据
    citations = await scraper.get_citations_by_paper_title(...)
    
    # 第三步：数据持久化（关键！）
    saved_count = 0
    try:
        for citation_data in citations:
            # 检查是否已存在
            existing = db.query(Citation).filter(
                Citation.original_paper_id == paper.id,
                Citation.citing_paper_title == citation_data['citing_paper_title']
            ).first()
            if existing:
                continue
            
            # 创建 Citation 记录
            new_citation = Citation(
                original_paper_id=paper.id,
                citing_paper_title=citation_data['citing_paper_title'],
                citing_paper_venue=citation_data.get('citing_paper_venue', ''),
                citing_year=citation_data.get('citing_year')
            )
            db.add(new_citation)
            db.flush()  # 获取 ID
            
            # 处理作者...
            saved_count += 1
        
        # 更新论文引用数
        paper.citation_count = (paper.citation_count or 0) + saved_count
        
        # 提交事务
        db.commit()
        logger.info(f"[同步] ✅ 数据库提交成功！保存了 {saved_count} 条新引用")
        
    except Exception as e:
        db.rollback()
        logger.error(f"[同步] ❌ 数据库写入失败: {e}")
        raise HTTPException(status_code=500, detail=f"数据库写入失败: {str(e)}")
    
    # 第四步：返回结果（包含实际保存数量）
    return ApiResponse(
        code=200,
        message=f"同步成功！保存了 {saved_count} 条新引用",
        data={
            "paper_id": paper.id,
            "citations_count": len(citations),
            "db_saved": saved_count  # 关键：实际保存数量
        }
    )
```

#### 2. 前端：显示真实的保存结果

```javascript
// frontend/src/views/CitationsView.vue

if (response.code === 200) {
    const dbSaved = response.data?.db_saved ?? 0
    
    if (dbSaved > 0) {
        syncResult.value = {
            success: true,
            message: `✅ 同步成功！保存了 ${dbSaved} 条新引用`
        }
    } else {
        syncResult.value = {
            success: true,
            message: `ℹ️ 获取到数据，但无新增（可能已存在）`
        }
    }
    
    // 重新加载引用数据
    await loadCitations()
}
```

### 修改的文件列表

| 文件 | 修改类型 | 说明 |
|------|----------|------|
| `backend/app/routers/sync.py` | **核心修复** | 添加完整的数据持久化逻辑 |
| `frontend/src/views/CitationsView.vue` | 优化 | 显示实际保存数量 |

### 验证方法

1. 启动后端，观察终端日志：
```
[同步] 开始同步论文: xxx
[同步] 找到论文: ID=1, 标题=xxx
[同步] 使用 Semantic Scholar API (免费)
[同步] 开始写入数据库，共 10 条引用...
[同步] 写入引用 #1: ID=101, 标题=xxx
[同步] 写入引用 #2: ID=102, 标题=xxx
...
[同步] ✅ 数据库提交成功！保存了 10 条新引用
```

2. 前端显示：`✅ 同步成功！保存了 10 条新引用`

3. 引用列表自动刷新，显示新数据

### 教训总结

1. **永远不要相信"成功"**：只有数据真正入库才算成功
2. **API 返回 ≠ 数据持久化**：这是两个完全独立的步骤
3. **日志审计至关重要**：如果没有日志，这个 Bug 几乎无法定位
4. **前端刷新必须在后端确认之后**：不能假设数据已落地

---

## 功能开发: AI 智能体论文总结 (GLM-5 接入)

### 开发日期
2026-03-22

### 功能概述

接入 GLM-5 大模型，实现论文智能总结功能：
- 核心关键词提取
- 一句话总结
- 学术价值分析

### 技术方案

#### 1. OpenAI SDK 兼容调用

GLM-5 提供 OpenAI SDK 兼容接口，使用 `AsyncOpenAI` 客户端：

```python
# backend/app/services/llm_service.py
from openai import AsyncOpenAI

client = AsyncOpenAI(
    api_key=settings.GLM_API_KEY,
    base_url=settings.GLM_BASE_URL,  # https://aihub.arcsysu.cn/v1/
    timeout=60.0
)

response = await client.chat.completions.create(
    model="glm-5",
    messages=[
        {"role": "system", "content": "你是一位专业的学术研究助手..."},
        {"role": "user", "content": prompt}
    ],
    temperature=0.7,
    max_tokens=500
)
```

#### 2. JSON 防幻觉策略

大模型可能返回带有 Markdown 标记的 JSON，需要多层容错提取：

```python
def _extract_json_from_response(self, content: str) -> Dict[str, Any]:
    # 尝试直接解析
    try:
        return json.loads(content)
    except JSONDecodeError:
        pass
    
    # 尝试提取 ```json ... ``` 格式
    json_pattern = r'```json\s*([\s\S]*?)\s*```'
    match = re.search(json_pattern, content)
    if match:
        return json.loads(match.group(1))
    
    # 尝试提取 { ... } 格式
    brace_pattern = r'\{[\s\S]*\}'
    # ...
```

#### 3. 异常处理层级

```
LLMServiceError (基类)
├── LLMKeyNotConfiguredError  # Key 未配置
├── LLMResponseParseError     # JSON 解析失败
└── 其他 API 错误 (AuthenticationError, RateLimitError, etc.)
```

### 新增文件

| 文件 | 说明 |
|------|------|
| `backend/app/services/__init__.py` | 服务层模块初始化 |
| `backend/app/services/llm_service.py` | LLM Agent 服务核心逻辑 |
| `backend/app/routers/ai_agent.py` | AI Agent API 路由 |

### 修改文件

| 文件 | 修改内容 |
|------|----------|
| `backend/app/routers/__init__.py` | 导入 ai_agent_router |
| `backend/app/main.py` | 注册 AI Agent 路由 |
| `frontend/src/api/index.js` | 添加 aiSummarizePaper API |
| `frontend/src/views/PapersView.vue` | 添加 AI 总结按钮和弹窗 |

### 验证方法

1. 启动后端，观察日志：
```
✅ LLMAgentService initialized (model=glm-5, key=sk-N****8Kyg)
```

2. 点击论文列表中的"✨ AI总结"按钮

3. 等待几秒后弹出分析结果窗口

1. **永远不要相信"成功"**：只有数据真正入库才算成功
2. **API 返回 ≠ 数据持久化**：这是两个完全独立的步骤
3. **日志审计至关重要**：如果没有日志，这个 Bug 几乎无法定位
4. **前端刷新必须在后端确认之后**：不能假设数据已落地