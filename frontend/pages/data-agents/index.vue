<template>
  <!--
    Data Agent Hub (HYBRID_DATA_AGENT_HUB) — NEW, additive surface.
    Phase 1: real page — starter-prompts hero + a grouped "Sources" directory
    read live from /available_data_sources (the 47-connector registry) with
    Connected state derived from /connections. Read-only + fail-soft: every
    fetch degrades to an empty section, never a crash. Flag OFF → redirect to
    the classic /plugins so nothing about the old experience changes.
    Connect routes to the EXISTING connect surface (/connectors) — Phase 2 wires
    the inline modal; no backend is touched here.
  -->
  <div class="flex justify-center px-6 md:px-8 text-sm bg-[#FBFBFC] h-full overflow-y-auto">
    <div class="w-full max-w-[1000px] py-8 text-[#1c1e22]">

      <div v-if="loadingFlag" class="flex flex-col items-center justify-center py-24">
        <Spinner class="h-4 w-4 text-[#9aa0aa]" />
      </div>

      <template v-else-if="hubOn">
        <!-- Header -->
        <div class="flex items-start gap-4">
          <span class="shrink-0 w-14 h-14 rounded-2xl bg-[#FBEFE4] border border-[#E8C9B5] grid place-items-center text-[#C2541E]">
            <UIcon name="i-heroicons-chart-bar" class="w-7 h-7" />
          </span>
          <div class="min-w-0">
            <div class="flex items-center gap-2">
              <h1 class="text-2xl font-semibold tracking-tight" style="font-family:'Spectral',ui-serif,Georgia,serif">Data Agent</h1>
              <span class="text-[9px] font-bold uppercase tracking-wide text-[#C2541E] bg-[#FBEFE4] rounded px-1.5 py-0.5">Experimental</span>
            </div>
            <p class="mt-1.5 text-[#6b7280] max-w-2xl leading-relaxed">
              Answer product &amp; business questions across all your connected data — BI, warehouses and documents. Answers as you, only over what you can access.
            </p>
          </div>
          <button
            @click="startChat()"
            :disabled="starting"
            class="ml-auto shrink-0 inline-flex items-center gap-2 rounded-xl bg-[#1c1e22] text-white px-4 py-2.5 text-[14px] font-semibold hover:opacity-90 transition-opacity disabled:opacity-50"
          >
            <Spinner v-if="starting" class="w-4 h-4" /><UIcon v-else name="i-heroicons-play" class="w-4 h-4" /> Try now
          </button>
        </div>

        <!-- Starter prompts hero -->
        <div class="mt-6 rounded-2xl border border-[#E8C9B5] p-5 flex flex-col gap-2.5" style="background:linear-gradient(135deg,#FBF3E6,#F1EDFB)">
          <button
            v-for="p in starters"
            :key="p"
            @click="startChat(p)"
            :disabled="starting"
            class="group flex items-center gap-2.5 bg-white border border-[#E7EAEE] rounded-xl px-4 py-3 text-left hover:-translate-y-0.5 hover:shadow-[0_10px_28px_rgba(33,27,20,0.10)] transition-all disabled:opacity-60"
          >
            <span class="inline-flex items-center gap-1.5 font-bold text-[#C2541E] shrink-0">
              <UIcon name="i-heroicons-chart-bar" class="w-4 h-4" /> Data Agent
            </span>
            <span class="text-[14px] text-[#1c1e22]">{{ p }}</span>
            <UIcon name="i-heroicons-arrow-right" class="ml-auto w-4 h-4 text-[#9aa0aa] group-hover:text-[#C2541E]" />
          </button>
        </div>

        <!-- My Data Agents (saved, named — Studio-backed) -->
        <div class="mt-8 flex items-baseline gap-2.5">
          <h2 class="text-[18px] font-bold text-[#1c1e22]">My Data Agents</h2>
          <span v-if="savedAgents.length" class="text-[13px] text-[#9aa0aa] tabular-nums">{{ savedAgents.length }}</span>
          <button
            @click="showSaveModal = true"
            :disabled="!connectedCount"
            class="ml-auto inline-flex items-center gap-1.5 rounded-lg border border-[#E7EAEE] bg-white px-3 py-1.5 text-[12.5px] font-semibold text-[#1c1e22] hover:border-[#C2541E] hover:text-[#A8330F] transition-colors disabled:opacity-40"
            :title="connectedCount ? 'Save the connected sources as a named agent' : 'Connect a source first'"
          >
            <UIcon name="i-heroicons-bookmark" class="w-4 h-4" /> Save as agent
          </button>
        </div>
        <div v-if="!savedAgents.length" class="mt-2 rounded-xl border border-dashed border-[#E7EAEE] bg-white p-5 text-center text-[13px] text-[#9aa0aa]">
          No saved agents yet — connect sources below, then <b class="text-[#6b7280]">Save as agent</b> to reuse the setup next time.
        </div>
        <div v-else class="mt-2 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          <div
            v-for="a in savedAgents"
            :key="a.id"
            class="group flex items-center gap-3 rounded-xl border border-[#E7EAEE] bg-white p-3.5 hover:border-[#E8C9B5] hover:shadow-[0_8px_22px_rgba(33,27,20,0.07)] transition-all"
          >
            <span class="shrink-0 w-10 h-10 rounded-xl bg-[#FBEFE4] border border-[#E8C9B5] grid place-items-center text-[#C2541E]">
              <UIcon name="i-heroicons-chart-bar" class="w-5 h-5" />
            </span>
            <div class="min-w-0 flex-1">
              <div class="text-[14px] font-semibold text-[#1c1e22] truncate">{{ a.name }}</div>
              <div class="text-[11.5px] text-[#9aa0aa]">{{ a.source_count != null ? a.source_count + ' sources' : 'Data Agent' }}</div>
            </div>
            <button
              @click="openAgent(a)"
              :disabled="starting"
              class="shrink-0 inline-flex items-center gap-1 rounded-lg bg-[#C2541E] text-white px-3 py-1.5 text-[12px] font-semibold hover:bg-[#A8330F] transition-colors disabled:opacity-50"
            >Open <UIcon name="i-heroicons-arrow-right" class="w-3.5 h-3.5" /></button>
          </div>
        </div>

        <!-- Sources directory -->
        <div class="mt-8 flex items-baseline gap-2.5">
          <h2 class="text-[18px] font-bold text-[#1c1e22]">Sources</h2>
          <span class="text-[13px] text-[#9aa0aa] tabular-nums">{{ connectedCount }} connected · {{ catalog.length }} available</span>
        </div>

        <div v-if="loadingCatalog" class="flex items-center gap-2 text-[#9aa0aa] py-8">
          <Spinner class="h-4 w-4" /> Loading sources…
        </div>

        <template v-else>
          <div v-for="grp in groups" :key="grp.key" class="mt-1">
            <div class="mt-6 mb-1 text-[12px] font-semibold" :class="grp.pilot ? 'text-[#A8330F]' : 'text-[#6b7280]'">
              <span v-if="grp.pilot">★ </span>{{ grp.label }}
              <span v-if="grp.mcp" class="text-[#6C5CE0] font-bold">(via MCP)</span>
            </div>
            <div
              v-for="s in grp.items"
              :key="s.type"
              class="flex items-center gap-3 py-3 px-1 border-t border-[#F0E8DC]"
              :class="grp.pilot && isConnected(s) ? 'rounded-lg bg-[#FBF3E6] border-transparent px-3' : ''"
            >
              <span class="shrink-0 w-9 h-9 rounded-[10px] grid place-items-center text-white font-extrabold text-[11px]" :style="{ background: tileColor(s.type) }">
                {{ abbr(s.title) }}
              </span>
              <div class="min-w-0 flex-1">
                <div class="text-[14.5px] font-semibold text-[#1c1e22] flex items-center gap-1.5">
                  {{ s.title }}
                  <span v-if="s.ui_form === 'mcp'" class="text-[9px] font-bold uppercase px-1.5 py-0.5 rounded bg-[#F1EDFB] text-[#6C5CE0]">MCP</span>
                  <span v-else-if="isAdminReady(s)" class="text-[9px] font-bold uppercase px-1.5 py-0.5 rounded bg-[#EEF5EE] text-[#3f7d53] border border-[#CFE0CF]" title="Configured by your admin — connect in one click as yourself">✓ Admin-ready</span>
                  <span v-else-if="s.status === 'active'" class="text-[9px] font-bold uppercase px-1.5 py-0.5 rounded bg-[#E4F1EA] text-[#2E7D5B]">Ready</span>
                </div>
                <div class="text-[12.5px] text-[#8A8175] truncate">{{ s.description || dataShapeLabel(s.data_shape) }}</div>
              </div>
              <template v-if="isConnected(s)">
                <span class="shrink-0 text-[11px] text-[#9aa0aa] tabular-nums hidden sm:inline">{{ syncLabel(s) }}</span>
                <span class="shrink-0 inline-flex items-center gap-1.5 rounded-lg bg-[#E4F1EA] text-[#2E7D5B] px-3.5 py-2 text-[12.5px] font-semibold">
                  <span class="w-1.5 h-1.5 rounded-full bg-[#2E7D5B]"></span> Connected
                </span>
                <button
                  @click="disconnect(s)"
                  title="Disconnect"
                  class="shrink-0 grid place-items-center w-8 h-8 rounded-lg border border-[#E7EAEE] bg-white text-[#9aa0aa] hover:border-[#F1D4CC] hover:text-[#B4331A] transition-colors"
                >
                  <UIcon name="i-heroicons-x-mark" class="w-4 h-4" />
                </button>
              </template>
              <button
                v-else
                @click="openConnect(s.type)"
                class="shrink-0 rounded-lg border border-[#E7EAEE] bg-white text-[#1c1e22] px-5 py-2 text-[12.5px] font-semibold hover:border-[#C2541E] hover:text-[#A8330F] transition-colors"
              >Connect</button>
            </div>
          </div>
        </template>
      </template>
    </div>

    <!-- Inline connect modal — the SAME canonical add-connection flow the
         /connectors page uses (handles every registry type incl. the MS
         per-user / device-code sources). On success we re-derive Connected
         state from /connections. Additive; no backend touched. -->
    <AddConnectionModal
      v-model="showAddConn"
      :initial-selected-type="selectedType"
      @created="onConnected"
    />

    <!-- Save-as-agent modal (Phase 5) — names a persistent Studio-backed Data
         Agent from the currently-connected sources. -->
    <div v-if="showSaveModal" class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/30" @click.self="showSaveModal = false">
      <div class="w-full max-w-md bg-white border border-[#E7EAEE] rounded-2xl shadow-xl p-6">
        <h2 class="text-[20px] font-semibold text-[#1c1e22]" style="font-family:'Spectral',ui-serif,Georgia,serif">Save as a Data Agent</h2>
        <p class="mt-1 text-[13px] text-[#6b7280]">Keep this set of {{ connectedCount }} connected source{{ connectedCount === 1 ? '' : 's' }} as a named agent you can reopen anytime.</p>
        <input
          v-model="newAgentName"
          type="text"
          placeholder="e.g. Finance Analyst"
          class="mt-4 w-full px-3 py-2.5 text-[14px] border border-[#E7EAEE] rounded-lg text-[#1c1e22] placeholder:text-[#9aa0aa] focus:outline-none focus:border-[#C2541E]"
          @keydown.enter="saveAgent"
        />
        <div class="mt-5 flex items-center justify-end gap-2">
          <button @click="showSaveModal = false" :disabled="savingAgent" class="px-3.5 py-2 text-[13px] font-medium rounded-lg text-[#6b7280] hover:bg-[#EEF0F3] disabled:opacity-50">Cancel</button>
          <button
            @click="saveAgent"
            :disabled="savingAgent || !newAgentName.trim()"
            class="inline-flex items-center gap-2 px-4 py-2 text-[13px] font-semibold rounded-lg bg-[#C2541E] text-white hover:bg-[#A8330F] transition-colors disabled:opacity-50"
          >
            <Spinner v-if="savingAgent" class="h-3.5 w-3.5" /> Save agent
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import Spinner from '@/components/Spinner.vue'
import AddConnectionModal from '~/components/AddConnectionModal.vue'

definePageMeta({ layout: 'default', auth: true })

// Inline connect modal state (Phase 2).
const showAddConn = ref(false)
const selectedType = ref<string | undefined>(undefined)
function openConnect(type: string) {
  selectedType.value = type
  showAddConn.value = true
}
async function onConnected() {
  showAddConn.value = false
  await refreshConnections()
}

const loadingFlag = ref(true)
const hubOn = ref(false)
const loadingCatalog = ref(true)

interface Source { type: string; title: string; description?: string; status?: string; data_shape?: string; ui_form?: string; catalog_ownership?: string }
const catalog = ref<Source[]>([])
const connectedTypes = ref<Set<string>>(new Set())
// Connector types the admin has published a template for → member one-click.
const adminReadyTypes = ref<Set<string>>(new Set())
function isAdminReady(s: Source): boolean { return adminReadyTypes.value.has(s.type) }

const starters = [
  'Help me get started with my first data task',
  'Analyze this quarter and recommend where to focus next',
  'Diagnose why a key metric changed and identify the drivers',
]

// ── grouping: Microsoft pilot pinned first, then warehouses, files, apps ──────
const PILOT = ['powerbi', 'powerbi_user', 'powerbi_report_server', 'ms_fabric', 'ms_fabric_user', 'sharepoint', 'onedrive']
const WAREHOUSE = ['postgresql', 'snowflake', 'bigquery', 'mysql', 'mssql', 'oracledb', 'clickhouse', 'trino', 'redshift', 'aws_athena', 'teradata', 'vertica', 'druid', 'pinot', 'azure_data_explorer', 'databricks', 'netsuite']
const FILES = ['google_drive', 'spreadsheet', 'file', 'csv']

function isConnected(s: Source): boolean { return connectedTypes.value.has(s.type) }
const connectedCount = computed(() => catalog.value.filter((s) => isConnected(s)).length)

const groups = computed(() => {
  const bag: Record<string, Source[]> = { pilot: [], warehouse: [], files: [], mcp: [], more: [] }
  for (const s of catalog.value) {
    if (PILOT.includes(s.type)) bag.pilot.push(s)
    else if (s.ui_form === 'mcp' || s.ui_form === 'custom_api') bag.mcp.push(s)
    else if (WAREHOUSE.includes(s.type)) bag.warehouse.push(s)
    else if (FILES.includes(s.type) || s.data_shape === 'files') bag.files.push(s)
    else bag.more.push(s)
  }
  // pilot ordered by our canonical list
  bag.pilot.sort((a, b) => PILOT.indexOf(a.type) - PILOT.indexOf(b.type))
  const out: any[] = []
  if (bag.pilot.length) out.push({ key: 'pilot', label: 'Microsoft pilot — one sign-in connects all four', items: bag.pilot, pilot: true })
  if (bag.warehouse.length) out.push({ key: 'warehouse', label: 'Data warehouse', items: bag.warehouse })
  if (bag.files.length) out.push({ key: 'files', label: 'Files & documents', items: bag.files })
  if (bag.mcp.length) out.push({ key: 'mcp', label: 'Company docs & apps', items: bag.mcp, mcp: true })
  if (bag.more.length) out.push({ key: 'more', label: 'More sources', items: bag.more })
  return out
})

const COLORS: Record<string, string> = {
  powerbi: '#E8A317', powerbi_user: '#E8A317', powerbi_report_server: '#E8A317',
  ms_fabric: '#0E7A5F', ms_fabric_user: '#0E7A5F', sharepoint: '#1B6FB3', onedrive: '#2A6FD6',
  bigquery: '#3B7AD9', snowflake: '#29B5E8', postgresql: '#31648C', mysql: '#00758F',
  mssql: '#A91D22', mcp: '#6C5CE0', custom_api: '#6C5CE0', google_drive: '#2E7D5B',
}
function tileColor(type: string): string { return COLORS[type] || '#8A8175' }
function abbr(title?: string): string {
  const t = (title || '?').replace(/\(.+\)/, '').trim()
  const parts = t.split(/\s+/)
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase()
  return t.slice(0, 2).toUpperCase()
}
function dataShapeLabel(shape?: string): string {
  if (shape === 'files') return 'Documents & files'
  if (shape === 'tools') return 'Tools & actions'
  if (shape === 'objects') return 'Objects'
  return 'Tables & datasets'
}

async function loadCatalog() {
  loadingCatalog.value = true
  try {
    const [resp, tplResp] = await Promise.all([
      useMyFetch('/available_data_sources', { method: 'GET' }),
      // Admin templates → which connectors a member can one-click connect.
      // Fails soft to [] (flag off / error).
      useMyFetch('/connectors/available', { method: 'GET' }).catch(() => ({ data: { value: [] } } as any)),
    ])
    const rows = ((resp as any)?.data?.value as any[]) || []
    // Hide the two non-connectable meta entries so the directory only lists real sources.
    catalog.value = rows.filter((r) => r?.is_connection !== false || r?.ui_form === 'mcp')
    const tpls = ((tplResp as any)?.data?.value as any[]) || []
    adminReadyTypes.value = new Set(tpls.map((t) => t?.type).filter(Boolean))
  } catch {
    catalog.value = []
  }
  await refreshConnections()
  loadingCatalog.value = false
}

const connByType = ref<Record<string, any>>({})
async function refreshConnections() {
  try {
    const cResp = await useMyFetch('/connections', { method: 'GET' })
    const conns = ((cResp as any)?.data?.value as any[]) || []
    connectedTypes.value = new Set(conns.map((c) => c?.type).filter(Boolean))
    const map: Record<string, any> = {}
    for (const c of conns) { if (c?.type && !map[c.type]) map[c.type] = c }
    connByType.value = map
  } catch {
    connectedTypes.value = new Set()
    connByType.value = {}
  }
  // The bindable Data Agents (DataSources) behind those connections — a chat
  // started from here binds to ALL of them so one question spans every source.
  try {
    const dResp = await useMyFetch('/data_sources', { method: 'GET' })
    const dss = ((dResp as any)?.data?.value as any[]) || []
    boundSourceIds.value = dss.map((d) => d?.id).filter(Boolean)
  } catch {
    boundSourceIds.value = []
  }
}

// ── Phase 5: sync time + disconnect (revoke) on connected tiles ──────────────
function syncLabel(s: Source): string {
  const c = connByType.value[s.type]
  const ts = c?.last_synced_at || c?.updated_at
  if (!ts) return 'connected'
  const diff = Date.now() - new Date(ts).getTime()
  if (isNaN(diff)) return 'connected'
  const m = Math.floor(diff / 60000)
  if (m < 1) return 'synced just now'
  if (m < 60) return `synced ${m}m ago`
  const h = Math.floor(m / 60)
  if (h < 24) return `synced ${h}h ago`
  return `synced ${Math.floor(h / 24)}d ago`
}
async function disconnect(s: Source) {
  const c = connByType.value[s.type]
  if (!c?.id) return
  try {
    await useMyFetch(`/connections/${c.id}`, { method: 'DELETE' })
  } catch { /* fail-soft */ }
  await refreshConnections()
}

// ── Phase 5: persistent NAMED Data Agents (Studio vessel) ────────────────────
interface SavedAgent { id: string; name: string; source_count?: number; member_count?: number }
const savedAgents = ref<SavedAgent[]>([])
const savingAgent = ref(false)
const showSaveModal = ref(false)
const newAgentName = ref('')

async function loadSavedAgents() {
  try {
    const resp = await useMyFetch('/studios', { method: 'GET' })
    const rows = ((resp as any)?.data?.value as any[]) || []
    savedAgents.value = rows.map((r) => ({ id: r.id, name: r.name, source_count: r.source_count ?? r.data_source_count, member_count: r.member_count }))
  } catch {
    savedAgents.value = []
  }
}

async function saveAgent() {
  const name = newAgentName.value.trim()
  if (!name || savingAgent.value) return
  savingAgent.value = true
  try {
    // 1) create the Studio vessel.
    const sResp = await useMyFetch('/studios', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, description: 'Data Agent', share_scope: 'private' }),
    })
    const sid = (sResp as any)?.data?.value?.id
    if (!sid) throw new Error('no studio id')
    // 2) pin every connected source to it (idempotent, fail-soft each).
    for (const dsId of boundSourceIds.value) {
      try {
        await useMyFetch(`/studios/${sid}/sources`, {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ agent_id: dsId }),
        })
      } catch { /* skip a source that won't pin */ }
    }
    showSaveModal.value = false
    newAgentName.value = ''
    await loadSavedAgents()
  } catch { /* keep modal open on failure */ } finally {
    savingAgent.value = false
  }
}

// Open a saved agent → a fresh chat bound to THAT agent's studio (its own sources).
async function openAgent(a: SavedAgent, prompt?: string) {
  if (starting.value) return
  starting.value = true
  try {
    const resp = await useMyFetch('/reports', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title: prompt ? prompt.slice(0, 60) : a.name, studio_id: a.id }),
    })
    const id = (resp as any)?.data?.value?.id
    if (id) { await navigateTo(prompt ? `/reports/${id}?new_message=${encodeURIComponent(prompt)}` : `/reports/${id}`); return }
    await navigateTo('/reports/new')
  } catch { await navigateTo('/reports/new') } finally { starting.value = false }
}

// Phase 3 — "Try now" / a starter prompt opens a fresh chat bound to every
// connected source (the report's own data_sources = the multi-source agent
// binding). Fail-soft: on any error fall back to a plain new report.
const boundSourceIds = ref<string[]>([])
const starting = ref(false)
async function startChat(prompt?: string) {
  if (starting.value) return
  starting.value = true
  try {
    const resp = await useMyFetch('/reports', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title: prompt ? prompt.slice(0, 60) : 'Data Agent', data_sources: boundSourceIds.value }),
    })
    if ((resp as any)?.error?.value) throw new Error('create failed')
    const id = (resp as any)?.data?.value?.id
    if (id) {
      // A starter prompt auto-sends via the report page's existing ?new_message
      // hook (fires once on a fresh report). "Try now" (no prompt) just opens
      // the bound chat. Zero-touch: reuses a query param the page already reads.
      const dest = prompt ? `/reports/${id}?new_message=${encodeURIComponent(prompt)}` : `/reports/${id}`
      await navigateTo(dest)
      return
    }
    await navigateTo('/reports/new')
  } catch {
    await navigateTo('/reports/new')
  } finally {
    starting.value = false
  }
}

onMounted(async () => {
  // Retired surface — the connector marketplace now lives in the member Plugins
  // page. Redirect any old link/bookmark there.
  await navigateTo('/plugins')
})
</script>
