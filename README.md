<<<<<<< HEAD
# douying_crawler —— 抖音数据采集工具箱

一个基于 **Python + DrissionPage** 的抖音公开数据采集工具，提供 **桌面版（Tkinter）** 与 **网页版（Vue 3 + FastAPI）** 两种界面，共用一个采集核心，支持 5 类数据采集，结果统一导出为 CSV。

> ⚠️ **免责声明**：本项目仅用于**学习、研究与个人合法用途**，采集的均为公开可见数据。请务必遵守目标平台（抖音）的用户协议、robots 约定与当地法律法规，控制采集频率，勿将本工具用于任何非法、商业侵权或损害他人权益的场景。使用本项目所产生的一切风险与责任由使用者自行承担。

---

## ✨ 功能特性

| 功能 | 触发方式 | 说明 |
|---|---|---|
| 🔍 关键词采集评论 | 关键词 | 按关键词搜索视频，逐个抓取视频下的评论 |
| 💬 直播弹幕采集 | 直播链接 | 按直播间链接实时抓取弹幕（自动去重） |
| 🎬 单视频评论 | 视频链接 | 按单个视频链接抓取该视频的评论 |
| 📹 关键词采集视频 | 关键词 | 抓取视频的作者、点赞/收藏/评论/分享等元信息 |
| 👤 关键词采集用户 | 关键词 | 抓取用户的昵称、个人简介、账号概览 |

- 🎨 **双端界面**：桌面 GUI 与 Web 控制台，采集核心代码共用、结果共享同一 `output/` 目录
- 📡 **实时日志**：Web 版通过 WebSocket 推送采集日志，按级别分色展示
- 📁 **结果导出**：统一导出 UTF-8 编码的 CSV，Web 版支持在线下载
- 🛡️ **单任务调度**：同一时刻只运行一个采集任务，避免多个浏览器/鼠标控制互相干扰

---

## 🖼️ 界面预览

**网页版控制台（Vue 3 + FastAPI）**

![网页版控制台](imges/jiemian1.png)

**桌面版（Tkinter）**

![桌面版](imges/jiemian2.png)

---

## 📁 项目结构

```
douying_crawler/
├── main.py                     # 桌面版入口（Tkinter，5 个标签页）
├── common.py                   # 公共模块：样式/日志/坐标捕获/output 目录工具
├── feature_comment_keyword.py  # 功能① 关键词采集评论
├── feature_danmaku.py          # 功能② 直播弹幕采集
├── feature_comment_video.py    # 功能③ 单视频评论
├── feature_video_info.py       # 功能④ 关键词采集视频信息
├── feature_user_info.py        # 功能⑤ 关键词采集用户信息
├── backend/                    # Web 版后端（FastAPI）
│   ├── core.py                 # 5 个采集核心（UI 无关，log 回调 + stop 事件）
│   ├── manager.py              # 任务管理器 + WebSocket 广播
│   ├── server.py               # REST 接口 + /ws + 静态托管前端
│   └── requirements.txt        # 后端依赖
├── frontend/                   # Web 版前端（Vue 3 + Vite）
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js          # 开发代理 /api、/ws → localhost:8000
│   └── src/
│       ├── App.vue             # 整体布局 + WebSocket 连接 + 状态管理
│       ├── style.css           # 深色主题 + 动画
│       ├── tasks.js            # 任务元数据（前端兜底）
│       └── components/
│           ├── TaskCard.vue    # 任务卡片（参数表单 + 开始/停止）
│           ├── LogConsole.vue  # 实时日志终端
│           └── OutputPanel.vue # 结果文件列表 + 下载
└── output/                     # 采集结果（CSV，运行时自动创建）
```

---

## 🧰 技术栈

- **采集核心**：[DrissionPage](https://github.com/g1879/DrissionPage)（驱动真实 Chrome 浏览器 + 接口监听）+ `pyautogui`（屏幕滚动定位）
- **桌面版**：Python 标准库 `tkinter`
- **Web 版后端**：[FastAPI](https://fastapi.tiangolo.com/) + [uvicorn](https://www.uvicorn.org/)（REST + WebSocket）
- **Web 版前端**：[Vue 3](https://vuejs.org/) + [Vite](https://vitejs.dev/)（手写 CSS，无额外 UI 框架）

---

## 🚀 快速开始

### 环境要求

- **Python 3.9+**（本机已测：Python 3.x，含 `tkinter`）
- **Node.js 16+**（仅 Web 版前端开发/构建需要）
- **Chrome 或 Edge 浏览器**（DrissionPage 需要驱动一个真实浏览器）
- 该浏览器需**已登录抖音**（采集的是需要登录态才能返回的公开接口数据）

### 1. 安装 Python 依赖

```bash
cd douying_crawler
pip install -r requirements.txt
```

> 完整依赖清单见根目录 `requirements.txt`（`drissionpage`、`pyautogui`、`fastapi`、`uvicorn`）。`backend/requirements.txt` 仅列出 Web 版后端所需的部分。

### 2a. 运行桌面版（Tkinter）

```bash
cd douying_crawler
python main.py
```

弹出「抖音数据采集工具箱」窗口，5 个标签页对应 5 个采集功能，填入参数点击「开始采集」即可。

### 2b. 运行网页版（Vue 3 + FastAPI）

**方式一：生产模式（推荐，一条命令）**

前端已提供构建产物（`frontend/dist`），后端会自动托管：

```bash
cd douying_crawler
python -m backend.server
```

浏览器打开 **http://localhost:8000** 即可（前端 + 接口都在此地址）。

**方式二：开发模式（热更新）**

```bash
# 终端 1：启动后端
cd douying_crawler
python -m backend.server

# 终端 2：启动前端开发服务器
cd douying_crawler/frontend
npm install
npm run dev          # 打开 http://localhost:5173
```

> 前端修改后若需更新生产模式，请在 `frontend/` 下执行 `npm run build` 重新构建。

---

## 📖 使用说明

### 各功能参数

| 功能 | 参数 | 说明 |
|---|---|---|
| 🔍 关键词采集评论 | 关键词 / 视频列表滚动次数 / 评论区滚动次数 / X 坐标 / Y 坐标 | 先按关键词搜索并滚动加载视频列表，再逐个打开视频滚动加载评论 |
| 💬 直播弹幕采集 | 直播链接 | 进入直播间后持续抓取弹幕，点击「停止」结束 |
| 🎬 单视频评论 | 视频链接 / 文件名 / 滚动次数 / X 坐标 / Y 坐标 | 打开单个视频页面滚动加载评论 |
| 📹 关键词采集视频 | 关键词 / 最大页数 | 滚动搜索页，逐页解析视频元信息 |
| 👤 关键词采集用户 | 用户名/关键词 / 爬取页数 | 滚动搜索页，解析用户卡片信息 |

### 关于「X / Y 坐标」

评论类功能使用 `pyautogui` 在**指定屏幕坐标处**执行鼠标滚动来触发懒加载。默认值为 `(2761, 584)`，这是在某块特定屏幕/分辨率下的评论区位置。**首次使用请调整为你的实际坐标**：

- 桌面版：点击「捕获坐标」后，在浏览器评论区域点击一下即可自动填入（Windows）；
- 网页版：直接在输入框填写 X / Y 坐标。

### 关于「已登录」

采集依赖抖音网页端接口返回的数据，这些接口需要登录态。请确保 DrissionPage 启动的浏览器已登录 `www.douyin.com`，否则可能采集不到数据或触发风控。

---

## ⚙️ 采集原理

1. 使用 `DrissionPage` 的 `ChromiumPage` 打开一个真实浏览器；
2. 通过 `driver.listen.start(...)` 监听抖音网页端接口（如评论列表、搜索列表接口）；
3. 通过滚动（JS 滚动或 `pyautogui` 屏幕滚动）触发页面懒加载；
4. 从 `driver.listen.wait(...)` 捕获接口响应体，解析出所需字段；
5. 写入 `output/` 目录下的 CSV 文件。

---

## 📤 输出文件

所有结果统一写入 `output/` 目录：

| 功能 | 输出文件 |
|---|---|
| 🔍 关键词采集评论 | `抖音评论_提取结果_{关键词}.csv` |
| 💬 直播弹幕采集 | `douyin_live_danmaku_{时间戳}.csv` |
| 🎬 单视频评论 | `抖音评论_提取结果_{文件名}.csv` |
| 📹 关键词采集视频 | `{关键词}.csv` |
| 👤 关键词采集用户 | `douyin_users_{关键词}.csv` |

评论类 CSV 字段：`评论内容 / 用户名 / IP属地 / 时间 / 用户抖音号 / 点赞`。
视频类 CSV 字段：`用户名 / 用户uid / 用户ID / 粉丝数量 / 发表时间 / 视频awemeid / 视频url / 视频描述 / 视频时长 / 点赞 / 收藏 / 评论 / 下载 / 分享`。

---

## ❓ 常见问题

**Q：点「开始采集」后没反应 / 页面空白？**
- Web 版：确认后端已启动（`python -m backend.server`），并强制刷新浏览器（`Ctrl + F5`）清缓存。若出现黄色「后端未连接」提示条，说明后端没起来。

**Q：采集不到数据？**
- 确认浏览器已登录抖音；确认坐标设置正确；适当调大滚动次数并降低采集频率，避免触发风控。

**Q：能同时跑多个任务吗？**
- 当前设计为**单任务运行**（`pyautogui` 全屏滚动与多浏览器会互相抢屏幕），同时只能跑一个任务，属有意限制。

**Q：支持 macOS / Linux 吗？**
- 采集核心与 Web 版跨平台；桌面版的「点击捕获坐标」依赖 Windows API（`ctypes`），其他平台请手动填写坐标。

---

## 📄 免责声明

本项目代码仅供**技术学习与研究**。请勿将其用于：

- 任何违反法律法规的行为；
- 违反抖音平台服务条款的行为；
- 商业抓取、批量营销、隐私侵犯或其他损害他人权益的用途。

使用者应当遵守当地法律及目标网站的使用条款，自行承担使用本项目的一切风险与后果。作者不对任何滥用行为负责。

---

## 📃 许可证

[MIT License](LICENSE)
=======
# douying_crawler
 一个基于 **Python + DrissionPage** 的抖音公开数据采集工具，提供 **桌面版（Tkinter）** 与 **网页版（Vue 3 + FastAPI）** 两种界面，共用一个采集核心，支持 5 类数据采集，结果统一导出为 CSV。  > ⚠️ **免责声明**：本项目仅用于**学习、研究与个人合法用途**，采集的均为公开可见数据。请务必遵守目标平台（抖音）的用户协议、robots 约定与当地法律法规，控制采集频率，勿将本工具用于任何非法、商业侵权或损害他人权益的场景。使用本项目所产生的一切风险与责任由使用者自行承担。
>>>>>>> bbe029b6732771e74c3e4c513ee5e7e41939635d
