<template>
    <Teleport to="body">
        <div v-if="open" class="fixed inset-0 z-[130]">
            <!-- Scrim -->
            <div class="absolute inset-0 bg-black/25" @click="$emit('close')" />

            <!-- Right-side drawer -->
            <aside
                class="absolute top-0 end-0 h-full w-full max-w-md bg-[#FBFBFC] border-s border-[#E7EAEE] shadow-xl flex flex-col"
                role="dialog"
                aria-label="Training review inbox"
            >
                <!-- Header -->
                <div class="flex items-center justify-between px-4 py-3 border-b border-[#E7EAEE]">
                    <div class="flex items-center gap-2 min-w-0">
                        <Icon name="heroicons-inbox-arrow-down" class="w-5 h-5 text-[#C2541E] flex-shrink-0" />
                        <h2 class="text-sm font-semibold text-[#1c1e22] truncate" style="font-family: 'Spectral', ui-serif, Georgia, serif">
                            Review inbox
                        </h2>
                        <span
                            v-if="totalCount"
                            class="text-[11px] font-semibold px-1.5 py-0.5 rounded-full bg-[#FBEFE4] text-[#C2541E] flex-shrink-0"
                        >{{ totalCount }}</span>
                    </div>
                    <button
                        type="button"
                        class="p-1 rounded hover:bg-[#EEF0F3] text-gray-400 hover:text-gray-700 transition-colors"
                        aria-label="Close"
                        @click="$emit('close')"
                    >
                        <Icon name="heroicons-x-mark" class="w-5 h-5" />
                    </button>
                </div>

                <!-- Body -->
                <div class="flex-1 overflow-y-auto px-4 py-3 space-y-4">
                    <p class="text-[11px] text-[#9aa0aa]">
                        Answers worth teaching from. <span class="font-medium text-[#3f7d53]">Approve</span> to keep &amp; learn,
                        <span class="font-medium text-[#6b6b6b]">Dismiss</span> to drop.
                    </p>

                    <div v-if="!sections.length" class="py-12 text-center">
                        <Icon name="heroicons-check-circle" class="w-8 h-8 mx-auto text-[#3f9e6a] mb-1.5" />
                        <p class="text-xs text-[#6b6b6b]">Nothing to review yet.</p>
                    </div>

                    <section
                        v-for="sec in sections"
                        :key="sec.key"
                        class="rounded-2xl border border-[#E7EAEE] bg-white p-3"
                    >
                        <div class="flex items-center justify-between mb-2">
                            <h3 class="text-xs font-semibold uppercase tracking-wide text-[#6b6b6b]">{{ sec.label }}</h3>
                            <span class="text-[11px] text-[#9aa0aa]">{{ (sec.items || []).length }}</span>
                        </div>

                        <div v-if="!(sec.items || []).length" class="text-[11px] text-[#9aa0aa] py-1">Nothing here.</div>

                        <ul v-else class="space-y-2">
                            <li
                                v-for="(item, i) in sec.items"
                                :key="i"
                                class="rounded-xl border border-[#EFE7DF] bg-[#FBFBFC] px-3 py-2"
                            >
                                <!-- negative / low_confidence -->
                                <template v-if="sec.key === 'negative' || sec.key === 'low_confidence'">
                                    <span class="inline-flex items-center gap-1 text-[9.5px] font-bold uppercase tracking-wide px-1.5 py-0.5 rounded-full mb-1"
                                        :class="sec.key === 'negative' ? 'bg-[#FBEAE3] text-[#A8330F]' : 'bg-[#FBEFE4] text-[#C2541E]'">
                                        {{ sec.key === 'negative' ? 'downvoted' : 'low confidence' }}
                                    </span>
                                    <div v-if="item.question" class="text-[12px] font-medium text-[#1c1e22] leading-snug">{{ item.question }}</div>
                                    <div v-if="item.answer_excerpt" class="text-[11px] text-[#6b6b6b] mt-0.5 leading-snug">{{ item.answer_excerpt }}</div>
                                    <div v-if="item.when" class="text-[10px] text-[#9aa0aa] mt-1">{{ item.when }}</div>
                                </template>

                                <!-- pending_knowledge -->
                                <template v-else-if="sec.key === 'pending_knowledge'">
                                    <div class="flex items-center gap-1.5 mb-0.5">
                                        <span v-if="item.kind" class="text-[10px] font-semibold uppercase tracking-wide px-1.5 py-0.5 rounded-full border border-[#CFE0CF] bg-[#EEF5EE] text-[#3f7d53]">{{ item.kind }}</span>
                                    </div>
                                    <div v-if="item.text" class="text-[12px] text-[#1c1e22] leading-snug">{{ item.text }}</div>
                                    <div v-if="item.why" class="text-[11px] text-[#9aa0aa] mt-0.5 leading-snug">{{ item.why }}</div>
                                </template>

                                <!-- conflicts -->
                                <template v-else-if="sec.key === 'conflicts'">
                                    <div class="text-[12px] text-[#1c1e22] leading-snug">
                                        <span class="text-[#A8330F] font-medium">{{ item.a }}</span>
                                        <span class="text-[#9aa0aa]"> ⇄ </span>
                                        <span class="text-[#A8330F] font-medium">{{ item.b }}</span>
                                    </div>
                                    <div v-if="item.reason" class="text-[11px] text-[#9aa0aa] mt-0.5 leading-snug">{{ item.reason }}</div>
                                </template>

                                <!-- fallback -->
                                <template v-else>
                                    <div class="text-[11px] text-[#6b6b6b] break-words">{{ JSON.stringify(item) }}</div>
                                </template>

                                <!-- Approve / Dismiss actions (actionable sections only) -->
                                <div v-if="sec.actionable" class="flex gap-1.5 mt-2 pt-2 border-t border-[#EFE7DF]">
                                    <button
                                        type="button"
                                        :disabled="isBusy(sec.key, item)"
                                        class="flex-1 inline-flex items-center justify-center gap-1 text-[11px] font-semibold px-2 py-1.5 rounded-lg border border-[#CFE0CF] bg-[#EEF5EE] text-[#3f7d53] hover:brightness-95 disabled:opacity-50"
                                        @click="doAction(sec, item, 'approve')"
                                    >
                                        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6"><path d="M5 13l4 4L19 7"/></svg>Approve
                                    </button>
                                    <button
                                        type="button"
                                        :disabled="isBusy(sec.key, item)"
                                        class="flex-1 inline-flex items-center justify-center gap-1 text-[11px] font-semibold px-2 py-1.5 rounded-lg border border-[#E7EAEE] bg-white text-[#6b6b6b] hover:brightness-95 disabled:opacity-50"
                                        @click="doAction(sec, item, 'dismiss')"
                                    >
                                        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6"><path d="M6 6l12 12M18 6L6 18"/></svg>Dismiss
                                    </button>
                                </div>
                            </li>
                        </ul>

                        <!-- C: clarify-questions filtered out of low-confidence -->
                        <div v-if="sec.hidden" class="mt-2 text-[10.5px] text-[#9aa0aa] text-center border border-dashed border-[#E7EAEE] rounded-lg py-1.5">
                            {{ sec.hidden }} clarify-question{{ sec.hidden > 1 ? 's' : '' }} hidden — not teachable
                        </div>
                    </section>
                </div>
            </aside>
        </div>
    </Teleport>
</template>

<script setup lang="ts">
import { computed, ref, watch, onBeforeUnmount } from 'vue'

const props = defineProps<{
    open: boolean
    sections?: { key: string; label: string; items?: any[]; actionable?: boolean; hidden?: number }[]
    counts?: Record<string, number>
}>()

const emit = defineEmits<{ close: []; action: [payload: { section: string; id: string; kind?: string; action: 'approve' | 'dismiss' }] }>()

const sections = computed(() => props.sections || [])

// Per-item in-flight guard so double-clicks can't fire twice. Keyed section:id.
const busy = ref<Record<string, boolean>>({})
function itemKey(sectionKey: string, item: any): string {
    return `${sectionKey}:${item?.id}`
}
function isBusy(sectionKey: string, item: any): boolean {
    return !!busy.value[itemKey(sectionKey, item)]
}
function doAction(sec: any, item: any, action: 'approve' | 'dismiss') {
    const k = itemKey(sec.key, item)
    if (busy.value[k]) return
    busy.value = { ...busy.value, [k]: true }
    // Parent owns the fetch + reload; it clears the row on success.
    emit('action', { section: sec.key, id: String(item?.id), kind: item?.kind, action })
}
const totalCount = computed(() => {
    const c = props.counts || {}
    return Object.values(c).reduce((a, b) => a + (Number(b) || 0), 0)
})

// Esc closes the drawer.
function onKey(e: KeyboardEvent) {
    if (e.key === 'Escape' && props.open) emit('close')
}
watch(() => props.open, (isOpen) => {
    if (isOpen) window.addEventListener('keydown', onKey)
    else window.removeEventListener('keydown', onKey)
}, { immediate: true })
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
</script>
