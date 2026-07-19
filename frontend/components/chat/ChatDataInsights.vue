<template>
  <!-- Additive smart summary: KPI strip + insight chips derived from a create_data
       result. Renders NOTHING when it can't derive (no rows / no numeric measure),
       so it can never break the surrounding chat. -->
  <div v-if="ready" class="cdi">
    <div class="cdi-kpis">
      <div v-for="k in kpis" :key="k.l" class="cdi-kpi">
        <div class="cdi-l">{{ k.l }}</div>
        <div class="cdi-v">{{ k.v }}</div>
        <div v-if="k.d" class="cdi-d">{{ k.d }}</div>
      </div>
    </div>
    <div v-if="chips.length" class="cdi-chips">
      <span v-for="(c, i) in chips" :key="i" class="cdi-chip">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><path d="M6 15l6-6 6 6"/></svg>
        <span v-html="c"></span>
      </span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{ toolExecution: any }>()

// ── pull rows + columns from the create_data result (defensive) ──────────────
const rows = computed<any[]>(() => {
  try {
    const rj = props.toolExecution?.result_json
    const r = rj?.data?.rows || rj?.data_preview?.rows || rj?.rows
    return Array.isArray(r) ? r : []
  } catch { return [] }
})

const money = /amount|value|revenue|usd|price|total|sum|cost|spend|sales/i

function numericCols(sample: any): string[] {
  if (!sample || typeof sample !== 'object') return []
  return Object.keys(sample).filter(k => {
    const v = sample[k]
    return typeof v === 'number' || (typeof v === 'string' && v !== '' && !isNaN(Number(v.replace(/[,$%\s]/g, ''))))
  })
}
function catCols(sample: any): string[] {
  if (!sample || typeof sample !== 'object') return []
  return Object.keys(sample).filter(k => typeof sample[k] === 'string' && isNaN(Number(String(sample[k]).replace(/[,$%\s]/g, ''))))
}
const num = (v: any) => {
  const n = typeof v === 'number' ? v : Number(String(v ?? '').replace(/[,$%\s]/g, ''))
  return isFinite(n) ? n : 0
}

// choose the measure column with the largest total magnitude, and a category col
const model = computed(() => {
  const rs = rows.value
  if (rs.length < 2) return null
  const nc = numericCols(rs[0])
  const cc = catCols(rs[0])
  if (!nc.length || !cc.length) return null
  let best = nc[0], bestSum = -1
  for (const c of nc) {
    const s = rs.reduce((a, r) => a + Math.abs(num(r[c])), 0)
    if (s > bestSum) { bestSum = s; best = c }
  }
  const cat = cc[0]
  const isMoney = money.test(best)
  const sorted = [...rs].map(r => ({ k: String(r[cat]), v: num(r[best]) })).sort((a, b) => b.v - a.v)
  return { measure: best, cat, isMoney, sorted }
})

const ready = computed(() => !!model.value && model.value.sorted.length >= 2)

function fmt(v: number, money = false): string {
  const abs = Math.abs(v)
  let s: string
  if (abs >= 1e6) s = (v / 1e6).toFixed(2) + 'M'
  else if (abs >= 1e3) s = Math.round(v / 1e3) + 'K'
  else s = String(Math.round(v * 100) / 100)
  return (money ? '$' : '') + s
}

const kpis = computed(() => {
  const m = model.value!
  const rs = m.sorted
  const total = rs.reduce((a, r) => a + r.v, 0)
  const top = rs[0]
  const avg = total / rs.length
  const label = m.measure.replace(/_/g, ' ')
  return [
    { l: 'Total ' + label, v: fmt(total, m.isMoney) },
    { l: 'Rows', v: String(rs.length) },
    { l: 'Top · ' + top.k, v: fmt(top.v, m.isMoney), d: total ? Math.round(top.v / total * 100) + '% of total' : '' },
    { l: 'Average', v: fmt(avg, m.isMoney) },
  ]
})

const chips = computed(() => {
  const m = model.value!
  const rs = m.sorted
  const total = rs.reduce((a, r) => a + r.v, 0)
  const out: string[] = []
  if (rs.length >= 2 && rs[1].v > 0) {
    const lead = Math.round((rs[0].v / rs[1].v - 1) * 100)
    if (lead > 0) out.push(`<b>${rs[0].k}</b> leads +${lead}% vs #2`)
  }
  if (total > 0 && rs.length >= 3) {
    const top2 = Math.round((rs[0].v + rs[1].v) / total * 100)
    out.push(`Top 2 = <b>${top2}%</b> of total`)
  }
  if (rs.length >= 3) {
    const last = rs[rs.length - 1]
    out.push(`<b>${last.k}</b> trails (${fmt(last.v, m.isMoney)})`)
  }
  return out.slice(0, 3)
})
</script>

<style scoped>
.cdi { margin: 6px 0 2px; }
.cdi-kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 7px; }
@media (max-width: 560px) { .cdi-kpis { grid-template-columns: repeat(2, 1fr); } }
.cdi-kpi { border: 1px solid #E7EAEE; border-radius: 11px; background: #FFFFFF; padding: 10px 12px; box-shadow: 0 1px 2px rgba(28,25,23,.04); }
.cdi-l { font-size: 9.5px; color: #9aa0aa; text-transform: uppercase; letter-spacing: .05em; font-weight: 800; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.cdi-v { font-size: 19px; font-weight: 700; margin-top: 2px; font-variant-numeric: tabular-nums; letter-spacing: -.02em; color: #1c1e22; }
.cdi-d { font-size: 11px; font-weight: 700; color: #2E7D5B; margin-top: 1px; }
.cdi-chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
.cdi-chip { display: inline-flex; align-items: center; gap: 6px; font-size: 12px; font-weight: 600; color: #57534E; background: #FFFFFF; border: 1px solid #E7EAEE; border-radius: 20px; padding: 5px 10px; }
.cdi-chip svg { width: 12px; height: 12px; color: #C2541E; flex: none; }
.cdi-chip :deep(b) { color: #1c1e22; }
</style>
