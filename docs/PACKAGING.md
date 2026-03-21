# Scholar Agent 打包说明

## 项目结构

```
ScholarAgent/
├── ScholarAgent.exe          # 启动器程序（Windows）
├── start.bat                 # Windows启动脚本（备用）
├── start.sh                  # Linux/Mac启动脚本
├── backend/                  # 后端服务
│   ├── app/                  # FastAPI应用
│   ├── data/                 # SQLite数据库
│   ├── venv/                 # Python虚拟环境
│   └── requirements.txt      # Python依赖
├── frontend/                 # 前端
│   └── dist/                 # 构建后的静态文件
├── docs/                     # 文档
└── README.md                 # 说明文档
```

## 打包步骤

### Windows环境打包

1. **安装依赖**
   ```bash
   # 安装Python依赖
   cd backend
   python -m venv venv
   call venv\Scripts\activate
   pip install -r requirements.txt
   pip install pyinstaller
   cd ..
   
   # 安装前端依赖并构建
   cd frontend
   npm install
   npm run build
   cd ..
   ```

2. **构建启动器exe**
   ```bash
   cd launcher
   pyinstaller --clean launcher.spec
   cd ..
   ```

3. **运行打包脚本**
   ```bash
   build.bat
   ```

4. **输出文件**
   - `release/ScholarAgent.zip` - 完整发布包

### Linux/Mac环境打包

1. **安装依赖**
   ```bash
   # 安装Python依赖
   cd backend
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   pip install pyinstaller
   cd ..
   
   # 安装前端依赖并构建
   cd frontend
   npm install
   npm run build
   cd ..
   ```

2. **运行打包脚本**
   ```bash
   chmod +x build.sh
   ./build.sh
   ```

## 使用方法

### Windows用户
1. 解压 `ScholarAgent.zip`
2. 双击 `ScholarAgent.exe` 启动
3. 等待加载动画完成后自动打开浏览器

### Linux/Mac用户
1. 解压 `ScholarAgent.zip`
2. 运行 `./start.sh`
3. 在浏览器中访问 http://localhost:3000

## 启动器功能

启动器程序会：
1. 显示加载动画窗口
2. 启动后端服务（端口8000）
3. 启动前端服务（端口3000）
4. 等待服务就绪后自动打开浏览器
5. 关闭加载动画窗口

## 注意事项

1. **端口占用**：确保8000和3000端口未被占用
2. **防火墙**：首次运行可能需要允许防火墙访问
3. **数据库**：首次运行会自动创建SQLite数据库并填充示例数据

## 开发模式

如需开发调试，可分别启动前后端：

```bash
# 启动后端
cd backend
source venv/bin/activate  # Linux/Mac
call venv\Scripts\activate  # Windows
python -m uvicorn app.main:app --reload --port 8000

# 启动前端开发服务器
cd frontend
npm run dev
```

## 技术栈

- **后端**: Python 3.9+ / FastAPI / SQLite / SQLAlchemy
- **前端**: Vue 3 / Vite / TailwindCSS
- **启动器**: Python / tkinter / PyInstaller