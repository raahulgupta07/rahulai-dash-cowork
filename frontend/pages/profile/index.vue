<template>
  <div class="px-6 md:px-8 py-6 text-sm text-[#1c1e22] bg-[#FBFBFC] flex-1 overflow-y-auto">
    <div class="max-w-[1120px] mx-auto">

      <!-- page header -->
      <div class="mb-5">
        <h1 class="text-[28px] leading-tight font-medium text-[#1c1e22]" style="font-family: 'Spectral', ui-serif, Georgia, serif">Profile</h1>
        <p class="text-[13.5px] text-[#6b7280] mt-1.5 max-w-[520px]">Your usage, activity and skills.</p>
      </div>

      <!-- identity row (left-aligned) -->
      <div class="flex items-center gap-3.5 mb-6">
        <div class="prof-avatar">{{ initials }}</div>
        <div class="min-w-0">
          <div class="flex items-center gap-2 flex-wrap">
            <span
              class="text-[19px] font-medium text-[#1c1e22] leading-tight"
              style="font-family: 'Spectral', ui-serif, Georgia, serif"
            >{{ displayName }}</span>
            <span class="prof-role-chip">{{ roleLabel }}</span>
          </div>
          <div class="text-[13px] text-[#6b7280] mt-0.5">@{{ handle }}</div>
        </div>
      </div>

      <!-- stat strip -->
      <section class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3 mb-6">
        <div class="rounded-2xl border border-[#E7EAEE] bg-white px-4 py-3.5">
          <div class="text-[20px] font-semibold text-[#1c1e22] leading-none tnum">{{ humanTokens(stats.lifetime_tokens) }}</div>
          <div class="text-[12px] text-[#6b7280] mt-1.5">Lifetime tokens</div>
        </div>
        <div class="rounded-2xl border border-[#E7EAEE] bg-white px-4 py-3.5">
          <div class="text-[20px] font-semibold text-[#1c1e22] leading-none tnum">{{ humanTokens(stats.peak_day_tokens) }}</div>
          <div class="text-[12px] text-[#6b7280] mt-1.5">Peak day</div>
        </div>
        <div class="rounded-2xl border border-[#E7EAEE] bg-white px-4 py-3.5">
          <div class="text-[20px] font-semibold text-[#1c1e22] leading-none tnum">{{ humanDuration(stats.longest_task_seconds) }}</div>
          <div class="text-[12px] text-[#6b7280] mt-1.5">Longest task</div>
        </div>
        <div class="rounded-2xl border border-[#E7EAEE] bg-white px-4 py-3.5">
          <div class="text-[20px] font-semibold text-[#1c1e22] leading-none tnum">{{ stats.current_streak || 0 }}<span class="text-[13px] font-medium text-[#6b7280] ms-0.5">d</span></div>
          <div class="text-[12px] text-[#6b7280] mt-1.5">Current streak</div>
        </div>
        <div class="rounded-2xl border border-[#E7EAEE] bg-white px-4 py-3.5">
          <div class="text-[20px] font-semibold text-[#1c1e22] leading-none tnum">{{ stats.longest_streak || 0 }}<span class="text-[13px] font-medium text-[#6b7280] ms-0.5">d</span></div>
          <div class="text-[12px] text-[#6b7280] mt-1.5">Longest streak</div>
        </div>
      </section>

      <!-- Token activity -->
      <section class="rounded-2xl border border-[#E7EAEE] bg-white p-5 mb-4">
        <div class="flex items-center justify-between mb-4">
          <h2 class="text-[16px] font-medium text-[#1c1e22]" style="font-family: 'Spectral', ui-serif, Georgia, serif">Token activity</h2>
          <div class="inline-flex items-center gap-0.5 rounded-full bg-[#EEF0F3] p-0.5">
            <button
              v-for="p in modes"
              :key="p"
              class="px-3 py-1 rounded-full text-[12px] font-medium transition-colors"
              :class="activeMode === p ? 'bg-[#C2541E] text-white' : 'text-[#6b7280] hover:text-[#1c1e22]'"
              @click="activeMode = p"
            >{{ p }}</button>
          </div>
        </div>

        <div class="prof-heat-scroll">
          <div class="prof-heat-grid">
            <div v-for="(col, ci) in heatColumns" :key="ci" class="prof-heat-col">
              <div
                v-for="(cell, ri) in col"
                :key="ri"
                class="prof-heat-cell"
                :style="{ background: cell ? bucketColor(cell.tokens) : 'transparent' }"
                :title="cell ? `${cell.date} · ${humanTokens(cell.tokens)} tokens` : ''"
              />
            </div>
          </div>
          <div class="prof-months">
            <span
              v-for="(m, i) in monthLabels"
              :key="i"
              class="prof-month"
              :style="{ left: m.left + 'px' }"
            >{{ m.label }}</span>
          </div>
        </div>
        <div class="prof-legend">
          <span class="prof-legend-lbl">Less</span>
          <span v-for="(c, i) in legendColors" :key="i" class="prof-legend-cell" :style="{ background: c }" />
          <span class="prof-legend-lbl">More</span>
        </div>
      </section>

      <!-- Two columns -->
      <section class="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div class="rounded-2xl border border-[#E7EAEE] bg-white p-5">
          <h2 class="text-[16px] font-medium text-[#1c1e22] mb-2" style="font-family: 'Spectral', ui-serif, Georgia, serif">Activity insights</h2>
          <ul class="prof-rows">
            <li class="prof-row">
              <span class="prof-row-lbl"><UIcon name="i-heroicons-bolt" class="prof-ic" /> Fast Mode</span>
              <span class="prof-row-val" :class="{ 'prof-muted': !insights.fast_mode_used }">
                {{ insights.fast_mode_used ? 'Used' : '—' }}
              </span>
            </li>
            <li class="prof-row">
              <span class="prof-row-lbl"><UIcon name="i-heroicons-cpu-chip" class="prof-ic" /> Most used model</span>
              <span class="prof-row-val" :class="{ 'prof-muted': !insights.most_used_model }">
                <template v-if="insights.most_used_model">
                  {{ shortModel(insights.most_used_model) }}
                  <span class="prof-pct tnum">{{ insights.most_used_model_pct }}%</span>
                </template>
                <template v-else>—</template>
              </span>
            </li>
            <li class="prof-row">
              <span class="prof-row-lbl"><UIcon name="i-heroicons-sparkles" class="prof-ic" /> Skills explored</span>
              <span class="prof-row-val tnum" :class="{ 'prof-muted': !insights.skills_explored }">
                {{ insights.skills_explored || '—' }}
              </span>
            </li>
            <li class="prof-row">
              <span class="prof-row-lbl"><UIcon name="i-heroicons-wrench-screwdriver" class="prof-ic" /> Total skills used</span>
              <span class="prof-row-val tnum" :class="{ 'prof-muted': !insights.total_skills_used }">
                {{ insights.total_skills_used || '—' }}
              </span>
            </li>
            <li class="prof-row">
              <span class="prof-row-lbl"><UIcon name="i-heroicons-rectangle-stack" class="prof-ic" /> Total tasks</span>
              <span class="prof-row-val tnum" :class="{ 'prof-muted': !insights.total_tasks }">
                {{ insights.total_tasks || '—' }}
              </span>
            </li>
            <li class="prof-row">
              <span class="prof-row-lbl"><UIcon name="i-heroicons-document-chart-bar" class="prof-ic" /> Reports created</span>
              <span class="prof-row-val tnum" :class="{ 'prof-muted': !insights.reports_created }">
                {{ insights.reports_created || '—' }}
              </span>
            </li>
          </ul>
        </div>

        <div class="rounded-2xl border border-[#E7EAEE] bg-white p-5">
          <h2 class="text-[16px] font-medium text-[#1c1e22] mb-2" style="font-family: 'Spectral', ui-serif, Georgia, serif">Most used skills</h2>
          <ul v-if="stats.most_used_skills && stats.most_used_skills.length" class="prof-skills">
            <li v-for="(s, i) in stats.most_used_skills" :key="i" class="prof-skill">
              <span class="prof-skill-ic"><UIcon name="i-heroicons-puzzle-piece" class="prof-ic" /></span>
              <span class="prof-skill-name">{{ s.name }}</span>
              <span class="prof-skill-runs tnum">{{ s.runs }} <span class="prof-skill-runs-lbl">runs</span></span>
            </li>
          </ul>
          <div v-else class="flex flex-col items-center justify-center py-14 text-center">
            <UIcon name="i-heroicons-puzzle-piece" class="w-8 h-8 text-[#9aa0aa] mb-2" />
            <p class="text-[13px] text-[#9aa0aa]">No skills run yet</p>
          </div>
        </div>
      </section>

      <!-- Instructions & Memory (HYBRID_USER_MEMORY, upstream #703) -->
      <section v-if="memoryOn" class="rounded-2xl border border-[#E7EAEE] bg-white p-5 mt-4">
        <div class="flex items-center justify-between mb-1">
          <h2 class="text-[16px] font-medium text-[#1c1e22]" style="font-family: 'Spectral', ui-serif, Georgia, serif">Instructions &amp; Memory</h2>
          <template v-if="confirmingClear">
            <span class="flex items-center gap-2">
              <span class="text-[12px] text-[#6b7280]">Clear all?</span>
              <button class="prof-mem-btn prof-mem-btn-danger" @click="clearAll">Yes, clear</button>
              <button class="prof-mem-btn prof-mem-btn-ghost" @click="confirmingClear = false">Cancel</button>
            </span>
          </template>
          <button v-else-if="memories.length" class="prof-mem-link" @click="confirmingClear = true">Clear all</button>
        </div>
        <p class="text-[12px] uppercase tracking-wide text-[#9aa0aa] mb-3">What the agent remembers about you · <span class="tnum">{{ memories.length }}/{{ memCap }}</span></p>

        <ul v-if="memories.length" class="prof-mem-list">
          <li v-for="m in memories" :key="m.id" class="prof-mem-item">
            <template v-if="editingId === m.id">
              <input v-model="editText" class="prof-mem-input" @keyup.enter="saveEdit(m)" @keyup.esc="cancelEdit" />
              <button class="prof-mem-btn" :disabled="!editText.trim()" @click="saveEdit(m)">Save</button>
              <button class="prof-mem-btn prof-mem-btn-ghost" @click="cancelEdit">Cancel</button>
            </template>
            <template v-else>
              <span class="prof-mem-text"><span v-if="m.mem_key" class="prof-mem-key">{{ m.mem_key }}</span>{{ m.text }}</span>
              <button class="prof-mem-icon" title="Edit" @click="startEdit(m)"><UIcon name="i-heroicons-pencil" class="w-3.5 h-3.5" /></button>
              <button class="prof-mem-icon" title="Delete" @click="removeMem(m)"><UIcon name="i-heroicons-trash" class="w-3.5 h-3.5" /></button>
            </template>
          </li>
        </ul>
        <div v-else class="prof-mem-empty">The agent hasn't saved anything about you yet.</div>

        <div v-if="adding" class="prof-mem-add">
          <input v-model="newText" placeholder="e.g. Prefer concise, bulleted answers" class="prof-mem-input" @keyup.enter="addMem" @keyup.esc="adding = false" />
          <button class="prof-mem-btn" :disabled="!newText.trim()" @click="addMem">Add</button>
          <button class="prof-mem-btn prof-mem-btn-ghost" @click="adding = false; newText = ''">Cancel</button>
        </div>
        <button v-else-if="memories.length < memCap" class="prof-mem-addlink" @click="adding = true"><UIcon name="i-heroicons-plus" class="w-3.5 h-3.5" /> Add memory</button>
        <p v-else class="text-[12px] text-[#9aa0aa] mt-2">Memory is full — delete one to add another.</p>

        <p class="text-[11.5px] text-[#9aa0aa] mt-3 pt-3 border-t border-[#EEF0F3]">Used in chat &amp; deep analysis only. Organization instructions always take priority.</p>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
// Self-contained Profile page — usage dashboard. Fail-soft everywhere: a failed
// stats fetch leaves the defaults, so the page always renders.
const { data: currentUser } = useAuth()

const modes = ['Daily', 'Weekly', 'Cumulative']
const activeMode = ref('Daily')

type Daily = { date: string; tokens: number }
type Skill = { name: string; runs: number }
interface Stats {
  lifetime_tokens: number
  peak_day_tokens: number
  longest_task_seconds: number
  current_streak: number
  longest_streak: number
  daily: Daily[]
  insights: {
    most_used_model: string | null
    most_used_model_pct: number
    skills_explored: number
    total_skills_used: number
    total_tasks: number
    reports_created: number
    fast_mode_used: boolean
  }
  most_used_skills: Skill[]
}

const DEFAULTS: Stats = {
  lifetime_tokens: 0,
  peak_day_tokens: 0,
  longest_task_seconds: 0,
  current_streak: 0,
  longest_streak: 0,
  daily: [],
  insights: {
    most_used_model: null,
    most_used_model_pct: 0,
    skills_explored: 0,
    total_skills_used: 0,
    total_tasks: 0,
    reports_created: 0,
    fast_mode_used: false,
  },
  most_used_skills: [],
}

const stats = ref<Stats>({ ...DEFAULTS })
const insights = computed(() => stats.value.insights || DEFAULTS.insights)

onMounted(async () => {
  try {
    const { data } = await useMyFetch('/me/profile-stats')
    if (data?.value) {
      const d = data.value as any
      stats.value = {
        ...DEFAULTS,
        ...d,
        insights: { ...DEFAULTS.insights, ...(d.insights || {}) },
        daily: Array.isArray(d.daily) ? d.daily : [],
        most_used_skills: Array.isArray(d.most_used_skills) ? d.most_used_skills : [],
      }
    }
  } catch (_) {
    // fail-soft — keep defaults
  }
  await loadMemFlag()
  await loadMemories()
})

// ---- Instructions & Memory (HYBRID_USER_MEMORY) ----
type Memory = { id: string; mem_key: string; text: string; created_at?: string }
const memoryOn = ref(false)
const memories = ref<Memory[]>([])
const memCap = ref(50)
const adding = ref(false)
const newText = ref('')
const editingId = ref<string | null>(null)
const editText = ref('')
const confirmingClear = ref(false)

async function loadMemFlag() {
  try {
    const resp = await useMyFetch('/organization/hybrid-flags', { method: 'GET' })
    const rows = ((resp as any)?.data?.value as any[]) || []
    const row = rows.find((r) => r.key === 'USER_MEMORY' || r.env_name === 'HYBRID_USER_MEMORY')
    memoryOn.value = !!row?.effective
  } catch {
    memoryOn.value = false
  }
}
async function loadMemories() {
  if (!memoryOn.value) return
  try {
    const { data } = await useMyFetch('/users/me/memories')
    const d = data?.value as any
    if (d) {
      memories.value = Array.isArray(d.items) ? d.items : []
      memCap.value = d.cap || 50
    }
  } catch {
    // fail-soft — leave list as-is
  }
}
async function addMem() {
  const t = newText.value.trim()
  if (!t) return
  try {
    await useMyFetch('/users/me/memories', { method: 'POST', body: { text: t, mem_key: null } })
    newText.value = ''
    adding.value = false
    await loadMemories()
  } catch {
    // fail-soft
  }
}
function startEdit(m: Memory) {
  editingId.value = m.id
  editText.value = m.text
}
function cancelEdit() {
  editingId.value = null
  editText.value = ''
}
async function saveEdit(m: Memory) {
  const t = editText.value.trim()
  if (!t) return
  try {
    await useMyFetch(`/users/me/memories/${m.id}`, { method: 'PUT', body: { text: t, mem_key: m.mem_key || null } })
    cancelEdit()
    await loadMemories()
  } catch {
    // fail-soft
  }
}
async function removeMem(m: Memory) {
  try {
    await useMyFetch(`/users/me/memories/${m.id}`, { method: 'DELETE' })
    await loadMemories()
  } catch {
    // fail-soft
  }
}
async function clearAll() {
  try {
    await useMyFetch('/users/me/memories', { method: 'DELETE' })
    confirmingClear.value = false
    await loadMemories()
  } catch {
    // fail-soft
  }
}

// ---- Identity ----
const displayName = computed<string>(() => {
  const u = currentUser.value as any
  return u?.name || u?.email?.split('@')[0] || 'You'
})
const handle = computed<string>(() => {
  const u = currentUser.value as any
  const base = (u?.email?.split('@')[0] || u?.name || 'you').toLowerCase()
  return base.replace(/[^a-z0-9_.]/g, '')
})
const roleLabel = computed<string>(() => {
  const u = currentUser.value as any
  if (u?.is_superuser) return 'ADMIN'
  return (u?.role || 'MEMBER').toString().toUpperCase()
})
const initials = computed<string>(() => {
  const n = displayName.value.trim()
  const parts = n.split(/\s+/)
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase()
  return n.slice(0, 2).toUpperCase()
})

// ---- Formatters ----
function humanTokens(n: number): string {
  const v = Number(n) || 0
  if (v >= 1e9) return (v / 1e9).toFixed(1) + 'B'
  if (v >= 1e6) return (v / 1e6).toFixed(1) + 'M'
  if (v >= 1e3) return (v / 1e3).toFixed(1) + 'K'
  return String(v)
}
function humanDuration(sec: number): string {
  const s = Math.max(0, Math.floor(Number(sec) || 0))
  if (s === 0) return '—'
  const m = Math.floor(s / 60)
  const rem = s % 60
  if (m === 0) return `${rem}s`
  return `${m}m ${rem.toString().padStart(2, '0')}s`
}
function shortModel(m: string): string {
  if (!m) return '—'
  const parts = m.split('/')
  return parts[parts.length - 1]
}

// ---- Heat-map ----
const HEAT_BUCKETS = ['#F1E7DC', '#F0CFAF', '#E19E63', '#C2541E', '#8F3A11']
const legendColors = HEAT_BUCKETS

const maxDaily = computed<number>(() => {
  let mx = 0
  for (const d of stats.value.daily) mx = Math.max(mx, Number(d.tokens) || 0)
  return mx
})

function bucketColor(tokens: number): string {
  const t = Number(tokens) || 0
  if (t <= 0) return HEAT_BUCKETS[0]
  const mx = maxDaily.value
  if (mx <= 0) return HEAT_BUCKETS[0]
  const r = t / mx
  if (r <= 0.25) return HEAT_BUCKETS[1]
  if (r <= 0.5) return HEAT_BUCKETS[2]
  if (r <= 0.75) return HEAT_BUCKETS[3]
  return HEAT_BUCKETS[4]
}

// 52 columns x 7 rows built from daily (last 371 days). Column 0 = oldest.
const heatColumns = computed<(Daily | null)[][]>(() => {
  const daily = stats.value.daily || []
  const cols: (Daily | null)[][] = []
  // pad to a multiple of 7 at the front so the last day sits at the end
  const total = daily.length
  const cells: (Daily | null)[] = [...daily]
  const remainder = total % 7
  if (remainder !== 0) {
    const pad = 7 - remainder
    for (let i = 0; i < pad; i++) cells.unshift(null)
  }
  for (let i = 0; i < cells.length; i += 7) {
    cols.push(cells.slice(i, i + 7))
  }
  return cols
})

// Month labels aligned to columns (9px cell + 2px gap => 11px stride).
const STRIDE = 11
const monthLabels = computed<{ label: string; left: number }[]>(() => {
  const out: { label: string; left: number }[] = []
  const cols = heatColumns.value
  let lastMonth = -1
  cols.forEach((col, ci) => {
    // first non-null cell in the column defines its month
    const cell = col.find((c) => c) as Daily | undefined
    if (!cell) return
    const dt = new Date(cell.date + 'T00:00:00')
    const mo = dt.getMonth()
    if (mo !== lastMonth) {
      lastMonth = mo
      out.push({
        label: dt.toLocaleString('en-US', { month: 'short' }),
        left: ci * STRIDE,
      })
    }
  })
  return out
})
</script>

<style scoped>
/* Identity avatar — keeps the terracotta accent (canonical accent tokens) */
.prof-avatar {
  width: 48px; height: 48px; border-radius: 9999px; flex: none;
  display: flex; align-items: center; justify-content: center;
  background: linear-gradient(140deg, #C2541E, #A8330F);
  color: #fff; font-weight: 600; font-size: 17px;
  letter-spacing: 0.5px;
}
.prof-role-chip {
  font-size: 10.5px; font-weight: 600; letter-spacing: 0.6px;
  padding: 2px 9px; border-radius: 9999px;
  background: #FBEFE4; color: #A8330F; border: 1px solid #E8C9B5;
}

/* Heat-map */
.prof-heat-scroll { overflow-x: auto; padding-bottom: 2px; }
.prof-heat-grid { display: flex; gap: 2px; width: max-content; }
.prof-heat-col { display: flex; flex-direction: column; gap: 2px; }
.prof-heat-cell { width: 11px; height: 11px; border-radius: 2px; }
.prof-months { position: relative; height: 13px; margin-top: 4px; width: max-content; }
.prof-month { position: absolute; top: 0; font-size: 9.5px; color: #9aa0aa; white-space: nowrap; }
.prof-legend { display: flex; align-items: center; gap: 4px; justify-content: flex-end; margin-top: 10px; }
.prof-legend-lbl { font-size: 10.5px; color: #9aa0aa; }
.prof-legend-cell { width: 11px; height: 11px; border-radius: 2px; }

/* Insights rows */
.prof-rows { list-style: none; margin: 0; padding: 0; }
.prof-row {
  display: flex; align-items: center; justify-content: space-between;
  padding: 8px 0; border-bottom: 1px solid #EEF0F3; font-size: 13.5px;
}
.prof-row:last-child { border-bottom: none; }
.prof-row-lbl { display: inline-flex; align-items: center; gap: 8px; color: #6b7280; }
.prof-ic { width: 15px; height: 15px; color: #C2541E; }
.prof-row-val { font-weight: 600; color: #1c1e22; display: inline-flex; align-items: baseline; gap: 6px; }
.prof-pct { font-size: 12px; font-weight: 500; color: #6b7280; }
.prof-muted { color: #9aa0aa !important; font-weight: 500; }

/* Skills list */
.prof-skills { list-style: none; margin: 0; padding: 0; }
.prof-skill { display: flex; align-items: center; gap: 12px; padding: 8px 0; border-bottom: 1px solid #EEF0F3; }
.prof-skill:last-child { border-bottom: none; }
.prof-skill-ic {
  width: 28px; height: 28px; border-radius: 8px; flex: none;
  display: flex; align-items: center; justify-content: center;
  background: #FBEFE4;
}
.prof-skill-name { flex: 1 1 auto; font-size: 13.5px; color: #1c1e22; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.prof-skill-runs { font-size: 13.5px; font-weight: 600; color: #1c1e22; }
.prof-skill-runs-lbl { font-size: 12px; font-weight: 500; color: #9aa0aa; }

.tnum { font-variant-numeric: tabular-nums; }

/* Instructions & Memory */
.prof-mem-list { list-style: none; margin: 0; padding: 0; }
.prof-mem-item {
  display: flex; align-items: center; gap: 8px;
  padding: 8px 0; border-bottom: 1px solid #EEF0F3; font-size: 13.5px;
}
.prof-mem-item:last-child { border-bottom: none; }
.prof-mem-text { flex: 1 1 auto; min-width: 0; color: #1c1e22; word-break: break-word; }
.prof-mem-key {
  display: inline-block; margin-right: 7px; padding: 1px 7px; border-radius: 6px;
  background: #FBEFE4; color: #A8330F; font-size: 11px; font-weight: 600; vertical-align: middle;
}
.prof-mem-icon {
  flex: none; width: 26px; height: 26px; border-radius: 7px;
  display: inline-flex; align-items: center; justify-content: center;
  color: #9aa0aa; transition: background 0.12s, color 0.12s;
}
.prof-mem-icon:hover { background: #F3F0EC; color: #C2541E; }
.prof-mem-empty { font-size: 13px; color: #9aa0aa; padding: 6px 0 2px; }
.prof-mem-input {
  flex: 1 1 auto; min-width: 0; font-size: 13.5px; color: #1c1e22;
  border: 1px solid #E7EAEE; border-radius: 8px; padding: 7px 10px; background: #fff;
}
.prof-mem-input:focus { outline: none; border-color: #C2541E; }
.prof-mem-add { display: flex; align-items: center; gap: 8px; margin-top: 10px; }
.prof-mem-btn {
  flex: none; font-size: 12.5px; font-weight: 500; padding: 6px 12px; border-radius: 8px;
  background: #C2541E; color: #fff; transition: opacity 0.12s;
}
.prof-mem-btn:disabled { opacity: 0.45; cursor: not-allowed; }
.prof-mem-btn-ghost { background: transparent; color: #6b7280; border: 1px solid #E7EAEE; }
.prof-mem-btn-danger { background: #B4230F; color: #fff; }
.prof-mem-addlink {
  display: inline-flex; align-items: center; gap: 5px; margin-top: 12px;
  font-size: 13px; font-weight: 500; color: #C2541E;
}
.prof-mem-addlink:hover { color: #A8330F; }
.prof-mem-link { font-size: 12.5px; font-weight: 500; color: #6b7280; }
.prof-mem-link:hover { color: #B4230F; }
</style>
