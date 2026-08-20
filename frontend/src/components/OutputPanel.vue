<script setup>
import { ref, watch, onMounted } from 'vue'

const props = defineProps({
  running: { type: String, default: null },
})

const files = ref([])
const loading = ref(false)

async function refresh() {
  loading.value = true
  try {
    files.value = await (await fetch('/api/outputs')).json()
  } catch (e) {
    files.value = []
  } finally {
    loading.value = false
  }
}

function fmtSize(bytes) {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / 1024 / 1024).toFixed(2) + ' MB'
}

const href = (name) => '/api/outputs/' + encodeURIComponent(name)

let prevRunning = props.running
watch(() => props.running, (val) => {
  // 任务结束后自动刷新文件列表
  if (prevRunning && !val) refresh()
  prevRunning = val
})

onMounted(refresh)
</script>

<template>
  <div class="glass output">
    <div class="output-head">
      <span class="title">📁 结果文件</span>
      <button class="refresh" :disabled="loading" @click="refresh">
        {{ loading ? '刷新中…' : '刷新' }}
      </button>
    </div>

    <div class="output-body">
      <div v-if="!files.length" class="empty">
        暂无结果文件，采集完成后 CSV 会出现在这里。
      </div>

      <div v-for="f in files" :key="f.name" class="file">
        <div class="file-info">
          <span class="file-icon">📄</span>
          <div class="meta">
            <div class="fname" :title="f.name">{{ f.name }}</div>
            <div class="fsub">{{ fmtSize(f.size) }} · {{ f.mtime }}</div>
          </div>
        </div>
        <a class="dl" :href="href(f.name)" download>下载</a>
      </div>
    </div>
  </div>
</template>

<style scoped>
.output {
  display: flex;
  flex-direction: column;
  overflow: hidden;
  min-height: 380px;
  max-height: 520px;
}

.output-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 16px;
  border-bottom: 1px solid var(--border);
}
.title { font-size: 14px; font-weight: 600; }

.refresh {
  padding: 6px 14px;
  font-size: 12px;
  font-weight: 600;
  color: var(--cyan);
  background: rgba(34, 211, 238, 0.08);
  border: 1px solid rgba(34, 211, 238, 0.3);
  border-radius: 9px;
  cursor: pointer;
  transition: background 0.15s;
}
.refresh:hover:not(:disabled) { background: rgba(34, 211, 238, 0.16); }
.refresh:disabled { opacity: 0.5; cursor: default; }

.output-body {
  flex: 1;
  overflow-y: auto;
  padding: 10px 14px;
}

.empty { padding: 30px 6px; color: var(--muted); font-size: 13px; text-align: center; }

.file {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 10px;
  border-radius: 11px;
  transition: background 0.15s;
}
.file:hover { background: rgba(148, 163, 184, 0.07); }

.file-info { display: flex; align-items: center; gap: 12px; min-width: 0; }
.file-icon { font-size: 20px; }
.meta { min-width: 0; }
.fname {
  font-size: 13px;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 260px;
}
.fsub { font-size: 11px; color: var(--muted); margin-top: 3px; }

.dl {
  flex: none;
  padding: 6px 14px;
  font-size: 12px;
  font-weight: 600;
  color: var(--green);
  text-decoration: none;
  border: 1px solid rgba(52, 211, 153, 0.35);
  border-radius: 9px;
  transition: background 0.15s;
}
.dl:hover { background: rgba(52, 211, 153, 0.12); }
</style>
