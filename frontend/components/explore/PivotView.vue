<template>
  <div class="pv-root">
    <div class="pv-hint">
      <span class="pv-drag">▦ Rows</span>
      <select class="pv-select" :value="rowKey" @change="rowKey = ($event.target as HTMLSelectElement).value">
        <option v-for="d in dimOptions" :key="d.key" :value="d.key">{{ d.label }}</option>
      </select>
      <span class="pv-drag">▤ Cols</span>
      <select class="pv-select" :value="colKey" @change="colKey = ($event.target as HTMLSelectElement).value">
        <option v-for="d in dimOptions" :key="d.key" :value="d.key">{{ d.label }}</option>
      </select>
      <span class="pv-sigma">Σ crosstab with totals</span>
    </div>

    <!-- loading -->
    <div v-if="loading" class="pv-skel">
      <div v-for="n in 5" :key="n" class="pv-skel-row"></div>
    </div>

    <!-- empty / failed -->
    <div v-else-if="!rows.length || !columns.length" class="pv-empty">
      No crosstab data available for this pairing.
      <div class="pv-empty-hint">Pick two different dimensions or widen the time range.</div>
    </div>

    <!-- table -->
    <div v-else class="pv-table-wrap">
      <table class="pv-table">
        <thead>
          <tr>
            <th>{{ rowLabel }} ↓ / {{ colLabel }} →</th>
            <th v-for="(c, ci) in columns" :key="ci">{{ c }}</th>
            <th class="pv-total-col">Total</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(r, ri) in rows" :key="ri">
            <td>{{ r.label }}</td>
            <td v-for="(v, vi) in r.values" :key="vi">{{ fmtNum(v) }}</td>
            <td class="pv-total-col">{{ fmtNum(r.total) }}</td>
          </tr>
          <tr class="pv-grand">
            <td>Total</td>
            <td v-for="(t, ti) in colTotals" :key="ti">{{ fmtNum(t) }}</td>
            <td class="pv-total-col">{{ fmtNum(grandTotal) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import { useMyFetch } from '~/composables/useMyFetch'

interface DimRef { table: string; column: string; label?: string }

const props = defineProps<{
  dataSourceId: string
  measureSql: string
  dimensions: DimRef[]
}>()

const loading = ref(false)
const columns = ref<string[]>([])
const rows = ref<Array<{ label: string; values: number[]; total: number }>>([])
const colTotals = ref<number[]>([])
const grandTotal = ref(0)

const dimOptions = computed(() =>
  (props.dimensions || []).map((d) => ({
    key: `${d.table}.${d.column}`,
    label: d.label || d.column || `${d.table}.${d.column}`,
    ref: d,
  })),
)

const rowKey = ref('')
const colKey = ref('')

const rowDim = computed(() => dimOptions.value.find((d) => d.key === rowKey.value)?.ref || null)
const colDim = computed(() => dimOptions.value.find((d) => d.key === colKey.value)?.ref || null)
const rowLabel = computed(() => dimOptions.value.find((d) => d.key === rowKey.value)?.label || 'Rows')
const colLabel = computed(() => dimOptions.value.find((d) => d.key === colKey.value)?.label || 'Cols')

function fmtNum(v: number) {
  if (v == null || isNaN(v)) return '—'
  return Math.round(v).toLocaleString()
}

async function fetchPivot() {
  if (!props.dataSourceId || !rowDim.value || !colDim.value) {
    rows.value = []
    columns.value = []
    return
  }
  loading.value = true
  try {
    const { data, error } = await useMyFetch<any>('/explore/pivot', {
      method: 'POST',
      body: {
        data_source_id: props.dataSourceId,
        measure_sql: props.measureSql,
        row_dim: { table: rowDim.value.table, column: rowDim.value.column },
        col_dim: { table: colDim.value.table, column: colDim.value.column },
      },
    })
    const payload = (!error?.value && (data?.value as any)) || null
    columns.value = payload?.columns || []
    rows.value = (payload?.rows || []).map((r: any) => {
      const values = (r.values || []).map((n: any) => Number(n) || 0)
      return {
        label: r.label ?? r.name ?? '—',
        values,
        total: Number(r.total ?? values.reduce((a: number, b: number) => a + b, 0)),
      }
    })
    colTotals.value = payload?.col_totals || columns.value.map((_c, i) => rows.value.reduce((a, r) => a + (r.values[i] || 0), 0))
    grandTotal.value = Number(payload?.grand_total ?? rows.value.reduce((a, r) => a + r.total, 0))
  } catch {
    rows.value = []
    columns.value = []
    colTotals.value = []
    grandTotal.value = 0
  } finally {
    loading.value = false
  }
}

// Default row/col to the first two distinct dimensions.
watch(
  () => dimOptions.value.map((d) => d.key).join('|'),
  () => {
    if (!dimOptions.value.find((d) => d.key === rowKey.value)) rowKey.value = dimOptions.value[0]?.key || ''
    if (!dimOptions.value.find((d) => d.key === colKey.value)) {
      colKey.value = dimOptions.value.find((d) => d.key !== rowKey.value)?.key || dimOptions.value[0]?.key || ''
    }
  },
  { immediate: true },
)

watch(() => [rowKey.value, colKey.value, props.dataSourceId, props.measureSql].join('|'), () => fetchPivot())

onMounted(fetchPivot)
</script>

<style scoped>
.pv-root {
  --accent-wash: #eaf1fe;
  --panel: #ffffff;
  --panel-2: #f7f8fa;
  --line: #e6e8ec;
  --line-2: #d4d8de;
  --ink: #1c1e22;
  --ink-2: #4a5058;
  --ink-3: #8a9099;
  --sans: 'Hanken Grotesk', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  font-family: var(--sans);
  color: var(--ink);
  font-size: 13px;
  padding: 14px;
}
.pv-hint {
  display: flex;
  gap: 8px;
  align-items: center;
  flex-wrap: wrap;
  font-size: 12px;
  color: var(--ink-3);
  margin-bottom: 12px;
}
.pv-drag {
  border: 1px dashed var(--line-2);
  border-radius: 7px;
  padding: 4px 9px;
  font-weight: 700;
  color: var(--ink-2);
  background: var(--panel-2);
}
.pv-select {
  font-size: 12px;
  border: 1px solid var(--line-2);
  border-radius: 7px;
  background: var(--panel);
  color: var(--ink-2);
  padding: 4px 7px;
  font-weight: 650;
}
.pv-sigma {
  margin-left: auto;
  font-weight: 600;
}
.pv-skel {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.pv-skel-row {
  height: 34px;
  border-radius: 7px;
  background: linear-gradient(90deg, #eef1f5 25%, #eaf1fe 37%, #eef1f5 63%);
  background-size: 400% 100%;
  animation: pv-shimmer 1.4s ease infinite;
}
@keyframes pv-shimmer {
  0% { background-position: 100% 50%; }
  100% { background-position: 0 50%; }
}
.pv-empty {
  text-align: center;
  color: var(--ink-3);
  padding: 28px 12px;
  line-height: 1.55;
}
.pv-empty-hint {
  margin-top: 8px;
  font-size: 12px;
}
.pv-table-wrap {
  overflow-x: auto;
}
.pv-table {
  border-collapse: collapse;
  width: 100%;
  font-size: 12px;
  min-width: 640px;
}
.pv-table th,
.pv-table td {
  border: 1px solid var(--line);
  padding: 7px 11px;
  text-align: right;
  font-variant-numeric: tabular-nums;
}
.pv-table th {
  background: var(--panel-2);
  font-weight: 750;
  color: var(--ink-2);
  position: sticky;
  top: 0;
}
.pv-table td:first-child,
.pv-table th:first-child {
  text-align: left;
  font-weight: 700;
}
.pv-table tbody tr:hover td { background: var(--accent-wash); }
.pv-total-col { font-weight: 800; }
.pv-grand td {
  font-weight: 800;
  background: var(--panel-2);
}
@media (prefers-reduced-motion: reduce) {
  .pv-skel-row { animation: none; }
}
</style>
