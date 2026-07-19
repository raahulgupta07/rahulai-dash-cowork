<template>
  <div class="xp-root">
    <div class="xp-head">
      <span class="xp-ic">⌬</span>
      <div class="xp-head-txt">
        Explain — driver analysis
        <span class="xp-sub">ranked movers vs previous period</span>
      </div>
      <select
        v-if="dimOptions.length > 1"
        class="xp-dim-select"
        :value="selectedKey"
        @change="onDimChange(($event.target as HTMLSelectElement).value)"
      >
        <option v-for="d in dimOptions" :key="d.key" :value="d.key">{{ d.label }}</option>
      </select>
    </div>

    <div class="xp-body">
      <!-- loading -->
      <div v-if="loading" class="xp-skel-wrap">
        <div v-for="n in 3" :key="n" class="xp-skel-row"></div>
      </div>

      <!-- empty / failed -->
      <div v-else-if="!movers.length" class="xp-empty">
        No driver movement to explain for
        <b>{{ measureLabel || 'this measure' }}</b>
        <span v-if="selectedDim"> on {{ selectedDim.label }}</span>.
        <div class="xp-empty-hint">Try a different dimension or widen the time range.</div>
      </div>

      <!-- movers -->
      <template v-else>
        <div class="xp-headline">
          Versus the <b>previous period</b>, the <b>{{ measureLabel }}</b> change on
          <b>{{ selectedDim?.label }}</b> is concentrated in a few movers:
        </div>

        <div class="xp-movers">
          <div v-for="(m, i) in movers" :key="i" class="xp-mrow">
            <span class="xp-rank">{{ i + 1 }}</span>
            <span class="xp-who">{{ m.name }}</span>
            <span class="xp-chip">mover vs prev</span>
            <span class="xp-delta" :class="m.direction">
              {{ m.direction === 'up' ? '+' : '' }}{{ fmtDelta(m.delta) }}
            </span>
          </div>
        </div>

        <div v-if="implication" class="xp-implication">
          <b>Business implication:</b> <span v-html="implication"></span>
        </div>

        <div class="xp-actions">
          <button class="xp-btn xp-btn-primary" @click="filterToTopDriver">
            Filter to {{ topDriverName }}
          </button>
          <button class="xp-btn" @click="alertOnDriver">🔔 Alert on this</button>
        </div>
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import { useMyFetch } from '~/composables/useMyFetch'

interface DimRef { table: string; column: string; label?: string }
interface Mover { name: string; delta: number; direction: 'up' | 'down' }

const props = defineProps<{
  dataSourceId: string
  measure: string
  measureSql: string
  measureLabel: string
  dimensions: DimRef[]
  timeRange: { key: string; label: string } | string
}>()

const emit = defineEmits<{ (e: 'filter', payload: { table: string; column: string; label: string; value: string }): void }>()

const loading = ref(false)
const movers = ref<Mover[]>([])
const implication = ref('')

const dimOptions = computed(() =>
  (props.dimensions || []).map((d) => ({
    key: `${d.table}.${d.column}`,
    label: d.label || d.column || `${d.table}.${d.column}`,
    ref: d,
  })),
)

const selectedKey = ref<string>('')
const selectedDim = computed(() => dimOptions.value.find((d) => d.key === selectedKey.value)?.ref || null)

const topDriverName = computed(() => movers.value[0]?.name || 'top driver')

function timeRangeKey() {
  return typeof props.timeRange === 'string' ? props.timeRange : props.timeRange?.key
}

function fmtDelta(v: number) {
  if (v == null || isNaN(v)) return '0'
  const abs = Math.abs(v)
  if (abs >= 1000) return Math.round(v).toLocaleString()
  return String(v)
}

async function fetchExplain() {
  if (!props.dataSourceId || !selectedDim.value) {
    movers.value = []
    implication.value = ''
    return
  }
  loading.value = true
  try {
    const { data, error } = await useMyFetch<any>('/explore/explain', {
      method: 'POST',
      body: {
        data_source_id: props.dataSourceId,
        measure: props.measure,
        measure_sql: props.measureSql,
        measure_label: props.measureLabel,
        dimension: { table: selectedDim.value.table, column: selectedDim.value.column },
        time_range: timeRangeKey(),
      },
    })
    const payload = (!error?.value && (data?.value as any)) || null
    const rawMovers = payload?.movers || []
    movers.value = rawMovers
      .map((m: any) => ({
        name: m.name ?? m.label ?? m[0] ?? '—',
        delta: Number(m.delta ?? m.value ?? m[1] ?? 0),
        direction: (m.direction ?? m[2] ?? (Number(m.delta ?? 0) >= 0 ? 'up' : 'down')) as 'up' | 'down',
      }))
      .filter((m: Mover) => m.name && m.name !== '—')
    implication.value = payload?.implication || ''
  } catch {
    movers.value = []
    implication.value = ''
  } finally {
    loading.value = false
  }
}

function filterToTopDriver() {
  const top = movers.value[0]
  if (!top || !selectedDim.value) return
  emit('filter', {
    table: selectedDim.value.table,
    column: selectedDim.value.column,
    label: selectedDim.value.label,
    value: top.name,
  })
}

function alertOnDriver() {
  try {
    // eslint-disable-next-line no-alert
    window.alert(`An alert would be created on ${topDriverName.value} (${props.measureLabel}).`)
  } catch {
    /* no-op */
  }
}

function onDimChange(key: string) {
  selectedKey.value = key
}

// Default the selected dimension to the first option; refetch when inputs change.
watch(
  () => dimOptions.value.map((d) => d.key).join('|'),
  () => {
    if (!dimOptions.value.find((d) => d.key === selectedKey.value)) {
      selectedKey.value = dimOptions.value[0]?.key || ''
    }
  },
  { immediate: true },
)

watch(
  () => [selectedKey.value, props.measure, timeRangeKey(), props.dataSourceId, props.measureSql].join('|'),
  () => fetchExplain(),
)

onMounted(fetchExplain)
</script>

<style scoped>
.xp-root {
  --accent: #2f6feb;
  --accent-ink: #1e50c0;
  --accent-wash: #eaf1fe;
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
  --sans: 'Hanken Grotesk', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  font-family: var(--sans);
  color: var(--ink);
  font-size: 13px;
}
.xp-head {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 11px 14px;
  border-bottom: 1px solid var(--line);
}
.xp-ic {
  width: 22px;
  height: 22px;
  border-radius: 6px;
  display: grid;
  place-items: center;
  font-size: 12px;
  background: var(--accent-wash);
  color: var(--accent-ink);
}
.xp-head-txt {
  font-weight: 800;
  font-size: 12.5px;
  display: flex;
  flex-direction: column;
}
.xp-sub {
  font-weight: 600;
  color: var(--ink-3);
  font-size: 11px;
}
.xp-dim-select {
  margin-left: auto;
  font-size: 12px;
  border: 1px solid var(--line-2);
  border-radius: 8px;
  background: var(--panel-2);
  color: var(--ink-2);
  padding: 5px 8px;
  max-width: 180px;
}
.xp-body {
  padding: 14px;
}
.xp-skel-wrap {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.xp-skel-row {
  height: 38px;
  border-radius: 9px;
  background: linear-gradient(90deg, #eef1f5 25%, #eaf1fe 37%, #eef1f5 63%);
  background-size: 400% 100%;
  animation: xp-shimmer 1.4s ease infinite;
}
@keyframes xp-shimmer {
  0% { background-position: 100% 50%; }
  100% { background-position: 0 50%; }
}
.xp-empty {
  color: var(--ink-3);
  font-size: 13px;
  text-align: center;
  padding: 22px 12px;
  line-height: 1.55;
}
.xp-empty-hint {
  margin-top: 8px;
  font-size: 12px;
}
.xp-headline {
  font-size: 13.5px;
  line-height: 1.5;
}
.xp-headline b { font-weight: 800; }
.xp-movers {
  margin-top: 12px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.xp-mrow {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 11px;
  border: 1px solid var(--line);
  border-radius: 9px;
  background: var(--panel);
}
.xp-rank {
  width: 20px;
  height: 20px;
  border-radius: 6px;
  background: var(--accent-wash);
  color: var(--accent-ink);
  font-weight: 800;
  display: grid;
  place-items: center;
  font-size: 11px;
  flex-shrink: 0;
}
.xp-who {
  flex: 1;
  font-weight: 700;
  min-width: 0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.xp-chip {
  font-size: 10px;
  font-weight: 750;
  background: var(--accent-wash);
  color: var(--accent-ink);
  padding: 2px 7px;
  border-radius: 20px;
  flex-shrink: 0;
}
.xp-delta {
  font-weight: 800;
  font-variant-numeric: tabular-nums;
  flex-shrink: 0;
}
.xp-delta.up { color: var(--up); }
.xp-delta.down { color: var(--down); }
.xp-implication {
  margin-top: 12px;
  border-left: 3px solid var(--accent);
  background: var(--accent-wash);
  border-radius: 0 9px 9px 0;
  padding: 10px 13px;
  font-size: 13px;
  line-height: 1.5;
}
.xp-actions {
  margin-top: 12px;
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.xp-btn {
  border: 1px solid var(--line-2);
  background: var(--panel);
  color: var(--ink-2);
  border-radius: 8px;
  padding: 7px 12px;
  font-size: 12px;
  font-weight: 700;
  cursor: pointer;
}
.xp-btn:hover { border-color: var(--accent); color: var(--accent-ink); }
.xp-btn-primary {
  background: var(--accent);
  color: #fff;
  border-color: var(--accent);
}
.xp-btn-primary:hover { background: var(--accent-ink); color: #fff; }
@media (prefers-reduced-motion: reduce) {
  .xp-skel-row { animation: none; }
}
</style>
