<template>
    <div v-if="!canManage" class="text-sm text-[#6b6b6b] py-8 text-center">
        {{ $t('connectors.askAdmin') }}
    </div>

    <div v-else>
        <!-- Summary + filter/search toolbar -->
        <div class="flex items-center gap-3 flex-wrap mb-5">
            <div class="inline-flex bg-[#F5F6F8] border border-[#E7EAEE] rounded-xl p-[3px] gap-[2px]">
                <button
                    v-for="f in filters"
                    :key="f.k"
                    @click="activeFilter = f.k"
                    class="text-[13px] font-semibold px-3.5 py-1.5 rounded-lg transition-colors flex items-center gap-1.5"
                    :class="activeFilter === f.k ? 'bg-[#C2541E] text-white' : 'text-[#6b6b6b] hover:text-[#1c1e22]'"
                >
                    {{ f.label }}
                    <span
                        class="text-[11px] font-bold rounded-full px-1.5"
                        :class="activeFilter === f.k ? 'bg-white/25 text-white' : 'bg-[#E7EAEE] text-[#9aa0aa]'"
                    >{{ f.count }}</span>
                </button>
            </div>

            <div class="ms-auto flex items-center gap-2">
                <span class="text-xs text-[#9aa0aa]">
                    <b class="text-[#3f9e6a]">{{ enabledCount }}</b> enabled for members
                </span>
                <div class="flex items-center gap-2 bg-white border border-[#E7EAEE] rounded-lg px-3 py-2 min-w-[220px]">
                    <svg class="w-3.5 h-3.5 text-[#9aa0aa]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="11" cy="11" r="7"/><path d="m20 20-3-3"/></svg>
                    <input v-model="q" :placeholder="`Search ${sources.length} connectors…`" class="text-[13px] bg-transparent outline-none w-full text-[#1c1e22]" />
                </div>
            </div>
        </div>

        <div v-if="loading" class="text-xs text-[#9aa0aa] py-10 text-center">Loading connectors…</div>

        <!-- Grouped sections -->
        <template v-else>
            <section v-for="sec in visibleSections" :key="sec.group" class="mb-7">
                <div class="flex items-center gap-2.5 mb-1">
                    <span class="w-2 h-2 rounded-sm shrink-0" :style="{ background: sec.model === 'self' ? '#2F6DB0' : '#8A5CD0' }"></span>
                    <h2 class="text-[15px] font-semibold text-[#1c1e22]">{{ sec.group }}</h2>
                    <span class="text-[11px] text-[#9aa0aa] font-semibold bg-[#F0F1F3] rounded-full px-2 py-0.5">{{ sec.items.length }}</span>
                </div>
                <p class="text-xs text-[#6b6b6b] mb-3 max-w-3xl" v-html="sec.desc"></p>

                <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-2.5">
                    <div
                        v-for="ds in sec.items"
                        :key="ds.type"
                        class="rounded-xl border bg-white p-3.5 flex flex-col gap-2.5 transition-colors"
                        :class="testState[ds.type]?.ok === false
                            ? 'border-[#e0b3ab]'
                            : isEnabled(ds.type) ? 'border-[#bcdcc9]' : 'border-[#E7EAEE] hover:border-[#EBCBB6]'"
                    >
                        <!-- header -->
                        <div class="flex items-start gap-2.5">
                            <span class="w-9 h-9 rounded-lg bg-white border border-[#E7EAEE] flex items-center justify-center overflow-hidden shrink-0" :class="isEnabled(ds.type) ? '' : 'opacity-70'">
                                <DataSourceIcon :type="ds.type" class="w-5 h-5" />
                            </span>
                            <div class="min-w-0 flex-1">
                                <div class="text-[13.5px] font-semibold text-[#1c1e22] leading-tight truncate">{{ ds.title }}</div>
                                <div class="text-[11px] text-[#9aa0aa] font-mono">{{ ds.type }}</div>
                            </div>
                            <!-- status badge -->
                            <span
                                class="text-[10px] font-bold uppercase tracking-wide px-2 py-0.5 rounded whitespace-nowrap"
                                :class="statusBadge(ds).cls"
                            >{{ statusBadge(ds).text }}</span>
                        </div>

                        <p class="text-[12px] text-[#6b6b6b] leading-snug min-h-[32px]">{{ ds.description || modelHint(ds) }}</p>

                        <!-- inline test result -->
                        <div v-if="testState[ds.type]" class="text-[11px] font-medium flex items-center gap-1.5"
                            :class="testState[ds.type].ok ? 'text-[#3f9e6a]' : 'text-[#B4432B]'">
                            <span>{{ testState[ds.type].ok ? '✓' : '✕' }}</span>
                            <span>{{ testState[ds.type].reason }}</span>
                        </div>

                        <!-- action row -->
                        <div class="flex items-center gap-2 border-t border-[#EFEAE0] pt-2.5 mt-0.5">
                            <button
                                @click="cardTest(ds)"
                                :disabled="!canTest(ds) || testing === ds.type"
                                class="text-[12px] font-semibold px-2.5 py-1.5 rounded-lg border border-[#E7EAEE] bg-[#FBFAF6] text-[#1c1e22] hover:border-[#EBCBB6] disabled:opacity-45 disabled:cursor-not-allowed flex items-center gap-1.5"
                                :title="canTest(ds) ? 'Test the configured connection' : 'Configure this connector first'"
                            >
                                <span v-if="testing === ds.type">⟳</span>
                                <svg v-else class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M13 2 4 14h7l-1 8 9-12h-7z"/></svg>
                                Test
                            </button>
                            <button
                                v-if="isConfigurable(ds)"
                                @click="openDrawer(ds)"
                                class="text-[12px] font-semibold px-2.5 py-1.5 rounded-lg border border-[#E7EAEE] bg-[#FBFAF6] text-[#1c1e22] hover:border-[#EBCBB6] flex items-center gap-1.5"
                            >
                                <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 7h16M4 12h16M4 17h10"/></svg>
                                {{ templateFor(ds) ? 'Edit' : 'Configure' }}
                            </button>

                            <!-- enable/disable toggle → members can use it -->
                            <div class="ms-auto flex items-center gap-2">
                                <span class="text-[11px] font-semibold" :class="isEnabled(ds.type) ? 'text-[#3f9e6a]' : 'text-[#9aa0aa]'">
                                    {{ isEnabled(ds.type) ? 'Enabled' : 'Disabled' }}
                                </span>
                                <UToggle
                                    :model-value="isEnabled(ds.type)"
                                    @update:model-value="setEnabled(ds.type, $event)"
                                    :aria-label="`Enable ${ds.title} for members`"
                                />
                            </div>
                        </div>
                    </div>
                </div>
            </section>

            <div v-if="!visibleSections.length" class="text-sm text-[#9aa0aa] py-10 text-center">
                No connectors match "{{ q }}".
            </div>
        </template>

        <!-- Derivation note -->
        <div class="text-[11.5px] text-[#9aa0aa] bg-[#FBFBFC] border border-[#E7EAEE] rounded-lg p-3 leading-relaxed mt-4">
            <b class="text-[#6b6b6b]">Groups are derived from the connector registry — no extra config.</b>
            <b class="text-[#6b6b6b]">Self-serve</b> = <code>ui_form=data_source</code>, <code>catalog_ownership=shared</code> (a member enters their own host + credentials, or uploads a file — MySQL).
            <b class="text-[#6b6b6b]">Admin sign-in</b> = <code>ui_form=integration</code> or <code>catalog_ownership=per_user</code> (you register the identity app once, members sign in, the secret never reaches them — Fabric).
            Enabling a connector adds it to the org's member whitelist (<code>connectors_enabled</code>).
        </div>

        <!-- CONFIGURE DRAWER (right slide-in, not a centered popup) -->
        <Teleport to="body">
            <div v-if="drawer.open" class="fixed inset-0 z-[60]">
                <div class="absolute inset-0 bg-[#1c181280] backdrop-blur-[1px]" @click="closeDrawer"></div>
                <aside class="absolute top-0 right-0 h-full w-full max-w-[780px] bg-[#FCFBF8] border-l border-[#E7EAEE] shadow-2xl flex flex-col">
                    <!-- header -->
                    <div class="flex items-start gap-3 p-5 border-b border-[#EFEAE0]">
                        <span class="w-9 h-9 rounded-lg bg-white border border-[#E7EAEE] flex items-center justify-center overflow-hidden shrink-0">
                            <DataSourceIcon :type="drawer.ds.type" class="w-5 h-5" />
                        </span>
                        <div class="min-w-0">
                            <h3 class="text-[17px] text-[#1c1e22] leading-tight" style="font-family:'Spectral',serif">{{ drawer.ds.title }}</h3>
                            <div class="text-[11px] text-[#9aa0aa] font-mono">{{ drawer.ds.type }} · {{ modelOf(drawer.ds) === 'self' ? 'self-serve' : 'admin sign-in' }}</div>
                        </div>
                        <button @click="closeDrawer" class="ms-auto w-7 h-7 rounded-lg bg-[#F0EBE1] text-[#6b6b6b] flex items-center justify-center hover:bg-[#E7EAEE]">✕</button>
                    </div>

                    <div class="flex-1 overflow-y-auto p-5 space-y-4">
                        <!-- enable banner -->
                        <div class="flex items-center gap-3 border border-[#E7EAEE] rounded-xl p-3 bg-white">
                            <div class="flex-1">
                                <div class="text-[13px] font-semibold text-[#1c1e22]">{{ isEnabled(drawer.ds.type) ? 'Enabled for members' : 'Disabled' }}</div>
                                <div class="text-[11px] text-[#9aa0aa]">{{ isEnabled(drawer.ds.type) ? 'Members can pin this in their Studios.' : 'Hidden from members until enabled.' }}</div>
                            </div>
                            <UToggle :model-value="isEnabled(drawer.ds.type)" @update:model-value="setEnabled(drawer.ds.type, $event)" aria-label="Enable for members" />
                        </div>

                        <!-- ADMIN identity: real tenant/endpoint template config -->
                        <template v-if="isTemplateType(drawer.ds)">
                            <p class="text-[11.5px] text-[#6b6b6b] bg-white border border-[#E7EAEE] rounded-lg p-3 leading-relaxed">
                                Register the identity app <b>once</b>. Members then sign in with their own Microsoft account from the Data Agents page — no shared password, and the secret never reaches them.
                            </p>
                            <div v-if="drawer.fields.includes('server_hostname')">
                                <label class="block text-[12px] font-semibold text-[#1c1e22] mb-1">SQL endpoint</label>
                                <input v-model="cfg.server_hostname" @input="drawer.test = null" placeholder="xxxxx.datawarehouse.fabric.microsoft.com"
                                    class="w-full border border-[#E7EAEE] rounded-lg px-3 py-2 text-sm bg-white focus:outline-none focus:border-[#C2541E]" />
                            </div>
                            <div>
                                <label class="block text-[12px] font-semibold text-[#1c1e22] mb-1">Tenant ID</label>
                                <input v-model="cfg.tenant_id" @input="drawer.test = null" placeholder="00000000-0000-0000-0000-000000000000"
                                    class="w-full border border-[#E7EAEE] rounded-lg px-3 py-2 text-sm bg-white focus:outline-none focus:border-[#C2541E]" />
                            </div>
                            <div v-if="drawer.test" class="text-xs rounded-lg p-2.5" :class="drawer.test.ok ? 'text-[#3f9e6a] bg-[#eef6f0]' : 'text-[#B4432B] bg-[#F7E7E2]'">
                                {{ drawer.test.ok ? '✓' : '✕' }} {{ drawer.test.reason }}
                            </div>
                        </template>

                        <!-- SELF-SERVE / other: full inline connection form — enter host +
                             credentials, Test, and Save a shared org connection right here.
                             ConnectForm handles fields/test/create itself (create_connection_only
                             → POST /connections, scope shared, visibility org). -->
                        <template v-else>
                            <p class="text-[11.5px] text-[#6b6b6b] bg-white border border-[#E7EAEE] rounded-lg p-3 leading-relaxed">
                                Configure a connection all members share, or leave it and just <b>enable</b> above so members add their own. Enter the details below, test, and save.
                            </p>
                            <ConnectForm
                                :key="drawer.ds.type"
                                mode="create_connection_only"
                                :initial-type="drawer.ds.type"
                                scope="shared"
                                visibility="org"
                                :force-show-system-credentials="true"
                                :hide-header="true"
                                :show-l-l-m-toggle="false"
                                @success="onConnectionCreated"
                            />
                        </template>

                        <div v-if="drawer.error" class="text-xs text-[#B4432B] bg-[#F7E7E2] rounded-lg p-2.5">{{ drawer.error }}</div>

                        <!-- Admin drawer = identity-level only (Enable · Edit config · Test).
                             Sync/Reconnect/Disconnect are per-user instance actions and live
                             on the plugin page — a Disconnect here would delete the org
                             TEMPLATE and break sign-in for every member. -->
                    </div>

                    <!-- footer -->
                    <div class="p-4 border-t border-[#EFEAE0] bg-[#FBFAF6] flex gap-2">
                        <button v-if="isTemplateType(drawer.ds)" @click="drawerTest" :disabled="drawer.testing || drawer.saving"
                            class="flex-1 text-[13px] font-semibold px-3 py-2.5 rounded-lg bg-white border border-[#E7EAEE] disabled:opacity-50 flex items-center justify-center gap-1.5">
                            <span v-if="drawer.testing">⟳ Testing…</span><span v-else>Test</span>
                        </button>
                        <button v-if="isTemplateType(drawer.ds)" @click="drawerSave" :disabled="drawer.saving"
                            class="flex-[1.5] text-[13px] font-semibold px-3 py-2.5 rounded-lg bg-[#C2541E] text-white hover:bg-[#A8330F] disabled:opacity-50 flex items-center justify-center gap-1.5">
                            <span v-if="drawer.saving">⟳</span>
                            {{ templateFor(drawer.ds) ? 'Save changes' : 'Save & enable for members' }}
                        </button>
                        <!-- Self-serve uses the embedded form's own Save; footer is just a subtle close. -->
                        <template v-else>
                            <span class="text-[11.5px] text-[#9aa0aa] self-center">Enter details above, test, then Save.</span>
                            <button @click="closeDrawer" class="ms-auto text-[13px] font-semibold px-4 py-2.5 rounded-lg bg-white border border-[#E7EAEE] text-[#1c1e22] hover:bg-[#F0EBE1]">Close</button>
                        </template>
                    </div>
                </aside>
            </div>
        </Teleport>
    </div>
</template>

<script lang="ts" setup>
import DataSourceIcon from '~/components/DataSourceIcon.vue'
import ConnectForm from '~/components/datasources/ConnectForm.vue'
import { useCan } from '~/composables/usePermissions'
import { DEFAULT_WHITELIST } from '~/composables/useDataAgent'

definePageMeta({ auth: true, layout: 'settings', permissions: ['manage_connections'] })

const toast = useToast()
const canManage = computed(() => useCan('manage_connections'))

// ---- data ------------------------------------------------------------------
type DS = { type: string; title: string; description?: string; ui_form?: string; catalog_ownership?: string; data_shape?: string; is_connection?: boolean; requires_license?: string | null }
const sources = ref<DS[]>([])
const templates = ref<any[]>([])
const enabledKeys = ref<string[] | null>(null)   // null → default whitelist
const hiddenKeys = ref<string[]>([])
const loading = ref(true)

// Microsoft identity connectors the admin configures ONCE (tenant / SQL endpoint),
// mirroring settings/connectors.vue. `key` = the /connectors/{key}/test-template id;
// `templateType` = the published DataSource type used to detect "configured".
const MS_CONFIG: Record<string, { key: string; fields: string[]; templateType: string }> = {
    ms_fabric:    { key: 'fabric',     fields: ['server_hostname', 'tenant_id'], templateType: 'ms_fabric' },
    powerbi:      { key: 'powerbi',    fields: ['tenant_id'],                    templateType: 'powerbi_user' },
    powerbi_user: { key: 'powerbi',    fields: ['tenant_id'],                    templateType: 'powerbi_user' },
    sharepoint:   { key: 'sharepoint', fields: ['tenant_id'],                    templateType: 'sharepoint' },
    onedrive:     { key: 'onedrive',   fields: ['tenant_id'],                    templateType: 'onedrive' },
}
const isTemplateType = (ds: DS) => !!MS_CONFIG[ds.type]
function templateFor(ds: DS) {
    const cfg = MS_CONFIG[ds.type]
    if (!cfg) return null
    return templates.value.find(tp => tp.type === cfg.templateType) || null
}

async function loadAll() {
    loading.value = true
    try {
        const [a, t, s] = await Promise.all([
            useMyFetch('/available_data_sources', { method: 'GET' }),
            useMyFetch('/connectors/available', { method: 'GET' }),
            useMyFetch('/organization/settings', { method: 'GET' }),
        ])
        sources.value = ((a.data.value as DS[]) || []).filter(d => d.is_connection !== false)
        templates.value = (t.data.value as any[]) || []
        const cfg = (s.data.value as any)?.config || {}
        enabledKeys.value = Array.isArray(cfg.connectors_enabled) ? cfg.connectors_enabled : null
        hiddenKeys.value = Array.isArray(cfg.connectors_hidden) ? cfg.connectors_hidden : []
    } catch {
        sources.value = []
    } finally {
        loading.value = false
    }
}

// ---- config-model derivation (no new schema) -------------------------------
// Microsoft / Google identity connectors the admin governs once (register the
// app/tenant → members sign in). The registry's `ui_form` is `data_source` for
// most of these (Fabric/Power BI/SharePoint), so ui_form alone misclassifies
// them as self-serve — pin them here explicitly to match how they actually
// connect (admin sign-in, not bring-your-own-creds).
const ADMIN_SIGNIN = new Set(['ms_fabric', 'ms_fabric_user', 'powerbi', 'powerbi_user', 'sharepoint', 'onedrive', 'google_drive'])
function modelOf(ds: DS): 'self' | 'admin' | 'tool' {
    if (ds.ui_form === 'mcp' || ds.ui_form === 'custom_api') return 'tool'
    if (ds.ui_form === 'integration' || ds.catalog_ownership === 'per_user' || ADMIN_SIGNIN.has(ds.type)) return 'admin'
    return 'self'
}
// Upload / local file connectors — no credentials, no host. `data_shape` describes
// OUTPUT (tables) so it can't detect these; match by type.
const FILE_TYPES = new Set(['spreadsheet', 'sqlite', 'duckdb', 'qvd', 'spark_connect'])
function sectionOf(ds: DS): { model: 'self' | 'admin'; group: string } {
    const m = modelOf(ds)
    if (m === 'tool') return { model: 'admin', group: 'Tool providers' }
    if (m === 'admin') return { model: 'admin', group: 'Admin sign-in · governed identity' }
    if (FILE_TYPES.has(ds.type) || ds.data_shape === 'files') return { model: 'self', group: 'Self-serve · files & uploads' }
    return { model: 'self', group: 'Self-serve · databases & apps' }
}
function modelHint(ds: DS): string {
    const m = modelOf(ds)
    if (m === 'admin') return 'You register the identity app once; members sign in with their own account.'
    if (ds.data_shape === 'files') return 'Members upload a file — no credentials, no setup.'
    return 'Members connect with their own host and credentials — a private 1:1 connection.'
}
const GROUP_ORDER = [
    'Self-serve · files & uploads',
    'Self-serve · databases & apps',
    'Admin sign-in · governed identity',
    'Tool providers',
]
const GROUP_DESC: Record<string, string> = {
    'Self-serve · files & uploads': 'Uploaded or local — <b>no credentials</b>. Live the moment a member drops a file.',
    'Self-serve · databases & apps': 'Member enters their <b>own host + login</b> (or API key). One connection, one owner. MySQL lives here.',
    'Admin sign-in · governed identity': 'You register <b>one identity app / service principal</b> → members sign in. The secret stays with you. Fabric lives here.',
    'Tool providers': 'Register a server or endpoint for the whole organization.',
}

// ---- enable/disable (real: connectors_enabled whitelist) -------------------
function effectiveEnabled(): string[] {
    return enabledKeys.value === null ? [...DEFAULT_WHITELIST] : enabledKeys.value
}
const isEnabled = (type: string) => effectiveEnabled().includes(type)
const enabledCount = computed(() => sources.value.filter(d => isEnabled(d.type)).length)

async function setEnabled(type: string, on: boolean) {
    const prev = enabledKeys.value === null ? null : [...enabledKeys.value]
    const base = effectiveEnabled()
    const next = on ? [...new Set([...base, type])] : base.filter(k => k !== type)
    enabledKeys.value = next // optimistic
    try {
        const { error } = await useMyFetch('/organization/settings', {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ config: { connectors_enabled: next } }),
        })
        if (error.value) throw error.value
        toast.add({ title: on ? 'Enabled for members' : 'Disabled', color: on ? 'green' : 'orange', icon: 'i-heroicons-check-circle' })
    } catch (e: any) {
        enabledKeys.value = prev // revert
        toast.add({ title: e?.data?.detail || e?.message || 'Update failed', color: 'red', icon: 'i-heroicons-exclamation-triangle' })
    }
}

// ---- status badge ----------------------------------------------------------
function statusBadge(ds: DS): { text: string; cls: string } {
    if (isEnabled(ds.type)) return { text: 'Enabled', cls: 'text-[#3f9e6a] bg-[#eef6f0]' }
    if (isTemplateType(ds) && templateFor(ds)) return { text: 'Configured', cls: 'text-[#8a5cd0] bg-[#F1EBFA]' }
    if (ds.requires_license) return { text: 'Licensed', cls: 'text-[#B4772E] bg-[#F7EEDF]' }
    return { text: 'Off', cls: 'text-[#8a857c] bg-[#EEF0F3]' }
}

// A card is "configurable" via the drawer if it's an MS identity template
// (real tenant/endpoint form) OR any connector (the honest enable + shared-conn panel).
const isConfigurable = (_ds: DS) => true
// Test is only real when there is a saved template config to validate.
const canTest = (ds: DS) => isTemplateType(ds) && !!templateFor(ds)

// ---- card-level test (MS template: validate stored tenant/endpoint) --------
const testing = ref<string | null>(null)
const testState = reactive<Record<string, { ok: boolean; reason: string }>>({})
async function cardTest(ds: DS) {
    const cfg = MS_CONFIG[ds.type]; const tpl = templateFor(ds)
    if (!cfg || !tpl) return
    testing.value = ds.type
    try {
        const { data, error } = await useMyFetch(`/connectors/${cfg.key}/test-template`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ tenant_id: tpl.config?.tenant_id || null, server_hostname: tpl.config?.server_hostname || null }),
        })
        if (error.value) throw error.value
        const r = (data.value as any) || {}
        testState[ds.type] = { ok: !!r.ok, reason: r.reason || (r.ok ? 'Connection looks good.' : 'Test failed.') }
    } catch {
        testState[ds.type] = { ok: false, reason: 'Could not reach the test endpoint.' }
    } finally {
        testing.value = null
    }
}

// ---- configure drawer ------------------------------------------------------
const drawer = reactive<{ open: boolean; ds: DS; fields: string[]; test: { ok: boolean; reason: string } | null; testing: boolean; saving: boolean; error: string }>({
    open: false, ds: { type: '', title: '' }, fields: [], test: null, testing: false, saving: false, error: '',
})
const cfg = reactive<{ server_hostname: string; tenant_id: string }>({ server_hostname: '', tenant_id: '' })

function openDrawer(ds: DS) {
    drawer.ds = ds
    drawer.fields = MS_CONFIG[ds.type]?.fields || []
    drawer.test = null; drawer.testing = false; drawer.saving = false; drawer.error = ''
    const tpl = templateFor(ds)
    cfg.server_hostname = tpl?.config?.server_hostname || ''
    cfg.tenant_id = tpl?.config?.tenant_id || ''
    drawer.open = true
}
function closeDrawer() { drawer.open = false }
// Strip disconnected the shared template → close the drawer + refresh the catalog.

// Self-serve: ConnectForm created a shared org connection → enable + refresh.
async function onConnectionCreated() {
    const t = drawer.ds.type
    if (!isEnabled(t)) await setEnabled(t, true)
    toast.add({ title: `${drawer.ds.title} — connection created & enabled for members`, color: 'green', icon: 'i-heroicons-check-circle' })
    drawer.open = false
    await loadAll()
}

async function drawerTest() {
    const key = MS_CONFIG[drawer.ds.type]?.key
    if (!key) return
    drawer.testing = true; drawer.test = null
    try {
        const { data, error } = await useMyFetch(`/connectors/${key}/test-template`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ tenant_id: cfg.tenant_id, server_hostname: cfg.server_hostname || null }),
        })
        if (error.value) throw error.value
        const r = (data.value as any) || {}
        drawer.test = { ok: !!r.ok, reason: r.reason || (r.ok ? 'Connection looks good.' : 'Test failed.') }
    } catch {
        drawer.test = { ok: false, reason: 'Could not reach the test endpoint.' }
    } finally {
        drawer.testing = false
    }
}

async function drawerSave() {
    const conf = MS_CONFIG[drawer.ds.type]
    if (!conf) return
    drawer.saving = true; drawer.error = ''
    try {
        const config: any = {}
        if (conf.fields.includes('server_hostname')) config.server_hostname = cfg.server_hostname.trim()
        config.tenant_id = cfg.tenant_id.trim() || null
        const existing = templateFor(drawer.ds)
        if (existing) {
            const { error } = await useMyFetch(`/data_sources/${existing.id}`, { method: 'PUT', body: { config, auth_policy: 'user_required' } })
            if (error.value) throw error.value
        } else {
            const { error } = await useMyFetch('/data_sources', {
                method: 'POST',
                body: { name: drawer.ds.title, type: conf.templateType, config, auth_policy: 'user_required', allowed_user_auth_modes: ['device_code'], is_user_template: true },
            })
            if (error.value) throw error.value
        }
        // Configuring an identity connector also enables it for members.
        if (!isEnabled(drawer.ds.type)) await setEnabled(drawer.ds.type, true)
        toast.add({ title: 'Configured & enabled', color: 'green', icon: 'i-heroicons-check-circle' })
        await loadAll()
        drawer.open = false
    } catch (e: any) {
        drawer.error = e?.data?.detail || e?.message || 'Save failed'
    } finally {
        drawer.saving = false
    }
}

// ---- filter / search / grouping --------------------------------------------
const activeFilter = ref<'all' | 'self' | 'admin' | 'enabled'>('all')
const q = ref('')

const filters = computed(() => [
    { k: 'all', label: 'All', count: sources.value.length },
    { k: 'self', label: 'Self-serve', count: sources.value.filter(d => sectionOf(d).model === 'self').length },
    { k: 'admin', label: 'Admin sign-in', count: sources.value.filter(d => sectionOf(d).model === 'admin').length },
    { k: 'enabled', label: 'Enabled', count: enabledCount.value },
])

const visibleSections = computed(() => {
    const term = q.value.trim().toLowerCase()
    const groups: Record<string, { model: 'self' | 'admin'; group: string; desc: string; items: DS[] }> = {}
    for (const ds of sources.value) {
        const sec = sectionOf(ds)
        if (activeFilter.value === 'self' && sec.model !== 'self') continue
        if (activeFilter.value === 'admin' && sec.model !== 'admin') continue
        if (activeFilter.value === 'enabled' && !isEnabled(ds.type)) continue
        if (term && !(`${ds.title} ${ds.type} ${sec.group}`.toLowerCase().includes(term))) continue
        if (!groups[sec.group]) groups[sec.group] = { model: sec.model, group: sec.group, desc: GROUP_DESC[sec.group] || '', items: [] }
        groups[sec.group].items.push(ds)
    }
    return GROUP_ORDER.filter(g => groups[g]).map(g => {
        groups[g].items.sort((a, b) => a.title.localeCompare(b.title))
        return groups[g]
    })
})

onMounted(loadAll)
</script>
