<template>
  <div ref="wrapRef" class="ds-spec-grid-wrap">
    <!-- ============ RICH executive layout (spec.rich === true) ============ -->
    <template v-if="isRich">
      <div class="ds-rich">
        <div v-if="spec?.title" class="ds-spec-title">{{ spec.title }}</div>

        <!-- 1. DECISION banner -->
        <div v-if="decision" class="ds-decision" :class="decisionLevelClass">
          <div class="ds-decision-eyebrow">
            Decision · {{ decision.level }} · Confidence: {{ decision.confidence }}
          </div>
          <div class="ds-decision-headline">{{ decision.headline }}</div>
          <div v-if="decision.detail" class="ds-decision-detail">{{ decision.detail }}</div>
        </div>

        <!-- 2. KEY INSIGHTS -->
        <div v-if="insights.length" class="ds-insights">
          <div class="ds-insights-title">Key Insights</div>
          <ul class="ds-insights-list">
            <li v-for="(ins, i) in insights" :key="i">{{ ins }}</li>
          </ul>
        </div>

        <!-- 3. WIDGET GRID -->
        <div class="ds-rich-grid">
          <div
            v-for="w in richWidgets"
            :key="w.id"
            class="ds-rich-cell"
            :class="'ds-rich-' + w.type"
          >
            <!-- KPI -->
            <div
              v-if="w.type === 'kpi'"
              class="ds-kpi"
              :style="{ '--kpi-accent': w.accent || '#C2541E' }"
            >
              <div class="ds-kpi-stripe"></div>
              <div class="ds-kpi-label">{{ w.title }}</div>
              <div class="ds-kpi-value">
                {{ fmtKpiValue(w) }}<span v-if="kpiUnitSuffix(w)" class="ds-kpi-unit">{{ kpiUnitSuffix(w) }}</span>
              </div>
              <div v-if="w.sub" class="ds-kpi-sub">{{ w.sub }}</div>
              <div
                v-if="w.delta != null"
                class="ds-kpi-delta"
                :class="w.delta >= 0 ? 'ds-up' : 'ds-down'"
              >
                {{ w.delta >= 0 ? '▲' : '▼' }} {{ Math.abs(w.delta).toLocaleString() }}
              </div>
              <template v-if="w.explain">
                <button type="button" class="ds-kpi-explain-toggle" @click="toggleExplain(w.id)">
                  {{ explainOpen[w.id] ? '▴ Hide' : '▾ Explain' }}
                </button>
                <div v-if="explainOpen[w.id]" class="ds-kpi-explain">
                  <p v-if="w.explain.reading"><b>Reading</b>{{ w.explain.reading }}</p>
                  <p v-if="w.explain.why"><b>Why</b>{{ w.explain.why }}</p>
                  <p v-if="w.explain.sowhat"><b>So what</b>{{ w.explain.sowhat }}</p>
                  <p v-if="w.explain.do"><b>Do</b>{{ w.explain.do }}</p>
                </div>
              </template>
            </div>

            <!-- CHART (native canvas, embedded data) -->
            <div v-else-if="w.type === 'chart'" class="ds-chart">
              <div class="ds-chart-title">{{ w.title }}</div>
              <div class="ds-chart-canvas-wrap">
                <canvas :ref="(el) => setCanvasRef(w.id, el)"></canvas>
              </div>
            </div>

            <!-- TABLE (reuses the existing per-widget fetch lifecycle) -->
            <div v-else-if="w.type === 'table'" class="ds-rich-table">
              <div class="ds-chart-title">{{ w.title }}</div>
              <div class="ds-rich-table-body">
                <template v-if="tileOf(w.id) === 'ready'">
                  <RenderTable :widget="w" :step="stepFor(w.id)" />
                </template>
                <template v-else-if="tileOf(w.id) === 'failed'">
                  <div class="ds-spec-failed">
                    <div class="ds-spec-failed-msg">Couldn't load this table.</div>
                    <button type="button" class="ds-spec-retry" @click="retryTile(w)">Retry</button>
                  </div>
                </template>
                <template v-else>
                  <div class="ds-spec-skeleton ds-spec-building">
                    <div class="ds-spec-skeleton-title"></div>
                    <div class="ds-spec-skeleton-body">
                      <span class="ds-spec-tile-spinner" aria-hidden="true"></span>
                    </div>
                  </div>
                </template>
              </div>
            </div>
          </div>
        </div>
      </div>
    </template>

    <!-- ============ Existing (non-rich) card-by-card grid — unchanged ============ -->
    <template v-else>
    <div v-if="spec?.title" class="ds-spec-title">{{ spec.title }}</div>
    <!-- Progressive build progress: spinner + "N of M built" + thin bar. Hides once settled. -->
    <div v-if="totalWidgets && !allSettled" class="ds-spec-progress">
      <span class="ds-spec-progress-spinner" aria-hidden="true"></span>
      <span class="ds-spec-progress-label">{{ readyCount }} of {{ totalWidgets }} built</span>
      <div class="ds-spec-progress-track">
        <div class="ds-spec-progress-fill" :style="{ width: progressPct + '%' }"></div>
      </div>
    </div>
    <div class="ds-spec-grid">
      <div
        v-for="(w, wIndex) in sortedWidgets"
        :key="w.id"
        class="ds-spec-card"
        :class="widgetSizeClass(w)"
      >
        <template v-if="tileOf(w.id) === 'ready'">
          <div class="ds-spec-card-header">
            <div class="ds-spec-card-title">
              {{ w.title }}
              <span
                v-if="governedChipsEnabled && w.governed && w.metric"
                class="ds-governed-chip"
                :title="w.metric"
              >✓ governed</span>
            </div>
            <div v-if="editEnabled" class="ds-edit-menu">
              <button
                type="button"
                class="ds-edit-btn"
                title="Move left"
                :disabled="wIndex === 0"
                @click="moveWidget(w.id, -1)"
              >‹</button>
              <button
                type="button"
                class="ds-edit-btn"
                title="Move right"
                :disabled="wIndex === sortedWidgets.length - 1"
                @click="moveWidget(w.id, 1)"
              >›</button>
              <button
                type="button"
                class="ds-edit-btn"
                title="Resize"
                @click="resizeWidget(w.id)"
              >⤢</button>
              <select
                class="ds-edit-select"
                title="Chart type"
                :value="w.type"
                @change="changeWidgetType(w.id, ($event.target as HTMLSelectElement).value)"
              >
                <option v-for="t in CHART_TYPES" :key="t" :value="t">{{ t }}</option>
              </select>
              <button
                type="button"
                class="ds-edit-btn ds-edit-remove"
                title="Remove"
                @click="removeWidget(w.id)"
              >✕</button>
            </div>
          </div>
          <div class="ds-spec-card-body">
            <RenderCount
              v-if="w.type === 'kpi'"
              :widget="w"
              :data="dataFor(w.id)"
              :data_model="dataModelFor(w)"
              :view="viewFor(w.id)"
            />
            <RenderTable
              v-else-if="w.type === 'table'"
              :widget="w"
              :step="stepFor(w.id)"
            />
            <div v-else class="h-full">
              <RenderVisual
                :widget="w"
                :data="dataFor(w.id)"
                :data_model="dataModelFor(w)"
                :view="viewFor(w.id)"
              />
            </div>
          </div>
        </template>
        <!-- building: its query fetch is in-flight -->
        <template v-else-if="tileOf(w.id) === 'building'">
          <div class="ds-spec-skeleton ds-spec-building">
            <div class="ds-spec-skeleton-title"></div>
            <div class="ds-spec-skeleton-body">
              <span class="ds-spec-tile-spinner" aria-hidden="true"></span>
            </div>
          </div>
        </template>
        <!-- failed: fetch errored/empty — retry re-runs ONLY this tile -->
        <template v-else-if="tileOf(w.id) === 'failed'">
          <div class="ds-spec-failed">
            <div class="ds-spec-failed-title">{{ w.title }}</div>
            <div class="ds-spec-failed-msg">Couldn't load this tile.</div>
            <button type="button" class="ds-spec-retry" @click="retryTile(w)">Retry this tile</button>
          </div>
        </template>
        <!-- queued: not yet fetching (faint placeholder) -->
        <template v-else>
          <div class="ds-spec-skeleton ds-spec-queued">
            <div class="ds-spec-skeleton-title"></div>
            <div class="ds-spec-skeleton-body"></div>
          </div>
        </template>
      </div>
    </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { useMyFetch } from '~/composables/useMyFetch'
import RenderVisual from '~/components/RenderVisual.vue'
import RenderCount from '~/components/RenderCount.vue'
import RenderTable from '~/components/RenderTable.vue'

interface RichExplain {
  reading?: string
  why?: string
  sowhat?: string
  do?: string
}

interface RichSeries {
  name?: string
  color?: string
  data?: number[]
}

interface SpecWidget {
  id: string
  title: string
  type: 'kpi' | 'chart' | 'bar' | 'line' | 'area' | 'donut' | 'scatter' | 'table'
  columns?: any[]
  order?: number
  // P2 (HYBRID_SPEC_GOVERNED_METRICS): display-only tag, set by the backend when the
  // widget's value matches an approved metric in the org's governed catalog.
  governed?: boolean
  metric?: string
  // P3 (HYBRID_DASHBOARD_EDIT): in-place edit state, only ever set/read when the flag is on.
  size?: 'S' | 'M' | 'L'
  // --- Rich spec (spec.rich === true) additions ---
  // kpi
  value?: number | string
  unit?: string
  sub?: string
  delta?: number | null
  accent?: string
  explain?: RichExplain | null
  // chart (data EMBEDDED — never fetched)
  chart_type?: 'line' | 'bar'
  x?: Array<string | number>
  series?: RichSeries[]
  // table (rich path fetches this query directly)
  query_id?: string
}

interface RichDecision {
  level: string
  confidence: string
  headline: string
  detail?: string
}

interface Spec {
  version?: number
  kind?: string
  title?: string
  // Rich executive layout — when true, render the full decision/insights/grid layout.
  rich?: boolean
  decision?: RichDecision | null
  insights?: string[]
  widgets?: SpecWidget[]
}

const props = defineProps<{
  spec: Spec
  reportId: string
  artifactId?: string
}>()

// Map the spec's closed type enum -> the internal data_model.type values that
// RenderVisual/RenderCount already know how to draw. Reuses existing render
// components verbatim — no new chart code.
const TYPE_MAP: Record<string, string> = {
  kpi: 'count',
  bar: 'bar_chart',
  line: 'line_chart',
  area: 'area_chart',
  donut: 'pie_chart',
  scatter: 'scatter_plot',
}

const CHART_TYPES = ['kpi', 'bar', 'line', 'area', 'donut', 'scatter', 'table'] as const

// --- P2/P3 flags -------------------------------------------------------
// Read once on mount via /organization/hybrid-flags .effective (same pattern used
// elsewhere in this app, e.g. pages/agents/[id]/index.vue). Both default OFF.
const governedChipsEnabled = ref(false)
const editEnabled = ref(false)
const toast = useToast()

async function loadHybridFlags() {
  try {
    const { data } = await useMyFetch<any[]>('/organization/hybrid-flags')
    const rows = (data.value as any[]) || []
    governedChipsEnabled.value = !!rows.find(r => r?.env_name === 'HYBRID_SPEC_GOVERNED_METRICS')?.effective
    editEnabled.value = !!rows.find(r => r?.env_name === 'HYBRID_DASHBOARD_EDIT')?.effective
  } catch {
    governedChipsEnabled.value = false
    editEnabled.value = false
  }
}

// --- P3 editable widget state -------------------------------------------
// A local editable clone of the spec's widgets. Only ever consulted for rendering
// when editEnabled is true, so the read-only (flag-off) path stays byte-identical
// to the original props.spec.widgets rendering.
function cloneWidgets(widgets: SpecWidget[]): SpecWidget[] {
  return widgets.map(w => ({ ...w }))
}
const localWidgets = ref<SpecWidget[]>(cloneWidgets(props.spec?.widgets || []))

const sortedWidgets = computed(() => {
  const widgets = editEnabled.value ? localWidgets.value : (props.spec?.widgets || [])
  return [...widgets].sort((a, b) => (a.order ?? 0) - (b.order ?? 0))
})

// --- RICH executive layout (spec.rich === true) -------------------------
// A deterministic, backend-authored layout: Decision banner + Key Insights +
// a 2-col widget grid (native KPI cards, native <canvas> charts with EMBEDDED
// data, and tables that reuse the existing per-widget fetch lifecycle).
// The read-only (non-rich) branch is untouched.
const isRich = computed(() => props.spec?.rich === true)
const decision = computed<RichDecision | null>(() => props.spec?.decision || null)
// Map decision level → semantic banner colour (ACT=critical, WATCH=warn, HOLD=good).
const decisionLevelClass = computed(() => {
  const lvl = String(decision.value?.level || '').toUpperCase()
  if (lvl === 'ACT') return 'lvl-act'
  if (lvl === 'WATCH') return 'lvl-watch'
  if (lvl === 'HOLD') return 'lvl-hold'
  return ''
})
const insights = computed<string[]>(() => props.spec?.insights || [])
const richWidgets = computed(() => {
  const widgets = props.spec?.widgets || []
  return [...widgets].sort((a, b) => (a.order ?? 0) - (b.order ?? 0))
})

const wrapRef = ref<HTMLElement | null>(null)

// KPI number format (per the proven prototype): >=1000 -> "12.3K", pct -> "64.3%".
function fmtKpiValue(w: SpecWidget): string {
  const v = w.value
  if (typeof v === 'string') return v
  if (typeof v !== 'number' || Number.isNaN(v)) return v == null ? '—' : String(v)
  if (w.unit === '%') return `${v.toFixed(1)}%`
  return v >= 1000
    ? `${(v / 1000).toFixed(1).replace(/\.0$/, '')}K`
    : Math.round(v).toLocaleString()
}
// Suffix unit only for non-percent, non-empty units (pct is baked into the value).
function kpiUnitSuffix(w: SpecWidget): string {
  if (typeof w.value !== 'number') return ''
  if (!w.unit || w.unit === '%') return ''
  return w.unit
}

// Per-KPI Explain toggle state.
const explainOpen = ref<Record<string, boolean>>({})
function toggleExplain(id: string) {
  explainOpen.value = { ...explainOpen.value, [id]: !explainOpen.value[id] }
}

// --- Native canvas charts (no external lib) -----------------------------
// Theme-aware: dark when :root[data-theme="dark"], light when explicitly
// "light", else follow prefers-color-scheme.
function isDarkTheme(): boolean {
  if (typeof document === 'undefined') return false
  const attr = document.documentElement.getAttribute('data-theme')
  if (attr === 'dark') return true
  if (attr === 'light') return false
  return !!window.matchMedia?.('(prefers-color-scheme: dark)').matches
}

const canvasEls: Record<string, HTMLCanvasElement | null> = {}
function setCanvasRef(id: string, el: any) {
  if (el) canvasEls[id] = el as HTMLCanvasElement
  else delete canvasEls[id]
}

// Read a resolved theme token off the live DOM so the canvas tracks light/dark
// exactly like the CSS (Tremor/shadcn-grade: one source of truth for colour).
function _token(name: string, fallback: string): string {
  if (typeof document === 'undefined') return fallback
  const v = getComputedStyle(document.documentElement).getPropertyValue(name)
  return (v && v.trim()) || fallback
}

// rounded-rect path (bar tops) — degrades gracefully on old canvas impls
function _roundTopRect(ctx: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, r: number) {
  const rr = Math.max(0, Math.min(r, w / 2, h))
  ctx.beginPath()
  ctx.moveTo(x, y + h)
  ctx.lineTo(x, y + rr)
  ctx.quadraticCurveTo(x, y, x + rr, y)
  ctx.lineTo(x + w - rr, y)
  ctx.quadraticCurveTo(x + w, y, x + w, y + rr)
  ctx.lineTo(x + w, y + h)
  ctx.closePath()
}

function _hexToRgba(hex: string, a: number): string {
  const m = /^#?([0-9a-f]{6})$/i.exec((hex || '').trim())
  if (!m) return hex
  const int = parseInt(m[1], 16)
  return `rgba(${(int >> 16) & 255}, ${(int >> 8) & 255}, ${int & 255}, ${a})`
}

function drawChart(w: SpecWidget, canvas: HTMLCanvasElement | null | undefined) {
  if (!canvas) return
  const dpr = window.devicePixelRatio || 1
  const cw = canvas.clientWidth || canvas.parentElement?.clientWidth || 300
  const ch = 158
  canvas.width = Math.max(1, Math.round(cw * dpr))
  canvas.height = Math.round(ch * dpr)
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  ctx.setTransform(1, 0, 0, 1, 0, 0)
  ctx.scale(dpr, dpr)
  ctx.clearRect(0, 0, cw, ch)

  const padL = 30, padR = 14, padT = 12, padB = 22
  const iw = cw - padL - padR
  const ih = ch - padT - padB
  const x = w.x || []
  const series = w.series || []
  const n = x.length || Math.max(0, ...series.map(s => (s.data || []).length))
  const allVals = series.flatMap(s => (s.data || []).filter(v => typeof v === 'number')) as number[]
  const max = allVals.length ? Math.max(...allVals) * 1.12 : 1

  // token-driven neutrals — matches the CSS theme, no hardcoded dark/light branch
  const gridColor = _token('--ds-grid', 'rgba(0,0,0,0.06)')
  const textColor = _token('--ds-muted', '#8a8175')
  const fallbackColor = _token('--ds-accent', '#C2541E')
  const numFont = "10px 'Hanken Grotesk', ui-sans-serif, system-ui, sans-serif"

  // faint horizontal grid + left value ticks (3 rows, Tremor-style)
  ctx.strokeStyle = gridColor
  ctx.lineWidth = 1
  ctx.fillStyle = textColor
  ctx.font = numFont
  ctx.textAlign = 'right'
  ctx.textBaseline = 'middle'
  const fmtTick = (v: number) =>
    Math.abs(v) >= 1e6 ? (v / 1e6).toFixed(1) + 'M'
      : Math.abs(v) >= 1e3 ? (v / 1e3).toFixed(0) + 'K'
        : String(Math.round(v))
  for (let g = 0; g <= 3; g++) {
    const gy = padT + (ih * g) / 3
    ctx.beginPath()
    ctx.moveTo(padL, gy)
    ctx.lineTo(padL + iw, gy)
    ctx.stroke()
    ctx.fillText(fmtTick((max * (3 - g)) / 3), padL - 6, gy)
  }

  const xLine = (i: number) => (n <= 1 ? padL + iw / 2 : padL + (iw * i) / (n - 1))
  const yPos = (v: number) => padT + ih - (Math.max(0, v) / max) * ih
  const groupW = iw / Math.max(n, 1)

  if (w.chart_type === 'bar') {
    const barW = (groupW / Math.max(series.length, 1)) * 0.6
    series.forEach((s, si) => {
      ctx.fillStyle = s.color || fallbackColor
      ;(s.data || []).forEach((v, i) => {
        if (typeof v !== 'number') return
        const gx = padL + groupW * i + groupW / 2 - (series.length * barW) / 2 + si * barW
        const bh = (Math.max(0, v) / max) * ih
        _roundTopRect(ctx, gx, padT + ih - bh, barW * 0.9, bh, 3)
        ctx.fill()
      })
    })
  } else {
    // line: area fill under the primary series + smooth polyline + emphasized endpoint
    series.forEach((s, si) => {
      const color = s.color || fallbackColor
      const pts = (s.data || []).map((v, i) => (typeof v === 'number' ? [xLine(i), yPos(v)] : null)).filter(Boolean) as number[][]
      if (!pts.length) return

      // area fill (single-series or first series only — keeps multi-series legible)
      if (si === 0 && series.length <= 2) {
        const grad = ctx.createLinearGradient(0, padT, 0, padT + ih)
        grad.addColorStop(0, _hexToRgba(color, 0.16))
        grad.addColorStop(1, _hexToRgba(color, 0.0))
        ctx.fillStyle = grad
        ctx.beginPath()
        ctx.moveTo(pts[0][0], padT + ih)
        pts.forEach(p => ctx.lineTo(p[0], p[1]))
        ctx.lineTo(pts[pts.length - 1][0], padT + ih)
        ctx.closePath()
        ctx.fill()
      }

      ctx.strokeStyle = color
      ctx.lineWidth = 2.25
      ctx.lineJoin = 'round'
      ctx.lineCap = 'round'
      ctx.beginPath()
      pts.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])))
      ctx.stroke()

      // emphasized last point (ring + fill) — the eye lands on the latest value
      const last = pts[pts.length - 1]
      ctx.fillStyle = _token('--ds-surface', '#ffffff')
      ctx.beginPath(); ctx.arc(last[0], last[1], 4.5, 0, Math.PI * 2); ctx.fill()
      ctx.fillStyle = color
      ctx.beginPath(); ctx.arc(last[0], last[1], 3, 0, Math.PI * 2); ctx.fill()
    })
  }

  // x labels (centered at bottom)
  ctx.fillStyle = textColor
  ctx.font = numFont
  ctx.textAlign = 'center'
  ctx.textBaseline = 'alphabetic'
  x.forEach((lbl, i) => {
    const lx = w.chart_type === 'bar' ? padL + groupW * i + groupW / 2 : xLine(i)
    ctx.fillText(String(lbl), lx, ch - 6)
  })
}

function drawAllCharts() {
  if (!isRich.value) return
  for (const w of richWidgets.value) {
    if (w.type === 'chart') drawChart(w, canvasEls[w.id])
  }
}

let _resizeObs: ResizeObserver | null = null
let _themeObs: MutationObserver | null = null
let _mql: MediaQueryList | null = null

onBeforeUnmount(() => {
  _resizeObs?.disconnect()
  _themeObs?.disconnect()
  _mql?.removeEventListener?.('change', drawAllCharts)
})

function cardSizeClass(type: string) {
  if (type === 'kpi') return 'ds-size-kpi'
  if (type === 'table') return 'ds-size-table'
  return 'ds-size-chart'
}

// widget.size (only ever set via the P3 resize control) overrides the type-based
// default so a resized widget keeps its chosen span even if its type changes later.
function widgetSizeClass(w: SpecWidget) {
  if (w.size === 'S') return 'ds-size-kpi'
  if (w.size === 'M') return 'ds-size-chart'
  if (w.size === 'L') return 'ds-size-table'
  return cardSizeClass(w.type)
}

// --- P3 persistence (debounced PATCH, fail-soft revert) -----------------
let patchTimer: ReturnType<typeof setTimeout> | null = null

function schedulePersist(prevSnapshot: SpecWidget[]) {
  if (!editEnabled.value || !props.artifactId) return
  if (patchTimer) clearTimeout(patchTimer)
  patchTimer = setTimeout(async () => {
    const updatedSpec: Spec = { ...props.spec, widgets: cloneWidgets(localWidgets.value) }
    try {
      const { error } = await useMyFetch(`/artifacts/${props.artifactId}/spec`, {
        method: 'PATCH',
        body: { spec: updatedSpec },
      })
      if (error?.value) throw error.value
    } catch (e) {
      console.error('[DashboardSpecGrid] Failed to persist dashboard edit, reverting:', e)
      localWidgets.value = prevSnapshot
      try {
        toast.add({ title: 'Could not save dashboard edit', description: 'Reverted the change.', color: 'red' })
      } catch { /* no-op */ }
    }
  }, 400)
}

function removeWidget(id: string) {
  const prev = cloneWidgets(localWidgets.value)
  localWidgets.value = localWidgets.value.filter(w => w.id !== id)
  schedulePersist(prev)
}

const SIZE_CYCLE: Array<'S' | 'M' | 'L'> = ['S', 'M', 'L']
function resizeWidget(id: string) {
  const prev = cloneWidgets(localWidgets.value)
  localWidgets.value = localWidgets.value.map((w) => {
    if (w.id !== id) return w
    const current = w.size || (w.type === 'kpi' ? 'S' : w.type === 'table' ? 'L' : 'M')
    const next = SIZE_CYCLE[(SIZE_CYCLE.indexOf(current) + 1) % SIZE_CYCLE.length]
    return { ...w, size: next }
  })
  schedulePersist(prev)
}

function changeWidgetType(id: string, type: string) {
  if (!CHART_TYPES.includes(type as any)) return
  const prev = cloneWidgets(localWidgets.value)
  localWidgets.value = localWidgets.value.map(w => (w.id === id ? { ...w, type: type as SpecWidget['type'] } : w))
  schedulePersist(prev)
}

function moveWidget(id: string, dir: -1 | 1) {
  const prev = cloneWidgets(localWidgets.value)
  const ordered = [...localWidgets.value].sort((a, b) => (a.order ?? 0) - (b.order ?? 0))
  const idx = ordered.findIndex(w => w.id === id)
  const swapIdx = idx + dir
  if (idx === -1 || swapIdx < 0 || swapIdx >= ordered.length) return
  const a = ordered[idx]
  const b = ordered[swapIdx]
  const aOrder = a.order ?? idx
  const bOrder = b.order ?? swapIdx
  localWidgets.value = localWidgets.value.map((w) => {
    if (w.id === a.id) return { ...w, order: bOrder }
    if (w.id === b.id) return { ...w, order: aOrder }
    return w
  })
  schedulePersist(prev)
}

// vizId -> { rows, columns, dataModel, view, step }
const dataById = ref<Record<string, any>>({})

// --- Per-tile lifecycle state machine ---------------------------------
// Each widget tile is exactly one of: queued (not yet fetching) -> building
// (its query fetch is in-flight) -> ready (chart rendered) | failed (fetch
// error/empty; user can Retry). Keyed by widget id so a tile's state is
// independent — one failed/slow tile never affects the others.
type TileState = 'queued' | 'building' | 'ready' | 'failed'
const tileState = ref<Record<string, TileState>>({})
// Cached query map so "Retry this tile" can re-fetch without reloading everything.
const queryMapRef = ref<Map<string, { query: any; viz: any }> | null>(null)

function tileOf(id: string): TileState {
  return tileState.value[id] || 'queued'
}
function setTile(id: string, s: TileState) {
  tileState.value = { ...tileState.value, [id]: s }
}
// Seed every widget as queued up-front so the first paint shows placeholders.
for (const w of props.spec?.widgets || []) {
  tileState.value[w.id] = 'queued'
}

const totalWidgets = computed(() => sortedWidgets.value.length)
const readyCount = computed(
  () => sortedWidgets.value.filter(w => tileOf(w.id) === 'ready').length,
)
const settledCount = computed(
  () => sortedWidgets.value.filter(w => ['ready', 'failed'].includes(tileOf(w.id))).length,
)
const allSettled = computed(
  () => totalWidgets.value > 0 && settledCount.value >= totalWidgets.value,
)
const progressPct = computed(
  () => (totalWidgets.value ? Math.round((settledCount.value / totalWidgets.value) * 100) : 0),
)

function dataFor(id: string) {
  const entry = dataById.value[id]
  return { rows: entry?.rows || [], columns: entry?.columns || [] }
}

function dataModelFor(w: SpecWidget) {
  const entry = dataById.value[w.id]
  const base = entry?.dataModel || {}
  return { ...base, type: TYPE_MAP[w.type] || base.type }
}

function viewFor(id: string) {
  return dataById.value[id]?.view || {}
}

function stepFor(id: string) {
  const entry = dataById.value[id]
  return entry?.step || { data: { rows: entry?.rows || [], columns: entry?.columns || [] }, status: entry ? 'success' : undefined }
}

// Resolve widget.id (a visualization id) -> its owning query, then fetch that
// query's default step for rows/columns/data_model. Mirrors the exact fetch
// pattern ArtifactFrame.vue already uses for its visualizationsData.
async function loadQueryMap(): Promise<Map<string, { query: any; viz: any }>> {
  const map = new Map<string, { query: any; viz: any }>()
  try {
    const params = props.artifactId
      ? `?report_id=${props.reportId}&artifact_id=${props.artifactId}`
      : `?report_id=${props.reportId}`
    const { data } = await useMyFetch(`/api/queries${params}`)
    const queries = Array.isArray(data.value) ? (data.value as any[]) : []
    for (const q of queries) {
      for (const v of q?.visualizations || []) {
        if (v?.id) map.set(v.id, { query: q, viz: v })
      }
    }
  } catch (e) {
    console.error('[DashboardSpecGrid] Failed to load queries:', e)
  }
  return map
}

// Fetch ONE widget's data. Throws on no-mapped-query / fetch error / empty step
// so the caller can mark the tile failed. Success populates dataById.
async function fetchWidget(w: SpecWidget, queryMap: Map<string, { query: any; viz: any }>) {
  // Rich table widgets carry query_id directly; legacy widgets resolve their
  // owning query via the viz-id map. Both then fetch the query's default step.
  let queryId: string
  let viz: any = null
  if (w.query_id) {
    queryId = w.query_id
  } else {
    const entry = queryMap.get(w.id)
    if (!entry) throw new Error(`No query mapped for widget ${w.id}`)
    queryId = entry.query.id
    viz = entry.viz
  }
  const { data: stepRes, error } = await useMyFetch(`/api/queries/${queryId}/default_step`)
  if (error?.value) throw error.value
  const step = (stepRes.value as any)?.step
  if (!step) throw new Error(`Empty step for widget ${w.id}`)
  dataById.value = {
    ...dataById.value,
    [w.id]: {
      rows: step?.data?.rows || [],
      columns: step?.data?.columns || [],
      dataModel: step?.data_model || {},
      view: viz?.view || {},
      step,
    },
  }
}

// Run one tile through its lifecycle: (optional stagger) -> building -> ready|failed.
// Fire-and-forget + self-contained try/catch so a slow/failed tile never blocks
// later tiles and never bubbles an error that could blank the grid.
async function runTile(
  w: SpecWidget,
  queryMap: Map<string, { query: any; viz: any }>,
  delayMs: number,
) {
  if (delayMs) await sleep(delayMs)
  setTile(w.id, 'building')
  try {
    await fetchWidget(w, queryMap)
    setTile(w.id, 'ready')
  } catch (e) {
    console.error('[DashboardSpecGrid] Tile failed', w.id, e)
    setTile(w.id, 'failed')
  }
}

// Re-attempt ONLY this widget's fetch (transient failures). No backend change.
async function retryTile(w: SpecWidget) {
  const queryMap = queryMapRef.value
  if (!queryMap) return
  setTile(w.id, 'building')
  try {
    await fetchWidget(w, queryMap)
    setTile(w.id, 'ready')
  } catch (e) {
    console.error('[DashboardSpecGrid] Retry failed', w.id, e)
    setTile(w.id, 'failed')
  }
}

function sleep(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

const STAGGER_MS = 180

onMounted(async () => {
  const prefersReducedMotion =
    typeof window !== 'undefined' &&
    window.matchMedia?.('(prefers-reduced-motion: reduce)').matches

  const [queryMap] = await Promise.all([loadQueryMap(), loadHybridFlags()])
  queryMapRef.value = queryMap
  const widgets = isRich.value ? richWidgets.value : sortedWidgets.value

  // Stagger the START of each tile's fetch by widget index so tiles fill in
  // one-by-one; each runTile is independent (no await between them) so a slow
  // or failing tile can't hold up the ones after it.
  // In rich mode only tables fetch — kpi + chart data is EMBEDDED (instant).
  widgets.forEach((w, i) => {
    if (isRich.value && w.type !== 'table') {
      setTile(w.id, 'ready')
      return
    }
    const delay = prefersReducedMotion ? 0 : i * STAGGER_MS
    runTile(w, queryMap, delay)
  })

  // Rich: draw the native canvas charts and keep them in sync with resize +
  // theme changes (prefers-color-scheme AND :root[data-theme]).
  if (isRich.value) {
    await nextTick()
    drawAllCharts()
    if (typeof ResizeObserver !== 'undefined' && wrapRef.value) {
      _resizeObs = new ResizeObserver(() => drawAllCharts())
      _resizeObs.observe(wrapRef.value)
    }
    if (typeof MutationObserver !== 'undefined') {
      _themeObs = new MutationObserver(() => drawAllCharts())
      _themeObs.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] })
    }
    _mql = window.matchMedia?.('(prefers-color-scheme: dark)') || null
    _mql?.addEventListener?.('change', drawAllCharts)
  }
})
</script>

<style scoped>
.ds-spec-grid-wrap {
  width: 100%;
  height: 100%;
  overflow-y: auto;
  padding: 16px;
  background: #FBFBFC;
}

.ds-spec-title {
  font-family: 'Spectral', ui-serif, Georgia, serif;
  font-size: 20px;
  font-weight: 500;
  color: #1c1e22;
  margin-bottom: 12px;
}

.ds-spec-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  grid-auto-rows: 140px;
  gap: 14px;
}

.ds-size-kpi {
  grid-column: span 1;
  grid-row: span 1;
}

.ds-size-chart {
  grid-column: span 2;
  grid-row: span 2;
}

.ds-size-table {
  grid-column: span 3;
  grid-row: span 2;
}

.ds-spec-card {
  background: #ffffff;
  border: 1px solid #E7EAEE;
  border-radius: 12px;
  padding: 12px;
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
}

.ds-spec-card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 6px;
  flex-shrink: 0;
  min-width: 0;
}

.ds-spec-card-title {
  font-size: 12px;
  font-weight: 600;
  color: #6b6b6b;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
}

/* P2 (HYBRID_SPEC_GOVERNED_METRICS): display-only "matches the approved metrics
   catalog" indicator. Good/green, matches the platform's status-good token. */
.ds-governed-chip {
  flex-shrink: 0;
  font-size: 10px;
  font-weight: 600;
  color: #2E7D5B;
  background: #E4F1EA;
  border: 1px solid #BFE0CE;
  border-radius: 999px;
  padding: 1px 7px;
  white-space: nowrap;
}

/* P3 (HYBRID_DASHBOARD_EDIT): per-card hover menu (remove/resize/change-type/reorder). */
.ds-edit-menu {
  display: flex;
  align-items: center;
  gap: 3px;
  flex-shrink: 0;
  opacity: 0;
  transition: opacity 0.12s ease;
}

.ds-spec-card:hover .ds-edit-menu,
.ds-edit-menu:focus-within {
  opacity: 1;
}

.ds-edit-btn {
  width: 20px;
  height: 20px;
  line-height: 1;
  font-size: 12px;
  border-radius: 5px;
  border: 1px solid #E7EAEE;
  background: #FBFBFC;
  color: #6b6b6b;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
}

.ds-edit-btn:hover:not(:disabled) {
  background: #FBEFE4;
  border-color: #C2541E;
  color: #C2541E;
}

.ds-edit-btn:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}

.ds-edit-remove:hover {
  background: #FBE4E4;
  border-color: #C24545;
  color: #C24545;
}

.ds-edit-select {
  font-size: 10px;
  border-radius: 5px;
  border: 1px solid #E7EAEE;
  background: #FBFBFC;
  color: #6b6b6b;
  padding: 2px 3px;
  max-width: 68px;
}

@media (prefers-reduced-motion: reduce) {
  .ds-edit-menu {
    transition: none;
  }
}

.ds-spec-card-body {
  flex: 1;
  min-height: 0;
  overflow: hidden;
}

.ds-spec-skeleton {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.ds-spec-skeleton-title {
  height: 10px;
  width: 50%;
  border-radius: 4px;
  background: linear-gradient(90deg, #EEF0F3 25%, #F5F6F8 37%, #EEF0F3 63%);
  background-size: 400% 100%;
  animation: ds-shimmer 1.4s ease infinite;
}

.ds-spec-skeleton-body {
  flex: 1;
  border-radius: 8px;
  background: linear-gradient(90deg, #EEF0F3 25%, #FBEFE4 37%, #EEF0F3 63%);
  background-size: 400% 100%;
  animation: ds-shimmer 1.4s ease infinite;
}

@keyframes ds-shimmer {
  0% { background-position: 100% 50%; }
  100% { background-position: 0 50%; }
}

/* --- Progressive build header ------------------------------------- */
.ds-spec-progress {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}

.ds-spec-progress-spinner {
  width: 14px;
  height: 14px;
  border-radius: 50%;
  border: 2px solid #E7EAEE;
  border-top-color: #C2541E;
  animation: ds-spin 0.8s linear infinite;
  flex-shrink: 0;
}

.ds-spec-progress-label {
  font-size: 12px;
  font-weight: 600;
  color: #6b6b6b;
  white-space: nowrap;
  flex-shrink: 0;
}

.ds-spec-progress-track {
  flex: 1;
  height: 4px;
  border-radius: 999px;
  background: #EEF0F3;
  overflow: hidden;
  min-width: 60px;
}

.ds-spec-progress-fill {
  height: 100%;
  border-radius: 999px;
  background: #C2541E;
  transition: width 0.35s ease;
}

@keyframes ds-spin {
  to { transform: rotate(360deg); }
}

/* --- queued: faint, no shimmer (not yet fetching) ----------------- */
.ds-spec-queued {
  opacity: 0.45;
}

.ds-spec-queued .ds-spec-skeleton-title,
.ds-spec-queued .ds-spec-skeleton-body {
  animation: none;
  background: #EEF0F3;
}

/* --- building: skeleton keeps shimmering + a small tile spinner --- */
.ds-spec-building .ds-spec-skeleton-body {
  position: relative;
}

.ds-spec-tile-spinner {
  position: absolute;
  top: 50%;
  left: 50%;
  width: 18px;
  height: 18px;
  margin: -9px 0 0 -9px;
  border-radius: 50%;
  border: 2px solid rgba(255, 255, 255, 0.7);
  border-top-color: #C2541E;
  animation: ds-spin 0.8s linear infinite;
}

/* --- failed: message + retry button ------------------------------- */
.ds-spec-failed {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  justify-content: center;
  gap: 6px;
  padding: 4px;
}

.ds-spec-failed-title {
  font-size: 12px;
  font-weight: 600;
  color: #6b6b6b;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 100%;
}

.ds-spec-failed-msg {
  font-size: 12px;
  color: #C24545;
}

.ds-spec-retry {
  margin-top: 2px;
  font-size: 12px;
  font-weight: 600;
  color: #C2541E;
  background: #FBEFE4;
  border: 1px solid #E9CBB4;
  border-radius: 6px;
  padding: 4px 10px;
  cursor: pointer;
}

.ds-spec-retry:hover {
  background: #F7E3D1;
  border-color: #C2541E;
}

@media (prefers-reduced-motion: reduce) {
  .ds-spec-progress-spinner,
  .ds-spec-tile-spinner {
    animation: none;
  }
  .ds-spec-progress-fill {
    transition: none;
  }
}

@media (prefers-reduced-motion: reduce) {
  .ds-spec-skeleton-title,
  .ds-spec-skeleton-body {
    animation: none;
  }
}

/* ============================================================
   RICH executive layout — world-class token theme (dashboard-pro)
   Ported design grammar: Tremor / shadcn-charts / Geist, expressed
   in CityAgent's warm identity. ONE accent, semantic triad kept
   SEPARATE from the accent, muted categorical, tabular numbers,
   faint grid + area fills. Tokens live on :global(:root) so the
   <canvas> renderer (getComputedStyle) shares the exact same theme.
   ============================================================ */
:global(:root) {
  --ds-surface: #ffffff;
  --ds-subtle: #FBFBFC;
  --ds-border: #E7EAEE;
  --ds-hairline: #F0E8DC;
  --ds-text: #1c1e22;
  --ds-body: #4a453e;
  --ds-muted: #8A8175;
  --ds-grid: rgba(0, 0, 0, 0.06);
  --ds-shadow: 0 1px 2px rgba(20, 14, 8, 0.05);
  /* one accent */
  --ds-accent: #C2541E;
  --ds-accent-ink: #A8330F;
  --ds-accent-soft: #FBF3E6;
  /* semantic triad — NEVER doubles as the accent */
  --ds-good: #2E7D5B;
  --ds-good-soft: #E4F1EA;
  --ds-warn: #B4772E;
  --ds-warn-soft: #FBF0DE;
  --ds-crit: #C24545;
  --ds-crit-soft: #FBE4E4;
}
@media (prefers-color-scheme: dark) {
  :global(:root) {
    --ds-surface: #231F1A;
    --ds-subtle: #1C1915;
    --ds-border: #3A342C;
    --ds-hairline: #2E2820;
    --ds-text: #F3EBDD;
    --ds-body: #d6cdbf;
    --ds-muted: #A89E90;
    --ds-grid: rgba(255, 255, 255, 0.10);
    --ds-shadow: 0 1px 2px rgba(0, 0, 0, 0.30);
    --ds-accent-soft: #2C2115;
    --ds-good-soft: #1E3128;
    --ds-warn-soft: #33291A;
    --ds-crit-soft: #33201F;
  }
}
:global(:root[data-theme='dark']) {
  --ds-surface: #231F1A;
  --ds-subtle: #1C1915;
  --ds-border: #3A342C;
  --ds-hairline: #2E2820;
  --ds-text: #F3EBDD;
  --ds-body: #d6cdbf;
  --ds-muted: #A89E90;
  --ds-grid: rgba(255, 255, 255, 0.10);
  --ds-shadow: 0 1px 2px rgba(0, 0, 0, 0.30);
  --ds-accent-soft: #2C2115;
  --ds-good-soft: #1E3128;
  --ds-warn-soft: #33291A;
  --ds-crit-soft: #33201F;
}
:global(:root[data-theme='light']) {
  --ds-surface: #ffffff;
  --ds-subtle: #FBFBFC;
  --ds-border: #E7EAEE;
  --ds-hairline: #F0E8DC;
  --ds-text: #1c1e22;
  --ds-body: #4a453e;
  --ds-muted: #8A8175;
  --ds-grid: rgba(0, 0, 0, 0.06);
  --ds-accent-soft: #FBF3E6;
  --ds-good-soft: #E4F1EA;
  --ds-warn-soft: #FBF0DE;
  --ds-crit-soft: #FBE4E4;
}

.ds-rich {
  width: 100%;
  font-variant-numeric: tabular-nums;
}

/* 1 · Decision banner — semantic level encodes urgency (ACT/WATCH/HOLD) */
.ds-decision {
  border-left: 4px solid var(--ds-accent);
  background: var(--ds-accent-soft);
  border-radius: 10px;
  padding: 12px 16px;
  margin-bottom: 14px;
}
.ds-decision.lvl-act { border-left-color: var(--ds-crit); background: var(--ds-crit-soft); }
.ds-decision.lvl-watch { border-left-color: var(--ds-warn); background: var(--ds-warn-soft); }
.ds-decision.lvl-hold { border-left-color: var(--ds-good); background: var(--ds-good-soft); }

.ds-decision-eyebrow {
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--ds-accent-ink);
  margin-bottom: 4px;
}
.ds-decision.lvl-act .ds-decision-eyebrow { color: var(--ds-crit); }
.ds-decision.lvl-watch .ds-decision-eyebrow { color: var(--ds-warn); }
.ds-decision.lvl-hold .ds-decision-eyebrow { color: var(--ds-good); }

.ds-decision-headline {
  font-family: 'Spectral', ui-serif, Georgia, serif;
  font-size: 20px;
  font-weight: 500;
  color: var(--ds-text);
  line-height: 1.3;
  text-wrap: balance;
}

.ds-decision-detail {
  font-size: 13px;
  color: var(--ds-muted);
  margin-top: 4px;
  line-height: 1.5;
}

/* 2 · Key Insights */
.ds-insights {
  background: var(--ds-surface);
  border: 1px solid var(--ds-border);
  border-radius: 12px;
  box-shadow: var(--ds-shadow);
  padding: 14px 16px;
  margin-bottom: 14px;
}

.ds-insights-title {
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.05em;
  text-transform: uppercase;
  color: var(--ds-muted);
  margin-bottom: 8px;
}

.ds-insights-list {
  margin: 0;
  padding-left: 18px;
}

.ds-insights-list li {
  font-size: 13px;
  color: var(--ds-body);
  line-height: 1.5;
  margin-bottom: 4px;
}

/* 3 · Widget grid — responsive 2-col, 1-col on narrow */
.ds-rich-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}

/* charts + tables span the full width; kpis take one column */
.ds-rich-chart,
.ds-rich-table {
  grid-column: span 2;
}

@media (max-width: 640px) {
  .ds-rich-grid {
    grid-template-columns: 1fr;
  }
  .ds-rich-chart,
  .ds-rich-table {
    grid-column: span 1;
  }
}

/* KPI card */
.ds-kpi {
  position: relative;
  background: var(--ds-surface);
  border: 1px solid var(--ds-border);
  border-radius: 12px;
  box-shadow: var(--ds-shadow);
  padding: 15px 14px 12px;
  overflow: hidden;
  min-width: 0;
}

.ds-kpi-stripe {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 3px;
  background: var(--kpi-accent, var(--ds-accent));
}

.ds-kpi-label {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.05em;
  text-transform: uppercase;
  color: var(--ds-muted);
}

.ds-kpi-value {
  font-family: 'Spectral', ui-serif, Georgia, serif;
  font-size: 28px;
  font-weight: 500;
  color: var(--ds-text);
  line-height: 1.15;
  margin-top: 5px;
  font-variant-numeric: tabular-nums;
}

.ds-kpi-unit {
  font-size: 14px;
  font-weight: 400;
  color: var(--ds-muted);
  margin-left: 3px;
}

.ds-kpi-sub {
  font-size: 12px;
  color: var(--ds-muted);
  margin-top: 3px;
}

.ds-kpi-delta {
  display: inline-block;
  font-size: 11px;
  font-weight: 600;
  border-radius: 999px;
  padding: 1px 8px;
  margin-top: 7px;
  font-variant-numeric: tabular-nums;
}

.ds-up {
  color: var(--ds-good);
  background: var(--ds-good-soft);
}

.ds-down {
  color: var(--ds-crit);
  background: var(--ds-crit-soft);
}

.ds-kpi-explain-toggle {
  display: block;
  margin-top: 9px;
  font-size: 11px;
  font-weight: 600;
  color: var(--ds-accent);
  background: none;
  border: none;
  padding: 0;
  cursor: pointer;
}

.ds-kpi-explain {
  margin-top: 7px;
  border-top: 1px solid var(--ds-hairline);
  padding-top: 7px;
}

.ds-kpi-explain p {
  font-size: 12px;
  color: var(--ds-body);
  margin: 3px 0;
  line-height: 1.45;
}

.ds-kpi-explain b {
  color: var(--ds-text);
  font-weight: 600;
  margin-right: 5px;
}

/* Chart + table cards */
.ds-chart,
.ds-rich-table {
  background: var(--ds-surface);
  border: 1px solid var(--ds-border);
  border-radius: 12px;
  box-shadow: var(--ds-shadow);
  padding: 14px;
  min-width: 0;
}

.ds-chart-title {
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 0.05em;
  text-transform: uppercase;
  color: var(--ds-muted);
  margin-bottom: 10px;
}

.ds-chart-canvas-wrap {
  width: 100%;
  height: 158px;
}

.ds-chart-canvas-wrap canvas {
  display: block;
  width: 100%;
  height: 158px;
}

.ds-rich-table-body {
  min-height: 120px;
  font-variant-numeric: tabular-nums;
}
</style>
