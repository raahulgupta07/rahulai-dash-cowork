<template>
    <UModal v-model="isOpen" :ui="{ width: 'sm:max-w-3xl' }">
        <div class="p-6">
            <!-- App-skill header (ChatGPT-Work style) -->
            <div class="flex items-start gap-3 mb-4">
                <span class="w-12 h-12 rounded-[13px] grid place-items-center shrink-0"
                    style="background:linear-gradient(135deg,#FBEDE4,#F4E5DA);color:#C2541E">
                    <Icon name="heroicons:sparkles" class="w-6 h-6" />
                </span>
                <div class="min-w-0 flex-1 pt-0.5">
                    <div class="flex items-center gap-2">
                        <h2 class="text-[22px] font-semibold text-[#1c1e22] truncate" style="font-family:'Spectral',ui-serif,Georgia,serif">
                            {{ detail?.name || skill?.name || 'Skill' }}
                        </h2>
                        <span class="text-[#9aa0aa] text-[17px]" style="font-family:'Spectral',ui-serif,Georgia,serif">Skill</span>
                    </div>
                    <p v-if="description" class="text-[13.5px] text-[#6b7280] mt-0.5 line-clamp-2">{{ description }}</p>
                </div>
                <div class="flex items-center gap-2 shrink-0">
                    <span :class="statusPillClass" class="px-2 py-0.5 rounded-full text-[11px] font-bold uppercase tracking-wide">{{ statusLabel }}</span>
                    <button @click="tryNow" :disabled="startingChat"
                        class="inline-flex items-center gap-1.5 rounded-lg bg-[#C2541E] text-white px-3 py-1.5 text-[13px] font-semibold hover:bg-[#A8330F] disabled:opacity-70">
                        <Icon name="heroicons:chat-bubble-left-right" class="w-4 h-4" /> Try now
                    </button>
                    <button @click="close" class="w-8 h-8 grid place-items-center rounded-lg text-gray-400 hover:bg-[#F5F6F8]">
                        <Icon name="heroicons:x-mark" class="w-5 h-5" />
                    </button>
                </div>
            </div>

            <!-- Loading -->
            <div v-if="loading" class="flex items-center justify-center py-12 text-gray-400">
                <Icon name="heroicons:arrow-path" class="w-5 h-5 animate-spin me-2" />
                <span class="text-sm">Loading skill…</span>
            </div>

            <!-- Error -->
            <div v-else-if="error" class="bg-red-50 border border-red-200 rounded-lg p-4 text-sm text-red-700">
                {{ error }}
            </div>

            <!-- Content -->
            <div v-else-if="detail || skill" class="space-y-4">
                <!-- Instructions eyebrow -->
                <div class="text-[13px] font-semibold text-[#1c1e22]">Instructions</div>

                <!-- SKILL.md body -->
                <div class="markdown-wrapper bg-gray-50 rounded-lg p-4 border max-h-[55vh] overflow-y-auto">
                    <MDC v-if="skillMd" :value="skillMd" class="markdown-content" />
                    <div v-else class="text-xs text-gray-400">
                        No SKILL.md body available.
                    </div>
                </div>

                <!-- Information (ChatGPT-Work style) -->
                <div>
                    <h3 class="text-[15px] font-semibold text-[#1c1e22] pb-2 border-b border-[#E7EAEE]"
                        style="font-family:'Spectral',ui-serif,Georgia,serif">Information</h3>
                    <dl class="text-[13px]">
                        <div v-for="row in infoRows" :key="row.k" class="flex py-2 border-b border-[#EEF0F3]">
                            <dt class="w-32 shrink-0 text-[#9aa0aa]">{{ row.k }}</dt>
                            <dd class="text-[#1c1e22] font-medium">{{ row.v }}</dd>
                        </div>
                    </dl>
                </div>

                <!-- ── Optimize (SkillOpt) ─────────────────────────────────── -->
                <div class="rounded-xl border border-[#E7EAEE] bg-[#F5F6F8] p-4">
                    <div class="flex items-start justify-between gap-3">
                        <div class="min-w-0">
                            <div class="flex items-center gap-1.5 text-[13px] font-medium text-[#1c1e22]">
                                <Icon name="heroicons:beaker" class="w-4 h-4 text-[#C2541E] shrink-0" />
                                Optimize (SkillOpt)
                            </div>
                            <p class="mt-1 text-xs text-[#6b6b6b] leading-relaxed">
                                Train the skill's instructions against tasks; keeps the new version only if
                                it beats the current one on held-out tasks. Runs in the background, can take
                                a few minutes.
                            </p>
                        </div>
                        <UButton
                            color="orange"
                            variant="outline"
                            size="sm"
                            icon="i-heroicons-sparkles"
                            :loading="optimizing"
                            :disabled="optimizing"
                            @click="handleOptimize"
                        >
                            {{ optimizing ? 'Optimizing…' : 'Optimize this skill' }}
                        </UButton>
                    </div>

                    <!-- Live phase indicator while running -->
                    <div
                        v-if="optimizing"
                        class="mt-3 flex items-center gap-2 rounded-lg border border-[#E7EAEE] bg-white p-3 text-xs text-[#1c1e22]"
                    >
                        <Icon name="heroicons:arrow-path" class="w-4 h-4 animate-spin text-[#C2541E] shrink-0" />
                        <span class="font-medium capitalize">{{ optPhaseLabel }}</span>
                        <span class="text-[#9aa0aa]">— optimizing in the background…</span>
                    </div>

                    <!-- Flag-off / disabled note -->
                    <div v-if="optNote" class="mt-3 rounded-lg border border-[#E7EAEE] bg-[#FBEFE4] p-3 text-xs text-[#A8330F]">
                        {{ optNote }}
                    </div>

                    <!-- Error (file's red style) -->
                    <div v-if="optError" class="mt-3 bg-red-50 border border-red-200 rounded-lg p-4 text-sm text-red-700">
                        {{ optError }}
                    </div>

                    <!-- Before / After results -->
                    <div
                        v-if="optDone && optScores"
                        class="mt-3 rounded-lg border border-[#E7EAEE] bg-white p-3 text-xs text-[#1c1e22]"
                    >
                        <!-- Gate verdict -->
                        <div
                            v-if="optGate"
                            class="mb-3 inline-flex items-center rounded-full px-2.5 py-1 text-[11px] font-medium border"
                            :class="optGate.accepted ? 'bg-[#eef6f0] text-[#3f9e6a] border-[#d7ebde]' : 'bg-[#FBEFE4] text-[#A8330F] border-[#E7EAEE]'"
                        >
                            <template v-if="optGate.accepted">
                                ✓ Optimized beats current (held-out {{ fmtScore2(optGate.seed_heldout) }} →
                                {{ fmtScore2(optGate.optimized_heldout) }}) — kept
                            </template>
                            <template v-else>
                                Current skill kept — optimization didn't improve held-out
                            </template>
                        </div>

                        <!-- Score table -->
                        <div class="overflow-x-auto">
                            <table class="w-full text-left text-[11px]">
                                <thead>
                                    <tr class="text-[#9aa0aa] uppercase tracking-wide">
                                        <th class="py-1 pr-3 font-medium"></th>
                                        <th class="py-1 pr-3 font-medium">Train</th>
                                        <th class="py-1 font-medium">Held-out</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <tr v-for="row in optScoreRows" :key="row.key" class="border-t border-[#F0E9DE]">
                                        <td class="py-1 pr-3 text-[#6b6b6b]">{{ row.label }}</td>
                                        <td class="py-1 pr-3">{{ fmtScore2(row.train) }}</td>
                                        <td
                                            class="py-1"
                                            :class="row.heldout != null && row.heldout === optBestHeldout ? 'font-semibold text-[#C2541E]' : ''"
                                        >
                                            {{ fmtScore2(row.heldout) }}
                                        </td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>

                        <!-- Meta line -->
                        <div class="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-[#9aa0aa]">
                            <span v-if="optResult?.frozen_model">Frozen: {{ optResult.frozen_model }}</span>
                            <span v-if="optResult?.optimizer_model">Optimizer: {{ optResult.optimizer_model }}</span>
                            <span v-if="optResult?.total_llm_calls != null">{{ optResult.total_llm_calls }} LLM calls</span>
                        </div>

                        <!-- Proposed SKILL.md + apply (only when accepted) -->
                        <div v-if="optGate?.accepted && optResult?.proposed_skill_md" class="mt-3">
                            <button
                                class="inline-flex items-center gap-1 text-[11px] font-medium text-[#C2541E] hover:underline"
                                @click="showProposed = !showProposed"
                            >
                                <Icon
                                    :name="showProposed ? 'heroicons:chevron-down' : 'heroicons:chevron-right'"
                                    class="w-3.5 h-3.5"
                                />
                                {{ showProposed ? 'Hide' : 'Show' }} proposed SKILL.md
                            </button>
                            <pre
                                v-if="showProposed"
                                class="mt-2 max-h-56 overflow-auto rounded border border-[#E7EAEE] bg-[#F5F6F8] p-2 text-[11px] leading-relaxed whitespace-pre-wrap text-[#1c1e22]"
                            >{{ optResult.proposed_skill_md }}</pre>

                            <div class="mt-3 flex items-center gap-2">
                                <UButton
                                    color="orange"
                                    variant="soft"
                                    size="2xs"
                                    icon="i-heroicons-plus-circle"
                                    :loading="applying"
                                    :disabled="applying || !!appliedMsg"
                                    @click="applyOptimized"
                                >
                                    Apply → save as new draft skill
                                </UButton>
                                <span v-if="appliedMsg" class="text-[11px] text-[#3f9e6a]">{{ appliedMsg }}</span>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- ── Versions ────────────────────────────────────────────── -->
                <div v-if="otherVersions.length" class="rounded-xl border border-[#E7EAEE] bg-white p-4">
                    <div class="flex items-center gap-1.5 text-[13px] font-medium text-[#1c1e22]">
                        <Icon name="heroicons:clock" class="w-4 h-4 text-[#C2541E] shrink-0" />
                        Versions
                        <span class="text-xs font-normal text-[#9aa0aa]">({{ otherVersions.length }})</span>
                    </div>
                    <p class="mt-1 text-xs text-[#6b6b6b]">
                        Other candidate / archived versions of this skill. Activate one to make it live
                        (the current active version is superseded).
                    </p>

                    <div class="mt-3 space-y-3">
                        <div
                            v-for="v in otherVersions"
                            :key="v.id"
                            class="rounded-lg border border-[#E7EAEE] bg-[#F5F6F8] p-3"
                        >
                            <div class="flex items-center justify-between gap-2">
                                <div class="flex items-center gap-2 min-w-0">
                                    <span
                                        class="inline-flex items-center rounded-full px-2 py-0.5 text-[11px] font-medium border"
                                        :class="versionPillClass(v.status)"
                                    >{{ (v.status || 'draft') }}</span>
                                    <span v-if="v.valid_at" class="text-[11px] text-[#9aa0aa]" style="font-family: ui-monospace, monospace">
                                        {{ fmtDate(v.valid_at) }}
                                    </span>
                                </div>
                                <UButton
                                    color="orange"
                                    variant="soft"
                                    size="2xs"
                                    icon="i-heroicons-arrow-up-circle"
                                    :loading="activatingId === v.id"
                                    :disabled="!!activatingId"
                                    @click="handleActivate(v)"
                                >
                                    Activate
                                </UButton>
                            </div>

                            <!-- before / after diff (active vs this candidate) -->
                            <div class="mt-2 grid grid-cols-1 sm:grid-cols-2 gap-2">
                                <div class="min-w-0">
                                    <div class="text-[10px] uppercase tracking-wide text-[#9aa0aa] mb-1">Active</div>
                                    <pre class="max-h-40 overflow-auto rounded border border-[#E7EAEE] bg-white p-2 text-[11px] leading-relaxed whitespace-pre-wrap text-[#6b6b6b]">{{ activeBodyPreview }}</pre>
                                </div>
                                <div class="min-w-0">
                                    <div class="text-[10px] uppercase tracking-wide text-[#9aa0aa] mb-1">This version</div>
                                    <pre class="max-h-40 overflow-auto rounded border border-[#E7EAEE] bg-white p-2 text-[11px] leading-relaxed whitespace-pre-wrap text-[#1c1e22]">{{ bodyPreview(v.skill_md) }}</pre>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Footer -->
            <div class="mt-6 flex items-center justify-between">
                <div class="flex items-center gap-2">
                    <UButton
                        v-if="canPromote"
                        color="primary"
                        variant="soft"
                        size="sm"
                        icon="i-heroicons-arrow-up-circle"
                        :loading="promoting"
                        @click="handlePromote"
                    >
                        Promote to Org
                    </UButton>
                    <UButton
                        color="red"
                        variant="outline"
                        size="sm"
                        icon="i-heroicons-trash"
                        :loading="deleting"
                        @click="handleDelete"
                    >
                        Delete
                    </UButton>
                </div>
                <UButton color="gray" variant="outline" size="sm" @click="close">
                    Close
                </UButton>
            </div>
        </div>
    </UModal>
</template>

<script setup lang="ts">
interface SkillSummary {
    id: string
    name: string
    description?: string
    scope?: string
    status?: string
    skill_md?: string
    valid_at?: string | null
    invalid_at?: string | null
    superseded_by?: string | null
}

interface SkillDetail {
    id: string
    name: string
    description?: string
    skill_md?: string
    category?: string
    scope?: string
}

interface OptimizeScorePair {
    train?: number
    heldout?: number
}

interface OptimizeGate {
    seed_heldout?: number
    optimized_heldout?: number
    accepted?: boolean
    kept?: 'seed' | 'optimized'
}

interface OptimizeStatus {
    status: 'queued' | 'running' | 'done' | 'error'
    phase?: string
    error?: string
    frozen_model?: string
    optimizer_model?: string
    total_llm_calls?: number
    scores?: {
        baseline?: OptimizeScorePair
        seed?: OptimizeScorePair
        optimized?: OptimizeScorePair
    }
    gate?: OptimizeGate
    proposed_skill_md?: string
    per_task?: Record<string, any>
}

interface Props {
    modelValue: boolean
    skill: SkillSummary | null
    // Full visible skills list (from /skills) so we can compute the version group client-side.
    allSkills?: SkillSummary[]
}

const props = defineProps<Props>()

const emit = defineEmits<{
    'update:modelValue': [value: boolean]
    'promoted': [id: string]
    'deleted': [id: string]
    'changed': []
}>()

const isOpen = computed({
    get: () => props.modelValue,
    set: (value) => emit('update:modelValue', value)
})

const detail = ref<SkillDetail | null>(null)
const loading = ref(false)
const error = ref<string | null>(null)
const promoting = ref(false)
const deleting = ref(false)

const description = computed(() => detail.value?.description || props.skill?.description || '')
const skillMd = computed(() => detail.value?.skill_md || '')
const category = computed(() => detail.value?.category || '')
const scope = computed(() => detail.value?.scope || props.skill?.scope || 'personal')

const scopeLabel = computed(() => {
    const s = (scope.value || '').toLowerCase()
    if (s === 'org' || s === 'organization') return 'Organization'
    if (s === 'global') return 'Global'
    return 'Personal'
})

const scopeBadgeClass = computed(() => {
    const s = (scope.value || '').toLowerCase()
    if (s === 'org' || s === 'organization') return 'bg-[#F4E5DA] text-[#A8330F]'
    if (s === 'global') return 'bg-purple-100 text-purple-700'
    return 'bg-gray-100 text-gray-700'
})

// ── App-skill header status + Information (ChatGPT-Work style) ──
const status = computed(() => (detail.value as any)?.status || props.skill?.status || 'active')
const statusLabel = computed(() => {
    const s = (status.value || '').toLowerCase()
    if (s === 'active') return 'Enabled'
    if (s === 'archived') return 'Archived'
    return s.charAt(0).toUpperCase() + s.slice(1)
})
const statusPillClass = computed(() => {
    const s = (status.value || '').toLowerCase()
    if (s === 'active') return 'bg-[#EAF6EE] text-[#2F7D52]'
    if (s === 'archived') return 'bg-gray-100 text-gray-500'
    return 'bg-[#FBEDE4] text-[#A8330F]'
})
const updatedLabel = computed(() => {
    const iso = (detail.value as any)?.valid_at || props.skill?.valid_at
    if (!iso) return '—'
    try { return new Date(iso).toLocaleDateString() } catch { return String(iso) }
})
const infoRows = computed(() => {
    const rows: { k: string; v: string }[] = [
        { k: 'Capabilities', v: 'Interactive, Instructions' },
        { k: 'Developer', v: 'CityAgent' },
    ]
    if (category.value) rows.push({ k: 'Category', v: category.value })
    rows.push({ k: 'Scope', v: scopeLabel.value })
    rows.push({ k: 'Status', v: statusLabel.value })
    rows.push({ k: 'Updated', v: updatedLabel.value })
    return rows
})

// Try now → start a fresh chat/report where the skill can be used.
const router = useRouter()
const startingChat = ref(false)
const tryNow = async () => {
    if (startingChat.value) return
    startingChat.value = true
    try {
        const { data } = await useMyFetch<any>('/reports', {
            method: 'POST',
            body: { title: 'untitled report', files: [], data_sources: [] },
        })
        const id = (data.value as any)?.id
        if (id) { close(); await router.push(`/reports/${id}`) }
    } finally {
        startingChat.value = false
    }
}

// Only personal skills can be promoted to org.
const canPromote = computed(() => {
    const s = (scope.value || '').toLowerCase()
    return s === 'personal' || s === '' || s === 'private'
})

const close = () => {
    isOpen.value = false
}

const fetchDetail = async (id: string) => {
    loading.value = true
    error.value = null
    detail.value = null
    try {
        const { data, error: fetchErr } = await useMyFetch<SkillDetail>(`/api/skills/${id}`, { method: 'GET' })
        if (fetchErr?.value) {
            throw fetchErr.value
        }
        detail.value = data.value || null
    } catch (e: any) {
        console.error('Failed to fetch skill detail:', e)
        error.value = 'Failed to load skill details.'
    } finally {
        loading.value = false
    }
}

const handlePromote = async () => {
    if (!props.skill?.id) return
    const confirmed = window.confirm('Promote this personal skill to the organization? It will be sent to the approval gate.')
    if (!confirmed) return
    promoting.value = true
    try {
        const { error: fetchErr } = await useMyFetch(`/api/skills/${props.skill.id}/promote`, { method: 'POST' })
        if (fetchErr?.value) {
            throw fetchErr.value
        }
        emit('promoted', props.skill.id)
        close()
    } catch (e: any) {
        console.error('Failed to promote skill:', e)
        error.value = 'Failed to promote skill.'
    } finally {
        promoting.value = false
    }
}

const handleDelete = async () => {
    if (!props.skill?.id) return
    const confirmed = window.confirm('Delete this skill? This action removes it from your skills.')
    if (!confirmed) return
    deleting.value = true
    try {
        const { error: fetchErr } = await useMyFetch(`/api/skills/${props.skill.id}`, { method: 'DELETE' })
        if (fetchErr?.value) {
            throw fetchErr.value
        }
        emit('deleted', props.skill.id)
        close()
    } catch (e: any) {
        console.error('Failed to delete skill:', e)
        error.value = 'Failed to delete skill.'
    } finally {
        deleting.value = false
    }
}

// ── Optimize (SkillOpt) state ──────────────────────────────────────────
const optimizing = ref(false)               // POST sent + polling in flight
const optRunId = ref<string | null>(null)
const optStatus = ref<'queued' | 'running' | 'done' | 'error' | null>(null)
const optPhase = ref<string | null>(null)
const optResult = ref<OptimizeStatus | null>(null)   // full status on done
const optNote = ref<string | null>(null)    // flag-off / disabled note (amber)
const optError = ref<string | null>(null)   // error (red)
const applying = ref(false)
const appliedMsg = ref<string | null>(null)
const showProposed = ref(false)

const POLL_INTERVAL_MS = 4000
const POLL_TIMEOUT_MS = 5 * 60 * 1000
let optPollTimer: ReturnType<typeof setTimeout> | null = null
let optDeadline = 0

const optDone = computed(() => optStatus.value === 'done')
const optScores = computed(() => optResult.value?.scores || null)
const optGate = computed(() => optResult.value?.gate || null)

const optPhaseLabel = computed(() => {
    const p = (optPhase.value || optStatus.value || 'queued').toString()
    return p.replace(/_/g, ' ')
})

const fmtScore2 = (n?: number | null) => {
    if (n == null || isNaN(n as number)) return '—'
    return (n as number).toFixed(2)
}

const optScoreRows = computed(() => {
    const s = optScores.value
    if (!s) return []
    return [
        { key: 'baseline', label: 'Baseline', train: s.baseline?.train, heldout: s.baseline?.heldout },
        { key: 'seed', label: 'Seed (current)', train: s.seed?.train, heldout: s.seed?.heldout },
        { key: 'optimized', label: 'Optimized', train: s.optimized?.train, heldout: s.optimized?.heldout },
    ]
})

// Highest held-out across the three rows → gets bolded.
const optBestHeldout = computed<number | null>(() => {
    const vals = optScoreRows.value
        .map(r => r.heldout)
        .filter((v): v is number => v != null && !isNaN(v))
    return vals.length ? Math.max(...vals) : null
})

const _clearOptPoll = () => {
    if (optPollTimer) {
        clearTimeout(optPollTimer)
        optPollTimer = null
    }
}

const _resetOptimize = () => {
    _clearOptPoll()
    optimizing.value = false
    optRunId.value = null
    optStatus.value = null
    optPhase.value = null
    optResult.value = null
    optNote.value = null
    optError.value = null
    applying.value = false
    appliedMsg.value = null
    showProposed.value = false
}

const _fetchErrMessage = (err: any): string => {
    return err?.data?.detail || err?.data?.message || err?.message || 'Something went wrong.'
}

const handleOptimize = async () => {
    if (!props.skill?.id || optimizing.value) return
    // Fresh run.
    _clearOptPoll()
    optResult.value = null
    optNote.value = null
    optError.value = null
    appliedMsg.value = null
    showProposed.value = false
    optPhase.value = 'queued'
    optStatus.value = 'queued'
    optimizing.value = true
    try {
        const { data, error: fetchErr } = await useMyFetch<any>(`/api/skills/${props.skill.id}/optimize`, {
            method: 'POST',
            body: { reps: 3 },
        })
        if (fetchErr?.value) {
            throw fetchErr.value
        }
        const res = data.value || {}
        if (!res.run_id) {
            throw new Error('Optimization did not start (no run id returned).')
        }
        optRunId.value = res.run_id
        optStatus.value = res.status || 'queued'
        optDeadline = Date.now() + POLL_TIMEOUT_MS
        _scheduleOptPoll()
    } catch (e: any) {
        console.error('Failed to start skill optimization:', e)
        optimizing.value = false
        const code = e?.statusCode || e?.status
        const msg = _fetchErrMessage(e)
        if (code === 404) {
            optNote.value = "Skill optimization isn't enabled."
        } else if (code === 422 && /REDIS_URL/i.test(msg)) {
            optNote.value = msg
        } else {
            optError.value = 'Failed to start skill optimization.'
        }
    }
}

const _scheduleOptPoll = () => {
    _clearOptPoll()
    optPollTimer = setTimeout(pollOptimize, POLL_INTERVAL_MS)
}

const pollOptimize = async () => {
    const skillId = props.skill?.id
    const runId = optRunId.value
    if (!skillId || !runId) return
    if (Date.now() > optDeadline) {
        optimizing.value = false
        optError.value = 'Optimization timed out — it may still be running in the background. Check back later.'
        return
    }
    try {
        const { data, error: fetchErr } = await useMyFetch<OptimizeStatus>(
            `/api/skills/${skillId}/optimize/${runId}`,
            { method: 'GET' },
        )
        if (fetchErr?.value) {
            throw fetchErr.value
        }
        const res = (data.value || {}) as OptimizeStatus
        optStatus.value = res.status
        optPhase.value = res.phase || res.status
        if (res.status === 'done') {
            optResult.value = res
            optimizing.value = false
            _clearOptPoll()
        } else if (res.status === 'error') {
            optimizing.value = false
            optError.value = res.error || 'Optimization failed.'
            _clearOptPoll()
        } else {
            // queued | running → keep polling
            _scheduleOptPoll()
        }
    } catch (e: any) {
        console.error('Failed to poll optimization status:', e)
        // Transient — keep polling until the deadline.
        _scheduleOptPoll()
    }
}

const applyOptimized = async () => {
    const runId = optRunId.value
    if (!runId || applying.value || appliedMsg.value) return
    applying.value = true
    try {
        const { data, error: fetchErr } = await useMyFetch<any>(`/api/skills/optimize/${runId}/apply`, {
            method: 'POST',
        })
        if (fetchErr?.value) {
            throw fetchErr.value
        }
        const res = data.value || {}
        appliedMsg.value = `Saved as draft '${res.name || 'skill'}' — review & activate in the skill library.`
        // A new draft skill now exists — reload the parent list.
        emit('changed')
    } catch (e: any) {
        console.error('Failed to apply optimized skill:', e)
        optError.value = 'Failed to save the optimized skill as a draft.'
    } finally {
        applying.value = false
    }
}

// ── Versions group (computed client-side from the full visible list) ───
const isActive = (s?: { status?: string }) => (s?.status || '').toLowerCase() === 'active'

// Other versions that share this skill's name + scope (drafts / archived), excluding the
// currently-open row and any active row (the open one is the active/live one).
const otherVersions = computed<SkillSummary[]>(() => {
    const cur = props.skill
    const all = props.allSkills
    if (!cur || !all || !all.length) return []
    const name = (cur.name || '').toLowerCase()
    const scope = (cur.scope || '').toLowerCase()
    return all.filter(s =>
        s.id !== cur.id &&
        (s.name || '').toLowerCase() === name &&
        (s.scope || '').toLowerCase() === scope &&
        !isActive(s)
    )
})

// The active body to diff against: prefer the loaded detail, else the prop, else the active
// row from the group.
const activeBodyPreview = computed(() => {
    const body = skillMd.value
        || props.skill?.skill_md
        || (props.allSkills || []).find(s =>
            isActive(s) &&
            (s.name || '').toLowerCase() === (props.skill?.name || '').toLowerCase() &&
            (s.scope || '').toLowerCase() === (props.skill?.scope || '').toLowerCase()
        )?.skill_md
        || ''
    return bodyPreview(body)
})

const bodyPreview = (md?: string | null) => {
    const txt = (md || '').trim()
    if (!txt) return '(no SKILL.md body)'
    return txt.length > 1500 ? txt.slice(0, 1500) + '\n…' : txt
}

const versionPillClass = (status?: string) => {
    const s = (status || 'draft').toLowerCase()
    if (s === 'archived') return 'bg-gray-100 text-gray-600 border-gray-200'
    return 'bg-[#FBEFE4] text-[#A8330F] border-[#E7EAEE]'
}

const fmtDate = (iso?: string | null) => {
    if (!iso) return ''
    try {
        return new Date(iso).toLocaleString()
    } catch {
        return iso
    }
}

const activatingId = ref<string | null>(null)
const handleActivate = async (v: SkillSummary) => {
    if (!v?.id || activatingId.value) return
    const confirmed = window.confirm('Make this version the live skill? The current active version will be superseded.')
    if (!confirmed) return
    activatingId.value = v.id
    try {
        const { error: fetchErr } = await useMyFetch(`/api/skills/${v.id}/activate`, { method: 'POST' })
        if (fetchErr?.value) {
            throw fetchErr.value
        }
        emit('changed')
        close()
    } catch (e: any) {
        console.error('Failed to activate skill version:', e)
        error.value = 'Failed to activate this version.'
    } finally {
        activatingId.value = null
    }
}

// Load the full SKILL.md body whenever the modal opens for a skill.
watch(
    () => [props.modelValue, props.skill?.id],
    ([open, id]) => {
        if (open && id) {
            // Reset optimizer state for the freshly-opened skill.
            _resetOptimize()
            fetchDetail(id as string)
        } else if (!open) {
            detail.value = null
            error.value = null
            _resetOptimize()
        }
    },
    { immediate: true }
)

// Stop any in-flight polling when the component is torn down.
onBeforeUnmount(() => {
    _clearOptPoll()
})
</script>
