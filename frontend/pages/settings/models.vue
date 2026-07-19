<template>
    <div class="mt-6">
        <!-- ===== AGENT DEFAULTS ===== -->
        <div class="relative border border-[#E7EAEE] rounded-xl bg-white p-4 mb-6">
            <span class="absolute -top-2.5 left-4 bg-[#2B2A26] text-white text-[9.5px] font-semibold px-2.5 py-0.5 rounded-full tracking-wide">AGENT DEFAULTS</span>

            <div class="flex items-start justify-between gap-3 mt-1">
                <p class="text-xs text-[#7c7368]">Used when an agent doesn't pick its own model.</p>
                <div class="flex items-center gap-2 shrink-0">
                    <span v-if="savedFlash" class="text-xs text-green-600 flex items-center gap-1">
                        <UIcon name="i-heroicons-check-circle" class="w-4 h-4" /> Saved
                    </span>
                    <button
                        @click="saveDefaults"
                        :disabled="savingDefaults"
                        class="bg-[#C2541E] hover:bg-[#A8330F] text-white text-sm px-3 py-1.5 rounded-lg disabled:opacity-50 flex items-center gap-1.5"
                    >
                        <UIcon v-if="savingDefaults" name="i-heroicons-arrow-path" class="w-4 h-4 animate-spin" />
                        {{ savingDefaults ? 'Saving…' : 'Save' }}
                    </button>
                </div>
            </div>

            <div class="mt-3 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                <div v-for="row in defaultRows" :key="row.key">
                    <label class="block text-[11px] font-semibold text-[#7c7368] uppercase tracking-wide mb-1">{{ row.label }}</label>
                    <select
                        v-model="agentDefaults[row.key]"
                        class="w-full border border-[#E7EAEE] rounded-lg px-3 py-1.5 text-sm bg-white text-[#2B2A26] focus:ring-[#C2541E] focus:border-[#C2541E]"
                    >
                        <option :value="null">— use system default —</option>
                        <option v-for="m in defaultModelOptions" :key="m.value" :value="m.value">{{ m.label }}</option>
                    </select>
                </div>
            </div>

            <!-- Document Studio: model that writes generative decks/sheets/docs/pdfs + a fallback -->
            <div class="mt-4 pt-4 border-t border-[#F0E8DA]">
                <div class="flex items-center gap-2 mb-1">
                    <label class="text-[11px] font-semibold text-[#7c7368] uppercase tracking-wide">Document Studio</label>
                    <span class="text-[10px] text-[#9a9086]">deck · sheet · doc · pdf — routed here on Auto; fallback re-runs if the first produces no file</span>
                </div>
                <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                        <label class="block text-[10px] font-medium text-[#9a9086] mb-1">Primary</label>
                        <select
                            v-model="agentDefaults.studio_primary"
                            class="w-full border border-[#E7EAEE] rounded-lg px-3 py-1.5 text-sm bg-white text-[#2B2A26] focus:ring-[#C2541E] focus:border-[#C2541E]"
                        >
                            <option :value="null">— use system default —</option>
                            <option v-for="m in defaultModelOptions" :key="'sp'+m.value" :value="m.value">{{ m.label }}</option>
                        </select>
                    </div>
                    <div>
                        <label class="block text-[10px] font-medium text-[#9a9086] mb-1">Fallback</label>
                        <select
                            v-model="agentDefaults.studio_fallback"
                            class="w-full border border-[#E7EAEE] rounded-lg px-3 py-1.5 text-sm bg-white text-[#2B2A26] focus:ring-[#C2541E] focus:border-[#C2541E]"
                        >
                            <option :value="null">— none —</option>
                            <option v-for="m in defaultModelOptions" :key="'sf'+m.value" :value="m.value">{{ m.label }}</option>
                        </select>
                    </div>
                </div>
            </div>

            <p v-if="defaultsError" class="mt-2 text-xs text-red-600">{{ defaultsError }}</p>
        </div>

        <LLMsComponent :organization="organization" />
    </div>
</template>

<script setup lang="ts">
const { organization } = useOrganization()
definePageMeta({ auth: true, permissions: ['manage_llm'], layout: 'settings' })

const defaultRows = [
    { key: 'analysis' as const, label: 'Analysis model' },
    { key: 'data_train' as const, label: 'Data Agent training' },
    { key: 'studio_train' as const, label: 'Studio Agent training' },
    { key: 'router' as const, label: 'Router / small' },
]

const agentDefaults = reactive<{ analysis: string | null; data_train: string | null; studio_train: string | null; router: string | null; studio_primary: string | null; studio_fallback: string | null }>({
    analysis: null,
    data_train: null,
    studio_train: null,
    router: null,
    studio_primary: null,
    studio_fallback: null,
})
const defaultModelOptions = ref<{ value: string; label: string }[]>([])
const savingDefaults = ref(false)
const savedFlash = ref(false)
const defaultsError = ref('')

const loadDefaultModelOptions = async () => {
    try {
        const { data } = await useMyFetch<any[]>('/llm/models', { method: 'GET' })
        const models = (data.value as any[]) || []
        defaultModelOptions.value = models
            .filter((m: any) => m && m.enabled !== false)
            .map((m: any) => ({ value: (m.model_id || m.id) as string, label: (m.name || m.model_id || m.id) as string }))
    } catch {
        defaultModelOptions.value = []
    }
}

const loadAgentDefaults = async () => {
    try {
        const { data } = await useMyFetch<any>('/llm/defaults', { method: 'GET' })
        const d = (data.value as any) || {}
        agentDefaults.analysis = d.analysis ?? null
        // fall back to the shared `train` default if a per-surface one isn't set yet
        agentDefaults.data_train = d.data_train ?? d.train ?? null
        agentDefaults.studio_train = d.studio_train ?? d.train ?? null
        agentDefaults.router = d.router ?? null
        agentDefaults.studio_primary = d.studio_primary ?? null
        agentDefaults.studio_fallback = d.studio_fallback ?? null
    } catch {
        // fail-soft: leave as system default
    }
}

const saveDefaults = async () => {
    savingDefaults.value = true
    savedFlash.value = false
    defaultsError.value = ''
    try {
        const { error } = await useMyFetch('/llm/defaults', {
            method: 'PUT',
            body: {
                analysis: agentDefaults.analysis,
                data_train: agentDefaults.data_train,
                studio_train: agentDefaults.studio_train,
                // keep the shared `train` key in sync (back-compat consumers)
                train: agentDefaults.data_train,
                router: agentDefaults.router,
                studio_primary: agentDefaults.studio_primary,
                studio_fallback: agentDefaults.studio_fallback,
            },
        })
        if (error.value) throw error.value
        savedFlash.value = true
        setTimeout(() => { savedFlash.value = false }, 2500)
    } catch (e: any) {
        defaultsError.value = 'Could not save agent defaults. Please try again.'
    } finally {
        savingDefaults.value = false
    }
}

onMounted(async () => {
    await loadDefaultModelOptions()
    await loadAgentDefaults()
})
</script>
