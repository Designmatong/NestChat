# 🐦 NestChat

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/PySide6-6.6+-green?logo=qt&logoColor=white" alt="PySide6">
  <img src="https://img.shields.io/badge/Ollama-Local%20LLM-orange?logo=ollama&logoColor=white" alt="Ollama">
  <img src="https://img.shields.io/badge/License-MIT-purple" alt="License">
</p>

<p align="center">
  <b>本地 AI 聊天助手 | Local AI Chat Assistant</b>
</p>

<p align="center">
  基于 Ollama 的本地大语言模型聊天客户端，支持流式输出、多模型切换、对话历史管理
</p>

<p align="center">
  A local LLM chat client powered by Ollama, featuring streaming output, multi-model switching, and conversation history management
</p>

---

## ✨ 功能特性 | Features

### 🌐 本地运行 | Local First
- 🔒 **数据隐私** - 所有对话本地存储，无需上传云端
- 💻 **离线使用** - 无需网络连接即可使用
- ⚡ **低延迟** - 本地推理，响应更快

### 💬 智能对话 | Smart Chat
- 📡 **流式输出** - 实时显示 AI 生成内容
- 🧠 **推理显示** - 支持 DeepSeek 等模型的思考过程展示
- ⏹️ **随时停止** - 一键停止生成，节省资源

### 📚 历史管理 | History Management
- 💾 **自动保存** - 对话记录自动持久化
- 📋 **多会话** - 支持创建和切换多个对话
- 🗑️ **会话管理** - 右键删除不需要的对话

### 🎨 界面设计 | UI Design
- 🌙 **现代界面** - 基于 Qt 的原生桌面体验
- 📱 **响应式布局** - 可调整窗口大小
- ⚙️ **设置面板** - 轻松配置服务器和模型

---

## 🚀 快速开始 | Quick Start

### 前提条件 | Prerequisites

1. **安装 Python 3.10+**
   ```bash
   # 下载 Python: https://www.python.org/downloads/
   ```

2. **安装并运行 Ollama**
   ```bash
   # 下载 Ollama: https://ollama.ai
   # 启动服务
   ollama serve
   
   # 下载模型（可选）
   ollama pull llama3
   ollama pull qwen2
   ollama pull deepseek-r1
   ```

### 安装步骤 | Installation

```bash
# 1. 克隆项目
git clone https://github.com/yourusername/NestChat.git
cd NestChat

# 2. 安装依赖
pip install -r requirements.txt

# 3. 运行应用
python main.py
```

### 首次使用 | First Use

1. 启动应用后，点击右上角 ⚙️ 按钮打开设置
2. 输入 Ollama 服务器地址（默认: `http://192.168.1.100:11434`）
3. 点击 "测试连接" 验证服务器状态
4. 从下拉列表选择要使用的模型
5. 开始对话！

---

## 📁 项目结构 | Project Structure

```
NestChat/
├── main.py                 # 应用入口 | Application entry
├── requirements.txt        # Python 依赖 | Dependencies
├── build.bat               # 打包脚本 | Build script
│
├── core/                   # 核心逻辑 | Core logic
│   ├── api_client.py       # Ollama API 客户端 | API client
│   ├── config.py           # 配置管理 | Configuration
│   ├── history.py          # 对话历史 | Chat history
│   └── logger.py           # 日志记录 | Logging
│
├── ui/                     # 用户界面 | User interface
│   ├── main_window.py      # 主窗口 | Main window
│   ├── settings_dialog.py  # 设置对话框 | Settings dialog
│   ├── theme.py            # 主题样式 | Theme & styles
│   └── widgets.py          # 自定义组件 | Custom widgets
│
└── dist/                   # 打包输出 | Build output
```

---

## 🔧 配置说明 | Configuration

应用配置存储在 `~/.nestchat/config.json`:

```json
{
  "server_url": "http://192.168.1.100:11434",
  "model": "",
  "window_geometry": null
}
```

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `server_url` | Ollama 服务器地址 | `http://192.168.1.100:11434` |
| `model` | 使用的模型名称（空=默认） | `""` |
| `window_geometry` | 窗口大小和位置 | `null` |

---

## 📦 打包为 EXE | Build as EXE

```bash
# Windows
build.bat

# 输出文件位于 dist/NestChat.exe
```

---

## 🛠️ 开发指南 | Development

### 环境搭建 | Setup

```bash
# 创建虚拟环境
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac

# 安装依赖
pip install -r requirements.txt
```

### 技术栈 | Tech Stack

- **GUI**: PySide6 (Qt 6)
- **HTTP**: httpx (异步支持)
- **Markdown**: markdown + pygments
- **打包**: PyInstaller

---

## 🤝 贡献指南 | Contributing

欢迎贡献代码！请遵循以下步骤：

1. Fork 本项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建 Pull Request

---

## 📝 更新日志 | Changelog

### v1.0.0 (2025-06-18)
- ✨ 初始发布
- 💬 流式对话支持
- 🧠 DeepSeek 推理内容显示
- 📚 多会话历史管理
- ⏹️ 生成停止功能
- 🔌 心跳检测

---

## 📄 许可证 | License

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 了解详情

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details

---

## 🙏 致谢 | Acknowledgments

- [Ollama](https://ollama.ai) - 本地大模型运行框架
- [PySide6](https://doc.qt.io/qtforpython-6/) - Qt for Python
- [PyInstaller](https://pyinstaller.org/) - Python 打包工具

---

<p align="center">
  <b>如果这个项目对您有帮助，请给个 ⭐ Star 支持一下！</b>
</p>

<p align="center">
  <b>If this project helps you, please give a ⭐ Star!</b>
</p>
