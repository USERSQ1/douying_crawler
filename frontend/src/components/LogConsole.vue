<script setup>
import { ref, computed, watch, nextTick } from 'vue'

const props = defineProps({
  logs: { type: Array, default: () => [] },
  tasks: { type: Array, default: () => [] },
})

const emit = defineEmits(['clear'])

const body = ref(null)

const nameMap = computed(() =>
  Object.fromEntries(props.tasks.map(t => [t.id, t.name]))
)

const levelColor = {
  info: 'var(--text)',
  success: 'var(--green)',
  warning: 'var(--amber)',
  error: 'var(--red)',
}

watch(() => props.logs.length, async () => {
  await nextTick()
  if (body.value) body.value.scrollTop = body.value.scrollHeight
})
</script>

<template>
  <div class="glass console">
    <div class="console-head">
      <div class="dots">
        <span class="d red"></span>
        <span class="d yellow"></span>
        <span class="d green"></span>
      </div>
      <span class="title">实时日志</span>
      <span class="count">{{ logs.length }}</span>
      <button class="clear" @click="emit('clear')">清空</button>
    </div>

    <div ref="body" class="console-body">
      <div v-if="!logs.length" class="empty">
        <span class="cursor">▊</span> 等待任务启动，日志将在这里实时滚动…
      </div>

      <div v-for="(log, i) in logs" :key="i" class="line">
        <span class="time">{{ log.ts }}</span>
        <span class="tag">{{ nameMap[log.task_id] || log.task_id }}</span>
        <span class="msg" :style="{ color: levelColor[log.level] || 'var(--text)' }">
          {{ log.message }}
        </span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.console {
  display: flex;
  flex-direction: column;
  overflow: hidden;
  min-height: 380px;
}

.console-head {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  border-bottom: 1px solid var(--border);
  background: rgba(10, 14, 26, 0.4);
}

.dots { display: flex; gap: 7px; }
.d { width: 11px; height: 11px; border-radius: 50%; }
.d.red { background: #f87171; }
.d.yellow { background: #fbbf24; }
.d.green { background: #34d399; }

.title { font-size: 13px; font-weight: 600; }
.count { font-size: 11px; color: var(--muted); }
.clear {
  margin-left: auto;
  padding: 4px 12px;
  font-size: 12px;
  color: var(--muted);
  background: transparent;
  border: 1px solid var(--border);
  border-radius: 8px;
  cursor: pointer;
  transition: color 0.15s, border-color 0.15s;
}
.clear:hover { color: var(--text); border-color: rgba(148, 163, 184, 0.4); }

.console-body {
  flex: 1;
  overflow-y: auto;
  padding: 14px 16px;
  font-family: var(--font-mono);
  font-size: 12.5px;
  line-height: 1.75;
}

.empty { color: var(--muted); }
.cursor { color: var(--cyan); animation: blink 1s steps(2) infinite; }
@keyframes blink { 50% { opacity: 0; } }

.line {
  display: flex;
  gap: 10px;
  align-items: baseline;
  padding: 1px 0;
  word-break: break-word;
}
.line:hover { background: rgba(148, 163, 184, 0.05); }

.time { flex: none; color: var(--muted); opacity: 0.7; }
.tag {
  flex: none;
  padding: 1px 8px;
  font-size: 11px;
  border-radius: 6px;
  color: var(--cyan);
  background: rgba(34, 211, 238, 0.1);
  border: 1px solid rgba(34, 211, 238, 0.2);
}
.msg { white-space: pre-wrap; }
</style>
