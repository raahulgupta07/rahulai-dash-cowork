<template>
    <div class="py-6">
        <!-- Hide content when there's a fetch error (layout shows error state) -->
        <div v-if="injectedFetchError" />
        <div v-else>

            <!-- Empty state (no model metadata yet) -->
            <div
                v-if="!loading && !hasAny"
                class="border border-[#E7EAEE] rounded-xl bg-white p-10 text-center shadow-sm"
            >
                <UIcon name="i-heroicons-cube" class="w-10 h-10 text-[#A8A29E] mx-auto mb-3" />
                <h3 class="text-base font-medium text-[#1C1917]">No model metadata yet</h3>
                <p class="mt-1.5 text-sm text-[#78716C] max-w-md mx-auto">
                    Train or sync this Power BI agent to map its measures &amp; relationships.
                </p>
            </div>

            <template v-else>
                <!-- Measures -->
                <div class="border border-[#E7EAEE] rounded-xl bg-white shadow-sm overflow-hidden">
                    <div class="px-5 py-3.5 border-b border-[#F5F6F8] flex items-center gap-2">
                        <UIcon name="i-heroicons-calculator" class="w-4 h-4 text-[#C2541E]" />
                        <span class="text-sm font-semibold text-[#1C1917]">Measures</span>
                        <span class="text-xs text-[#A8A29E]">{{ measures.length }}</span>
                    </div>
                    <div v-if="loading" class="px-5 py-8 text-center text-sm text-[#A8A29E]">Loading…</div>
                    <div v-else-if="!measures.length" class="px-5 py-8 text-center text-sm text-[#A8A29E]">
                        No measures found.
                    </div>
                    <div v-else>
                        <div class="grid grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)_minmax(0,2fr)] gap-3 px-5 py-2 text-[11px] font-semibold uppercase tracking-wide text-[#A8A29E] bg-[#FBFBFC] border-b border-[#F5F6F8]">
                            <div>Measure</div>
                            <div>Table</div>
                            <div>DAX expression</div>
                        </div>
                        <div class="divide-y divide-[#F5F6F8]">
                            <div
                                v-for="(m, i) in measures"
                                :key="i"
                                class="grid grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)_minmax(0,2fr)] gap-3 px-5 py-2.5 text-sm items-start"
                            >
                                <div class="text-[#1C1917] font-medium break-words">{{ m.name }}</div>
                                <div class="text-[#78716C] break-words">{{ m.table || '—' }}</div>
                                <div class="min-w-0">
                                    <code v-if="m.expression" class="block text-xs text-[#44403C] bg-[#F5F4F1] rounded px-2 py-1 break-words whitespace-pre-wrap font-mono">{{ m.expression }}</code>
                                    <span v-else class="text-[#A8A29E]">—</span>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Relationships -->
                <div class="mt-4 border border-[#E7EAEE] rounded-xl bg-white shadow-sm overflow-hidden">
                    <div class="px-5 py-3.5 border-b border-[#F5F6F8] flex items-center gap-2">
                        <UIcon name="i-heroicons-link" class="w-4 h-4 text-[#C2541E]" />
                        <span class="text-sm font-semibold text-[#1C1917]">Relationships</span>
                        <span class="text-xs text-[#A8A29E]">{{ relationships.length }}</span>
                    </div>
                    <div v-if="loading" class="px-5 py-8 text-center text-sm text-[#A8A29E]">Loading…</div>
                    <div v-else-if="!relationships.length" class="px-5 py-8 text-center text-sm text-[#A8A29E]">
                        No relationships found.
                    </div>
                    <div v-else>
                        <div class="grid grid-cols-[minmax(0,1.4fr)_auto_minmax(0,1.4fr)_minmax(0,1.4fr)] gap-3 px-5 py-2 text-[11px] font-semibold uppercase tracking-wide text-[#A8A29E] bg-[#FBFBFC] border-b border-[#F5F6F8]">
                            <div>From</div>
                            <div></div>
                            <div>To</div>
                            <div>Key</div>
                        </div>
                        <div class="divide-y divide-[#F5F6F8]">
                            <div
                                v-for="(r, i) in relationships"
                                :key="i"
                                class="grid grid-cols-[minmax(0,1.4fr)_auto_minmax(0,1.4fr)_minmax(0,1.4fr)] gap-3 px-5 py-2.5 text-sm items-center"
                            >
                                <div class="text-[#1C1917] break-words">{{ r.from_table }}</div>
                                <div class="text-[11px] font-semibold text-[#1F8878] bg-[#E4F6F3] rounded px-1.5 py-0.5 whitespace-nowrap">＊→1</div>
                                <div class="text-[#C2541E] break-words">{{ r.to_table }}</div>
                                <div class="text-xs text-[#78716C] break-words">
                                    <code v-if="r.from_column || r.to_column" class="bg-[#F5F4F1] rounded px-1.5 py-0.5 font-mono">{{ relKey(r) }}</code>
                                    <span v-else>—</span>
                                    <span v-if="r.cardinality" class="ms-2 text-[#A8A29E]">{{ r.cardinality }}</span>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </template>
        </div>
    </div>
</template>

<script setup lang="ts">
definePageMeta({ auth: true, layout: 'data' })
import type { Ref } from 'vue'

const route = useRoute()
const injectedAgentId = inject<string | null>('injectedAgentId', null)
const id = computed(() => injectedAgentId || String(route.params.id || ''))

// Inject integration data from layout (mirrors tables.vue).
const injectedFetchError = inject<Ref<number | null>>('fetchError', ref(null))

type Measure = { name: string; table?: string; expression?: string }
type Relationship = {
    from_table: string
    to_table: string
    from_column?: string
    to_column?: string
    cardinality?: string
}

const loading = ref(true)
const measures = ref<Measure[]>([])
const relationships = ref<Relationship[]>([])

const hasAny = computed(() => measures.value.length > 0 || relationships.value.length > 0)

function relKey(r: Relationship) {
    if (r.from_column && r.to_column && r.from_column !== r.to_column) {
        return `${r.from_column} = ${r.to_column}`
    }
    return r.from_column || r.to_column || ''
}

async function loadModelMeta() {
    if (!id.value) return
    loading.value = true
    try {
        const { data } = await useMyFetch<any>(`/data_sources/${id.value}/model-meta`, { method: 'GET' })
        const r = (data.value as any) || {}
        measures.value = Array.isArray(r.measures) ? r.measures : []
        relationships.value = Array.isArray(r.relationships) ? r.relationships : []
    } catch (e) {
        // Fail-soft: leave empty arrays → friendly empty-state.
        measures.value = []
        relationships.value = []
    } finally {
        loading.value = false
    }
}

watch(id, () => { loadModelMeta() }, { immediate: true })
</script>
