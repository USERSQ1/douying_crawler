"""FastAPI 入口：REST 接口 + WebSocket 推送 + 静态托管前端构建产物。"""
import asyncio
import json
import os
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .core import OUTPUT_DIR, ensure_output_dir
from .manager import TASK_DEFS, ConnectionManager, TaskManager

conn = ConnectionManager()
manager = TaskManager(conn)


@asynccontextmanager
async def lifespan(app):
    conn.set_loop(asyncio.get_event_loop())
    yield


app = FastAPI(title="抖音数据采集控制台", lifespan=lifespan)

# 本地工具，放开跨域以便 Vite 开发服务器（5173）直连
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class StartRequest(BaseModel):
    params: dict = {}


# ---------------------------------------------------------------------------
# REST 接口
# ---------------------------------------------------------------------------
@app.get("/api/tasks")
def list_tasks():
    return TASK_DEFS


@app.get("/api/status")
def status():
    return manager.status()


@app.post("/api/tasks/{task_id}/start")
def start_task(task_id: str, req: StartRequest):
    ok, msg = manager.start(task_id, req.params)
    if not ok:
        raise HTTPException(status_code=409, detail=msg)
    return {"ok": True}


@app.post("/api/tasks/{task_id}/stop")
def stop_task(task_id: str):
    ok, msg = manager.stop()
    if not ok:
        raise HTTPException(status_code=409, detail=msg)
    return {"ok": True}


@app.get("/api/outputs")
def list_outputs():
    ensure_output_dir()
    files = []
    for name in os.listdir(OUTPUT_DIR):
        path = os.path.join(OUTPUT_DIR, name)
        if os.path.isfile(path):
            files.append({
                "name": name,
                "size": os.path.getsize(path),
                "mtime": time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(os.path.getmtime(path))),
            })
    files.sort(key=lambda f: f["name"], reverse=True)
    return files


@app.get("/api/outputs/{name}")
def download_output(name: str):
    if "/" in name or "\\" in name or name.startswith("."):
        raise HTTPException(status_code=400, detail="非法文件名")
    path = os.path.join(OUTPUT_DIR, name)
    if not os.path.isfile(path):
        raise HTTPException(status_code=404, detail="文件不存在")
    return FileResponse(path, filename=name)


# ---------------------------------------------------------------------------
# WebSocket：登录即回放当前状态与近期日志，之后实时推送
# ---------------------------------------------------------------------------
@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await conn.connect(ws)
    try:
        await ws.send_text(json.dumps({"type": "status", **manager.status()}, ensure_ascii=False))
        for task in TASK_DEFS:
            for entry in manager.get_recent_logs(task["id"]):
                await ws.send_text(json.dumps(entry, ensure_ascii=False))

        while True:
            await ws.receive_text()  # 保持连接，同时探测客户端断开
    except WebSocketDisconnect:
        conn.disconnect(ws)
    except Exception:
        conn.disconnect(ws)


# ---------------------------------------------------------------------------
# 生产模式：托管前端构建产物 frontend/dist（npm run build 后一条命令跑通）
# ---------------------------------------------------------------------------
_DIST_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "frontend", "dist")
if os.path.isdir(_DIST_DIR):
    app.mount("/", StaticFiles(directory=_DIST_DIR, html=True), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.server:app", host="0.0.0.0", port=8000, reload=False)
