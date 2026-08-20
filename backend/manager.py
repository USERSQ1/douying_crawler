"""任务管理器 + WebSocket 连接管理。"""
import asyncio
import json
import threading
from collections import deque
from datetime import datetime

from . import core

# 5 个任务的定义（前端据此渲染表单）
TASK_DEFS = [
    {
        "id": "video_info",
        "name": "关键词采集视频",
        "icon": "📹",
        "description": "按关键词抓取视频信息（作者/点赞/评论等）",
        "params": [
            {"key": "keyword", "label": "关键词", "type": "text", "required": True},
            {"key": "max_pages", "label": "最大页数", "type": "number", "default": 50},
        ],
    },
    {
        "id": "user_info",
        "name": "关键词采集用户",
        "icon": "👤",
        "description": "按关键词抓取用户信息（昵称/简介/概览）",
        "params": [
            {"key": "keyword", "label": "用户名/关键词", "type": "text", "required": True},
            {"key": "page", "label": "爬取页数", "type": "number", "default": 1},
        ],
    },
    {
        "id": "comment_keyword",
        "name": "关键词采集评论",
        "icon": "🔍",
        "description": "按关键词搜索视频，逐个抓取评论",
        "params": [
            {"key": "keyword", "label": "搜索关键词", "type": "text", "required": True},
            {"key": "scroll_video", "label": "视频列表滚动次数", "type": "number", "default": 5},
            {"key": "scroll_comment", "label": "评论区滚动次数", "type": "number", "default": 5},
            {"key": "x", "label": "X 坐标", "type": "number", "default": 2761},
            {"key": "y", "label": "Y 坐标", "type": "number", "default": 584},
        ],
    },
    {
        "id": "danmaku",
        "name": "直播弹幕采集",
        "icon": "💬",
        "description": "按直播链接抓取实时弹幕",
        "params": [
            {"key": "live_url", "label": "直播链接", "type": "text",
             "required": True, "default": "https://live.douyin.com/444241438327"},
        ],
    },
    {
        "id": "comment_video",
        "name": "单视频评论",
        "icon": "🎬",
        "description": "按视频链接抓取单个视频的评论",
        "params": [
            {"key": "url", "label": "视频链接", "type": "text", "required": True},
            {"key": "name", "label": "文件名", "type": "text", "default": "单视频评论"},
            {"key": "page", "label": "滚动次数", "type": "number", "default": 5},
            {"key": "x", "label": "X 坐标", "type": "number", "default": 2761},
            {"key": "y", "label": "Y 坐标", "type": "number", "default": 584},
        ],
    },
]

RUNNERS = {
    "comment_keyword": core.comment_keyword,
    "danmaku": core.danmaku,
    "comment_video": core.comment_video,
    "video_info": core.video_info,
    "user_info": core.user_info,
}


class ConnectionManager:
    """维护活跃 WebSocket 连接，支持从任意线程广播。"""

    def __init__(self):
        self.active = []
        self.loop = None
        self._lock = threading.Lock()

    def set_loop(self, loop):
        self.loop = loop

    async def connect(self, ws):
        await ws.accept()
        with self._lock:
            self.active.append(ws)

    def disconnect(self, ws):
        with self._lock:
            if ws in self.active:
                self.active.remove(ws)

    def broadcast(self, data):
        """可从采集线程调用；内部切回主事件循环发送。"""
        if not self.loop:
            return
        asyncio.run_coroutine_threadsafe(self._send(data), self.loop)

    async def _send(self, data):
        text = json.dumps(data, ensure_ascii=False)
        with self._lock:
            targets = list(self.active)
        for ws in targets:
            try:
                await ws.send_text(text)
            except Exception:
                self.disconnect(ws)


class TaskManager:
    """单任务调度：同一时刻只允许一个任务运行，日志缓冲 + 状态广播。"""

    def __init__(self, conn):
        self.conn = conn
        self.states = {t["id"]: "idle" for t in TASK_DEFS}
        self.running_id = None
        self.stop_event = None
        self.thread = None
        self.logs = {}  # task_id -> deque(dict)
        self._lock = threading.Lock()

    # ----- 日志 -----
    def _log(self, task_id, level, message):
        entry = {
            "type": "log",
            "task_id": task_id,
            "level": level,
            "message": message,
            "ts": datetime.now().strftime("%H:%M:%S"),
        }
        with self._lock:
            self.logs.setdefault(task_id, deque(maxlen=500)).append(entry)
        self.conn.broadcast(entry)

    def get_recent_logs(self, task_id):
        with self._lock:
            return list(self.logs.get(task_id, []))

    # ----- 状态 -----
    def status(self):
        with self._lock:
            return {"running": self.running_id, "tasks": dict(self.states)}

    def _broadcast_status(self):
        with self._lock:
            payload = {"type": "status", "running": self.running_id,
                       "tasks": dict(self.states)}
        self.conn.broadcast(payload)

    def _set_state(self, task_id, state):
        with self._lock:
            self.states[task_id] = state
        self._broadcast_status()

    # ----- 启停 -----
    def start(self, task_id, params):
        with self._lock:
            if self.running_id is not None:
                return False, "已有任务运行中，请先停止当前任务"
            if task_id not in RUNNERS:
                return False, "未知任务"
            self.running_id = task_id
            self.states[task_id] = "running"
            self.stop_event = threading.Event()

        def _run():
            log = lambda level, msg: self._log(task_id, level, msg)
            try:
                result = RUNNERS[task_id](params, log, self.stop_event)
                if self.stop_event.is_set():
                    self._log(task_id, "warning", "任务已停止")
                    self._set_state(task_id, "stopped")
                else:
                    self._log(task_id, "success", f"任务结束：{result}")
                    self._set_state(task_id, "done")
            except Exception as e:
                self._log(task_id, "error", f"任务异常：{e}")
                self._set_state(task_id, "error")
            finally:
                with self._lock:
                    if self.running_id == task_id:
                        self.running_id = None
                        self.stop_event = None
                self._broadcast_status()

        self.thread = threading.Thread(target=_run, daemon=True)
        self.thread.start()
        self._broadcast_status()
        return True, ""

    def stop(self):
        with self._lock:
            if self.running_id is None:
                return False, "当前没有运行中的任务"
            ev = self.stop_event
        if ev:
            ev.set()
        return True, ""
