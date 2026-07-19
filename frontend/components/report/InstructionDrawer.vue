<template>
    <Teleport to="body">
        <div v-if="modelValue" class="fixed inset-0 z-[70]">
            <!-- Backdrop -->
            <div
                class="absolute inset-0"
                style="background: rgba(15,17,20,.4)"
                @click="close"
            />

            <!-- Right-side drawer -->
            <aside
                class="absolute top-0 end-0 h-full bg-white overflow-y-auto"
                style="width: min(430px, 92vw); padding: 20px; border-inline-start: 1px solid #E7EAEE"
                role="dialog"
                aria-label="Instruction detail"
            >
                <!-- Close -->
                <div class="flex items-start justify-between gap-3">
                    <h2 class="text-[14px] font-semibold text-[#1c1e22] leading-snug pr-6">
                        {{ instruction?.title || 'Instruction' }}
                    </h2>
                    <button
                        type="button"
                        class="-mt-1 -me-1 p-1 rounded hover:bg-[#F3F4F6] text-[#6b7280] hover:text-[#1c1e22] transition-colors flex-shrink-0"
                        aria-label="Close"
                        @click="close"
                    >
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M6 6l12 12M18 6L6 18"/></svg>
                    </button>
                </div>

                <!-- Meta line -->
                <div v-if="metaText" class="text-[11px] text-[#6b7280] mt-1">{{ metaText }}</div>

                <!-- Full text -->
                <pre
                    class="mt-3 rounded-xl border border-[#E7EAEE] bg-[#FBFBFC] p-3 text-[11.5px] font-mono text-[#1c1e22]"
                    style="white-space: pre-wrap; word-break: break-word"
                >{{ instruction?.text || '' }}</pre>

                <!-- Actions -->
                <div v-if="instruction?.id" class="flex items-center gap-2 mt-4">
                    <button
                        v-if="canApprove"
                        type="button"
                        :disabled="busy"
                        class="inline-flex items-center justify-center text-[12px] font-semibold px-3 py-1.5 rounded-lg bg-[#C2541E] text-white hover:brightness-95 disabled:opacity-50 transition"
                        @click="updateStatus('published')"
                    >
                        Approve
                    </button>
                    <button
                        type="button"
                        :disabled="busy"
                        class="inline-flex items-center justify-center text-[12px] font-semibold px-3 py-1.5 rounded-lg border border-[#E7EAEE] bg-white text-[#6b7280] hover:bg-[#FBFBFC] disabled:opacity-50 transition"
                        @click="updateStatus('archived')"
                    >
                        Archive
                    </button>
                </div>
            </aside>
        </div>
    </Teleport>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'

interface Instruction {
    id?: string
    title?: string
    text?: string
    status?: string
    category?: string
    updated_at?: string
}

const props = defineProps<{
    modelValue: boolean
    instruction: Instruction | null
}>()

const emit = defineEmits<{
    'update:modelValue': [value: boolean]
    changed: []
}>()

const busy = ref(false)

const canApprove = computed(() => {
    const s = (props.instruction?.status || '').toLowerCase()
    return s === 'pending' || s === 'draft'
})

const metaText = computed(() => {
    const i = props.instruction
    if (!i) return ''
    const parts: string[] = []
    if (i.category) parts.push(i.category)
    if (i.status) parts.push(i.status)
    if (i.updated_at) {
        const d = new Date(i.updated_at)
        if (!isNaN(d.getTime())) parts.push(d.toLocaleDateString())
    }
    return parts.join(' · ')
})

function close() {
    emit('update:modelValue', false)
}

async function updateStatus(status: string) {
    const id = props.instruction?.id
    if (!id || busy.value) return
    busy.value = true
    try {
        const res: any = await useMyFetch(`/instructions/${id}`, {
            method: 'PUT',
            body: { status },
        })
        if (res?.error?.value) throw res.error.value
        emit('changed')
        close()
    } catch (error: any) {
        try {
            useToast().add({
                title: status === 'published' ? 'Could not approve instruction' : 'Could not archive instruction',
                color: 'red',
            })
        } catch {
            // eslint-disable-next-line no-console
            console.warn('InstructionDrawer: update failed', error)
        }
    } finally {
        busy.value = false
    }
}
</script>
