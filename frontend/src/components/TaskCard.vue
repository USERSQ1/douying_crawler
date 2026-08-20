<script setup>
import { reactive, computed } from 'vue'

const props = defineProps({
  task: { type: Object, required: true },
  state: { type: String, default: 'idle' },
  isRunning: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
})

const emit = defineEmits(['start', 'stop'])

const form = reactive({})
props.task.params.forEach(p => {
  form[p.key] = p.default ?? ''
})

const stateText = computed(() => ({
  idle: '就绪',
  running: '运行中',
  done: '已完成',
  error: '出错',
  stopped: '已停止',
}[props.state] || '就绪'))

const stateClass = computed(() => `state-${props.state}`)

function submit() {
  if (props.isRunning) {
    emit('stop', { id: props.task.id })
  } else {
    emit('start', { id: props.task.id, params: { ...form } })
  }
}
</script>

<template>
  <div class="glass card" :class="{ running: isRunning }">
    <div class="card-head">
      <div class="icon">{{ task.icon }}</div>
      <div class="head-text">
        <div class="name">{{ task.name }}</div>
        <div class="desc">{{ task.description }}</div>
      </div>
      <span class="badge" :class="stateClass">
        <span class="dot" :class="{ running: isRunning }"></span>
        {{ stateText }}
      </span>
    </div>

    <form class="fields" @submit.prevent="submit">
      <label v-for="p in task.params" :key="p.key" class="field">
        <span class="label">{{ p.label }}</span>
        <input
          v-model="form[p.key]"
          :type="p.type === 'number' ? 'number' : 'text'"
          :required="p.required"
          :disabled="isRunning || disabled"
          class="input"
        />
      </label>

      <button
        type="submit"
        class="run-btn"
        :class="{ stop: isRunning }"
        :disabled="disabled"
      >
        {{ isRunning ? '■ 停止采集' : '▶ 开始采集' }}
      </button>
    </form>
  </div>
</template>

<style scoped>
.card {
  padding: 20px;
  transition: transform 0.22s ease, border-color 0.22s ease, box-shadow 0.22s ease;
}
.card:hover { transform: translateY(-4px); }
.card.running {
  border-color: rgba(34, 211, 238, 0.5);
  box-shadow: 0 0 0 1px rgba(34, 211, 238, 0.2), 0 24px 60px -24px rgba(34, 211, 238, 0.4);
}

.card-head {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 18px;
}

.icon {
  width: 46px;
  height: 46px;
  flex: none;
  display: grid;
  place-items: center;
  font-size: 22px;
  border-radius: 13px;
  background: var(--grad);
  box-shadow: 0 8px 22px -8px rgba(167, 139, 250, 0.7);
}

.head-text { flex: 1; min-width: 0; }
.name { font-size: 16px; font-weight: 700; }
.desc { font-size: 12px; color: var(--muted); margin-top: 3px; }

.badge {
  flex: none;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 600;
  padding: 5px 10px;
  border-radius: 999px;
  color: var(--muted);
  background: rgba(148, 163, 184, 0.1);
  border: 1px solid var(--border);
}
.state-running { color: var(--cyan); border-color: rgba(34, 211, 238, 0.4); }
.state-done { color: var(--green); border-color: rgba(52, 211, 153, 0.4); }
.state-error { color: var(--red); border-color: rgba(248, 113, 113, 0.4); }
.state-stopped { color: var(--amber); border-color: rgba(251, 191, 36, 0.4); }

.fields { display: flex; flex-direction: column; gap: 12px; }

.field { display: flex; flex-direction: column; gap: 6px; }
.label { font-size: 12px; color: var(--muted); }

.input {
  width: 100%;
  padding: 10px 12px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: rgba(10, 14, 26, 0.55);
  color: var(--text);
  font-family: var(--font-mono);
  font-size: 13px;
  outline: none;
  transition: border-color 0.18s, box-shadow 0.18s;
}
.input:focus {
  border-color: rgba(34, 211, 238, 0.6);
  box-shadow: 0 0 0 3px rgba(34, 211, 238, 0.12);
}
.input:disabled { opacity: 0.5; cursor: not-allowed; }

.run-btn {
  margin-top: 4px;
  padding: 12px;
  border: none;
  border-radius: 11px;
  font-size: 14px;
  font-weight: 700;
  color: #04121a;
  cursor: pointer;
  background: var(--grad);
  background-size: 150% 150%;
  transition: transform 0.16s, box-shadow 0.16s, filter 0.16s;
}
.run-btn:hover:not(:disabled) {
  transform: translateY(-2px);
  filter: brightness(1.08);
  box-shadow: 0 12px 28px -10px rgba(34, 211, 238, 0.7);
}
.run-btn:disabled { opacity: 0.45; cursor: not-allowed; }
.run-btn.stop {
  background: linear-gradient(120deg, #f87171, #fbbf24);
  color: #1a0b06;
}
</style>
