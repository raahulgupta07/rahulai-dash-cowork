<template>
  <div class="bg-[#FBFBFC] h-full overflow-y-auto text-[#1c1e22]">
    <div class="max-w-[1120px] mx-auto px-6 md:px-8 py-6">

      <!-- ── BREADCRUMB ─────────────────────────────────────────── -->
      <div class="flex items-center gap-1.5 text-[13px] text-[#6b7280]">
        <NuxtLink to="/plugins" class="hover:text-[#1c1e22]">Plugins</NuxtLink>
        <UIcon name="i-heroicons-chevron-right" class="w-3.5 h-3.5 text-[#9aa0aa]" />
        <span class="text-[#1c1e22] font-medium truncate">{{ title }}</span>
      </div>

      <div>

      <!-- ── HEADER ─────────────────────────────────────────────── -->
      <div class="mt-6 flex items-start gap-4">
        <span class="w-14 h-14 rounded-2xl grid place-items-center shrink-0"
          style="background:linear-gradient(135deg,#FBEDE4,#F4E5DA);color:#C2541E;box-shadow:0 6px 20px -8px rgba(194,84,30,.35);border:1px solid #EEDDD0">
          <DataSourceIcon :type="slug" class="w-8 h-8" />
        </span>
        <div class="flex-1 min-w-0 pt-0.5">
          <div class="flex items-start justify-between gap-3">
            <div class="min-w-0">
              <h1 class="text-[23px] font-semibold tracking-tight truncate"
                style="font-family:'Spectral',ui-serif,Georgia,serif">{{ title }}</h1>
              <p class="mt-0.5 text-[14.5px] text-[#6b7280]">{{ subtitle }}</p>
            </div>
            <div class="flex items-center gap-2 shrink-0">
              <button type="button" class="w-[34px] h-[34px] grid place-items-center rounded-[9px] border border-[#E7EAEE] bg-white text-[#78716C] hover:bg-[#F5F6F8]"
                title="Copy link" @click="copyLink">
                <UIcon name="i-heroicons-link" class="w-4 h-4" />
              </button>
              <button type="button"
                class="inline-flex items-center gap-1.5 rounded-[9px] border border-[#E7EAEE] bg-white px-[15px] py-[9px] text-[13.5px] font-semibold text-[#1c1e22] hover:bg-[#F5F6F8]"
                @click="openConfigure">
                <UIcon name="i-heroicons-adjustments-horizontal" class="w-4 h-4" /> Configure &amp; Train
              </button>
              <button type="button"
                class="inline-flex items-center gap-1.5 rounded-[9px] bg-[#C2541E] text-white px-[15px] py-[9px] text-[13.5px] font-semibold hover:bg-[#A8330F] disabled:opacity-70"
                :disabled="startingChat" @click="tryNow()">
                <UIcon name="i-heroicons-chat-bubble-left-right" class="w-4 h-4" /> Try now
              </button>
            </div>
          </div>
          <!-- Connector action strip (flag-gated, self-hides when off) -->
          <ConnectorsActionStrip
            class="mt-3"
            :data-source-id="agentId"
            :connector-key="slug"
            @disconnected="onDisconnected"
          />
        </div>
      </div>

      <!-- ── AGENT HEALTH (additive; only when the plugin resolves to a
             connected data source with readiness data) ──────────────── -->
      <div v-if="readiness" class="mt-6 border border-[#E7EAEE] rounded-2xl bg-white overflow-hidden">
        <div class="px-4 py-2.5 border-b border-[#F1F2F4] text-[11px] font-bold tracking-[0.06em] uppercase text-[#9aa0aa]">
          Agent health
        </div>
        <div class="px-4 py-3.5 flex flex-col gap-3.5">

          <!-- Row 1: sync state + grounding counts -->
          <div class="flex items-center gap-2 text-[13px]">
            <span class="font-semibold" :class="syncTone">{{ syncLabel }}</span>
            <span class="ml-auto text-[#6b7280] tabular-nums">{{ groundingLine }}</span>
          </div>

          <!-- Row 2: Readiness bar (click → Configure & Train) -->
          <button type="button" @click="openConfigure"
            class="flex items-center gap-3 text-left -mx-1 px-1 py-1 rounded-lg hover:bg-[#F5F6F8] transition-colors">
            <span class="text-[13px] text-[#1c1e22] shrink-0 w-[74px]">Readiness</span>
            <span class="flex-1 h-[7px] rounded bg-[#EEF0F3] overflow-hidden">
              <span class="block h-full bg-[#C2541E] rounded" :style="{ width: readiness.score + '%' }"></span>
            </span>
            <span class="text-[13px] font-bold text-[#1c1e22] tabular-nums shrink-0">{{ readiness.score }}<span class="text-[11px] font-medium text-[#9aa0aa]">/100</span></span>
            <span class="text-[12px] text-[#9aa0aa] tabular-nums shrink-0 whitespace-nowrap">{{ readiness.described }}/{{ readiness.total }} tables described</span>
          </button>

          <!-- Row 3: Training stage summary (click → Configure & Train), omitted when no stage data -->
          <button v-if="stageSummary" type="button" @click="openConfigure"
            class="flex items-start gap-3 text-left -mx-1 px-1 py-1 rounded-lg hover:bg-[#F5F6F8] transition-colors">
            <span class="text-[13px] text-[#1c1e22] shrink-0 w-[74px]">Training</span>
            <span class="text-[12.5px] text-[#6b7280] leading-[1.5] min-w-0">{{ stageSummary }}</span>
          </button>

          <!-- Row 4: last sync + auto-train -->
          <div class="flex items-center gap-2 text-[12.5px] pt-0.5 border-t border-[#F5F6F8] mt-0.5">
            <span v-if="lastSyncLabel" class="text-[#6b7280]">Last sync {{ lastSyncLabel }}</span>
            <span v-if="trainSupported" class="ml-auto text-[#6b7280]">
              Auto-train
              <span class="font-semibold" :class="autoTrain.enabled ? 'text-[#2F7D52]' : 'text-[#9aa0aa]'">
                ● {{ autoTrain.enabled ? 'ON' : 'OFF' }}
              </span>
            </span>
          </div>

        </div>
      </div>

      <!-- ── HERO PROMPT CARDS ─────────────────────────────────── -->
      <div class="mt-6 rounded-[18px] p-6 border border-[#E7EAEE]"
        style="background:linear-gradient(120deg,#efe7df,#e9e6f0)">
        <div class="flex flex-col gap-3">
          <button v-for="(p, i) in starters" :key="i" @click="tryNow(p.text)"
            class="group w-full max-w-[640px] mx-auto flex items-center gap-2.5 rounded-xl bg-white border border-[#E7EAEE] px-3.5 py-3 text-left hover:border-[#E8C9B5] transition-colors shadow-sm">
            <span class="text-[#C2541E] font-bold text-[13.5px] inline-flex items-center gap-1.5 shrink-0 whitespace-nowrap">
              <DataSourceIcon :type="slug" class="w-[15px] h-[15px]" />{{ title }}
            </span>
            <span class="text-[13.5px] text-[#1c1e22] min-w-0 flex-1">{{ p.text }}</span>
            <span class="ml-auto w-6 h-6 rounded-full bg-[#F5F6F8] grid place-items-center shrink-0 text-[#6b7280] group-hover:bg-[#EEE1D6]">
              <UIcon name="i-heroicons-arrow-right" class="w-3.5 h-3.5" />
            </span>
          </button>
        </div>
      </div>

      <!-- ── DESCRIPTION ───────────────────────────────────────── -->
      <p class="mt-6 text-[14.5px] leading-[1.6] text-[#6b7280] max-w-[760px]">{{ description }}</p>

      <!-- ── SKILLS ────────────────────────────────────────────── -->
      <div class="mt-8">
        <div class="flex items-baseline gap-2 pb-2.5 border-b border-[#E7EAEE]">
          <h2 class="text-[19px] font-semibold" style="font-family:'Spectral',ui-serif,Georgia,serif">Skills</h2>
          <span class="text-[#9aa0aa] text-[15px] font-semibold">{{ skills.length }}</span>
        </div>
        <button v-for="sk in skills" :key="sk.key" @click="openSpec(sk)"
          class="mt-2.5 w-full flex items-center gap-3.5 px-4 py-3.5 border border-[#E7EAEE] bg-white rounded-[13px] text-left hover:bg-[#F5F6F8] first:mt-3">
          <span class="w-10 h-10 rounded-[10px] grid place-items-center shrink-0"
            style="background:linear-gradient(135deg,#FBEDE4,#F4E5DA);color:#C2541E">
            <UIcon :name="sk.icon" class="w-[22px] h-[22px]" />
          </span>
          <div class="min-w-0">
            <div class="font-semibold text-[14.5px]">{{ sk.name }}</div>
            <div class="text-[#9aa0aa] text-[13px] mt-px truncate">{{ sk.tagline }}</div>
          </div>
          <div class="ml-auto flex items-center gap-3.5 shrink-0">
            <span class="text-[11px] font-bold tracking-wide uppercase px-2 py-[3px] rounded-full"
              :class="sk.on ? 'bg-[#EAF6EE] text-[#2F7D52]' : 'bg-[#F5F6F8] text-[#9aa0aa]'">
              {{ sk.on ? 'Enabled' : 'Off' }}
            </span>
            <!-- real toggle only on Auto-train; others are display-only status -->
            <span v-if="sk.key === 'autotrain' && trainSupported" @click.stop="toggleAutoTrain"
              class="relative inline-block w-10 h-[23px] rounded-full transition-colors cursor-pointer"
              :class="sk.on ? 'bg-[#C2541E]' : 'bg-[#cfc9c0]'">
              <span class="absolute top-[2.5px] w-[18px] h-[18px] rounded-full bg-white shadow transition-all"
                :class="sk.on ? 'left-[19.5px]' : 'left-[2.5px]'"></span>
            </span>
          </div>
        </button>
      </div>

      <!-- ── INFORMATION ───────────────────────────────────────── -->
      <div class="mt-8">
        <h2 class="text-[19px] font-semibold pb-2.5 border-b border-[#E7EAEE]"
          style="font-family:'Spectral',ui-serif,Georgia,serif">Information</h2>
        <dl class="text-[13.5px]">
          <div v-for="row in infoRows" :key="row.k" class="flex items-center py-[11px] border-b border-[#EEF0F3]">
            <dt class="w-[150px] shrink-0 text-[#9aa0aa]">{{ row.k }}</dt>
            <dd class="text-[#1c1e22] font-medium tabular-nums flex items-center gap-2.5 min-w-0" :style="row.style || ''">
              <span>{{ row.v }}</span>
              <span v-if="typeof row.bar === 'number'" class="w-[110px] h-[6px] rounded bg-[#EEF0F3] overflow-hidden shrink-0">
                <span class="block h-full bg-[#C2541E] rounded" :style="{ width: row.bar + '%' }"></span>
              </span>
            </dd>
          </div>
        </dl>
      </div>
      </div>
    </div>

    <!-- ── SPEC MODAL ──────────────────────────────────────────── -->
    <div v-if="spec" class="fixed inset-0 z-40 flex items-start justify-center px-5 pt-[70px]"
      style="background:rgba(30,26,22,.42)" @click.self="spec = null">
      <div class="w-full max-w-[660px] bg-white border border-[#E7EAEE] rounded-[20px] overflow-hidden flex flex-col max-h-[82vh]"
        style="box-shadow:0 30px 80px -20px rgba(0,0,0,.4)">
        <div class="flex items-center px-5 pt-[18px] gap-2.5">
          <span class="w-10 h-10 rounded-[10px] grid place-items-center shrink-0"
            style="background:linear-gradient(135deg,#FBEDE4,#F4E5DA);color:#C2541E">
            <UIcon :name="spec.icon" class="w-[22px] h-[22px]" />
          </span>
          <div class="ml-auto flex items-center gap-3">
            <button class="w-[30px] h-[30px] grid place-items-center rounded-lg text-[#78716C] hover:bg-[#F5F6F8]" @click="spec = null">
              <UIcon name="i-heroicons-x-mark" class="w-[17px] h-[17px]" />
            </button>
          </div>
        </div>
        <div class="px-6 pt-3.5">
          <div class="text-[24px] font-semibold" style="font-family:'Spectral',ui-serif,Georgia,serif">
            {{ spec.name }} <span class="font-normal text-[#9aa0aa] text-[20px] ml-1.5">Skill</span>
          </div>
          <div class="text-[#6b7280] text-[14px] mt-0.5">{{ spec.tagline }}</div>
        </div>
        <div class="mx-6 mt-4 mb-0 p-5 border border-[#E7EAEE] rounded-[14px] overflow-y-auto bg-[#F5F6F8]">
          <div class="text-[13.5px] text-[#6b7280] pb-3 border-b border-[#E7EAEE] mb-3">{{ spec.lead }}</div>
          <h4 class="text-[14px] font-bold mb-2.5">{{ spec.head }}</h4>
          <ul class="flex flex-col gap-2.5 pl-5 list-disc marker:text-[#c9c3ba]">
            <li v-for="(it, i) in spec.items" :key="i" class="text-[13.5px] text-[#6b7280] leading-[1.55]" v-html="it"></li>
          </ul>
        </div>
        <div class="px-6 py-4 flex justify-end border-t border-[#E7EAEE] bg-white">
          <button class="inline-flex items-center gap-1.5 rounded-[9px] bg-[#C2541E] text-white px-[15px] py-[9px] text-[13.5px] font-semibold hover:bg-[#A8330F]"
            @click="spec = null; tryNow()">
            <UIcon name="i-heroicons-chat-bubble-left-right" class="w-4 h-4" /> Try now
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import DataSourceIcon from '~/components/DataSourceIcon.vue'
import ConnectorsActionStrip from '~/components/connectors/ConnectorsActionStrip.vue'
import type { AgentReadiness } from '~/composables/useAgentReadiness'

const props = defineProps<{ agentId: string; title: string; slug: string }>()

const router = useRouter()

// Disconnected → the connector no longer resolves to an instance; return to Plugins.
function onDisconnected() { router.push('/plugins') }
const route = useRoute()
const toast = useToast?.()

const integration = ref<any>(null)

// ── Agent health (shared readiness scoring; fail-soft → band/rows hidden) ──────
const { fetchAgentReadiness } = useAgentReadiness()
const readiness = ref<AgentReadiness | null>(null)

// stage-name order for a readable Training summary
const HEALTH_STAGE_ORDER = ['discover', 'introspect', 'profile', 'values', 'meanings', 'metrics', 'queries', 'rules', 'ready']
const DONE_STATES = new Set(['done', 'reused'])

// sync state row 1 — synced / syncing / not synced
const isSyncingStages = computed(() =>
  Object.values(readiness.value?.stages || {}).some((s: any) => String(s?.status || '').toLowerCase() === 'working'))
const syncLabel = computed(() => {
  if (isSyncingStages.value) return '⟳ Syncing…'
  if (readiness.value && (readiness.value.lastSyncAt || trainedStages.value.done > 0)) return '● Synced & ready'
  return '○ Not synced'
})
const syncTone = computed(() => {
  if (isSyncingStages.value) return 'text-[#C2541E]'
  if (syncLabel.value.startsWith('●')) return 'text-[#2F7D52]'
  return 'text-[#9aa0aa]'
})
const groundingLine = computed(() => {
  const r = readiness.value
  if (!r) return ''
  const conns = connCount.value || 1
  return `${r.tables} tables · ${r.columns} columns · ${conns} ${conns === 1 ? 'connection' : 'connections'}`
})

// how many of the known stages have real artifacts
const trainedStages = computed(() => {
  const stages = readiness.value?.stages || {}
  const keys = Object.keys(stages)
  const known = keys.length ? keys : HEALTH_STAGE_ORDER
  let done = 0
  for (const k of known) {
    const st = String((stages as any)[k]?.status || '').toLowerCase()
    if (DONE_STATES.has(st)) done++
  }
  return { done, total: known.length }
})

// Row 3 compact stage summary: "done ▸ a, b, c · queued ▸ x, y" (capped, truncated)
const stageSummary = computed(() => {
  const stages = readiness.value?.stages
  if (!stages || typeof stages !== 'object' || !Object.keys(stages).length) return ''
  const order = (k: string) => { const i = HEALTH_STAGE_ORDER.indexOf(k); return i < 0 ? 99 : i }
  const doneNames: string[] = []
  const queuedNames: string[] = []
  for (const [k, v] of Object.entries(stages)) {
    const st = String((v as any)?.status || '').toLowerCase()
    if (DONE_STATES.has(st)) doneNames.push(k)
    else if (st === 'queued' || st === 'empty' || st === '') queuedNames.push(k)
  }
  doneNames.sort((a, b) => order(a) - order(b))
  queuedNames.sort((a, b) => order(a) - order(b))
  const CAP = 4
  const fmt = (names: string[]) => {
    const shown = names.slice(0, CAP).join(', ')
    const extra = names.length > CAP ? ` +${names.length - CAP}` : ''
    return shown + extra
  }
  const parts: string[] = []
  if (doneNames.length) parts.push(`done ▸ ${fmt(doneNames)}`)
  if (queuedNames.length) parts.push(`queued ▸ ${fmt(queuedNames)}`)
  return parts.join(' · ')
})

// relative "last sync" label
const lastSyncLabel = computed(() => {
  const iso = readiness.value?.lastSyncAt
  if (!iso) return ''
  const t = Date.parse(iso)
  if (!isFinite(t)) return ''
  const sec = Math.max(0, Math.round((Date.now() - t) / 1000))
  if (sec < 60) return 'just now'
  const min = Math.round(sec / 60)
  if (min < 60) return `${min}m ago`
  const hr = Math.round(min / 60)
  if (hr < 24) return `${hr}h ago`
  const d = Math.round(hr / 24)
  return `${d}d ago`
})

const subtitle = computed(() => `Query, model and report on your ${props.title} data — connected as a live data agent.`)
const description = computed(() =>
  integration.value?.description ||
  `Connects to your ${props.title} workspace, learns your semantic model — tables, measures and relationships — and answers questions, builds reports and monitors metrics against live data. Configure grounding and train the agent from Configure & Train; ask questions from any chat or report.`)

const starters = computed(() => {
  const n = props.title
  return [
    { text: `Show sales trend by region for the last 12 months` },
    { text: `Which stores are below target margin this quarter, and why?` },
    { text: `Build a dashboard of top 10 SKUs by units and revenue` },
  ].map(s => ({ ...s, label: n }))
})

// ── Information rows (real data, defensive) ──────────────────────
const DEV_MAP: Record<string, string> = {
  powerbi_user: 'Microsoft Power BI', powerbi: 'Microsoft Power BI',
  ms_fabric: 'Microsoft Fabric', ms_fabric_user: 'Microsoft Fabric',
  sharepoint: 'Microsoft SharePoint', onedrive: 'Microsoft OneDrive',
}
const tableCount = computed(() =>
  (integration.value?.connections || []).reduce((s: number, c: any) => s + (c.table_count || 0), 0))
const account = computed(() => {
  const cfg = (integration.value?.connections?.[0]?.config) || {}
  return cfg.email || cfg.ms_account_email || cfg.upn || integration.value?.owner_email || '—'
})
const connCount = computed(() => (integration.value?.connections?.length || 0))
type InfoRow = { k: string; v: string; style?: string; bar?: number }
const infoRows = computed<InfoRow[]>(() => {
  const rows: InfoRow[] = [
    { k: 'Status', v: '● Connected · sign-in', style: 'color:#2F7D52' },
  ]
  // Readiness (only when scored) — value + mini bar.
  if (readiness.value) rows.push({ k: 'Readiness', v: `${readiness.value.score}/100`, bar: readiness.value.score })
  // Grounding — tables + columns when readiness carries them, else table count.
  if (readiness.value) rows.push({ k: 'Grounding', v: `${readiness.value.tables} tables · ${readiness.value.columns} columns` })
  else rows.push({ k: 'Grounding', v: tableCount.value ? `${tableCount.value} tables` : 'Not trained yet' })
  // Trained — stages done + last sync (only when stage data present).
  if (readiness.value && trainedStages.value.total) {
    const last = lastSyncLabel.value ? ` · last sync ${lastSyncLabel.value}` : ''
    rows.push({ k: 'Trained', v: `${trainedStages.value.done}/${trainedStages.value.total} stages${last}` })
  }
  rows.push(
    { k: 'Capabilities', v: 'Query, Report, Monitor, Interactive' },
    { k: 'Account', v: account.value },
    { k: 'Provider', v: DEV_MAP[props.slug] || props.title },
    { k: 'Category', v: 'Analytics & BI' },
    { k: 'Version', v: 'connector 2.4' },
  )
  return rows
})

// ── Skills (capability rows + one real Auto-train toggle) ────────
const trainSupported = ref(true)
const autoTrain = reactive({ enabled: true, cadence: 'on_sync', auto_approve: false })
const savingAutoTrain = ref(false)

const skills = computed(() => {
  const base = [
    {
      key: 'model', on: true, icon: 'i-heroicons-cube',
      name: 'Semantic model & querying',
      tagline: 'Understand tables, measures and relationships; answer with live data',
      lead: `Grounding layer used whenever answering questions or building reports against ${props.title}.`,
      head: 'What this agent knows & how it behaves',
      items: [
        `<span class="req">GROUNDED</span> <b>${tableCount.value || '—'} tables</b> mapped from the semantic model — column meanings and types learned on connect, refreshed on train.`,
        `<b>Metrics:</b> resolved from the model's measures. The agent uses your definitions, never invented math.`,
        `<b>Relationships:</b> joins are chosen from the model, not guessed.`,
        `<b>Freshness:</b> queries run against live data via user sign-in; a stale token surfaces a reconnect prompt rather than wrong numbers.`,
        `<span class="req">HARD RULE</span> <b>Scope:</b> results are filtered to the signed-in user's permitted data. Never returns rows outside granted scope.`,
        `<span class="req">HARD RULE</span> <b>No fabrication:</b> if a metric or table isn't in the model, the agent says so — it does not approximate.`,
      ],
    },
    {
      key: 'report', on: true, icon: 'i-heroicons-presentation-chart-bar',
      name: 'Report & dashboard authoring',
      tagline: 'Generate visuals, dashboards and scheduled reports from prompts',
      lead: `Used when the durable output is a report, dashboard, chart or a scheduled recurring brief on ${props.title}.`,
      head: 'Authoring rules',
      items: [
        `<b>Chart choice:</b> match the visual to the data shape — trend → line, comparison → bar, part-to-whole → stacked. Prefer few high-value visuals.`,
        `<span class="req">HARD RULE</span> <b>Audience-facing copy:</b> titles and labels written for the reader, not internal planning notes.`,
        `<b>Grounding first:</b> every visual traces to a known table/metric.`,
        `<b>Scheduling:</b> any report can be saved and scheduled (daily / weekly).`,
      ],
    },
    {
      key: 'autotrain', on: autoTrain.enabled, icon: 'i-heroicons-academic-cap',
      name: 'Continuous training',
      tagline: 'Keep grounding fresh — retrain on new data automatically',
      lead: 'Controls whether the agent re-learns its semantic model when the underlying data changes.',
      head: 'How training works',
      items: [
        `<b>On sync:</b> when connected data changes, the agent re-profiles tables and refreshes descriptions, metrics and example values.`,
        `<b>Manual:</b> run a one-off train any time from Configure &amp; Train.`,
        `<b>Toggle:</b> turn this off to freeze grounding at its current state.`,
      ],
    },
  ]
  return base
})

// ── actions ──────────────────────────────────────────────────────
const startingChat = ref(false)
async function tryNow(prompt?: string) {
  if (startingChat.value) return
  startingChat.value = true
  try {
    const { data } = await useMyFetch<any>('/reports', {
      method: 'POST',
      body: { title: 'untitled report', files: [], data_sources: [props.agentId] },
    })
    const id = (data.value as any)?.id
    if (id) {
      const q: any = {}
      if (prompt) q.q = prompt
      await router.push({ path: `/reports/${id}`, query: q })
    }
  } finally {
    startingChat.value = false
  }
}
function openConfigure() {
  router.replace({ query: { ...route.query, mode: 'configure' } })
}
function copyLink() { try { navigator.clipboard?.writeText(window.location.href) } catch { /* ignore */ } }

const spec = ref<any>(null)
function openSpec(sk: any) { spec.value = sk }

async function loadAutoTrain() {
  try {
    const { data, error } = await useMyFetch<any>(`/data_sources/${props.agentId}/auto-train`, { method: 'GET' })
    if (error?.value) { trainSupported.value = false; return }
    const r = data.value as any
    if (r && typeof r === 'object') {
      autoTrain.enabled = r.enabled ?? true
      autoTrain.cadence = r.cadence || 'on_sync'
      autoTrain.auto_approve = r.auto_approve ?? false
    }
  } catch { trainSupported.value = false }
}
async function toggleAutoTrain() {
  const next = !autoTrain.enabled
  autoTrain.enabled = next
  savingAutoTrain.value = true
  try {
    const { error } = await useMyFetch(`/data_sources/${props.agentId}/auto-train`, {
      method: 'PUT', body: { ...autoTrain, enabled: next },
    })
    if (error?.value) throw error.value
  } catch {
    autoTrain.enabled = !next
    toast?.add?.({ title: 'Could not update training', color: 'red' })
  } finally {
    savingAutoTrain.value = false
  }
}

async function fetchIntegration() {
  try {
    const { data } = await useMyFetch(`/data_sources/${props.agentId}`, { method: 'GET' })
    integration.value = data.value
  } catch { /* fail-soft — header/info fall back to props */ }
}

async function loadReadiness() {
  if (!props.agentId) return
  readiness.value = await fetchAgentReadiness(props.agentId)  // null → band + rows hidden
}

onMounted(() => { fetchIntegration(); loadAutoTrain(); loadReadiness() })
</script>

<style scoped>
:deep(.req) {
  display: inline-block; font-size: 10.5px; font-weight: 800; letter-spacing: .04em;
  color: #C2541E; background: #FBEDE4; padding: 1px 6px; border-radius: 5px; margin-right: 5px; vertical-align: 1px;
}
</style>
