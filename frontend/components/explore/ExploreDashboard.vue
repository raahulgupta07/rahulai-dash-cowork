<template>
  <div class="ex-root" :class="{ 'ex-fs': isFullscreen }">
    <!-- chrome: controls + filter bar -->
    <div class="ex-chrome">
      <div class="ex-controls">
        <!-- time-range picker -->
        <div class="ex-pickr" @click="cycleTimeRange">
          📅 {{ activeTimeRange.label }}
          <span class="ex-mut">▾</span>
        </div>

        <!-- compare toggle -->
        <div class="ex-cmp" @click="toggleCompare">
          <div class="ex-sw" :class="{ on: compare }"></div>
          Comparing <span class="ex-mut">vs previous period</span>
        </div>

        <!-- explore / pivot segmented -->
        <div class="ex-seg">
          <button :class="{ on: view === 'explore' }" @click="setView('explore')">📊 Explore</button>
          <button :class="{ on: view === 'pivot' }" @click="setView('pivot')">▦ Pivot</button>
        </div>

        <!-- chrome: share + expand (parity with the classic dashboard frame) -->
        <div class="ex-chrome-actions">
          <button class="ex-cbtn" title="Copy a link to this view" @click="shareView">↗ Share</button>
          <button class="ex-cbtn" :title="isFullscreen ? 'Exit full screen' : 'Full screen'" @click="toggleFullscreen">
            {{ isFullscreen ? '⤡ Exit' : '⛶ Expand' }}
          </button>
        </div>
      </div>

      <div class="ex-filterbar">
        <span class="ex-flbl">Filters</span>
        <span v-if="!filters.length" class="ex-fnone">No filters — click any leaderboard row to slice</span>
        <span
          v-for="(f, i) in filters"
          :key="i"
          class="ex-fchip"
        >
          {{ f.label }}: <b>{{ f.value }}</b>
          <span class="ex-fx" title="remove" @click="removeFilter(f)">✕</span>
        </span>
      </div>
    </div>

    <!-- board -->
    <div class="ex-board">
      <!-- KPI rail -->
      <div class="ex-kpis" :class="{ cmp: compare }">
        <template v-if="loadingKpis">
          <div v-for="n in Math.max(measures.length, 4)" :key="'ks' + n" class="ex-kpi-skel"></div>
        </template>
        <template v-else>
          <div
            v-for="m in measures"
            :key="m.key"
            class="ex-kpi"
            :class="{ on: m.key === activeMeasureKey }"
            @click="setActiveMeasure(m.key)"
          >
            <div class="ex-kpi-n">{{ m.label }}</div>
            <div class="ex-kpi-v">{{ fmtValue(kpiFor(m.key).value, m.format) }}</div>
            <div
              v-if="compare"
              class="ex-kpi-d"
              :class="deltaDir(kpiFor(m.key).delta)"
            >
              {{ deltaArrow(kpiFor(m.key).delta) }} {{ deltaLabel(kpiFor(m.key).delta) }}
              <span class="ex-mut">vs prev</span>
            </div>
            <svg class="ex-spark" viewBox="0 0 220 30" preserveAspectRatio="none">
              <path
                :d="sparkPath(kpiFor(m.key).spark, 220, 28)"
                fill="none"
                :stroke="m.key === activeMeasureKey ? 'var(--accent)' : 'var(--ink-3)'"
                stroke-width="1.8"
              />
            </svg>
          </div>
        </template>
      </div>

      <!-- Explore view: leaderboards -->
      <div v-if="view === 'explore'" class="ex-lb-wrap">
        <div class="ex-lb-head">
          <span class="ex-lb-m">Showing <b>{{ activeMeasureLabel }}</b> by dimension</span>
          <button class="ex-explain-all" @click="openExplain(null)">⌬ Explain movers</button>
        </div>

        <!-- loading -->
        <div v-if="loadingBoards" class="ex-lb-grid">
          <div v-for="n in Math.max(dimensions.length, 3)" :key="'bs' + n" class="ex-lb-skel"></div>
        </div>

        <!-- empty / failed -->
        <div v-else-if="!boards.length" class="ex-board-empty">
          Couldn't load leaderboards for this measure.
          <div class="ex-board-empty-hint">Adjust the time range or clear a filter and try again.</div>
        </div>

        <!-- boards -->
        <div v-else class="ex-lb-grid">
          <div v-for="(b, bi) in boards" :key="bi" class="ex-lb">
            <div class="ex-lb-h">
              <span>{{ b.label }}</span>
              <span class="ex-lb-u">{{ b.unit }}</span>
            </div>
            <div v-if="!b.rows.length" class="ex-lb-emptyrow">No rows</div>
            <div
              v-for="(r, ri) in b.rows"
              :key="ri"
              class="ex-row"
              :class="{ sel: isSelected(b, r) }"
              @click="toggleFilter(b, r)"
            >
              <span class="ex-track" :style="{ width: barPct(r.value, b.max) + '%' }"></span>
              <span class="ex-nm">{{ r.name }}</span>
              <span
                v-if="compare"
                class="ex-mv"
                :class="deltaDir(r.delta)"
              >{{ deltaArrow(r.delta) }}{{ deltaLabel(r.delta) }}</span>
              <span class="ex-val">{{ fmtValue(r.value, activeMeasure?.format) }}</span>
            </div>
            <div class="ex-exp" @click="openExplain(b)">⌬ Explain {{ b.label }} movers</div>
          </div>
        </div>
      </div>

      <!-- Pivot view -->
      <div v-else class="ex-pivot">
        <PivotView
          :data-source-id="dataSourceId"
          :measure-sql="activeMeasure?.measure_sql || ''"
          :dimensions="dimensions"
        />
      </div>
    </div>

    <!-- Explain dock -->
    <div class="ex-dock">
      <div class="ex-card">
        <ExplainPanel
          v-if="explainOpen"
          :data-source-id="dataSourceId"
          :measure="activeMeasureKey"
          :measure-sql="activeMeasure?.measure_sql || ''"
          :measure-label="activeMeasureLabel"
          :dimensions="explainDimensions"
          :time-range="activeTimeRange"
          @filter="onExplainFilter"
        />
        <div v-else class="ex-explain-empty">
          <div class="ex-ic-exp">⌬</div>
          Press <span class="ex-kbd">E</span> or use “Explain movers” to decompose the change by dimension.
          <div style="margin-top: 12px">
            <button class="ex-explain-btn" @click="openExplain(null)">⌬ Explain {{ activeMeasureLabel }} movers</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount, watch } from 'vue'
import { useMyFetch } from '~/composables/useMyFetch'
// Explicit imports — components/explore/* whose filename doesn't start with "Explore"
// auto-register with an "Explore" prefix, so we import these two directly.
import ExplainPanel from './ExplainPanel.vue'
import PivotView from './PivotView.vue'

interface DimRef { table: string; column: string; label?: string }
interface Measure { key: string; label: string; measure_sql: string; agg: string; format: string }
interface Filter { table: string; column: string; label: string; value: string }
interface BoardRow { name: string; value: number; delta: number }
interface Board { table: string; column: string; label: string; unit: string; rows: BoardRow[]; max: number }
interface Kpi { value: number; delta: number; spark: number[] }

const props = defineProps<{
  dataSourceId: string
  spec: {
    measures?: any[]
    dimensions?: DimRef[]
    time_dim?: string
    default_compare?: boolean
  }
}>()

// ---- normalize spec ------------------------------------------------------
const measures = computed<Measure[]>(() =>
  (props.spec?.measures || []).map((m: any, i: number) => {
    if (typeof m === 'string') return { key: m, label: m, measure_sql: '', agg: 'sum', format: '' }
    const key = m.key || m.name || m.id || `m${i}`
    return {
      key,
      label: m.label || m.name || key,
      measure_sql: m.measure_sql || m.sql || '',
      agg: m.agg || m.aggregation || 'sum',
      format: m.format || m.fmt || '',
    }
  }),
)

const dimensions = computed<DimRef[]>(() =>
  (props.spec?.dimensions || []).map((d: any) => ({
    table: d.table,
    column: d.column,
    label: d.label || d.column || `${d.table}.${d.column}`,
  })),
)

// ---- state ---------------------------------------------------------------
const TIME_RANGES = [
  { key: 'all', label: 'All time' },
  { key: '24h', label: 'Last 24h' },
  { key: '7d', label: 'Last 7 days' },
  { key: '30d', label: 'Last 30 days' },
]
// Default to All time — data is often historical (a "Last 7 days" default silently
// filters out every row and the whole board reads 0). All time always shows data.
const timeRangeIdx = ref(0)
const activeTimeRange = computed(() => TIME_RANGES[timeRangeIdx.value])

// Build the {column,start,end} payload the engine expects. 'all' → no filter.
function timeRangePayload(): Record<string, any> {
  const key = activeTimeRange.value.key
  const col = (props.spec as any)?.time_dim?.column
  if (key === 'all' || !col) return {}
  const end = new Date()
  const start = new Date(end)
  if (key === '24h') start.setDate(end.getDate() - 1)
  else if (key === '7d') start.setDate(end.getDate() - 7)
  else if (key === '30d') start.setDate(end.getDate() - 30)
  const iso = (d: Date) => d.toISOString().slice(0, 10)
  return { column: col, start: iso(start), end: iso(end) }
}
// The metrics-view's shared fact table (all dimensions live on it).
function factTable(): string {
  return (dimensions.value[0]?.table) || (props.spec as any)?.time_dim?.table || ''
}
const isFullscreen = ref(false)

const activeMeasureKey = ref('')
const compare = ref(!!props.spec?.default_compare)
const view = ref<'explore' | 'pivot'>('explore')
const filters = ref<Filter[]>([])

const kpis = ref<Record<string, Kpi>>({})
const boards = ref<Board[]>([])
const loadingKpis = ref(false)
const loadingBoards = ref(false)

const explainOpen = ref(false)
const explainDim = ref<Board | null>(null)

const activeMeasure = computed(() => measures.value.find((m) => m.key === activeMeasureKey.value) || measures.value[0])
const activeMeasureLabel = computed(() => activeMeasure.value?.label || 'measure')

// Dimensions passed to the Explain panel: a single dim when opened from a board,
// otherwise the whole list (global Explain).
const explainDimensions = computed<DimRef[]>(() => {
  if (explainDim.value) return [{ table: explainDim.value.table, column: explainDim.value.column, label: explainDim.value.label }]
  return dimensions.value
})

// ---- formatting helpers --------------------------------------------------
function fmtValue(v: number, fmt?: string): string {
  if (v == null || isNaN(v)) return '—'
  if (fmt === '$') return '$' + Math.round(v).toLocaleString()
  if (fmt === '%') return v.toFixed(2) + '%'
  if (fmt === 'k') return v >= 1000 ? (v / 1000).toFixed(v >= 100000 ? 0 : 1) + 'k' : String(v)
  return Math.round(v).toLocaleString()
}
function sparkPath(arr: number[], w: number, h: number): string {
  const a = arr && arr.length ? arr : [0, 0]
  const mn = Math.min(...a)
  const mx = Math.max(...a)
  const r = mx - mn || 1
  return a
    .map((v, i) => `${i ? 'L' : 'M'}${((i / (a.length - 1 || 1)) * w).toFixed(1)},${(h - ((v - mn) / r) * h).toFixed(1)}`)
    .join(' ')
}
function barPct(value: number, max: number): string {
  if (!max) return '0'
  return ((value / max) * 100).toFixed(1)
}
function deltaDir(d: number) { return (d ?? 0) >= 0 ? 'up' : 'down' }
function deltaArrow(d: number) { return (d ?? 0) >= 0 ? '▲' : '▼' }
function deltaLabel(d: number) {
  const v = d ?? 0
  return `${v >= 0 ? '+' : ''}${v}%`
}
function kpiFor(key: string): Kpi {
  return kpis.value[key] || { value: 0, delta: 0, spark: [] }
}
function isSelected(b: Board, r: BoardRow) {
  return filters.value.some((f) => f.table === b.table && f.column === b.column && f.value === r.name)
}

// ---- data fetching -------------------------------------------------------
function filterPayload() {
  return filters.value.map((f) => ({ table: f.table, column: f.column, value: f.value }))
}

async function fetchKpis() {
  if (!props.dataSourceId || !measures.value.length) return
  loadingKpis.value = true
  try {
    const { data, error } = await useMyFetch<any>('/explore/kpis', {
      method: 'POST',
      body: {
        data_source_id: props.dataSourceId,
        measures: measures.value.map((m) => ({ key: m.key, measure_sql: m.measure_sql })),
        table: factTable(),
        time_range: timeRangePayload(),
        compare: compare.value,
        filters: filterPayload(),
      },
    })
    const payload = (!error?.value && (data?.value as any)) || null
    const next: Record<string, Kpi> = {}
    for (const row of payload?.kpis || []) {
      const key = row.key || row.measure
      if (!key) continue
      next[key] = {
        value: Number(row.value ?? 0),
        delta: Number(row.delta ?? 0),
        spark: (row.spark || row.series || []).map((n: any) => Number(n) || 0),
      }
    }
    kpis.value = next
  } catch {
    kpis.value = {}
  } finally {
    loadingKpis.value = false
  }
}

async function fetchLeaderboards() {
  if (!props.dataSourceId || !activeMeasure.value) return
  loadingBoards.value = true
  try {
    const { data, error } = await useMyFetch<any>('/explore/leaderboards', {
      method: 'POST',
      body: {
        data_source_id: props.dataSourceId,
        measure: activeMeasure.value.key,
        measure_sql: activeMeasure.value.measure_sql,
        dimensions: dimensions.value.map((d) => ({ table: d.table, column: d.column })),
        time_range: timeRangePayload(),
        compare: compare.value,
        filters: filterPayload(),
      },
    })
    const payload = (!error?.value && (data?.value as any)) || null
    const rawBoards = payload?.groups || payload?.boards || payload?.dimensions || []
    boards.value = rawBoards.map((b: any) => {
      const rows: BoardRow[] = (b.rows || []).map((r: any) => ({
        name: r.name ?? r.label ?? r[0] ?? '—',
        value: Number(r.value ?? r[1] ?? 0),
        delta: Number(r.delta ?? r[2] ?? 0),
      }))
      const max = rows.reduce((mx, r) => Math.max(mx, r.value), 0)
      const dimMeta = dimensions.value.find((d) => d.table === b.table && d.column === b.column)
      return {
        table: b.table ?? dimMeta?.table ?? '',
        column: b.column ?? dimMeta?.column ?? '',
        label: b.label ?? dimMeta?.label ?? b.column ?? '—',
        unit: b.unit || activeMeasureLabel.value.toLowerCase(),
        rows,
        max,
      }
    })
  } catch {
    boards.value = []
  } finally {
    loadingBoards.value = false
  }
}

function refetchAll() {
  fetchKpis()
  fetchLeaderboards()
}

// ---- interactions --------------------------------------------------------
function setActiveMeasure(key: string) {
  if (activeMeasureKey.value === key) return
  activeMeasureKey.value = key
  fetchLeaderboards()
}

function toggleFilter(b: Board, r: BoardRow) {
  const idx = filters.value.findIndex((f) => f.table === b.table && f.column === b.column && f.value === r.name)
  if (idx >= 0) filters.value.splice(idx, 1)
  else filters.value.push({ table: b.table, column: b.column, label: b.label, value: r.name })
  refetchAll()
}

function removeFilter(f: Filter) {
  const idx = filters.value.findIndex((x) => x.table === f.table && x.column === f.column && x.value === f.value)
  if (idx >= 0) filters.value.splice(idx, 1)
  refetchAll()
}

function onExplainFilter(payload: { table: string; column: string; label: string; value: string }) {
  const exists = filters.value.some((f) => f.table === payload.table && f.column === payload.column && f.value === payload.value)
  if (!exists) filters.value.push({ ...payload })
  refetchAll()
}

function cycleTimeRange() {
  timeRangeIdx.value = (timeRangeIdx.value + 1) % TIME_RANGES.length
  refetchAll()
}

function toggleCompare() {
  compare.value = !compare.value
  refetchAll()
}

function setView(v: 'explore' | 'pivot') {
  view.value = v
}

function toggleFullscreen() {
  isFullscreen.value = !isFullscreen.value
}

async function shareView() {
  try {
    const url = typeof window !== 'undefined' ? window.location.href : ''
    if (url && navigator?.clipboard?.writeText) {
      await navigator.clipboard.writeText(url)
    }
  } catch {
    /* clipboard blocked — no-op */
  }
}

function openExplain(b: Board | null) {
  explainDim.value = b
  explainOpen.value = true
}

// ---- keyboard: "E" opens Explain -----------------------------------------
function onKeydown(e: KeyboardEvent) {
  const tag = (document.activeElement?.tagName || '').toUpperCase()
  if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return
  if (e.key === 'e' || e.key === 'E') openExplain(null)
}

// ---- lifecycle -----------------------------------------------------------
watch(
  () => measures.value.map((m) => m.key).join('|'),
  () => {
    if (!measures.value.find((m) => m.key === activeMeasureKey.value)) {
      activeMeasureKey.value = measures.value[0]?.key || ''
    }
  },
  { immediate: true },
)

onMounted(() => {
  refetchAll()
  window.addEventListener('keydown', onKeydown)
})
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
})
</script>

<style scoped>
.ex-chrome-actions {
  margin-left: auto;
  display: inline-flex;
  gap: 6px;
}
.ex-cbtn {
  border: 1px solid var(--line-2);
  background: var(--panel);
  color: var(--ink-2);
  border-radius: 8px;
  padding: 6px 11px;
  font-size: 12px;
  font-weight: 650;
  cursor: pointer;
  font-family: var(--sans);
}
.ex-cbtn:hover {
  border-color: var(--accent);
  color: var(--accent-ink);
}
.ex-root.ex-fs {
  position: fixed;
  inset: 0;
  z-index: 200;
  overflow: auto;
  background: var(--bg);
}

.ex-root {
  --accent: #2f6feb;
  --accent-ink: #1e50c0;
  --accent-wash: #eaf1fe;
  --bg: #f7f8fa;
  --panel: #ffffff;
  --panel-2: #f7f8fa;
  --line: #e6e8ec;
  --line-2: #d4d8de;
  --ink: #1c1e22;
  --ink-2: #4a5058;
  --ink-3: #8a9099;
  --up: #2e7d5b;
  --up-wash: #e4f1ea;
  --down: #c24545;
  --down-wash: #fbe4e4;
  --bar-track: #eef1f5;
  --shadow: 0 1px 2px rgba(31, 35, 40, 0.05), 0 10px 30px rgba(31, 35, 40, 0.06);
  --sans: 'Hanken Grotesk', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  font-family: var(--sans);
  color: var(--ink);
  font-size: 13px;
  line-height: 1.45;
  width: 100%;
}

/* chrome */
.ex-chrome {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 14px 14px 0 0;
  box-shadow: var(--shadow);
  border-bottom: none;
}
.ex-controls {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 16px;
  border-bottom: 1px solid var(--line);
  flex-wrap: wrap;
}
.ex-pickr {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  border: 1px solid var(--line-2);
  border-radius: 8px;
  padding: 6px 11px;
  font-size: 12px;
  font-weight: 650;
  cursor: pointer;
  background: var(--panel-2);
  user-select: none;
}
.ex-pickr:hover { border-color: var(--accent); }
.ex-mut { color: var(--ink-3); font-weight: 600; }
.ex-cmp {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  font-size: 12px;
  font-weight: 650;
  cursor: pointer;
  padding: 6px 10px;
  border-radius: 8px;
  user-select: none;
}
.ex-sw {
  width: 34px;
  height: 19px;
  border-radius: 20px;
  background: var(--line-2);
  position: relative;
  transition: background 0.16s;
}
.ex-sw.on { background: var(--accent); }
.ex-sw::after {
  content: '';
  position: absolute;
  top: 2px;
  left: 2px;
  width: 15px;
  height: 15px;
  border-radius: 50%;
  background: #fff;
  transition: left 0.16s;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.3);
}
.ex-sw.on::after { left: 17px; }
.ex-seg {
  margin-left: auto;
  display: inline-flex;
  background: var(--panel-2);
  border: 1px solid var(--line);
  border-radius: 9px;
  padding: 3px;
}
.ex-seg button {
  border: none;
  background: transparent;
  color: var(--ink-2);
  font-weight: 700;
  font-size: 12px;
  padding: 5px 13px;
  border-radius: 6px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 5px;
}
.ex-seg button.on { background: var(--accent); color: #fff; }

.ex-filterbar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  border-bottom: 1px solid var(--line);
  min-height: 38px;
  flex-wrap: wrap;
}
.ex-flbl {
  font-size: 11px;
  color: var(--ink-3);
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.4px;
}
.ex-fnone { font-size: 12px; color: var(--ink-3); }
.ex-fchip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: var(--accent-wash);
  color: var(--accent-ink);
  border: 1px solid rgba(194, 84, 30, 0.3);
  border-radius: 20px;
  padding: 3px 6px 3px 10px;
  font-size: 11.5px;
  font-weight: 650;
}
.ex-fchip b { font-weight: 800; }
.ex-fx {
  cursor: pointer;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  background: rgba(194, 84, 30, 0.18);
}
.ex-fx:hover { background: var(--accent); color: #fff; }

/* board */
.ex-board {
  background: var(--panel);
  border: 1px solid var(--line);
  border-top: none;
  border-radius: 0 0 14px 14px;
  box-shadow: var(--shadow);
  display: grid;
  grid-template-columns: 250px 1fr;
  overflow: hidden;
}
.ex-kpis {
  border-right: 1px solid var(--line);
  padding: 8px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  background: var(--panel-2);
}
.ex-kpi {
  border: 1px solid transparent;
  border-radius: 11px;
  padding: 11px 12px;
  cursor: pointer;
  background: var(--panel);
  box-shadow: var(--shadow);
  transition: border-color 0.12s;
}
.ex-kpi:hover { border-color: var(--line-2); }
.ex-kpi.on { border-color: var(--line); border-left: 3px solid var(--accent); box-shadow: 0 0 0 2px var(--accent-wash); }
.ex-kpi-n {
  font-size: 11px;
  font-weight: 700;
  color: var(--ink-2);
  letter-spacing: 0.2px;
}
.ex-kpi-v {
  font-size: 22px;
  font-weight: 800;
  letter-spacing: -0.5px;
  margin-top: 2px;
  font-variant-numeric: tabular-nums;
}
.ex-kpi-d {
  font-size: 11px;
  font-weight: 750;
  margin-top: 1px;
  display: inline-flex;
  align-items: center;
  gap: 4px;
}
.ex-kpi-d.up { color: var(--up); }
.ex-kpi-d.down { color: var(--down); }
.ex-spark { margin-top: 7px; height: 30px; width: 100%; display: block; }
.ex-kpi-skel {
  height: 92px;
  border-radius: 11px;
  background: linear-gradient(90deg, #eef1f5 25%, #eaf1fe 37%, #eef1f5 63%);
  background-size: 400% 100%;
  animation: ex-shimmer 1.4s ease infinite;
}

.ex-lb-wrap { padding: 12px; overflow: auto; }
.ex-lb-head {
  display: flex;
  align-items: center;
  gap: 9px;
  margin-bottom: 10px;
  flex-wrap: wrap;
}
.ex-lb-m { font-size: 12px; color: var(--ink-3); }
.ex-lb-m b { color: var(--ink); font-weight: 800; }
.ex-explain-all {
  margin-left: auto;
  border: 1px solid var(--line-2);
  background: var(--panel);
  color: var(--accent-ink);
  border-radius: 8px;
  padding: 5px 11px;
  font-size: 12px;
  font-weight: 700;
  cursor: pointer;
}
.ex-explain-all:hover { border-color: var(--accent); background: var(--accent-wash); }
.ex-lb-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 12px;
}
.ex-lb {
  border: 1px solid var(--line);
  border-radius: 11px;
  overflow: hidden;
  background: var(--panel);
}
.ex-lb-h {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 11px;
  background: var(--panel-2);
  border-bottom: 1px solid var(--line);
  font-weight: 750;
  font-size: 12px;
}
.ex-lb-u { color: var(--ink-3); font-weight: 700; font-size: 11px; }
.ex-lb-emptyrow { padding: 10px 11px; font-size: 12px; color: var(--ink-3); }
.ex-row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 11px;
  cursor: pointer;
  position: relative;
  font-size: 12px;
}
.ex-row:hover { background: var(--accent-wash); }
.ex-row.sel { background: var(--accent-wash); }
.ex-track {
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  background: var(--bar-track);
  z-index: 0;
}
.ex-row.sel .ex-track,
.ex-row:hover .ex-track { background: rgba(194, 84, 30, 0.16); }
.ex-nm {
  position: relative;
  z-index: 1;
  flex: 1;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  color: var(--ink);
}
.ex-val {
  position: relative;
  z-index: 1;
  font-variant-numeric: tabular-nums;
  font-weight: 700;
  color: var(--ink-2);
}
.ex-mv {
  position: relative;
  z-index: 1;
  font-size: 10.5px;
  font-weight: 750;
  padding: 1px 5px;
  border-radius: 5px;
}
.ex-mv.up { background: var(--up-wash); color: var(--up); }
.ex-mv.down { background: var(--down-wash); color: var(--down); }
.ex-exp {
  padding: 6px 11px;
  font-size: 11px;
  color: var(--accent-ink);
  font-weight: 700;
  cursor: pointer;
  border-top: 1px solid var(--line);
}
.ex-exp:hover { background: var(--panel-2); }
.ex-lb-skel {
  height: 180px;
  border-radius: 11px;
  background: linear-gradient(90deg, #eef1f5 25%, #eaf1fe 37%, #eef1f5 63%);
  background-size: 400% 100%;
  animation: ex-shimmer 1.4s ease infinite;
}
.ex-board-empty {
  padding: 40px 16px;
  text-align: center;
  color: var(--ink-3);
  font-size: 13px;
  line-height: 1.55;
}
.ex-board-empty-hint { margin-top: 8px; font-size: 12px; }
.ex-pivot { grid-column: 1 / -1; overflow: auto; }

/* dock */
.ex-dock { margin-top: 14px; }
.ex-card {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 14px;
  box-shadow: var(--shadow);
  overflow: hidden;
}
.ex-explain-empty {
  padding: 26px 16px;
  text-align: center;
  color: var(--ink-3);
  font-size: 13px;
  line-height: 1.55;
}
.ex-ic-exp {
  width: 34px;
  height: 34px;
  border-radius: 8px;
  margin: 0 auto 10px;
  display: grid;
  place-items: center;
  font-size: 16px;
  background: var(--accent-wash);
  color: var(--accent-ink);
}
.ex-kbd {
  display: inline-block;
  border: 1px solid var(--line-2);
  border-bottom-width: 2px;
  border-radius: 5px;
  padding: 1px 7px;
  font-family: ui-monospace, 'SF Mono', Menlo, monospace;
  font-size: 11px;
  font-weight: 700;
  color: var(--ink-2);
}
.ex-explain-btn {
  border: 1px solid var(--accent);
  background: var(--accent);
  color: #fff;
  border-radius: 8px;
  padding: 7px 13px;
  font-size: 12px;
  font-weight: 700;
  cursor: pointer;
}
.ex-explain-btn:hover { background: var(--accent-ink); }

@keyframes ex-shimmer {
  0% { background-position: 100% 50%; }
  100% { background-position: 0 50%; }
}

@media (max-width: 900px) {
  .ex-board { grid-template-columns: 1fr; }
  .ex-kpis {
    flex-direction: row;
    overflow: auto;
    border-right: none;
    border-bottom: 1px solid var(--line);
  }
  .ex-kpi { min-width: 160px; }
}
@media (prefers-reduced-motion: reduce) {
  .ex-kpi-skel,
  .ex-lb-skel { animation: none; }
}
</style>
