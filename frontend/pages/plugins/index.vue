<template>
  <div class="bg-[#FBFBFC] h-full overflow-y-auto text-[#1c1e22]">
    <div class="max-w-[1120px] mx-auto px-6 md:px-8 py-6">

      <!-- ── top bar: tabs + actions ─────────────────────────────────────── -->
      <div class="flex items-center justify-between gap-3">
        <div class="inline-flex items-center gap-2">
          <button
            type="button"
            @click="tab = 'plugins'"
            class="px-3.5 py-1.5 rounded-full text-[13px] font-medium border transition-colors"
            :class="tab === 'plugins' ? 'bg-[#C2541E] text-white border-[#C2541E]' : 'bg-white text-[#565b64] border-[#E7EAEE] hover:bg-[#F5F6F8]'"
          >Plugins</button>
          <button
            type="button"
            @click="tab = 'skills'"
            class="px-3.5 py-1.5 rounded-full text-[13px] font-medium border transition-colors"
            :class="tab === 'skills' ? 'bg-[#C2541E] text-white border-[#C2541E]' : 'bg-white text-[#565b64] border-[#E7EAEE] hover:bg-[#F5F6F8]'"
          >Skills</button>
          <button
            v-if="fileAgentEnabled"
            type="button"
            @click="tab = 'agents'"
            class="px-3.5 py-1.5 rounded-full text-[13px] font-medium border transition-colors"
            :class="tab === 'agents' ? 'bg-[#C2541E] text-white border-[#C2541E]' : 'bg-white text-[#565b64] border-[#E7EAEE] hover:bg-[#F5F6F8]'"
          >Agents</button>
          <button
            v-if="orgChartEnabled"
            type="button"
            @click="tab = 'departments'"
            class="px-3.5 py-1.5 rounded-full text-[13px] font-medium border transition-colors"
            :class="tab === 'departments' ? 'bg-[#C2541E] text-white border-[#C2541E]' : 'bg-white text-[#565b64] border-[#E7EAEE] hover:bg-[#F5F6F8]'"
          >Departments</button>
        </div>
        <div class="flex items-center gap-2">
          <button type="button" title="Refresh" @click="reload"
            class="w-8 h-8 grid place-items-center rounded-lg border border-[#E7EAEE] bg-white text-[#6b7280] hover:text-[#1c1e22] hover:border-[#E8C9B5]">
            <Icon name="heroicons:arrow-path" class="w-[17px] h-[17px]" />
          </button>
        </div>
      </div>

      <!-- ── PLUGINS TAB ─────────────────────────────────────────────────── -->
      <template v-if="tab === 'plugins'">
        <h1 class="mt-6 text-[26px] font-semibold tracking-tight" style="font-family:'Spectral',ui-serif,Georgia,serif">Plugins</h1>
        <p class="mt-1 text-[14.5px] text-[#6b7280]">Work with CityAgent across your favorite tools</p>

        <!-- search -->
        <div class="relative mt-5">
          <Icon name="heroicons:magnifying-glass" class="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-[#9aa0aa]" />
          <input v-model="search" type="text" placeholder="Search plugins"
            class="w-full pl-10 pr-3 py-2.5 text-[14px] rounded-xl bg-white border border-[#E7EAEE] placeholder:text-[#9aa0aa] focus:outline-none focus:border-[#C2541E] transition-colors" />
        </div>

        <div v-if="loading" class="mt-10 flex items-center gap-2 text-[#9aa0aa]">
          <Spinner class="h-4 w-4" /> Loading plugins…
        </div>

        <template v-else>
          <!-- Installed strip -->
          <h2 class="mt-8 text-[16px] font-semibold">Installed</h2>
          <div class="mt-3 flex items-center gap-2.5 flex-wrap">
            <div v-if="installed" class="w-9 h-9 rounded-[11px] grid place-items-center text-white shrink-0"
              :style="daGradient" title="Data Agent">
              <Icon name="heroicons:chart-bar" class="w-5 h-5" />
            </div>
            <span v-for="t in installedIconTypes" :key="t"
              class="w-9 h-9 rounded-[11px] bg-white border border-[#E7EAEE] grid place-items-center overflow-hidden shrink-0">
              <DataSourceIcon :type="t" class="w-5 h-5" />
            </span>
            <span v-if="!installed && !installedIconTypes.length" class="text-[13px] text-[#9aa0aa]">
              Nothing installed yet — install the Data Agent below.
            </span>
          </div>

          <!-- Your data — things you UPLOAD (no external sign-in) -->
          <div class="mt-7">
            <div class="flex items-baseline gap-2">
              <h3 class="text-[15px] font-semibold">Your data</h3>
              <span class="text-[12.5px] text-[#9aa0aa]">· upload a file or database — no sign-in</span>
            </div>
            <div class="mt-2 border-t border-[#E7EAEE]"></div>
            <div class="grid grid-cols-1 md:grid-cols-2 gap-x-8">
              <PluginRow
                title="Data Agent"
                subtitle="Answer product and business questions with data"
                :da="true"
                :cta="installed ? 'open' : 'install'"
                @open="goDetail('data-agent')"
                @action="onDataAgentAction"
              />
              <template v-for="s in uploadConnectors" :key="s.type">
                <PluginRow
                  :title="s.title"
                  :subtitle="s.description"
                  :icon-type="s.type"
                  :cta="connCta(s)"
                  cta-label="Upload"
                  :data-source-id="instanceId(s.type)"
                  :connector-key="s.type"
                  :readiness="readinessForType(s.type)"
                  @open="goDetail(s.type)"
                  @action="openConnect(s.type)"
                  @disconnected="refreshConnections()"
                />
              </template>
            </div>
          </div>

          <!-- Connectors — external systems you SIGN IN to -->
          <div v-if="signinConnectors.length" class="mt-9">
            <div class="flex items-baseline gap-2">
              <h3 class="text-[15px] font-semibold">Connectors</h3>
              <span class="text-[12.5px] text-[#9aa0aa]">· sign in to an external source</span>
            </div>
            <div class="mt-2 border-t border-[#E7EAEE]"></div>
            <div class="grid grid-cols-1 md:grid-cols-2 gap-x-8">
              <PluginRow
                v-for="s in signinConnectors"
                :key="s.type"
                :title="s.title"
                :subtitle="s.description"
                :icon-type="s.type"
                :cta="connCta(s)"
                :data-source-id="instanceId(s.type)"
                :connector-key="s.type"
                :readiness="readinessForType(s.type)"
                @open="goDetail(s.type)"
                @action="openConnect(s.type)"
                @disconnected="refreshConnections()"
              />
            </div>
          </div>

          <!-- Category groups -->
          <template v-for="grp in categoryGroups" :key="grp.key">
            <div class="mt-9">
              <h3 class="text-[15px] font-semibold">{{ grp.label }}</h3>
              <div class="mt-2 border-t border-[#E7EAEE]"></div>
              <div class="grid grid-cols-1 md:grid-cols-2 gap-x-8">
                <PluginRow
                  v-for="s in grp.items"
                  :key="s.type"
                  :title="s.title"
                  :subtitle="s.description"
                  :icon-type="s.type"
                  :cta="connCta(s)"
                  :data-source-id="instanceId(s.type)"
                  :connector-key="s.type"
                  :readiness="readinessForType(s.type)"
                  @open="goDetail(s.type)"
                  @action="openConnect(s.type)"
                  @disconnected="refreshConnections()"
                />
              </div>
            </div>
          </template>

        </template>
      </template>

      <!-- ── SKILLS TAB ──────────────────────────────────────────────────── -->
      <template v-else-if="tab === 'skills'">
        <h1 class="mt-6 text-[26px] font-semibold tracking-tight" style="font-family:'Spectral',ui-serif,Georgia,serif">Skills</h1>
        <p class="mt-1 text-[14.5px] text-[#6b7280]">Reusable playbooks your agents pick automatically</p>

        <div class="relative mt-5">
          <Icon name="heroicons:magnifying-glass" class="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-[#9aa0aa]" />
          <input v-model="search" type="text" placeholder="Search skills"
            class="w-full pl-10 pr-3 py-2.5 text-[14px] rounded-xl bg-white border border-[#E7EAEE] placeholder:text-[#9aa0aa] focus:outline-none focus:border-[#C2541E] transition-colors" />
        </div>

        <div v-if="loadingSkills" class="mt-8 text-[#9aa0aa]">Loading skills…</div>
        <div v-else-if="!filteredSkills.length" class="mt-8 text-[#9aa0aa]">No skills match “{{ search }}”.</div>
        <template v-else>
          <div class="grid grid-cols-1 md:grid-cols-2 gap-x-8 mt-6">
            <NuxtLink
              v-for="folder in skillFolders"
              :key="folder.name"
              :to="`/plugins/skill-app/${encodeURIComponent(folder.name)}`"
              class="flex items-center gap-3 py-3.5 border-b border-[#EEF0F3] cursor-pointer hover:bg-[#F5F6F8] rounded-lg px-2 -mx-2 transition-colors"
            >
              <span class="w-9 h-9 rounded-[11px] grid place-items-center text-white shrink-0" :style="{ background: catStyle(folder.name).grad }">
                <Icon :name="catIcon(folder.name)" class="w-5 h-5" />
              </span>
              <div class="min-w-0 flex-1">
                <div class="text-[14px] font-medium truncate">{{ folder.name }} <span class="text-[#9aa0aa] font-normal">· {{ folder.items.length }}</span></div>
                <div class="text-[13px] text-[#6b7280] truncate">{{ catStyle(folder.name).tagline }}</div>
              </div>
              <span class="text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-[#EAF6EE] text-[#2F7D52] shrink-0">On</span>
              <span class="shrink-0 rounded-lg border border-[#E7EAEE] bg-white px-3 py-1 text-[12px] font-medium text-[#1c1e22] hover:border-[#E8C9B5]">Open</span>
            </NuxtLink>
          </div>
        </template>
      </template>

      <!-- ── AGENTS TAB ──────────────────────────────────────────────────── -->
      <template v-else-if="tab === 'agents'">
        <div class="mt-6 flex items-start justify-between gap-3">
          <div>
            <h1 class="text-[26px] font-semibold tracking-tight" style="font-family:'Spectral',ui-serif,Georgia,serif">Agents</h1>
            <p class="mt-1 text-[14.5px] text-[#6b7280]">Your agents — file agents and studios. Name one, upload data &amp; train.</p>
          </div>
          <button type="button" @click="openCreateAgent"
            class="shrink-0 inline-flex items-center gap-1.5 rounded-lg bg-[#C2541E] px-3.5 py-2 text-[13px] font-semibold text-white hover:bg-[#a8481a]">
            <Icon name="heroicons:plus" class="w-4 h-4" /> New agent
          </button>
        </div>

        <div class="relative mt-5">
          <Icon name="heroicons:magnifying-glass" class="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-[#9aa0aa]" />
          <input v-model="search" type="text" placeholder="Search agents"
            class="w-full pl-10 pr-3 py-2.5 text-[14px] rounded-xl bg-white border border-[#E7EAEE] placeholder:text-[#9aa0aa] focus:outline-none focus:border-[#C2541E] transition-colors" />
        </div>

        <div v-if="loadingAgents" class="mt-8 text-[#9aa0aa]">Loading agents…</div>
        <template v-else>
          <div class="grid grid-cols-1 md:grid-cols-2 gap-x-8 mt-6">
            <NuxtLink
              v-for="a in filteredAgents"
              :key="a.id"
              :to="`/plugins/agent/${a.id}`"
              class="flex items-center gap-3 py-3.5 border-b border-[#EEF0F3] cursor-pointer hover:bg-[#F5F6F8] rounded-lg px-2 -mx-2 transition-colors"
            >
              <span class="w-9 h-9 rounded-[11px] grid place-items-center text-white shrink-0"
                :style="(a.avatar && a.avatar.length <= 4) ? '' : 'background: linear-gradient(135deg,#3A6EA5,#7fb0e0)'"
                :class="(a.avatar && a.avatar.length <= 4) ? 'bg-[#F1ECE4]' : ''">
                <span v-if="a.avatar && a.avatar.length <= 4" class="text-[18px] leading-none">{{ a.avatar }}</span>
                <Icon v-else name="heroicons:document-text" class="w-5 h-5" />
              </span>
              <div class="min-w-0 flex-1">
                <div class="text-[14px] font-medium truncate">{{ a.name }}
                  <span class="ml-1.5 align-middle text-[9px] font-bold uppercase px-1.5 py-0.5 rounded"
                    :class="(a.config && a.config.agent_kind === 'file') ? 'bg-[#E6F0FA] text-[#2C6EB5]' : 'bg-[#F1EDE6] text-[#8a5a1f]'">{{ (a.config && a.config.agent_kind === 'file') ? 'File' : 'Studio' }}</span>
                </div>
                <div class="text-[13px] text-[#6b7280] truncate">{{ a.description || 'Upload files and train this agent.' }}</div>
              </div>
              <span class="shrink-0 rounded-lg border border-[#E7EAEE] bg-white px-3 py-1 text-[12px] font-medium text-[#1c1e22] hover:border-[#E8C9B5]">Open</span>
            </NuxtLink>

            <button type="button" @click="openCreateAgent"
              class="flex items-center gap-3 py-3.5 border-b border-[#EEF0F3] text-[#9aa0aa] hover:text-[#C2541E] hover:bg-[#F5F6F8] rounded-lg px-2 -mx-2 transition-colors text-left">
              <span class="w-9 h-9 rounded-[11px] border border-dashed border-current grid place-items-center text-[16px] leading-none shrink-0">+</span>
              <div class="min-w-0 flex-1"><div class="text-[14px] font-medium">New agent</div><div class="text-[13px]">name it, then train</div></div>
            </button>
          </div>
          <div v-if="!filteredAgents.length" class="mt-4 text-[13px] text-[#9aa0aa]">No file agents yet — create one.</div>
        </template>
      </template>

      <!-- ── DEPARTMENTS TAB (search + rows, Plugins-hub grammar) ────────── -->
      <template v-else-if="tab === 'departments'">
        <h1 class="mt-6 text-[26px] font-semibold tracking-tight" style="font-family:'Spectral',ui-serif,Georgia,serif">Departments</h1>
        <p class="mt-1 text-[14.5px] text-[#6b7280]">One company, fourteen departments — each a team of skills your agents draw on</p>

        <div class="relative mt-5">
          <Icon name="heroicons:magnifying-glass" class="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-[#9aa0aa]" />
          <input v-model="search" type="text" placeholder="Search departments"
            class="w-full pl-10 pr-3 py-2.5 text-[14px] rounded-xl bg-white border border-[#E7EAEE] placeholder:text-[#9aa0aa] focus:outline-none focus:border-[#C2541E] transition-colors" />
        </div>

        <div v-if="loadingSkills" class="mt-8 text-[#9aa0aa]">Loading departments…</div>
        <div v-else-if="!filteredDeptCards.length" class="mt-8 text-[#9aa0aa] text-[13px]">
          {{ search ? `No departments match “${search}”.` : 'No departments to show yet.' }}
        </div>
        <template v-else>
          <div class="mt-8 border-t border-[#E7EAEE]"></div>
          <div class="grid grid-cols-1 md:grid-cols-2 gap-x-8">
            <div v-for="d in filteredDeptCards" :key="d.name"
              class="flex items-center gap-3 py-3.5 border-b border-[#EEF0F3] cursor-pointer hover:bg-[#F5F6F8] rounded-lg px-2 -mx-2 transition-colors"
              @click="goDept(d.name)">
              <span class="w-9 h-9 rounded-[11px] bg-white border border-[#E7EAEE] grid place-items-center text-[#C2541E] shrink-0">
                <Icon :name="d.icon" class="w-5 h-5" />
              </span>
              <div class="min-w-0 flex-1">
                <div class="text-[14px] font-medium text-[#1c1e22] truncate">{{ d.name }}</div>
                <div class="text-[13px] text-[#6b7280] truncate">{{ d.count }} {{ d.count === 1 ? 'skill' : 'skills' }} · {{ d.preview.slice(0, 2).join(', ') }}</div>
              </div>
              <button type="button" @click.stop="goDept(d.name)"
                class="shrink-0 rounded-lg border border-[#E7EAEE] bg-white px-3 py-1 text-[12px] font-medium text-[#1c1e22] hover:border-[#E8C9B5]">Open</button>
            </div>
          </div>
        </template>
      </template>

    </div>

    <!-- Create file agent (name + description only) -->
    <div v-if="showCreateAgent" class="fixed inset-0 z-[60] bg-black/40 grid place-items-center px-4" @click.self="showCreateAgent = false">
      <div class="w-full max-w-[460px] bg-white rounded-2xl border border-[#E7EAEE] shadow-xl p-6">
        <h3 class="text-[19px] font-semibold" style="font-family:'Spectral',ui-serif,Georgia,serif">New File Agent</h3>
        <p class="mt-1 text-[12.5px] text-[#6b7280]">Just a name and description. Add data after — in the workbench.</p>
        <label class="block mt-4 text-[11px] font-semibold tracking-wide uppercase text-[#9aa0aa]">Name</label>
        <input v-model="newAgentName" type="text" placeholder="e.g. CRM Analyst" @keyup.enter="createAgent"
          class="mt-1.5 w-full px-3 py-2.5 text-[14px] rounded-xl bg-[#FBFAF8] border border-[#E7EAEE] focus:outline-none focus:border-[#C2541E]" />
        <label class="block mt-3 text-[11px] font-semibold tracking-wide uppercase text-[#9aa0aa]">Description</label>
        <textarea v-model="newAgentDesc" rows="2" placeholder="What does this agent analyze?"
          class="mt-1.5 w-full px-3 py-2.5 text-[14px] rounded-xl bg-[#FBFAF8] border border-[#E7EAEE] focus:outline-none focus:border-[#C2541E] resize-y"></textarea>
        <div class="mt-5 flex items-center justify-end gap-2">
          <button type="button" @click="showCreateAgent = false"
            class="rounded-lg border border-[#E7EAEE] bg-white px-3.5 py-2 text-[13px] font-medium text-[#565b64] hover:bg-[#F5F6F8]">Cancel</button>
          <button type="button" :disabled="!newAgentName.trim() || creatingAgent" @click="createAgent"
            class="rounded-lg bg-[#C2541E] px-3.5 py-2 text-[13px] font-semibold text-white hover:bg-[#a8481a] disabled:opacity-50">
            {{ creatingAgent ? 'Creating…' : 'Create →' }}
          </button>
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
import { ref, computed, onMounted, watch } from 'vue'
import Spinner from '@/components/Spinner.vue'
import DataSourceIcon from '~/components/DataSourceIcon.vue'
import PluginRow from '~/components/plugins/PluginRow.vue'
import AddConnectionModal from '~/components/AddConnectionModal.vue'
import ConnectorsRegisterModal from '~/components/connectors/ConnectorsRegisterModal.vue'
import { useDataAgent, resolveEnabledTypes } from '~/composables/useDataAgent'
import { useCan } from '~/composables/usePermissions'
import { DEPT_ORDER, DEPT_ICON, deptSlug, isDept } from '~/composables/useDepartments'

definePageMeta({ auth: true, layout: 'default' })

const router = useRouter()
const { installed, installDataAgent } = useDataAgent()
// Enabling connectors org-wide is a SUPER-ADMIN action only (not every manage_connections holder).
const canManage = computed(() => useCan('full_admin_access'))

const daGradient = 'background: linear-gradient(135deg,#7aa8ff,#a78bfa 55%,#f0a0c0);'

type TabKey = 'plugins' | 'skills' | 'agents' | 'departments'
const route = useRoute()
const _qtab = String(route.query.tab || '')
const tab = ref<TabKey>(
  _qtab === 'skills' ? 'skills'
  : _qtab === 'agents' ? 'agents'
  : _qtab === 'departments' ? 'departments'
  : 'plugins')
const scope = ref<'public' | 'personal'>('public')
const search = ref('')
// Keep the active tab in the URL so a refresh stays on the same tab.
watch(tab, (t) => { search.value = ''; router.replace({ query: { ...route.query, tab: t } }) })

// ── catalog state ───────────────────────────────────────────────────────────
interface Source { type: string; title: string; description?: string; ui_form?: string; is_connection?: boolean }
const catalog = ref<Source[]>([])
const connectedTypes = ref<Set<string>>(new Set())
// connector_kind → connected Data-Agent instance id (for the action strip). Only
// connectors that resolve to a live data source row get a strip.
const connectorInstances = ref<Record<string, string>>({})
function instanceId(type: string): string | null { return connectorInstances.value[type] || null }
// connector_kind → readiness % (shared scoring), resolved lazily per CONNECTED instance.
const { fetchAgentReadiness } = useAgentReadiness()
const readinessByType = ref<Record<string, number | null>>({})
function readinessForType(type: string): number | null {
  const v = readinessByType.value[type]
  return typeof v === 'number' ? v : null
}
async function loadReadiness() {
  // Only connected instances (a handful) — lazy, fail-soft, never blocks the list.
  const entries = Object.entries(connectorInstances.value)
  await Promise.all(entries.map(async ([type, dsId]) => {
    if (!dsId) return
    const r = await fetchAgentReadiness(dsId)
    readinessByType.value = { ...readinessByType.value, [type]: r ? r.score : null }
  }))
}
const adminReadyTypes = ref<Set<string>>(new Set())
const enabledTypes = ref<Set<string>>(new Set())
const loading = ref(true)

const PER_USER = new Set(['powerbi_user', 'ms_fabric_user', 'sharepoint', 'onedrive', 'google_drive', 'excel', 'spreadsheet'])
const COMPANY = new Set(['openproject', 'glpi', 'servicenow', 'opensearch'])
const MCP_FORMS = new Set(['mcp', 'custom_api'])
const PER_USER_SIBLING: Record<string, string> = { powerbi: 'powerbi_user', ms_fabric: 'ms_fabric_user' }

function matchesSearch(s: Source): boolean {
  const q = search.value.trim().toLowerCase()
  if (!q) return true
  return (s.title + ' ' + (s.description || '') + ' ' + s.type).toLowerCase().includes(q)
}
function isEnabled(s: Source): boolean { return enabledTypes.value.has(s.type) }
function isConnected(s: Source): boolean { return connectedTypes.value.has(s.type) }
function isAdminReady(s: Source): boolean {
  return adminReadyTypes.value.has(s.type) || adminReadyTypes.value.has(PER_USER_SIBLING[s.type] || '')
}
function connCta(s: Source): 'connected' | 'connect' {
  return isConnected(s) ? 'connected' : 'connect'
}

const usableConnectors = computed(() => {
  if (!installed.value) return []
  return catalog.value.filter((s) => {
    if (MCP_FORMS.has(s.ui_form || '') || MCP_FORMS.has(s.type)) return false
    if (!isEnabled(s)) return false
    return matchesSearch(s)
  })
})
// "Your data" = things you UPLOAD (a file/database, no external sign-in). Split
// out from the sign-in connectors so a Spreadsheet reads "Upload", not "Connect".
const UPLOAD_TYPES = new Set(['spreadsheet', 'excel'])
const uploadConnectors = computed(() => usableConnectors.value.filter((s) => UPLOAD_TYPES.has(s.type)))
// "Connectors" = external systems you SIGN IN to (Power BI / Fabric / SharePoint / OneDrive / Drive).
const signinConnectors = computed(() => usableConnectors.value.filter((s) => PER_USER.has(s.type) && !UPLOAD_TYPES.has(s.type)))
const categoryGroups = computed(() => {
  const bi: Source[] = []
  const company: Source[] = []
  for (const s of usableConnectors.value) {
    if (PER_USER.has(s.type)) continue
    if (COMPANY.has(s.type)) company.push(s)
    else bi.push(s)
  }
  const out: { key: string; label: string; items: Source[] }[] = []
  if (bi.length) out.push({ key: 'bi', label: 'Data & BI', items: bi })
  if (company.length) out.push({ key: 'company', label: 'Company systems', items: company })
  return out
})

const disabledConnectors = computed(() =>
  catalog.value.filter((s) =>
    !(MCP_FORMS.has(s.ui_form || '') || MCP_FORMS.has(s.type)) && !isEnabled(s)))
const disabledCount = computed(() => disabledConnectors.value.length)
const disabledPreviewTypes = computed(() => disabledConnectors.value.slice(0, 3).map((s) => s.type))
const disabledPreviewNames = computed(() => disabledConnectors.value.slice(0, 2).map((s) => s.title).join(', '))

const installedIconTypes = computed(() => Array.from(connectedTypes.value).slice(0, 12))

// ── actions ───────────────────────────────────────────────────────────────
const showAddConn = ref(false)
const selectedType = ref<string | undefined>(undefined)
// Sign-in connectors connect via the adaptive sign-in modal (email+pw → device-code),
// mirroring ConnectorsActionStrip's reconnect; everything else keeps AddConnectionModal.
const SIGNIN_CONNECT = new Set(['powerbi_user', 'ms_fabric_user', 'sharepoint', 'onedrive', 'google_drive'])
const showSignin = ref(false)
const signinTemplate = ref<any>(null)
async function openConnect(type?: string) {
  if (type && SIGNIN_CONNECT.has(type)) {
    try {
      const { data } = await useMyFetch('/connectors/available', { method: 'GET' })
      const tpls = ((data as any)?.value as any[]) || []
      const tpl = tpls.find((t) => t?.type === type || t?.key === type)
      if (tpl) { signinTemplate.value = tpl; showSignin.value = true; return }
    } catch { /* fall through to the generic modal */ }
  }
  selectedType.value = type; showAddConn.value = true
}
async function onSignedIn() { showSignin.value = false; await refreshConnections() }
async function onConnected() { showAddConn.value = false; await refreshConnections() }
function goDetail(slug: string) { router.push(`/plugins/${slug}`) }
function onDataAgentAction() { installDataAgent() }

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
  // Resolve connector_kind → live data-source instance for the action strip.
  try {
    const dResp = await useMyFetch('/data_sources', { method: 'GET' })
    const rows = ((dResp as any)?.data?.value as any[]) || []
    const map: Record<string, string> = {}
    for (const r of rows) { if (r?.connector_kind && r?.id && !map[r.connector_kind]) map[r.connector_kind] = r.id }
    connectorInstances.value = map
  } catch { connectorInstances.value = {} }
  loadReadiness()  // lazy, fail-soft — fills the "N% ready" chip as scores resolve
}
async function loadCatalog() {
  loading.value = true
  try {
    const [resp, tplResp, settingsResp] = await Promise.all([
      useMyFetch('/available_data_sources', { method: 'GET' }),
      useMyFetch('/connectors/available', { method: 'GET' }).catch(() => ({ data: { value: [] } } as any)),
      useMyFetch('/organization/settings', { method: 'GET' }).catch(() => ({ data: { value: {} } } as any)),
    ])
    const rows = ((resp as any)?.data?.value as any[]) || []
    catalog.value = rows.filter((r) => r?.is_connection !== false || MCP_FORMS.has(r?.ui_form) || MCP_FORMS.has(r?.type))
    const tpls = ((tplResp as any)?.data?.value as any[]) || []
    adminReadyTypes.value = new Set(tpls.map((t) => t?.type).filter(Boolean))
    const cfg = ((settingsResp as any)?.data?.value?.config as any) || {}
    enabledTypes.value = resolveEnabledTypes(cfg)
  } catch { catalog.value = [] }
  await refreshConnections()
  loading.value = false
}
function reload() { loadCatalog(); loadSkills(); loadAgents() }

// ── file agents (HYBRID_FILE_AGENT): the Agents tab lists file-only studios ───
interface FileAgent { id: string; name: string; description?: string; avatar?: string; config?: any }
const fileAgentEnabled = ref(false)
const agents = ref<FileAgent[]>([])
const loadingAgents = ref(false)
const showCreateAgent = ref(false)
const newAgentName = ref('')
const newAgentDesc = ref('')
const creatingAgent = ref(false)

const orgChartEnabled = ref(false)
async function loadFileAgentFlag() {
  try {
    const { data } = await useMyFetch<any>('/api/organization/hybrid-flags')
    const rows: any[] = Array.isArray(data.value) ? (data.value as any[]) : []
    const row = rows.find((r: any) => r?.env_name === 'HYBRID_FILE_AGENT' || r?.key === 'file_agent')
    if (row && typeof row.effective === 'boolean') fileAgentEnabled.value = row.effective
    orgChartEnabled.value = !!rows.find((r: any) => r?.env_name === 'HYBRID_ORG_CHART')?.effective
  } catch { /* flag plumbing absent → leave OFF */ }
}
async function loadAgents() {
  if (!fileAgentEnabled.value) return
  loadingAgents.value = true
  try {
    const { data } = await useMyFetch<FileAgent[]>('/studios', { method: 'GET' })
    // Show ALL agents here (file agents + studio agents) so the Agents tab fully
    // replaces the Agent Studio page. Data agents live in the Plugins/connectors tab.
    agents.value = (data.value as FileAgent[]) || []
  } catch { agents.value = [] } finally { loadingAgents.value = false }
}
const filteredAgents = computed(() => {
  const q = search.value.trim().toLowerCase()
  if (!q) return agents.value
  return agents.value.filter((a) => (a.name + ' ' + (a.description || '')).toLowerCase().includes(q))
})
function openCreateAgent() { newAgentName.value = ''; newAgentDesc.value = ''; showCreateAgent.value = true }
async function createAgent() {
  const name = newAgentName.value.trim()
  if (!name || creatingAgent.value) return
  creatingAgent.value = true
  try {
    const { data } = await useMyFetch<any>('/studios', {
      method: 'POST',
      body: { name, description: newAgentDesc.value.trim() || undefined, config: { agent_kind: 'file' } },
    })
    const id = (data.value as any)?.id
    showCreateAgent.value = false
    if (id) navigateTo(`/studios/${id}`)
    else await loadAgents()
  } catch { /* keep modal open on failure */ } finally { creatingAgent.value = false }
}

// ── skills ────────────────────────────────────────────────────────────────
interface Skill { id: string; name: string; description?: string; category?: string }
const skills = ref<Skill[]>([])
const loadingSkills = ref(false)
const loadSkills = async () => {
  loadingSkills.value = true
  try {
    const { data } = await useMyFetch<Skill[]>('/api/skills', { method: 'GET' })
    skills.value = (data.value as Skill[]) || []
  } catch { skills.value = [] } finally { loadingSkills.value = false }
}
const filteredSkills = computed(() => {
  const q = search.value.trim().toLowerCase()
  if (!q) return skills.value
  return skills.value.filter((s) => (s.name + ' ' + (s.description || '') + ' ' + (s.category || '')).toLowerCase().includes(q))
})
function catStyle(name: string) {
  const M: Record<string, { grad: string; tagline: string }> = {
    Analytics: { grad: 'linear-gradient(135deg,#C2541E,#A8330F)', tagline: 'Diagnose metrics, audit data and forecast — the analyst toolkit' },
    Finance: { grad: 'linear-gradient(135deg,#2F7D52,#1f5c3c)', tagline: 'FP&A, close, valuation and treasury' },
    Operations: { grad: 'linear-gradient(135deg,#3F8F76,#2a6e58)', tagline: 'Supply, inventory and process' },
    Marketing: { grad: 'linear-gradient(135deg,#B4772E,#8a5a1f)', tagline: 'Campaigns, funnels and channel ROI' },
    Sales: { grad: 'linear-gradient(135deg,#C2541E,#8a3a12)', tagline: 'Pipeline, forecast and deal analytics' },
    IT: { grad: 'linear-gradient(135deg,#5c6470,#3d434c)', tagline: 'Tickets, assets and system health' },
    Legal: { grad: 'linear-gradient(135deg,#6C5CE0,#4c3fb0)', tagline: 'Contracts, compliance and risk' },
    Product: { grad: 'linear-gradient(135deg,#3F8F76,#2f6db0)', tagline: 'Usage, adoption and roadmap signals' },
    'People & HR': { grad: 'linear-gradient(135deg,#6C5CE0,#4c3fb0)', tagline: 'Headcount, attrition and comp' },
    HR: { grad: 'linear-gradient(135deg,#6C5CE0,#4c3fb0)', tagline: 'Headcount, attrition and comp' },
    Documents: { grad: 'linear-gradient(135deg,#B4772E,#8a5a1f)', tagline: 'Summarize, extract and format documents' },
  }
  return M[name] || { grad: 'linear-gradient(135deg,#8A8175,#5c554c)', tagline: 'Reusable playbooks your agents pick automatically' }
}
// Real per-category icon (instead of the generic puzzle glyph).
function catIcon(name: string): string {
  const M: Record<string, string> = {
    Analytics: 'heroicons:chart-bar', Finance: 'heroicons:banknotes', HR: 'heroicons:users', 'People & HR': 'heroicons:users',
    IT: 'heroicons:cpu-chip', Legal: 'heroicons:scale', Marketing: 'heroicons:megaphone', Sales: 'heroicons:currency-dollar',
    Documents: 'heroicons:document-text', Operations: 'heroicons:cog-6-tooth', Product: 'heroicons:cube',
    'Customer Service': 'heroicons:chat-bubble-left-right', customer: 'heroicons:chat-bubble-left-right',
    'ESG & Comms': 'heroicons:globe-alt', Digital: 'heroicons:device-phone-mobile', diagnostic: 'heroicons:magnifying-glass',
    descriptive: 'heroicons:list-bullet', behavioral: 'heroicons:sparkles', 'Project & Facilities': 'heroicons:building-office-2',
    library: 'heroicons:book-open', profiling: 'heroicons:identification',
  }
  return M[name] || 'heroicons:puzzle-piece'
}
const skillFolders = computed(() => {
  const groups: Record<string, Skill[]> = {}
  for (const s of filteredSkills.value) {
    const name = (s.category && s.category.trim()) ? s.category.trim() : 'General'
    ;(groups[name] ||= []).push(s)
  }
  return Object.keys(groups).sort((a, b) => a.localeCompare(b)).map((name) => ({ name, items: groups[name] }))
})

// ── departments (HYBRID_ORG_CHART): 14-dept catalog from skills grouped by category ──
interface DeptCard { name: string; icon: string; count: number; preview: string[] }
const deptCards = computed<DeptCard[]>(() => {
  const byDept: Record<string, string[]> = {}
  for (const s of skills.value) {
    const cat = (s.category || '').trim()
    if (!isDept(cat)) continue
    if (!byDept[cat]) byDept[cat] = []
    if (s.name) byDept[cat].push(String(s.name))
  }
  return Object.keys(byDept)
    .map((name) => ({
      name,
      icon: DEPT_ICON[name] || 'heroicons:rectangle-group',
      count: byDept[name].length,
      preview: byDept[name].slice(0, 3),
    }))
    .sort((a, b) => b.count - a.count || DEPT_ORDER.indexOf(a.name as any) - DEPT_ORDER.indexOf(b.name as any))
})
const filteredDeptCards = computed(() => {
  const q = search.value.trim().toLowerCase()
  if (!q) return deptCards.value
  return deptCards.value.filter((d) => (d.name + ' ' + d.preview.join(' ')).toLowerCase().includes(q))
})
// Open the dept detail UNDER /plugins so the Plugins rail item stays active
// (breadcrumb Plugins › Departments › Name); /departments now redirects here.
function goDept(name: string) { router.push(`/plugins/department/${deptSlug(name)}`) }

onMounted(async () => { loadCatalog(); loadSkills(); await loadFileAgentFlag(); loadAgents() })
</script>
