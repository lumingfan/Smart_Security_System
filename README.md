这是一个为您生成的标准 GitHub README.md 文档。它结合了您提供的**设计文档**（作为架构基础）和**实际代码**（反映了人脸识别、邮件防抖动、报警过滤等新增功能）。

---

# Intelligent Edge Security Monitoring System (IESMS)

**智能边缘安防监控系统**

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/release/python-390/)
[![Flask](https://img.shields.io/badge/framework-Flask-green.svg)](https://flask.palletsprojects.com/)
[![OpenCV](https://img.shields.io/badge/computer%20vision-OpenCV-red.svg)](https://opencv.org/)
[![License](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)

IESMS 是一个基于边缘计算的智能视频监控系统，专为 Raspberry Pi 4B 设计（同时也兼容 macOS/Linux 开发环境）。该系统不仅能进行实时视频流传输，还集成了**人脸检测与识别**功能，能够在本地判断“熟人”与“陌生人”，仅针对陌生入侵触发报警，真正实现了“数据不出域，报警秒级达”。

---

## 📖 目录

- [核心功能](#-核心功能)
- [系统架构](#-系统架构)
- [硬件要求](#-硬件要求)
- [快速开始](#-快速开始)
  - [1. 环境准备](#1-环境准备)
  - [2. 配置环境变量](#2-配置环境变量)
  - [3. 模型与数据库初始化](#3-模型与数据库初始化)
  - [4. 启动系统](#4-启动系统)
- [使用说明](#-使用说明)
- [API 文档](#-api-文档)
- [测试](#-测试)
- [目录结构](#-目录结构)

---

## ✨ 核心功能

1.  **实时视频监控**：基于 MJPEG 流的高低延迟视频预览（Web 仪表盘）。
2.  **边缘 AI 推理**：
    *   集成 **YuNet** 进行高性能人脸检测。
    *   集成 **SFace** 进行人脸特征提取与比对。
    *   **熟人过滤**：支持白名单机制（`known_faces/`），识别到熟人自动忽略，不触发报警。
3.  **智能报警系统**：
    *   **陌生人入侵检测**：检测到未注册人脸且置信度高时触发。
    *   **邮件通知**：发送包含现场抓拍图片的警报邮件。
    *   **智能防抖动**：
        *   报警冷却时间：30秒。
        *   邮件发送频率限制：同类事件每 1 小时最多发送一次邮件，避免轰炸。
4.  **数据持久化与管理**：
    *   报警事件记录（SQLite）。
    *   抓拍图片本地存储。
    *   提供数据自动清理脚本（`cleanup.py`）。
5.  **安全认证**：基于 Flask-Login 的用户会话管理，敏感接口鉴权。

---

## 🏗 系统架构

系统采用 B/S 架构，后端运行在边缘设备上。

*   **前端**：HTML5 + Bootstrap (服务端渲染模板)。
*   **后端**：Flask Web Server，负责 API 响应和业务逻辑。
*   **核心层**：独立守护线程 (`CameraSystem`)，负责 OpenCV 视频采集、AI 推理和报警逻辑，互不阻塞。
*   **数据层**：SQLite 数据库存储日志，文件系统存储图片。

---

## 🔌 硬件要求

*   **推荐设备**：Raspberry Pi 4B (4GB+ RAM)
*   **摄像头**：Pi Camera Module V2 (CSI接口) 或 USB 摄像头
*   **开发环境**：macOS / Linux (代码已做跨平台适配)

---

## 🚀 快速开始

### 1. 环境准备

克隆仓库并安装依赖：

```bash
git clone https://github.com/your_username/Smart_Security_System.git
cd Smart_Security_System

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# 安装依赖
pip install -r requirements.txt
```

*注：`requirements.txt` 应包含：flask, flask-login, flask-sqlalchemy, opencv-python, python-dotenv*

### 2. 配置环境变量

在项目根目录创建 `.env` 文件：

```ini
# .env
SECRET_KEY=your-super-secret-key-change-it
DATABASE_URL=sqlite:///instance/monitoring.db

# 邮件报警配置 (以 Gmail 为例)
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=465
MAIL_USE_SSL=True
MAIL_USERNAME=your_email@gmail.com
MAIL_PASSWORD=your_app_password
MAIL_DEFAULT_SENDER=your_email@gmail.com
MAIL_RECIPIENT=alert_receiver@example.com
```

### 3. 模型与数据库初始化

1.  **下载模型文件**：
    下载 `face_detection_yunet_2023mar.onnx` 和 `face_recognition_sface_2021dec.onnx`，并将它们放入 `weights/` 目录中。

2.  **添加熟人照片（可选）**：
    将不需要报警的人员照片（如 `me.jpg`）放入 `known_faces/` 目录。系统启动时会自动提取特征。

3.  **初始化数据库与管理员**：

```bash
python init_db.py
```
*输出提示：Admin user created successfully! Username: admin, Password: admin123*

### 4. 启动系统

```bash
python run.py
```
系统将默认运行在 `http://0.0.0.0:15001`。

---

## 🖥 使用说明

1.  打开浏览器访问 `http://localhost:15001`。
2.  使用默认账号登录：
    *   **用户名**: `admin`
    *   **密码**: `admin123`
3.  **Dashboard**: 查看实时监控画面。如果检测到陌生人，画面中人脸框将显示红色，熟人显示绿色。
4.  **Events**: 查看历史报警记录及抓拍照片。

**定时清理数据**：
可以通过 crontab 定期运行清理脚本，删除 7 天前的记录：
```bash
python cleanup.py
```

---

## 📡 API 文档

| 方法 | 路径 | 权限 | 描述 |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/login` | 公开 | 用户登录 |
| `GET` | `/api/stream/video` | 需登录 | MJPEG 实时视频流 |
| `GET` | `/api/events` | 需登录 | 获取历史报警记录 (JSON) |
| `GET` | `/api/system/status` | 需登录 | 获取系统状态 (CPU温度/内存) |

---

## 🧪 测试

项目包含单元测试和功能测试模块。

```bash
# 运行后端逻辑测试 (无需摄像头)
python -m unittest test/test_m3_backend.py

# 运行摄像头核心测试 (需连接摄像头, 按q退出)
python -m test.test_m2_core
```

---

## 📂 目录结构

```text
Smart_Security_System/
├── app/
│   ├── __init__.py          # Flask App 初始化与配置
│   ├── camera_core.py       # 核心：单例模式，负责采集、AI识别、报警
│   ├── models.py            # 数据库模型 (User, Event)
│   ├── routes.py            # API 路由与视图函数
│   └── services/
│       └── mail_service.py  # 邮件发送服务 (线程异步)
├── instance/                # 数据库存储位置
├── known_faces/             # [需新建] 存放熟人照片
├── static/
│   └── captures/            # 报警抓拍图片存储路径
├── weights/                 # [需新建] ONNX 模型文件
├── test/                    # 测试套件
├── .env                     # [需新建] 环境变量配置
├── cleanup.py               # 数据清理脚本
├── config.py                # 配置加载类
├── init_db.py               # 数据库初始化脚本
└── run.py                   # 启动入口
```

---

## 📝 待办事项 (Roadmap)

- [ ] **夜视优化**: 适配 IR-CUT 摄像头自动切换。
- [ ] **云存储**: 支持抓拍图片上传至 AWS S3 / OSS。
- [ ] **前端优化**: 将前端重构为 Vue.js 独立应用。

---

## 📄 License

MIT License. See [LICENSE](LICENSE) for more information.
