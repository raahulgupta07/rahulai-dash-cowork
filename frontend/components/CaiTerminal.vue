<!--
  CaiTerminal — the one terminal surface for the whole app.

  Scout's face, enlarged: the same dark screen (#191510) + cyan accent as CaiRobot,
  with mac window chrome, glyph rows, a blinking cursor, and an optional status bar.
  Replaces the hand-rolled warm-dark terminals (AgentSyncLog, ConnectorsConnectCli,
  StudioRobotDock, AgentTrainingFlow, studio train-log).

  Usage:
    <CaiTerminal :lines="lines" title="agent — sync" status-left="2/4 tables" status-right="0:09" />

  Props:
    lines       — [{ key?, ts?, level, msg, table?, rows? }]  level: step|ok|active|warn|error
    title       — centered titlebar text (mac chrome). '' hides the centered title.
    statusLeft  — bottom-left status text (omit → no status bar)
    statusRight — bottom-right status text
    boot        — empty-state line while lines is []
    maxHeight   — body max-height px (default 300)
    autoscroll  — pin to bottom as lines grow (default true)
-->
<template>
  <div class="cait">
    <div class="cait-bar">
      <span class="cait-lights"><i class="r" /><i class="y" /><i class="g" /></span>
      <span v-if="title" class="cait-title">{{ title }}</span>
      <slot name="bar-right" />
    </div>

    <div ref="bodyEl" class="cait-body" :style="{ maxHeight: maxHeight + 'px' }">
      <div v-if="!lines || !lines.length" class="cait-boot">{{ boot }}</div>
      <div
        v-for="(ln, i) in (lines || [])"
        :key="ln.key ?? i"
        class="cait-row"
        :class="'lvl-' + (ln.level || 'step')"
      >
        <span v-if="ln.ts" class="cait-ts">{{ ln.ts }}</span>
        <span class="cait-gly" :class="ln.tool ? 'tool' : (ln.level || 'step')">{{ ln.tool ? '●' : glyph(ln.level) }}</span>
        <span class="cait-msg" :class="{ 'cait-msg-tool': ln.tool, 'cait-msg-sub': ln.sub }">
          <template v-if="ln.table"><span class="cait-tbl">{{ ln.table }}</span><span class="cait-sep">  ·  </span></template>{{ ln.msg }}<template v-if="ln.kpi != null"><span class="cait-sep">  ·  </span><span class="cait-kpi">{{ ln.kpi }}</span></template><template v-if="ln.rows != null"><span class="cait-sep">  ·  </span><span class="cait-dim">{{ fmtRows(ln.rows) }}</span></template>
          <span v-if="(ln.level === 'active') && i === lastActive" class="cait-cursor" />
        </span>
      </div>
    </div>

    <div v-if="statusLeft || statusRight || $slots.status" class="cait-status">
      <span class="cait-sl"><slot name="status">{{ statusLeft }}</slot></span>
      <span class="cait-sr">{{ statusRight }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch, nextTick } from 'vue'

type Line = { key?: string | number; ts?: string; level?: string; msg: string; table?: string; rows?: number | null; tool?: boolean; kpi?: string; sub?: boolean }

const props = withDefaults(defineProps<{
  lines?: Line[]
  title?: string
  statusLeft?: string
  statusRight?: string
  boot?: string
  maxHeight?: number
  autoscroll?: boolean
}>(), {
  lines: () => [],
  title: '',
  statusLeft: '',
  statusRight: '',
  boot: 'starting…',
  maxHeight: 300,
  autoscroll: true,
})

const bodyEl = ref<HTMLElement | null>(null)

const lastActive = computed(() => {
  const ls = props.lines || []
  for (let i = ls.length - 1; i >= 0; i--) if (ls[i].level === 'active') return i
  return -1
})

function glyph(level?: string): string {
  return ({ step: '▸', ok: '✓', active: '⟳', warn: '◦', error: '✕' } as Record<string, string>)[level || 'step'] || '◦'
}
function fmtRows(n: number): string {
  try { return `${Number(n).toLocaleString()} rows` } catch { return `${n} rows` }
}

watch(() => (props.lines || []).length, (grew, was) => {
  if (props.autoscroll && grew > (was || 0)) {
    nextTick(() => { const e = bodyEl.value; if (e) e.scrollTop = e.scrollHeight })
  }
})
</script>

<style scoped>
.cait {
  --screen: #191510; --screen2: #1F1811; --edge: #0d0a07;
  --cyan: #33C6D6; --green: #5FBF86; --amber: #E0A44B; --red: #E06A55;
  --ink: #CFC6B6; --dim: #6D6455; --tbl: #E0B872;
  border-radius: 13px; overflow: hidden; border: 1px solid var(--edge);
  background: linear-gradient(180deg, #17120D, var(--screen2));
}
.cait-bar {
  position: relative; display: flex; align-items: center; gap: 7px;
  padding: 8px 12px; border-bottom: 1px solid #2b2119;
}
.cait-lights { display: flex; gap: 7px; }
.cait-lights i { width: 10px; height: 10px; border-radius: 50%; }
.cait-lights .r { background: #ED6A5E; } .cait-lights .y { background: #F4BF4F; } .cait-lights .g { background: #61C554; }
.cait-title {
  position: absolute; left: 0; right: 0; text-align: center; pointer-events: none;
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 11px; color: #c9bdaa;
}
.cait-body {
  background: radial-gradient(120% 80% at 50% -10%, #23201a 0%, var(--screen) 45%, #14110d 100%);
  padding: 13px 15px 15px; overflow: auto;
  font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 12px; line-height: 1.85;
}
.cait-body::-webkit-scrollbar { width: 8px; }
.cait-body::-webkit-scrollbar-thumb { background: #332c22; border-radius: 8px; }
.cait-boot { color: var(--dim); }
.cait-row { display: flex; gap: 9px; white-space: pre-wrap; word-break: break-word; }
.cait-ts { color: var(--dim); flex: none; user-select: none; font-variant-numeric: tabular-nums; }
.cait-gly { flex: none; width: 12px; text-align: center; user-select: none; }
.cait-gly.step { color: #a89e8c; }
.cait-gly.ok { color: var(--green); }
.cait-gly.active { color: var(--cyan); display: inline-block; animation: cait-spin 1s linear infinite; }
.cait-gly.warn { color: var(--amber); }
.cait-gly.error { color: var(--red); }
.cait-msg { flex: 1; min-width: 0; color: var(--ink); }
.cait-tbl { color: var(--tbl); }
.cait-sep { color: var(--dim); }
.cait-dim { color: var(--dim); }
.cait-kpi { color: #fff; font-weight: 600; }
.cait-gly.tool { color: var(--cyan); }
.cait-msg-tool { color: var(--cyan); font-weight: 600; }
.cait-msg-sub { color: var(--dim); }
.cait-row.lvl-active .cait-msg { color: #f0dcc0; }
.cait-cursor {
  display: inline-block; width: 7px; height: 13px; background: var(--cyan);
  margin-left: 2px; vertical-align: -2px; animation: cait-blink 1s steps(1) infinite;
}
.cait-status {
  display: flex; justify-content: space-between; align-items: center;
  padding: 7px 13px; border-top: 1px solid #2b2119;
  font-family: ui-monospace, Menlo, monospace; font-size: 10.5px; color: var(--dim);
}
.cait-sr { color: var(--cyan); font-variant-numeric: tabular-nums; }
@keyframes cait-spin { to { transform: rotate(360deg); } }
@keyframes cait-blink { 50% { opacity: 0; } }
@media (prefers-reduced-motion: reduce) { .cait-gly.active, .cait-cursor { animation: none; } }
</style>
