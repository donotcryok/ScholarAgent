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