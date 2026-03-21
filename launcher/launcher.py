#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Scholar Agent 启动器
- 显示加载动画
- 启动后端服务（进程内启动）
- 等待连接成功后打开浏览器
"""

import os
import sys
import subprocess
import threading
import time
import webbrowser
import urllib.request
import urllib.error
import tempfile
from pathlib import Path
from datetime import datetime

# 配置
BACKEND_PORT = 8000
FRONTEND_PORT = 3000
MAX_WAIT_SECONDS = 60
CHECK_INTERVAL = 0.5

# 日志文件路径
LOG_DIR = Path(tempfile.gettempdir()) / "scholar-agent"
LOG_FILE = LOG_DIR / "launcher.log"

# 确保日志目录存在
LOG_DIR.mkdir(parents=True, exist_ok=True)

def log_message(message: str, level: str = "INFO"):
    """写入日志"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_line = f"[{timestamp}] [{level}] {message}\n"
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(log_line)
    except:
        pass
    print(log_line, end="")

# 尝试导入tkinter
try:
    import tkinter as tk
    from tkinter import ttk
    HAS_TK = True
except ImportError:
    HAS_TK = False
    log_message("tkinter未安装，将使用命令行模式", "WARNING")


def get_base_path() -> Path:
    """获取程序基础路径"""
    if getattr(sys, 'frozen', False):
        # PyInstaller打包后的路径
        return Path(sys._MEIPASS)
    else:
        # 开发环境路径
        return Path(__file__).parent.parent


def check_backend_ready(url: str) -> bool:
    """检查后端服务是否就绪"""
    try:
        req = urllib.request.Request(url, method='GET')
        with urllib.request.urlopen(req, timeout=2) as response:
            return response.status == 200
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError):
        return False


def run_backend_in_thread(base_path: Path):
    """在后台线程中运行后端服务"""
    backend_path = base_path / "backend"
    
    # 添加backend路径到sys.path
    if str(backend_path) not in sys.path:
        sys.path.insert(0, str(backend_path))
    
    log_message(f"在进程内启动后端服务...")
    log_message(f"Backend路径: {backend_path}")
    log_message(f"sys.path: {sys.path[:3]}...")
    
    try:
        # 导入并运行FastAPI应用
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
        import traceback
        log_message(traceback.format_exc(), "ERROR")
    except Exception as e:
        log_message(f"启动后端失败: {e}", "ERROR")
        import traceback
        log_message(traceback.format_exc(), "ERROR")


def start_frontend_server(base_path: Path) -> subprocess.Popen:
    """启动前端静态文件服务器"""
    frontend_dist = base_path / "frontend" / "dist"
    python_exe = sys.executable
    
    log_message(f"启动前端服务，工作目录: {frontend_dist}")
    
    if sys.platform == 'win32':
        creationflags = subprocess.CREATE_NO_WINDOW
        cmd = [python_exe, "-m", "http.server", str(FRONTEND_PORT)]
        process = subprocess.Popen(
            cmd,
            cwd=str(frontend_dist),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=creationflags
        )
    else:
        cmd = [python_exe, "-m", "http.server", str(FRONTEND_PORT)]
        process = subprocess.Popen(
            cmd,
            cwd=str(frontend_dist),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
    
    return process


class LoadingWindow:
    """加载动画窗口"""
    
    def __init__(self):
        # ========== 关键修复：在最前面初始化所有状态变量 ==========
        self.running = True
        self.animation_frame = 0
        self.animation_labels = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
        
        # 创建主窗口
        self.root = tk.Tk()
        self.root.title("Scholar Agent")
        self.root.geometry("450x280")
        self.root.resizable(False, False)
        self.root.overrideredirect(True)  # 无边框窗口
        
        # 居中显示
        self.root.update_idletasks()
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width - 450) // 2
        y = (screen_height - 280) // 2
        self.root.geometry(f'450x280+{x}+{y}')
        
        # 设置窗口样式
        self.root.configure(bg='#0f0f23')
        
        # 创建圆角效果的边框
        self.border_frame = tk.Frame(self.root, bg='#00d4ff', padx=2, pady=2)
        self.border_frame.pack(fill='both', expand=True)
        
        self.main_frame = tk.Frame(self.border_frame, bg='#0f0f23')
        self.main_frame.pack(fill='both', expand=True)
        
        # 标题
        self.title_label = tk.Label(
            self.main_frame,
            text="📚 Scholar Agent",
            font=("Microsoft YaHei", 20, "bold"),
            fg='#00d4ff',
            bg='#0f0f23'
        )
        self.title_label.pack(pady=(40, 5))
        
        # 副标题
        self.subtitle_label = tk.Label(
            self.main_frame,
            text="科研文献及学者关系管理系统",
            font=("Microsoft YaHei", 10),
            fg='#888888',
            bg='#0f0f23'
        )
        self.subtitle_label.pack(pady=(0, 20))
        
        # 状态文本
        self.status_var = tk.StringVar(value="正在初始化...")
        self.status_label = tk.Label(
            self.main_frame,
            textvariable=self.status_var,
            font=("Microsoft YaHei", 11),
            fg='#ffffff',
            bg='#0f0f23'
        )
        self.status_label.pack(pady=10)
        
        # 进度条容器
        self.progress_frame = tk.Frame(self.main_frame, bg='#0f0f23')
        self.progress_frame.pack(pady=10, fill='x', padx=50)
        
        # 进度条
        style = ttk.Style()
        style.theme_use('clam')
        style.configure(
            "Custom.Horizontal.TProgressbar",
            troughcolor='#1a1a3e',
            background='#00d4ff',
            lightcolor='#00d4ff',
            darkcolor='#00d4ff',
            bordercolor='#0f0f23',
            thickness=6
        )
        
        self.progress = ttk.Progressbar(
            self.progress_frame,
            length=350,
            mode='indeterminate',
            style="Custom.Horizontal.TProgressbar"
        )
        self.progress.pack()
        self.progress.start(8)
        
        # 动画标签
        self.animation_label = tk.Label(
            self.main_frame,
            text="",
            font=("Arial", 16),
            fg='#00d4ff',
            bg='#0f0f23'
        )
        self.animation_label.pack(pady=5)
        
        # 提示文本
        self.hint_label = tk.Label(
            self.main_frame,
            text="首次启动可能需要几秒钟...",
            font=("Microsoft YaHei", 9),
            fg='#555555',
            bg='#0f0f23'
        )
        self.hint_label.pack(pady=10)
        
        # 设置关闭事件处理
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        
        # ========== 在所有初始化完成后启动动画 ==========
        self.animate_loading()
    
    def animate_loading(self):
        """加载动画"""
        if self.running:
            try:
                self.animation_label.config(text=self.animation_labels[self.animation_frame])
                self.animation_frame = (self.animation_frame + 1) % len(self.animation_labels)
                self.root.after(100, self.animate_loading)
            except tk.TclError:
                pass
    
    def update_status(self, message: str):
        """更新状态文本"""
        if self.running:
            try:
                self.status_var.set(message)
                self.root.update_idletasks()
                log_message(f"状态: {message}")
            except tk.TclError:
                pass
    
    def on_close(self):
        """关闭窗口"""
        self.running = False
        try:
            self.root.destroy()
        except:
            pass
    
    def show(self):
        """显示窗口"""
        self.root.mainloop()
    
    def close(self):
        """关闭窗口"""
        if self.running:
            self.running = False
            try:
                self.root.quit()
                self.root.destroy()
            except:
                pass


def main():
    """主函数"""
    log_message("=" * 50)
    log_message("Scholar Agent 启动器开始运行")
    log_message(f"日志文件: {LOG_FILE}")
    log_message("=" * 50)
    
    base_path = get_base_path()
    log_message(f"基础路径: {base_path}")
    
    frontend_process = None
    backend_thread = None
    
    if HAS_TK:
        # 创建加载窗口
        window = LoadingWindow()
        
        def run_startup():
            nonlocal frontend_process, backend_thread
            
            try:
                # 启动后端（在后台线程中）
                window.update_status("正在启动后端服务...")
                backend_thread = threading.Thread(
                    target=run_backend_in_thread,
                    args=(base_path,),
                    daemon=True
                )
                backend_thread.start()
                
                # 等待后端就绪
                window.update_status("等待后端服务就绪...")
                backend_url = f"http://localhost:{BACKEND_PORT}/api/dashboard/stats"
                
                waited = 0
                while waited < MAX_WAIT_SECONDS:
                    if check_backend_ready(backend_url):
                        break
                    time.sleep(CHECK_INTERVAL)
                    waited += CHECK_INTERVAL
                    
                    if int(waited) % 2 == 0:
                        window.update_status(f"等待后端服务就绪... ({int(waited)}s)")
                
                if waited >= MAX_WAIT_SECONDS:
                    window.update_status("❌ 后端启动超时，请查看日志")
                    log_message("后端启动超时", "ERROR")
                    time.sleep(5)
                    return
                
                # 启动前端服务器
                window.update_status("正在启动前端服务...")
                frontend_process = start_frontend_server(base_path)
                time.sleep(1)
                
                # 打开浏览器
                window.update_status("正在打开浏览器...")
                frontend_url = f"http://localhost:{FRONTEND_PORT}"
                webbrowser.open(frontend_url)
                
                window.update_status("✅ 启动完成！")
                log_message("启动完成！")
                time.sleep(1)
                
                # 关闭加载窗口
                window.close()
                
            except Exception as e:
                log_message(f"启动异常: {str(e)}", "ERROR")
                import traceback
                log_message(traceback.format_exc(), "ERROR")
                window.update_status(f"❌ 启动失败: {str(e)}")
                time.sleep(5)
                window.close()
        
        # 在后台线程中运行启动逻辑
        startup_thread = threading.Thread(target=run_startup, daemon=True)
        startup_thread.start()
        
        # 显示窗口
        window.show()
        
    else:
        # 无GUI模式
        print("=" * 50)
        print("  Scholar Agent 启动中...")
        print("=" * 50)
        
        print("[1/3] 正在启动后端服务...")
        backend_thread = threading.Thread(
            target=run_backend_in_thread,
            args=(base_path,),
            daemon=True
        )
        backend_thread.start()
        
        print("[2/3] 等待后端服务就绪...")
        backend_url = f"http://localhost:{BACKEND_PORT}/api/dashboard/stats"
        
        waited = 0
        while waited < MAX_WAIT_SECONDS:
            if check_backend_ready(backend_url):
                break
            time.sleep(CHECK_INTERVAL)
            waited += CHECK_INTERVAL
        
        if waited >= MAX_WAIT_SECONDS:
            print("❌ 后端启动超时")
            return
        
        print("[3/3] 正在启动前端服务...")
        frontend_process = start_frontend_server(base_path)
        time.sleep(1)
        
        print()
        print("=" * 50)
        print("  Scholar Agent 已启动！")
        print(f"  前端地址: http://localhost:{FRONTEND_PORT}")
        print(f"  后端API: http://localhost:{BACKEND_PORT}")
        print("=" * 50)
        
        frontend_url = f"http://localhost:{FRONTEND_PORT}"
        webbrowser.open(frontend_url)
        
        print("按Ctrl+C停止服务...")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n正在停止服务...")
    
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


if __name__ == "__main__":
    main()