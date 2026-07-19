<template>
    <div class="flex bg-[#F5F6F8] text-sm overflow-hidden h-full">

        <!-- LEFT RAIL / AGENT SUB-NAV (mirrors layouts/data.vue) -->
        <aside class="cag-side shrink-0 self-stretch min-h-0 overflow-y-auto flex flex-col m-2">
            <NuxtLink to="/plugins" class="cag-back">
                <UIcon name="i-heroicons-arrow-left" class="w-3.5 h-3.5" /> Plugins
            </NuxtLink>

            <!-- agent identity head -->
            <div class="cag-agenthead">
                <div class="cag-ic">
                    <DataSourceIcon :type="slug" class="w-[18px] h-[18px]" />
                </div>
                <div class="min-w-0">
                    <div class="cag-nm truncate">{{ title }}</div>
                    <div class="cag-st"><span class="d"></span>Connected</div>
                </div>
            </div>

            <!-- grouped tab nav -->
            <nav class="flex-1 pb-2">
                <template v-for="grp in tabGroups" :key="grp.label">
                    <div class="cag-navgrp">{{ grp.label }}</div>
                    <button
                        v-for="tab in grp.items"
                        :key="tab.name"
                        type="button"
                        :class="['cag-navitem w-full text-left', activeTab === tab.name ? 'on' : '']"
                        @click="selectTab(tab.name)"
                    >
                        <UIcon :name="tab.icon" class="cag-navitem-ic" />
                        <span class="flex-1 truncate">{{ tab.label }}</span>
                        <span v-if="tab.name === 'tables' && tableCount > 0" class="ct">{{ tableCount }}</span>
                    </button>
                </template>

                <!-- Connection group: actions -->
                <div class="cag-navgrp">Connection</div>
                <button @click="testConn" :disabled="testing" class="cag-navitem w-full text-left">
                    <Spinner v-if="testing" class="cag-navitem-ic" />
                    <UIcon v-else name="i-heroicons-bolt" class="cag-navitem-ic" />
                    <span class="flex-1 truncate">Test connection</span>
                </button>
            </nav>
        </aside>

        <!-- MAIN (page card) -->
        <div class="flex-1 min-w-0 m-2 min-h-0 flex flex-col">
            <div class="flex flex-col min-h-0 flex-1 bg-[#FBFBFC] border border-[#E7EAEE] rounded-xl overflow-hidden" style="box-shadow: 0 1px 2px rgba(28,25,23,.04), 0 1px 3px rgba(28,25,23,.06)">

                <!-- FROZEN header — identity / actions -->
                <div class="shrink-0 px-6 md:px-8 pt-6 pb-4 border-b border-[#F5F6F8]">
                    <div class="flex items-start justify-between gap-4">
                        <div class="min-w-0 flex-1">
                            <p class="text-sm text-[#78716C] truncate">{{ integration?.description || 'Query and analyze your ' + title + ' data.' }}</p>
                        </div>
                        <div class="shrink-0 flex items-center gap-3">
                            <!-- Train + Auto-train (hidden on backends where the endpoint 404s) -->
                            <template v-if="trainSupported">
                                <button
                                    type="button"
                                    :disabled="training"
                                    class="inline-flex items-center gap-1.5 border border-[#E7EAEE] rounded-lg px-3 py-1.5 text-sm font-medium text-[#44403C] hover:bg-[#F5F6F8] disabled:opacity-70"
                                    @click="trainNow"
                                >
                                    <UIcon name="heroicons-bolt" class="w-4 h-4" :class="training ? 'animate-spin' : ''" />
                                    {{ training ? 'Training…' : 'Train' }}
                                </button>
                                <button
                                    type="button"
                                    :disabled="savingAutoTrain"
                                    class="inline-flex items-center gap-2 rounded-lg border border-[#E7EAEE] px-2.5 py-1.5 text-sm font-medium text-[#44403C] hover:bg-[#F5F6F8] disabled:opacity-60"
                                    :title="autoTrain.enabled ? 'Auto-train is on' : 'Auto-train is off'"
                                    @click="saveAutoTrain(!autoTrain.enabled)"
                                >
                                    <span>Auto-train</span>
                                    <span class="relative inline-block w-8 h-[18px] rounded-full transition-colors" :class="autoTrain.enabled ? 'bg-[#C2541E]' : 'bg-[#D6D1CA]'">
                                        <span class="absolute top-[2px] left-[2px] w-[14px] h-[14px] rounded-full bg-white shadow transition-transform" :class="autoTrain.enabled ? 'translate-x-[14px]' : ''"></span>
                                    </span>
                                </button>
                            </template>
                            <UButton
                                color="gray"
                                size="sm"
                                class="bg-[#C2541E] hover:bg-[#A8461A] text-white ring-0 rounded-lg font-medium"
                                :loading="startingChat"
                                @click="startChat"
                            >
                                New Report
                                <UIcon name="heroicons-arrow-right" class="w-3.5 h-3.5 ms-1" />
                            </UButton>
                        </div>
                    </div>
                </div>

                <!-- SCROLLING page content — the mounted agent tab -->
                <div class="flex-1 min-h-0 overflow-y-auto px-6 md:px-8 py-6">
                    <component :is="activeComponent" :key="activeTab" />
                </div>
            </div>
        </div>
    </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, provide, onMounted } from 'vue'
import DataSourceIcon from '~/components/DataSourceIcon.vue'
import Spinner from '~/components/Spinner.vue'
import { useCan } from '~/composables/usePermissions'

// The agent tab bodies (Nuxt pages) reused off-route as plain components. They read
// the agent id from `injectedAgentId` (provided below) instead of route.params.id.
import AgentOverview from '~/pages/agents/[id]/index.vue'
import AgentTables from '~/pages/agents/[id]/tables.vue'
import AgentModel from '~/pages/agents/[id]/model.vue'
import AgentQueries from '~/pages/agents/[id]/queries.vue'
import AgentContext from '~/pages/agents/[id]/context.vue'
import AgentTools from '~/pages/agents/[id]/tools.vue'
import AgentMemory from '~/pages/agents/[id]/memory.vue'
import AgentActivity from '~/pages/agents/[id]/activity.vue'
import AgentMonitoring from '~/pages/agents/[id]/monitoring.vue'
import AgentEvals from '~/pages/agents/[id]/evals.vue'
import AgentSettings from '~/pages/agents/[id]/settings.vue'

const props = defineProps<{ agentId: string; title: string; slug: string }>()

const route = useRoute()
const router = useRouter()
const toast = useToast?.()

// ── shared injections (mirror layouts/data.vue so the reused tab bodies work) ──
provide('injectedAgentId', props.agentId)   // plain string — known at mount (keyed by agentId)

const integration = ref<any>(null)
const isLoading = ref(true)
const fetchError = ref<number | null>(null)
const trainKick = ref(0)

async function fetchIntegration(silent = false) {
    if (!silent) isLoading.value = true
    fetchError.value = null
    try {
        const { data, error } = await useMyFetch(`/data_sources/${props.agentId}`, { method: 'GET' })
        if (error?.value) throw error.value
        integration.value = data.value
    } catch (_e) {
        if (!integration.value) fetchError.value = 500
    } finally {
        if (!silent) isLoading.value = false
    }
}

provide('integration', integration)
provide('fetchIntegration', fetchIntegration)
provide('isLoading', isLoading)
provide('fetchError', fetchError)
provide('trainKick', trainKick)

const tableCount = computed(() =>
    (integration.value?.connections || []).reduce((sum: number, c: any) => sum + (c.table_count || 0), 0)
)

// ── rail tabs (mirror layouts/data.vue grouping) ──────────────────────────────
const canViewMonitoring = computed(() => useCan('full_admin_access'))
const canManageEvals = computed(() => useCan('manage_evals'))

const TABS: Record<string, any> = {
    '': { component: AgentOverview },
    tables: { component: AgentTables },
    model: { component: AgentModel },
    queries: { component: AgentQueries },
    context: { component: AgentContext },
    tools: { component: AgentTools },
    memory: { component: AgentMemory },
    activity: { component: AgentActivity },
    monitoring: { component: AgentMonitoring },
    evals: { component: AgentEvals },
    settings: { component: AgentSettings },
}

const GROUPS = [
    {
        label: 'Explore',
        items: [
            { name: '', label: 'Overview', icon: 'i-heroicons-squares-2x2' },
            { name: 'tables', label: 'Tables', icon: 'i-heroicons-table-cells' },
            { name: 'model', label: 'Model', icon: 'i-heroicons-cube' },
            { name: 'queries', label: 'Queries', icon: 'i-heroicons-command-line' },
        ],
    },
    {
        label: 'Configure',
        items: [
            { name: 'context', label: 'Instructions', icon: 'i-heroicons-document-text' },
            { name: 'tools', label: 'Tools', icon: 'i-heroicons-wrench-screwdriver' },
            { name: 'memory', label: 'Memory', icon: 'i-heroicons-sparkles' },
            { name: 'settings', label: 'Settings', icon: 'i-heroicons-cog-6-tooth' },
        ],
    },
    {
        label: 'Observe',
        items: [
            { name: 'activity', label: 'Activity', icon: 'i-heroicons-signal' },
            { name: 'monitoring', label: 'Monitoring', icon: 'i-heroicons-chart-bar', gate: canViewMonitoring },
            { name: 'evals', label: 'Evals', icon: 'i-heroicons-check-badge', gate: canManageEvals },
        ],
    },
]

const tabGroups = computed(() =>
    GROUPS.map(g => ({ label: g.label, items: g.items.filter(t => !t.gate || (t.gate as any).value) }))
        .filter(g => g.items.length > 0)
)

const activeTab = computed(() => {
    const t = String(route.query.tab || '')
    return t in TABS ? t : ''
})
const activeComponent = computed(() => (TABS[activeTab.value] || TABS['']).component)
function selectTab(name: string) {
    router.replace({ query: { ...route.query, tab: name || undefined } })
}

// ── header actions ────────────────────────────────────────────────────────────
const startingChat = ref(false)
async function startChat() {
    if (startingChat.value) return
    startingChat.value = true
    try {
        const { data } = await useMyFetch<any>('/reports', {
            method: 'POST',
            body: { title: 'untitled report', files: [], data_sources: [props.agentId] },
        })
        const id = (data.value as any)?.id
        if (id) await router.push(`/reports/${id}`)
    } finally {
        startingChat.value = false
    }
}

// Test connection
const testing = ref(false)
async function testConn() {
    if (testing.value) return
    testing.value = true
    try {
        const { data, error } = await useMyFetch<any>(`/data_sources/${props.agentId}/test_connection`, { method: 'GET' })
        if (error?.value) throw error.value
        const r = data.value as any
        toast?.add?.({
            title: r?.success ? 'Connection OK' : 'Connection failed',
            description: r?.message || '',
            color: r?.success ? 'green' : 'red',
        })
    } catch (e: any) {
        toast?.add?.({ title: 'Connection failed', description: e?.data?.detail || e?.message || '', color: 'red' })
    } finally {
        testing.value = false
    }
}

// Manual Train + Auto-train (share ONE feature gate: hidden when the endpoint 404s)
const trainSupported = ref(true)
const training = ref(false)
const savingAutoTrain = ref(false)
const autoTrain = reactive<{ enabled: boolean; cadence: string; auto_approve: boolean }>({
    enabled: true, cadence: 'on_sync', auto_approve: false,
})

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

async function saveAutoTrain(enabled: boolean) {
    autoTrain.enabled = enabled          // optimistic
    savingAutoTrain.value = true
    try {
        const { error } = await useMyFetch(`/data_sources/${props.agentId}/auto-train`, {
            method: 'PUT', body: { ...autoTrain, enabled },
        })
        if (error?.value) throw error.value
    } catch {
        toast?.add?.({ title: 'Could not update auto-train', color: 'red' })
    } finally {
        savingAutoTrain.value = false
    }
}

async function trainNow() {
    if (training.value) return
    training.value = true
    try {
        const { data, error } = await useMyFetch<any>(`/data_sources/${props.agentId}/train`, {
            method: 'POST', body: { auto_approve: autoTrain.auto_approve },
        })
        if (error?.value) {
            const st = (error.value as any)?.statusCode || (error.value as any)?.status
            if (st === 404) trainSupported.value = false
            throw error.value
        }
        const r = (data.value as any) || {}
        if (r.started === false) {
            toast?.add?.({ title: r.reason === 'busy' ? 'Already training…' : 'Training not started' })
        } else {
            toast?.add?.({ title: 'Training started' })
            trainKick.value++          // nudge the AgentSyncLog terminal on Overview
        }
    } catch (e: any) {
        toast?.add?.({ title: 'Train failed', description: e?.data?.detail || e?.message || '', color: 'red' })
    } finally {
        training.value = false
    }
}

onMounted(() => {
    fetchIntegration()
    loadAutoTrain()
})
</script>

<style scoped>
/* Agent sub-nav — copied from layouts/data.vue (.side / .agenthead / .navgrp / .navitem). */
.cag-side { width: 240px; background: #FBFBFC; border: 1px solid #E7EAEE; border-radius: 16px; padding: 14px 12px; font-family: 'Hanken Grotesk', system-ui, sans-serif; }

.cag-back { display: inline-flex; align-items: center; gap: 6px; color: #78716C; font-size: 13px; margin-bottom: 16px; text-decoration: none; }
.cag-back:hover { color: #1C1917; }

.cag-agenthead { display: flex; align-items: center; gap: 10px; padding: 0 6px 16px; border-bottom: 1px solid #F5F6F8; margin-bottom: 14px; }
.cag-ic { width: 34px; height: 34px; border-radius: 9px; background: #FBEDE4; display: flex; align-items: center; justify-content: center; color: #C2541E; flex: none; }
.cag-nm { font-weight: 600; font-size: 13.5px; line-height: 1.25; color: #1C1917; }
.cag-st { font-size: 11px; color: #15803D; display: flex; align-items: center; gap: 4px; margin-top: 2px; }
.cag-st .d { width: 6px; height: 6px; border-radius: 50%; background: #15803D; }

.cag-navgrp { font-size: 10.5px; font-weight: 600; letter-spacing: .06em; color: #A8A29E; text-transform: uppercase; padding: 14px 8px 6px; }
.cag-navitem { display: flex; align-items: center; gap: 10px; padding: 7px 9px; border-radius: 8px; color: #44403C; font-weight: 500; font-size: 13.5px; cursor: pointer; margin-bottom: 1px; text-decoration: none; background: none; border: none; transition: background .12s, color .12s; }
.cag-navitem:hover { background: #F5F6F8; }
.cag-navitem.on { background: #FBEDE4; color: #C2541E; font-weight: 600; }
.cag-navitem:disabled { opacity: .55; cursor: default; }
.cag-navitem-ic { width: 16px; height: 16px; flex: 0 0 16px; }
.cag-navitem .ct { margin-left: auto; font-size: 11.5px; color: #A8A29E; font-weight: 600; }
.cag-navitem.on .ct { color: #C2541E; }
</style>
