<template>
  <div>
    <!-- 4 action cards -->
    <div v-if="!activeCard" class="qsc-grid">
      <button v-for="card in CARDS" :key="card.key" type="button" class="qsc-card" @click="press(card)">
        <UIcon :name="card.icon" class="qsc-icon" />
        <span class="qsc-title">{{ card.title }}</span>
      </button>
    </div>
    <!-- completion list for the pressed card. Show rows instantly (static until the
         grounded set arrives, then swap); a tiny hint marks the personalizing pass. -->
    <div v-else class="qsc-list">
      <button v-for="(row, ri) in rowsFor(activeCard)" :key="ri" type="button" class="qsc-row" @click="pick(activeCard, row)">
        <UIcon :name="activeCard.icon" class="qsc-row-icon" />
        <span class="qsc-row-text"><span v-if="!row.full" class="qsc-stem">{{ activeCard.stem }}</span><span class="qsc-tail">{{ row.text }}</span></span>
      </button>
      <div class="qsc-foot">
        <span v-if="loading && !hasDynamic(activeCard)" class="qsc-personalizing">personalizing to your data…</span>
        <button type="button" class="qsc-back" @click="clear">
          <UIcon name="i-heroicons-x-mark" class="w-3.5 h-3.5" /> back
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted } from 'vue'

const props = defineProps<{
  dataSourceIds?: string[]
}>()
const emit = defineEmits<{ (e: 'pick', text: string): void }>()

const CARDS = [
  { key: 'build', bucket: 'build', title: 'Build a dashboard or deck', icon: 'i-heroicons-chart-bar-square', stem: 'Build ',
    variants: ['a dashboard for revenue & growth', 'a board deck of recent results', 'a KPI dashboard for this month', 'a report on top customers'] },
  { key: 'analyze', bucket: 'analyze', title: 'Deep analysis of the data', icon: 'i-heroicons-table-cells', stem: 'Analyze ',
    variants: ["what's driving the trend", 'the top and bottom performers', 'this month vs last', 'customer churn drivers'] },
  { key: 'brief', bucket: 'brief', title: 'Brief me on recent work', icon: 'i-heroicons-bars-3-bottom-left', stem: 'Brief me on ',
    variants: ['recent work', 'recent decisions', 'key updates for stakeholders', 'customer feedback'] },
  { key: 'automate', bucket: 'automate', title: 'Automate recurring work', icon: 'i-heroicons-clock', stem: 'Automate ',
    variants: ['a weekly summary report', 'a daily KPI digest', 'an alert on anomalies', 'a monthly deck'] },
]

const activeCard = ref<any>(null)
const buckets = ref<Record<string, string[]>>({})
const loading = ref(false)
let _lastKey = ''
let _debounce: any = null

function hasDynamic(card: any): boolean {
  return Array.isArray(buckets.value[card.bucket]) && buckets.value[card.bucket].length > 0
}
function rowsFor(card: any): { text: string; full: boolean }[] {
  if (hasDynamic(card)) return buckets.value[card.bucket].map((q) => ({ text: q, full: true }))
  return card.variants.map((v: string) => ({ text: v, full: false }))
}
function press(card: any) { activeCard.value = card }
function pick(card: any, row: { text: string; full: boolean }) {
  emit('pick', row.full ? row.text : (card.stem + row.text).trim())
}
function clear() { activeCard.value = null }

async function load() {
  const ids = (props.dataSourceIds || []).filter(Boolean)
  const key = [...ids].sort().join(',')
  if (key === _lastKey) return
  _lastKey = key
  if (!ids.length) { buckets.value = {}; return }
  loading.value = true
  try {
    const { data } = await useMyFetch('/suggestions/questions', { method: 'POST', body: { data_source_ids: ids } })
    buckets.value = (data.value as any) || {}
  } catch {
    buckets.value = {}
  } finally {
    loading.value = false
  }
}
function scheduleLoad() {
  clearTimeout(_debounce)
  _debounce = setTimeout(load, 400)
}

watch(() => props.dataSourceIds, scheduleLoad, { deep: true })
onMounted(load)
defineExpose({ clear })
</script>

<style scoped>
.qsc-grid {
  position: relative; z-index: 10; display: grid; grid-template-columns: repeat(2, 1fr);
  gap: 10px; width: 100%; max-width: 720px; margin: 0 auto;
}
@media (min-width: 768px) { .qsc-grid { grid-template-columns: repeat(4, 1fr); } }
.qsc-card {
  display: flex; flex-direction: column; align-items: flex-start; gap: 10px;
  padding: 14px; border-radius: 14px; background: #FBFBFC; border: 1px solid #E7EAEE;
  box-shadow: 0 1px 3px rgba(33,27,20,.05); text-align: left; cursor: pointer;
  transition: border-color .15s ease, box-shadow .15s ease, transform .15s ease;
}
.qsc-card:hover { border-color: #C2541E; box-shadow: 0 4px 12px rgba(194,84,30,.12); transform: translateY(-1px); }
.qsc-icon { width: 20px; height: 20px; color: #A8330F; }
.qsc-title { font-size: 13.5px; font-weight: 700; color: #1c1e22; line-height: 1.3; }
.qsc-list {
  position: relative; z-index: 10; display: flex; flex-direction: column; gap: 2px;
  width: 100%; max-width: 720px; margin: 0 auto; animation: qsc-in .2s ease;
}
@keyframes qsc-in { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: translateY(0); } }
.qsc-row {
  display: flex; align-items: center; gap: 10px; width: 100%; text-align: left;
  padding: 11px 12px; border-radius: 12px; background: transparent; cursor: pointer; transition: background .15s ease;
}
.qsc-row:hover { background: #F5F6F8; }
.qsc-row-icon { width: 16px; height: 16px; color: #1F9D57; flex-shrink: 0; }
.qsc-row-text { font-size: 14px; line-height: 1.3; }
.qsc-stem { color: #9aa0aa; }
.qsc-tail { color: #1c1e22; font-weight: 600; }
.qsc-foot { display: flex; align-items: center; justify-content: space-between; margin-top: 4px; padding: 0 4px; }
.qsc-personalizing { font-size: 11px; color: #b8b2a6; }
.qsc-back {
  margin-left: auto; display: inline-flex; align-items: center; gap: 4px;
  padding: 4px 8px; font-size: 11px; color: #9aa0aa; cursor: pointer; border-radius: 8px; transition: color .15s ease;
}
.qsc-back:hover { color: #C2541E; }
</style>
