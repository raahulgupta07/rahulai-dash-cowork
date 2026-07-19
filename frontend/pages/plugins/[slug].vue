<template>
  <!-- Connected → this connector's page BECOMES the app/skill view (ChatGPT-Work style),
       on the same /plugins/{slug} URL. "Configure & Train" (?mode=configure) flips it to the
       full Data-Agent workspace (rail + editable tabs). -->
  <PluginApp v-if="agentId && !configureMode" :key="'app-' + agentId" :agent-id="agentId" :title="title" :slug="slug" />
  <PluginWorkspace v-else-if="agentId" :key="'ws-' + agentId" :agent-id="agentId" :title="title" :slug="slug" />

  <!-- Not connected → the existing marketplace detail card (unchanged). -->
  <div v-else class="bg-[#FBFBFC] h-full overflow-y-auto text-[#1c1e22]">
    <div class="max-w-[1120px] mx-auto px-6 md:px-8 py-6">

      <!-- breadcrumb -->
      <div class="flex items-center justify-between">
        <div class="flex items-center gap-1.5 text-[13px] text-[#6b7280]">
          <NuxtLink to="/plugins" class="hover:text-[#1c1e22]">Plugins</NuxtLink>
          <Icon name="heroicons:chevron-right" class="w-3.5 h-3.5 text-[#9aa0aa]" />
          <span class="text-[#1c1e22] font-medium">{{ title }}</span>
        </div>
        <button v-if="!isDataAgent" type="button" title="Copy link" @click="copyLink"
          class="w-7 h-7 grid place-items-center rounded-lg text-[#9aa0aa] hover:bg-[#F5F6F8]">
          <Icon name="heroicons:link" class="w-4 h-4" />
        </button>
      </div>

      <div>
        <!-- header -->
        <div class="mt-6 flex items-start gap-4">
          <span v-if="isDataAgent" class="w-14 h-14 rounded-2xl grid place-items-center text-white shrink-0" :style="daGradient">
            <Icon name="heroicons:chart-bar" class="w-7 h-7" />
          </span>
          <span v-else class="w-14 h-14 rounded-2xl bg-white border border-[#E7EAEE] grid place-items-center overflow-hidden shrink-0">
            <DataSourceIcon :type="slug" class="w-8 h-8" />
          </span>
          <div class="flex-1 min-w-0 pt-0.5">
            <div class="flex items-start justify-between gap-3">
              <div class="min-w-0">
                <h1 class="text-[23px] font-semibold tracking-tight truncate" style="font-family:'Spectral',ui-serif,Georgia,serif">{{ title }}</h1>
                <p class="mt-0.5 text-[14.5px] text-[#6b7280]">{{ subtitle }}</p>
              </div>
              <div class="flex items-center gap-2 shrink-0">
                <button v-if="isDataAgent && installed" @click="tryNow()"
                  class="inline-flex items-center gap-1.5 rounded-lg bg-[#C2541E] text-white px-4 py-2 text-[13px] font-semibold hover:bg-[#A8330F]">
                  <Icon name="heroicons:play" class="w-4 h-4" /> Try now
                </button>
                <button v-else-if="isDataAgent" @click="install()"
                  class="inline-flex items-center gap-1.5 rounded-lg bg-[#C2541E] text-white px-4 py-2 text-[13px] font-semibold hover:bg-[#A8330F]">
                  <Icon name="heroicons:plus" class="w-4 h-4" /> Install
                </button>
                <button v-else-if="connected"
                  class="inline-flex items-center gap-1.5 rounded-lg border border-[#CFE0CF] px-4 py-2 text-[13px] font-semibold text-[#2F6F4F] bg-[#EEF5EE]">
                  <Icon name="heroicons:check" class="w-4 h-4" /> Connected
                </button>
                <button v-else @click="openConnect()"
                  class="inline-flex items-center gap-1.5 rounded-lg bg-[#C2541E] text-white px-4 py-2 text-[13px] font-semibold hover:bg-[#A8330F]">
                  <Icon name="heroicons:plus" class="w-4 h-4" /> Install plugin
                </button>
              </div>
            </div>
          </div>
        </div>

        <!-- suggested-prompt hero -->
        <div class="mt-6 rounded-2xl border border-[#E8C9B5] p-5 md:p-6"
          style="background: linear-gradient(140deg,#FBEFE4 0%,#F4E5DA 45%,#FFFFFF 100%);">
          <div class="flex flex-col items-center gap-2.5">
            <button v-for="(p, i) in starters" :key="i" @click="tryNow(p.text)"
              class="group w-full max-w-[580px] flex items-center gap-2.5 rounded-full bg-white border border-[#E7EAEE] px-4 py-2.5 text-left hover:border-[#E8C9B5] transition-colors shadow-sm">
              <span v-if="isDataAgent" class="w-4 h-4 rounded grid place-items-center text-white shrink-0" :style="daGradient">
                <Icon name="heroicons:chart-bar" class="w-3 h-3" />
              </span>
              <span v-else class="w-4 h-4 grid place-items-center overflow-hidden shrink-0">
                <DataSourceIcon :type="slug" class="w-4 h-4" />
              </span>
              <span class="text-[13px] font-bold text-[#C2541E] shrink-0">{{ p.label }}</span>
              <span class="text-[13.5px] text-[#1c1e22] min-w-0 flex-1">{{ p.text }}</span>
              <span class="w-6 h-6 rounded-full bg-[#F5F6F8] grid place-items-center shrink-0 group-hover:bg-[#EEE1D6]">
                <Icon name="heroicons:arrow-right" class="w-3.5 h-3.5 text-[#6b7280]" />
              </span>
            </button>
          </div>
        </div>

        <!-- description -->
        <p class="mt-6 text-[14px] leading-[1.75] text-[#6b7280]">{{ description }}</p>

        <!-- Apps -->
        <div class="mt-8">
          <h2 class="text-[16px] font-semibold">Apps <span class="text-[#9aa0aa] font-normal">{{ appsCount }}</span></h2>
          <div class="mt-2 border-t border-[#E7EAEE]"></div>

          <template v-if="isDataAgent">
            <div v-if="!enabledConnectors.length" class="py-6 text-[13px] text-[#6b7280]">
              No connectors enabled yet. Ask your admin to enable data sources for the Data Agent.
            </div>
            <template v-for="grp in appGroups" :key="grp.key">
              <div class="text-[11.5px] font-semibold uppercase tracking-[0.06em] text-[#9aa0aa] mt-5 mb-1">{{ grp.label }}</div>
              <PluginRow
                v-for="s in grp.items"
                :key="s.type"
                :title="s.title"
                :subtitle="s.description"
                :icon-type="s.type"
                :cta="isConnected(s) ? 'connected' : 'connect'"
                :connector-key="s.type"
                @open="goDetail(s.type)"
                @action="openConnect(s.type)"
              />
            </template>
          </template>

          <template v-else>
            <div class="flex items-center gap-3 py-3.5">
              <span class="w-9 h-9 rounded-[11px] bg-white border border-[#E7EAEE] grid place-items-center overflow-hidden shrink-0">
                <DataSourceIcon :type="slug" class="w-5 h-5" />
              </span>
              <div class="min-w-0">
                <div class="text-[14px] font-medium">{{ title }}</div>
                <div class="text-[13px] text-[#6b7280]">{{ subtitle }}</div>
              </div>
            </div>

            <h2 class="mt-6 text-[16px] font-semibold">Information</h2>
            <div class="mt-2 border-t border-[#E7EAEE]"></div>
            <dl class="text-[14px]">
              <div v-for="row in infoRows" :key="row.k" class="flex py-2.5 border-b border-[#EEF0F3]">
                <dt class="w-40 shrink-0 text-[#6b7280]">{{ row.k }}</dt>
                <dd class="text-[#1c1e22]">{{ row.v }}</dd>
              </div>
            </dl>
          </template>
        </div>
      </div>

    </div>

    <AddConnectionModal
      v-model="showAddConn"
      :initial-selected-type="selectedType"
      :member-connect-only="true"
      @created="onConnected"
    />
    <ConnectorsRegisterModal
      v-if="signinTemplate"
      v-model="showSignin"
      :template="signinTemplate"
      @registered="onSignedIn"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import DataSourceIcon from '~/components/DataSourceIcon.vue'
import AddConnectionModal from '~/components/AddConnectionModal.vue'
import ConnectorsRegisterModal from '~/components/connectors/ConnectorsRegisterModal.vue'
import PluginApp from '~/components/plugins/PluginApp.vue'
import PluginWorkspace from '~/components/plugins/PluginWorkspace.vue'
import PluginRow from '~/components/plugins/PluginRow.vue'
import { useDataAgent, resolveEnabledTypes } from '~/composables/useDataAgent'

definePageMeta({ auth: true, layout: 'default' })

const route = useRoute()
const router = useRouter()
const slug = computed(() => String(route.params.slug || ''))
const configureMode = computed(() => String(route.query.mode || '') === 'configure')
const isDataAgent = computed(() => slug.value === 'data-agent')
const { installed, installDataAgent } = useDataAgent()

const daGradient = 'background: linear-gradient(135deg,#7aa8ff,#a78bfa 55%,#f0a0c0);'

// ── catalog ─────────────────────────────────────────────────────────────────
interface Source { type: string; title: string; description?: string; ui_form?: string; is_connection?: boolean }
const catalog = ref<Source[]>([])
const connectedTypes = ref<Set<string>>(new Set())
const enabledTypes = ref<Set<string>>(new Set())

const PER_USER = new Set(['powerbi_user', 'ms_fabric_user', 'sharepoint', 'onedrive', 'google_drive', 'excel', 'spreadsheet'])
const COMPANY = new Set(['openproject', 'glpi', 'servicenow', 'opensearch'])
const MCP_FORMS = new Set(['mcp', 'custom_api'])

function isConnected(s: Source): boolean { return connectedTypes.value.has(s.type) }
const connected = computed(() => connectedTypes.value.has(slug.value))

// A CONNECTED connector = a row in GET /data_sources whose connector_kind === slug.
// That row's id is the Data-Agent id used by /agents/{id}. When present we render the
// full workspace inline instead of the marketplace card.
const agentId = ref<string | null>(null)
async function resolveAgent() {
  if (isDataAgent.value) { agentId.value = null; return }
  try {
    const resp = await useMyFetch('/data_sources', { method: 'GET' })
    const rows = ((resp as any)?.data?.value as any[]) || []
    const match = rows.find((r) => r?.connector_kind === slug.value)
    agentId.value = match?.id || null
  } catch { agentId.value = null }
}

const entry = computed<Source | undefined>(() => catalog.value.find((s) => s.type === slug.value))

const title = computed(() => isDataAgent.value ? 'Data Agent' : (entry.value?.title || prettify(slug.value)))
const subtitle = computed(() => isDataAgent.value
  ? 'Answer product and business questions with data'
  : `Query and analyze ${title.value}`)

const description = computed(() => isDataAgent.value
  ? 'Data Agent helps you turn questions about your product or business into answers you can trust. Ask why a metric changed, what the data shows about where a team should focus next, how to define KPIs, whether a dataset is reliable, or how large an opportunity might be, and it can help you investigate the data and turn the findings into shareable reports, charts, dashboards, notebooks, and recommendations. Start with the data you already have: connected warehouses, BI or product analytics tools, docs, chats, spreadsheets, uploaded files, or pasted results. The agent guides you through the right workflow, checks sources where possible, and keeps the evidence visible in reviewable tables, charts, dashboards, and reports you can share.'
  : `Query and analyze your ${title.value} data directly in CityAgent. Ask questions in plain language, drill into your metrics, and get answers grounded in your actual data. With ${title.value} connected, the agent can reason about your data alongside your docs, chats, and decisions — and turn findings into reviewable tables, charts, dashboards, and reports.`)

const starters = computed(() => {
  if (isDataAgent.value) {
    return [
      { label: 'Data Agent', text: 'Help me get started with my first data task' },
      { label: 'Data Agent', text: 'Analyze product or business data and recommend where to focus next' },
      { label: 'Data Agent', text: 'Diagnose why a key metric changed and identify the biggest drivers' },
    ]
  }
  const n = title.value
  return [
    { label: n, text: `@${n} how many active users did we have in Feb?` },
    { label: n, text: `@${n} add descriptions to any metrics that don't have one` },
    { label: n, text: `@${n} create a dashboard for purchase metrics` },
  ]
})

const enabledConnectors = computed(() => catalog.value.filter((s) =>
  !(MCP_FORMS.has(s.ui_form || '') || MCP_FORMS.has(s.type)) && enabledTypes.value.has(s.type)))
const appGroups = computed(() => {
  const ms: Source[] = []; const bi: Source[] = []; const co: Source[] = []
  for (const s of enabledConnectors.value) {
    if (PER_USER.has(s.type)) ms.push(s)
    else if (COMPANY.has(s.type)) co.push(s)
    else bi.push(s)
  }
  const out: { key: string; label: string; items: Source[] }[] = []
  if (ms.length) out.push({ key: 'ms', label: 'Microsoft & files', items: ms })
  if (bi.length) out.push({ key: 'bi', label: 'Data & BI', items: bi })
  if (co.length) out.push({ key: 'co', label: 'Company docs', items: co })
  return out
})
const appsCount = computed(() => isDataAgent.value ? enabledConnectors.value.length : 1)

const DEV_MAP: Record<string, string> = {
  powerbi_user: 'Microsoft', ms_fabric_user: 'Microsoft', sharepoint: 'Microsoft', onedrive: 'Microsoft',
  google_drive: 'Google', bigquery: 'Google', snowflake: 'Snowflake', tableau: 'Salesforce',
  servicenow: 'ServiceNow', openproject: 'OpenProject', glpi: 'GLPI', opensearch: 'OpenSearch',
}
const infoRows = computed(() => {
  const cat = COMPANY.has(slug.value) ? 'Company systems' : 'Data & BI'
  return [
    { k: 'Capabilities', v: 'Interactive, Read, Write' },
    { k: 'Developer', v: DEV_MAP[slug.value] || title.value },
    { k: 'Category', v: cat },
    { k: 'Version', v: '1.0.0' },
  ]
})

// ── actions ──────────────────────────────────────────────────────────────
const showAddConn = ref(false)
const selectedType = ref<string | undefined>(undefined)
// Sign-in connectors connect via the adaptive sign-in modal (email+pw → device-code);
// everything else keeps the generic AddConnectionModal.
const SIGNIN_CONNECT = new Set(['powerbi_user', 'ms_fabric_user', 'sharepoint', 'onedrive', 'google_drive'])
const showSignin = ref(false)
const signinTemplate = ref<any>(null)
async function openConnect(type?: string) {
  const t = type || slug.value
  if (SIGNIN_CONNECT.has(t)) {
    try {
      const { data } = await useMyFetch('/connectors/available', { method: 'GET' })
      const tpls = ((data as any)?.value as any[]) || []
      const tpl = tpls.find((x) => x?.type === t || x?.key === t)
      if (tpl) { signinTemplate.value = tpl; showSignin.value = true; return }
    } catch { /* fall through to the generic modal */ }
  }
  selectedType.value = t; showAddConn.value = true
}
async function onSignedIn() { showSignin.value = false; await refreshConnections(); await resolveAgent() }
async function onConnected() { showAddConn.value = false; await refreshConnections(); await resolveAgent() }
function goDetail(type: string) { router.push('/plugins/' + type) }
function install() { installDataAgent() }
function tryNow(prompt?: string) {
  const q: any = {}
  if (prompt) q.q = prompt
  router.push({ path: '/reports/new', query: q })
}
function copyLink() { try { navigator.clipboard?.writeText(window.location.href) } catch { /* ignore */ } }
function prettify(t: string) { return t.replace(/[_-]+/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase()) }

async function refreshConnections() {
  try {
    const cResp = await useMyFetch('/connections', { method: 'GET' })
    const conns = ((cResp as any)?.data?.value as any[]) || []
    // Sign-in connector types: an ownerless row is the admin TEMPLATE (kept so
    // members can sign in) — only a user-owned clone means "connected".
    const SIGNIN_TYPES = new Set(['powerbi_user', 'ms_fabric_user', 'sharepoint', 'onedrive', 'google_drive'])
    connectedTypes.value = new Set(conns
      .filter((c) => !(SIGNIN_TYPES.has(c?.type) && !c?.owner_user_id))
      .map((c) => c?.type).filter(Boolean))
  } catch { connectedTypes.value = new Set() }
}
async function load() {
  try {
    const [resp, settingsResp] = await Promise.all([
      useMyFetch('/available_data_sources', { method: 'GET' }),
      useMyFetch('/organization/settings', { method: 'GET' }).catch(() => ({ data: { value: {} } } as any)),
    ])
    const rows = ((resp as any)?.data?.value as any[]) || []
    catalog.value = rows.filter((r) => r?.is_connection !== false || MCP_FORMS.has(r?.ui_form) || MCP_FORMS.has(r?.type))
    const cfg = ((settingsResp as any)?.data?.value?.config as any) || {}
    enabledTypes.value = resolveEnabledTypes(cfg)
  } catch { catalog.value = [] }
  await refreshConnections()
  await resolveAgent()
}
onMounted(load)
</script>
