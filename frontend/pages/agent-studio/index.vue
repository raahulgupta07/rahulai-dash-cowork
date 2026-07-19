<template>
    <div class="agent-studio-root flex justify-center text-sm min-h-full bg-[#FBFBFC] text-[#1A1611]">
        <div class="max-w-[1120px] mx-auto px-6 md:px-8 py-6">
            <!-- Header -->
            <div class="mb-[26px]">
                <h1 class="agent-studio-h1">Agent Studio</h1>
                <p class="mt-3 text-[16px] leading-relaxed text-[#6E6356] max-w-[640px]">
                    One home for your agents — the analyst studios you build and train, and the
                    connector-backed data agents your team signs into.
                </p>
                <!-- Search -->
                <div class="relative mt-4 mb-4"><UIcon name="i-heroicons-magnifying-glass" class="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-[#9aa0aa]" /><input v-model="agentSearch" type="text" placeholder="Search agents…" class="w-full pl-10 pr-3 py-2.5 text-[13px] rounded-xl border border-[#E7EAEE] bg-white text-[#1c1e22] placeholder:text-[#9aa0aa] focus:outline-none focus:border-[#C2541E] transition-colors" /></div>
            </div>

            <!-- Pill tab bar (shared gallery grammar) -->
            <div class="flex items-center gap-2 flex-wrap mb-5">
                <button
                    @click="activeTab = 'studios'"
                    class="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full text-[13px] font-medium border transition-colors"
                    :class="activeTab === 'studios'
                        ? 'bg-[#C2541E] text-white border-[#C2541E]'
                        : 'bg-white text-[#565b64] border-[#E7EAEE] hover:bg-[#F5F6F8]'"
                >
                    <UIcon name="i-heroicons-rectangle-group" class="w-4 h-4" />Studio Agents
                    <span :class="activeTab === 'studios' ? 'text-white/80' : 'text-[#9aa0aa]'">{{ studioCount }}</span>
                </button>
                <button
                    @click="activeTab = 'data'"
                    class="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full text-[13px] font-medium border transition-colors"
                    :class="activeTab === 'data'
                        ? 'bg-[#C2541E] text-white border-[#C2541E]'
                        : 'bg-white text-[#565b64] border-[#E7EAEE] hover:bg-[#F5F6F8]'"
                >
                    <UIcon name="i-heroicons-circle-stack" class="w-4 h-4" />Data Agents
                    <span :class="activeTab === 'data' ? 'text-white/80' : 'text-[#9aa0aa]'">{{ dataCount }}</span>
                </button>
            </div>

            <!-- ============ STUDIO AGENTS ============ -->
            <section v-show="activeTab === 'studios'">
                <div v-if="studiosLoading" class="flex flex-col items-center justify-center py-20">
                    <Spinner class="h-4 w-4 text-[#9aa0aa]" />
                    <p class="text-sm text-[#6b6b6b] mt-2">Loading studios…</p>
                </div>

                <div v-else-if="studiosError" class="bg-red-50 border border-red-200 rounded-lg p-4 text-sm text-red-700">
                    Couldn't load studio agents.
                    <UButton color="red" variant="ghost" size="xs" class="ms-2 cursor-pointer" @click="fetchStudios">Retry</UButton>
                </div>

                <template v-else>
                    <!-- Empty -->
                    <div v-if="studios.length === 0" class="flex flex-col items-center justify-center py-24 text-center">
                        <UIcon name="i-heroicons-film" class="w-10 h-10 text-[#9aa0aa] mb-3" />
                        <p class="text-[15px] text-[#1c1e22] font-medium">No studio agents yet</p>
                        <p class="text-[13px] text-[#9aa0aa] mt-1 max-w-sm">
                            Build a studio agent to train on your data.
                            <NuxtLink to="/studios" class="text-[#C2541E] font-medium hover:underline">Go to Agent Studios →</NuxtLink>
                        </p>
                    </div>

                    <!-- Grid -->
                    <div v-else class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                        <button
                            v-for="s in filteredStudios"
                            :key="s.id"
                            @click="gotoStudio(s.id)"
                            class="group flex flex-col gap-2.5 rounded-2xl border border-[#E7EAEE] bg-[#FBFBFC] p-3.5 hover:bg-[#F5F6F8] hover:border-[#9aa0aa] transition-colors text-start"
                        >
                            <!-- icon tile -->
                            <div class="w-10 h-10 rounded-xl bg-[#F5F6F8] border border-[#E7EAEE] flex items-center justify-center text-[#C2541E]">
                                <UIcon name="i-heroicons-rectangle-group" class="w-5 h-5" />
                            </div>
                            <!-- title row -->
                            <div class="flex items-center gap-2 flex-wrap">
                                <span class="text-[14px] font-bold text-[#1c1e22] truncate" :title="s.name || 'Untitled'">{{ s.name || 'Untitled studio' }}</span>
                                <span class="text-[9px] font-bold uppercase tracking-wide px-1.5 py-0.5 rounded bg-[#EEF0F3] text-[#6b7280]">STUDIO</span>
                                <span
                                    role="button"
                                    class="inline-flex items-center gap-1.5 rounded-lg bg-[#C2541E] hover:bg-[#A8330F] px-3 py-1.5 text-[13px] font-medium text-white transition-colors"
                                    @click.stop="gotoStudio(s.id)"
                                >
                                    <UIcon name="i-heroicons-chat-bubble-left-right" class="w-3.5 h-3.5" />Chat
                                </span>
                            </div>
                            <!-- subtitle -->
                            <div class="text-[12px] text-[#6b7280] leading-snug line-clamp-2">{{ studioSubtitle(s) }}</div>
                            <!-- footer meta -->
                            <div class="text-[11px] text-[#9aa0aa] mt-auto">{{ studioMeta(s) }}</div>
                        </button>
                    </div>
                </template>
            </section>

            <!-- ============ DATA AGENTS ============ -->
            <section v-show="activeTab === 'data'">
                <div v-if="dataLoading" class="flex flex-col items-center justify-center py-20">
                    <Spinner class="h-4 w-4 text-[#9aa0aa]" />
                    <p class="text-sm text-[#6b6b6b] mt-2">Loading data agents…</p>
                </div>

                <template v-else>
                    <!-- Grid -->
                    <div v-if="dataAgents.length > 0" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                        <button
                            v-for="ds in filteredDataAgents"
                            :key="ds.id"
                            @click="userHasAccess(ds) ? openAgent(ds) : openCredentialsModal(ds)"
                            class="group flex flex-col gap-2.5 rounded-2xl border border-[#E7EAEE] bg-[#FBFBFC] p-3.5 hover:bg-[#F5F6F8] hover:border-[#9aa0aa] transition-colors text-start"
                        >
                            <!-- icon tile -->
                            <div class="w-10 h-10 rounded-xl bg-[#F5F6F8] border border-[#E7EAEE] flex items-center justify-center text-[#C2541E]">
                                <UIcon name="i-heroicons-circle-stack" class="w-5 h-5" />
                            </div>
                            <!-- title row -->
                            <div class="flex items-center gap-2 flex-wrap">
                                <span class="text-[14px] font-bold text-[#1c1e22] truncate" :title="ds.name || 'Untitled'">{{ ds.name || 'Untitled data agent' }}</span>
                                <span class="text-[9px] font-bold uppercase tracking-wide px-1.5 py-0.5 rounded bg-[#EEF0F3] text-[#6b7280]">DATA</span>
                                <span v-if="!userHasAccess(ds)" class="text-[9px] font-bold uppercase tracking-wide px-1.5 py-0.5 rounded bg-[#FBEFE4] text-[#A8330F]">SIGN IN</span>
                            </div>
                            <!-- subtitle -->
                            <div class="text-[12px] text-[#6b7280] leading-snug line-clamp-2">{{ dataSubtitle(ds) }}</div>
                            <!-- footer meta -->
                            <div class="text-[11px] text-[#9aa0aa] mt-auto">{{ getTableCount(ds) }} tables</div>
                        </button>
                    </div>

                    <!-- Empty -->
                    <div v-else class="flex flex-col items-center justify-center py-24 text-center">
                        <UIcon name="i-heroicons-circle-stack" class="w-10 h-10 text-[#9aa0aa] mb-3" />
                        <p class="text-[15px] text-[#1c1e22] font-medium">No data agents yet</p>
                        <p class="text-[13px] text-[#9aa0aa] mt-1 max-w-sm">
                            Data agents are created when you sign into a connector.
                            <NuxtLink to="/agents" class="text-[#C2541E] font-medium hover:underline">Manage connectors →</NuxtLink>
                        </p>
                    </div>
                </template>
            </section>

            <!-- Per-user credentials modal (Data Agents connect flow) -->
            <UserDataSourceCredentialsModal v-model="showCredsModal" :data-source="selectedDs" @saved="fetchDataAgents" />
        </div>
    </div>
</template>

<script setup lang="ts">
import UserDataSourceCredentialsModal from '~/components/UserDataSourceCredentialsModal.vue'
import Spinner from '~/components/Spinner.vue'

definePageMeta({ auth: true, layout: 'default' })

// Warm design fonts (Spectral serif headings + Hanken Grotesk body), matching siblings.
useHead({
    link: [
        { rel: 'preconnect', href: 'https://fonts.googleapis.com' },
        { rel: 'preconnect', href: 'https://fonts.gstatic.com', crossorigin: '' },
        { rel: 'stylesheet', href: 'https://fonts.googleapis.com/css2?family=Spectral:ital,wght@0,400;0,500;0,600;1,400;1,500&family=Hanken+Grotesk:wght@400;500;600;700&display=swap' },
    ],
})

const router = useRouter()
const route = useRoute()
const { data: currentUser } = useAuth()

// ?tab=data deep-links the Data Agents tab.
const activeTab = ref<'studios' | 'data'>(route.query.tab === 'data' ? 'data' : 'studios')

// Free-text search over the currently-visible tab's agent list (name + subtitle).
const agentSearch = ref('')

// ---------------- Studio Agents (mirrors pages/studios/index.vue) ----------------
interface Studio {
    id: string
    name: string
    owner_user_id: string
    source_count?: number
    sources_preview?: { name: string; type?: string | null }[]
    [k: string]: any
}

const studios = ref<Studio[]>([])
const studiosLoading = ref(true)
const studiosError = ref(false)

const studioCount = computed(() => studios.value.length)

// Search-filtered studios (name + subtitle). Counts on the pills stay unfiltered.
const filteredStudios = computed(() => {
    const q = agentSearch.value.trim().toLowerCase()
    if (!q) return studios.value
    return studios.value.filter((s) =>
        `${s.name || ''} ${studioSubtitle(s)}`.toLowerCase().includes(q)
    )
})

const fetchStudios = async () => {
    studiosLoading.value = true
    studiosError.value = false
    try {
        const { data, error } = await useMyFetch<Studio[]>('/studios', { method: 'GET' })
        if (error?.value) throw error.value
        studios.value = data.value || []
    } catch (e) {
        console.error('Failed to fetch studios:', e)
        studiosError.value = true
    } finally {
        studiosLoading.value = false
    }
}

const gotoStudio = (id: string) => router.push(`/studios/${id}`)

// ---- Compact-card display helpers (fields already present on /studios) ----
function timeAgo(iso?: string): string {
    if (!iso) return ''
    const then = new Date(iso).getTime()
    if (isNaN(then)) return ''
    const s = Math.floor((Date.now() - then) / 1000)
    if (s < 60) return 'just now'
    const m = Math.floor(s / 60)
    if (m < 60) return `${m}m ago`
    const h = Math.floor(m / 60)
    if (h < 24) return `${h}h ago`
    const d = Math.floor(h / 24)
    if (d < 7) return `${d}d ago`
    return `${Math.floor(d / 7)}w ago`
}

// One-line subtitle: bound source name (fallback to persona / a generic label).
function studioSubtitle(s: Studio): string {
    const src = s.sources_preview?.[0]?.name
    if (src) return src
    if (s.persona) return String(s.persona)
    const n = s.source_count ?? s.sources_preview?.length ?? 0
    return n ? `${n} ${n === 1 ? 'source' : 'sources'}` : 'No source yet'
}

// Meta line: `N chats · N source · <ago>`, omitting bits gracefully.
function studioMeta(s: Studio): string {
    const parts: string[] = []
    const chats = s.chat_count
    if (typeof chats === 'number') parts.push(`${chats} ${chats === 1 ? 'chat' : 'chats'}`)
    const src = s.source_count ?? s.sources_preview?.length
    if (typeof src === 'number') parts.push(`${src} ${src === 1 ? 'source' : 'sources'}`)
    const ago = timeAgo(s.last_active_at)
    if (ago) parts.push(ago)
    return parts.join(' · ')
}

// Data-agent subtitle: connector kind name, else table count.
function dataSubtitle(ds: any): string {
    const m = connectorMeta(ds)
    if (m?.name) return m.name
    const t = getTableCount(ds)
    return t ? `${t} ${t === 1 ? 'table' : 'tables'}` : 'Connector'
}

// ---------------- Data Agents (mirrors pages/agents/index.vue) ----------------
const connected_ds = ref<any[]>([])
const dataLoading = ref(true)

// A connector agent is identified by ds.connector_kind (the 4 Microsoft/cloud
// connectors + per-user clones). File uploads (null) are excluded — same rule
// the /agents page uses.
const CONNECTOR_KINDS = new Set([
    'powerbi_user', 'powerbi',
    'ms_fabric', 'ms_fabric_user',
    'sharepoint', 'onedrive',
])
const dataAgents = computed(() => (connected_ds.value || []).filter((ds: any) => {
    if (ds.is_user_template) return false
    return CONNECTOR_KINDS.has(ds.connector_kind)
}))
const dataCount = computed(() => dataAgents.value.length)

// Search-filtered data agents (name + subtitle). Counts on the pills stay unfiltered.
const filteredDataAgents = computed(() => {
    const q = agentSearch.value.trim().toLowerCase()
    if (!q) return dataAgents.value
    return dataAgents.value.filter((ds: any) =>
        `${ds.name || ''} ${dataSubtitle(ds)}`.toLowerCase().includes(q)
    )
})

const CONNECTOR_META: Record<string, { logo: string; name: string }> = {
    ms_fabric: { logo: '/data_sources_icons/ms_fabric.png', name: 'Microsoft Fabric' },
    ms_fabric_user: { logo: '/data_sources_icons/ms_fabric.png', name: 'Microsoft Fabric' },
    powerbi: { logo: '/data_sources_icons/powerbi.png', name: 'Power BI' },
    powerbi_user: { logo: '/data_sources_icons/powerbi.png', name: 'Power BI' },
    sharepoint: { logo: '/data_sources_icons/sharepoint.png', name: 'SharePoint' },
    onedrive: { logo: '/data_sources_icons/onedrive.png', name: 'OneDrive' },
}
function connectorMeta(ds: any): { logo: string; name: string; subtitle: string } | null {
    if (!ds?.template_source_id) return null
    const type = ds.connections?.[0]?.type || ds.type
    const m = CONNECTOR_META[type]
    if (!m) return null
    const subtitle = (ds.name || '').includes('·') ? String(ds.name).split('·').pop()!.trim() : ''
    return { ...m, subtitle }
}

function getTableCount(ds: any): number {
    const connections = ds.connections || []
    if (connections.length > 0) {
        return connections.reduce((sum: number, conn: any) => sum + (conn.table_count || 0), 0)
    }
    return ds.tables?.length || 0
}

function requiresUserAuth(ds: any): boolean {
    const connections = ds.connections || []
    return ds.auth_policy === 'user_required' ||
        connections.some((conn: any) => conn.auth_policy === 'user_required')
}

// Whether the viewer can already query this agent (own creds or system fallback).
function userHasAccess(ds: any): boolean {
    if (!requiresUserAuth(ds)) return true
    const connections = ds.connections || []
    if (connections.length > 0) {
        return connections.every((conn: any) =>
            conn.auth_policy !== 'user_required' || conn.user_status?.has_user_credentials || conn.user_status?.effective_auth === 'system'
        )
    }
    return ds.user_status?.has_user_credentials === true || ds.user_status?.effective_auth === 'system'
}

const showCredsModal = ref(false)
const selectedDs = ref<any>(null)
const connectingId = ref<string | null>(null)
const signIn = useConnectionSignIn()
const toast = useToast()

function findPendingSignInConnection(ds: any): any | null {
    for (const conn of (ds.connections || [])) {
        if (conn.auth_policy === 'user_required' && !conn.user_status?.has_user_credentials) return conn
    }
    return null
}

async function openCredentialsModal(ds: any) {
    // OAuth-only pending connection → jump straight to the provider, skip the modal.
    const pending = findPendingSignInConnection(ds)
    if (pending) {
        connectingId.value = ds.id
        const result = await signIn.triggerUserSignIn(pending)
        if (result.redirecting) return
        connectingId.value = null
        if (result.error) toast.add({ title: 'Sign-in failed', description: result.error, color: 'red' })
    }
    selectedDs.value = ds
    showCredsModal.value = true
}

function openAgent(ds: any) {
    if (!userHasAccess(ds)) return
    navigateTo(`/agents/${ds.id}`)
}

const fetchDataAgents = async () => {
    dataLoading.value = true
    try {
        const { data } = await useMyFetch('/data_sources', { method: 'GET' })
        connected_ds.value = (data.value as any[]) || []
    } catch (e) {
        console.error('Failed to fetch data agents:', e)
        connected_ds.value = []
    } finally {
        dataLoading.value = false
    }
}

onMounted(() => {
    fetchStudios()
    fetchDataAgents()
})
</script>

<style scoped>
.agent-studio-root { font-family: 'Hanken Grotesk', system-ui, sans-serif; }
.agent-studio-h1 {
    font-family: 'Spectral', ui-serif, Georgia, serif;
    /* normalized to text-2xl font-semibold tracking-tight to match sibling pages */
    font-weight: 600; font-size: 1.5rem; line-height: 2rem; letter-spacing: -.025em;
    margin: 0; color: #1c1e22;
}
</style>
