<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import TaskCard from './components/TaskCard.vue'
import LogConsole from './components/LogConsole.vue'
import OutputPanel from './components/OutputPanel.vue'
import { FALLBACK_TASKS } from './tasks.js'

const tasks = ref([...FALLBACK_TASKS])
const status = ref({ running: null, tasks: {} })
const logs = ref([])
const wsConnected = ref(false)
const backendOnline = ref(false)

let ws = null
let retryTimer = null

const runningTask = computed(() => status.value.running)
const runningLabel = computed(() => {
  if (!runningTask.value) return '空闲'
  const t = tasks.value.find(t => t.id === runningTask.value)
  return t ? t.name : '运行中'
})

async function fetchTasks() {
  try {
    const data = await (await fetch('/api/tasks')).json()
    if (Array.isArray(data) && data.length) {
      tasks.value = data
      backendOnline.value = true
    }
  } catch (e) {
    // 后端未启动：保留兜底任务，界面照常显示采集卡片
    backendOnline.value = false
  }
}

async function fetchStatus() {
  try {
    status.value = await (await fetch('/api/status')).json()
    backendOnline.value = true
  } catch (e) { /* ignore */ }
}

function connectWS() {
  const url = (location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/ws'
  ws = new WebSocket(url)

  ws.onopen = () => { wsConnected.value = true; backendOnline.value = true }
  ws.onclose = () => {
    wsConnected.value = false
    scheduleReconnect()
  }
  ws.onerror = () => { ws.close() }
  ws.onmessage = (ev) => {
    try {
      const data = JSON.parse(ev.data)
      if (data.type === 'status') {
        status.value = { running: data.running, tasks: data.tasks || {} }
      } else if (data.type === 'log') {
        logs.value.push(data)
        if (logs.value.length > 2000) logs.value = logs.value.slice(-1500)
      }
    } catch (e) { /* ignore */ }
  }
}

function scheduleReconnect() {
  clearTimeout(retryTimer)
  retryTimer = setTimeout(connectWS, 2000)
}

function pushLog(id, level, message) {
  logs.value.push({
    type: 'log', task_id: id, level,
    message, ts: new Date().toLocaleTimeString('zh-CN', { hour12: false }),
  })
}

async function onStart({ id, params }) {
  try {
    const res = await fetch(`/api/tasks/${id}/start`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ params }),
    })
    if (!res.ok) {
      const err = await res.json().catch(() => ({}))
      pushLog(id, 'error', err.detail || '启动失败')
    }
  } catch (e) {
    pushLog(id, 'error', '无法连接后端，请先启动后端（python -m backend.server）')
  }
}

async function onStop({ id }) {
  try {
    await fetch(`/api/tasks/${id}/stop`, { method: 'POST' })
  } catch (e) {
    pushLog(id, 'error', '无法连接后端，停止失败')
  }
}

function clearLogs() {
  logs.value = []
}

onMounted(() => {
  fetchTasks()
  fetchStatus()
  connectWS()
})

onBeforeUnmount(() => {
  clearTimeout(retryTimer)
  if (ws) ws.close()
})
</script>

<template>
  <div class="grid-overlay"></div>

  <div class="page">
    <header class="hero">
      <div class="hero-text">
        <h1 class="title">抖音数据采集<span class="grad-text">控制台</span></h1>
        <p class="subtitle">在浏览器里驱动采集 · 实时日志 · 结果下载</p>
      </div>
      <div class="hero-status">
        <span class="pill" :class="{ on: !!runningTask }">
          <span class="dot" :class="{ running: !!runningTask }"></span>
          {{ runningLabel }}
        </span>
        <span class="pill ghost" :class="{ on: wsConnected }">
          <span class="dot conn" :class="{ on: wsConnected }"></span>
          {{ wsConnected ? '已连接' : '连接中' }}
        </span>
      </div>
    </header>

    <div v-if="!backendOnline" class="offline">
      <span class="offline-icon">⚠️</span>
      <div>
        <div class="offline-title">后端未连接 —— 无法开始采集</div>
        <div class="offline-tip">
          请先在「抖音采集工具」目录下运行
          <code>python -m backend.server</code>，然后刷新本页；开发模式需另开终端运行
          <code>npm run dev</code>。
        </div>
      </div>
    </div>

    <section class="cards">
      <TaskCard
        v-for="task in tasks"
        :key="task.id"
        :task="task"
        :state="status.tasks[task.id] || 'idle'"
        :is-running="runningTask === task.id"
        :disabled="!!runningTask && runningTask !== task.id"
        @start="onStart"
        @stop="onStop"
      />
    </section>

    <section class="bottom">
      <LogConsole :logs="logs" :tasks="tasks" @clear="clearLogs" />
      <OutputPanel :running="runningTask" />
    </section>
  </div>
</template>

<style scoped>
.page {
  max-width: 1280px;
  margin: 0 auto;
  padding: 40px 28px 60px;
}

.hero {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  flex-wrap: wrap;
  margin-bottom: 34px;
}

.title {
  font-size: clamp(30px, 4vw, 44px);
  font-weight: 800;
  letter-spacing: -0.5px;
  line-height: 1.1;
}

.subtitle {
  margin-top: 10px;
  color: var(--muted);
  font-size: 15px;
}

.hero-status { display: flex; gap: 12px; }

.pill {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  padding: 9px 16px;
  border-radius: 999px;
  font-size: 13px;
  font-weight: 600;
  color: var(--muted);
  background: var(--panel);
  border: 1px solid var(--border);
  backdrop-filter: blur(12px);
}
.pill.on { color: var(--text); border-color: rgba(52, 211, 153, 0.35); }

.dot.conn { background: var(--muted); }
.dot.conn.on { background: var(--green); box-shadow: 0 0 8px var(--green); }

.offline {
  display: flex;
  gap: 14px;
  align-items: flex-start;
  padding: 16px 18px;
  margin-bottom: 22px;
  border-radius: 14px;
  color: #fde68a;
  background: rgba(251, 191, 36, 0.08);
  border: 1px solid rgba(251, 191, 36, 0.35);
  backdrop-filter: blur(12px);
}
.offline-icon { font-size: 20px; line-height: 1.4; }
.offline-title { font-weight: 700; font-size: 14px; }
.offline-tip { margin-top: 4px; font-size: 13px; color: var(--muted); line-height: 1.6; }
.offline-tip code {
  font-family: var(--font-mono);
  padding: 1px 6px;
  border-radius: 6px;
  color: #fde68a;
  background: rgba(251, 191, 36, 0.12);
}

.cards {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(360px, 1fr));
  gap: 20px;
  margin-bottom: 24px;
}

.bottom {
  display: grid;
  grid-template-columns: 1.5fr 1fr;
  gap: 20px;
  align-items: start;
}

@media (max-width: 900px) {
  .bottom { grid-template-columns: 1fr; }
}
</style>
