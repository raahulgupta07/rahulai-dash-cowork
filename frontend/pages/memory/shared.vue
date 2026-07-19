<template>
    <div class="px-6 md:px-8 py-6 text-sm bg-[#FBFBFC] flex-1 overflow-y-auto text-[#1c1e22]">
        <div class="max-w-[1120px] mx-auto">
        <!-- Header -->
        <div class="mb-2">
            <h1 class="text-[28px] leading-tight font-medium text-[#1c1e22]" style="font-family: 'Spectral', ui-serif, Georgia, serif">
                Shared Memory<span v-if="loaded && enabled && groups.length" class="text-[13px] font-normal text-[#9aa0aa] ms-1" style="font-family: ui-sans-serif, system-ui, sans-serif">{{ groups.reduce((n, g) => n + g.items.length, 0) }}</span>
            </h1>
            <p class="text-[13.5px] text-[#6b7280] mt-1.5 max-w-[520px]">
                Reusable knowledge across all your agents, grouped by the data it belongs to. Learned once,
                reused by everyone who has the same data — sanitized so no data values are exposed, and you
                only see the data you have access to.
            </p>
        </div>

        <!-- Loading -->
        <div v-if="!loaded" class="inline-flex items-center text-[#6b7280] text-xs mt-6">
            <Spinner class="w-4 h-4 me-2" /> Loading…
        </div>

        <!-- Off -->
        <div v-else-if="!enabled" class="flex flex-col items-center justify-center py-20 text-center">
            <div class="w-12 h-12 rounded-2xl bg-[#FBEFE4] border border-[#E8C9B5] text-[#C2541E] flex items-center justify-center mb-3 text-[20px]">◇</div>
            <p class="text-[15px] text-[#1c1e22] font-medium">Shared Memory is turned off</p>
            <p class="text-[13px] text-[#9aa0aa] mt-1 max-w-sm">Enable it in Settings → Features (Shared Memory).</p>
        </div>

        <!-- Empty -->
        <div v-else-if="!groups.length" class="flex flex-col items-center justify-center py-24 text-center">
            <div class="w-12 h-12 rounded-2xl bg-[#FBEFE4] border border-[#E8C9B5] text-[#C2541E] flex items-center justify-center mb-3 text-[20px]">≡</div>
            <p class="text-[15px] text-[#1c1e22] font-medium">No shared knowledge yet</p>
            <p class="text-[13px] text-[#9aa0aa] mt-1 max-w-sm">It builds up as agents answer verified questions and recover from errors.</p>
        </div>

        <!-- 3 tiers: Global (all agents) · By data · Personal -->
        <div v-else>
            <template v-for="tier in tiers" :key="tier.key">
                <template v-if="tier.groups.length">
                    <!-- tier folder header -->
                    <div class="flex items-center gap-2 mt-6 mb-3">
                        <span class="text-[12px] font-bold uppercase tracking-[0.08em] text-[#9aa0aa]">{{ tier.label }}</span>
                        <span class="text-[11px] px-2 py-0.5 rounded-full bg-[#EEF0F3] text-[#6b7280]">{{ tier.groups.reduce((n, g) => n + g.items.length, 0) }}</span>
                        <span class="text-[11px] text-[#9aa0aa]">{{ tier.desc }}</span>
                    </div>

                    <div v-for="grp in tier.groups" :key="grp.scope_kind + grp.scope_key" class="mb-5">
                        <!-- scope sub-header -->
                        <div class="flex items-center gap-2 mb-2">
                            <span class="text-[10.5px] px-2 py-0.5 rounded-full bg-[#EEF0F3] text-[#6b7280]">{{ scopeName(grp) }}</span>
                            <span v-if="grp.scope_kind !== 'org' && grp.scope_kind !== 'user'" class="text-[12px] font-mono text-[#6b7280] truncate max-w-[340px]">{{ grp.scope_key }}</span>
                            <span class="text-[11px] text-[#9aa0aa] ms-auto">{{ grp.items.length }} facts</span>
                        </div>
                        <!-- flush grid of fact cards -->
                        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                            <div v-for="it in grp.items" :key="it.id" class="flex flex-col gap-1.5 rounded-2xl border border-[#E7EAEE] bg-[#FBFBFC] p-3.5">
                                <div class="flex items-center gap-2 flex-wrap">
                                    <span class="text-[14px] font-bold text-[#1c1e22] truncate">{{ it.title || it.kind }}</span>
                                    <span class="text-[9px] font-bold uppercase tracking-wide px-1.5 py-0.5 rounded bg-[#EEF0F3] text-[#6b7280]">{{ kindTag(it.kind) }} {{ it.kind }}</span>
                                </div>
                                <div class="text-[12px] text-[#6b7280] leading-snug font-mono break-all line-clamp-3">{{ preview(it) }}</div>
                                <span class="mt-auto text-[10.5px] px-2 py-0.5 rounded-full bg-[#F0FDF4] text-[#3F9B6B] border border-[#BBF7D0] w-fit">✓ {{ it.verified_count }}</span>
                            </div>
                        </div>
                    </div>
                </template>
            </template>
        </div>
        </div>
    </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'

definePageMeta({ auth: true, layout: 'default' })

const loaded = ref(false)
const enabled = ref(false)
const groups = ref<any[]>([])

function kindTag(k: string) {
    return ({ query_template: '⌘', dax_template: '⌘', mistake: '⚠', meaning: '≡', join: '⋈', howto: '★' } as Record<string, string>)[k] || '•'
}

const tiers = computed(() => {
    const by = (t: string) => groups.value.filter((g: any) => (g.tier || 'data') === t)
    return [
        { key: 'global',   label: 'Global',   desc: 'every agent learns from this', chip: 'bg-[#FEF3C7] text-[#B45309] border border-[#FDE68A]', groups: by('global') },
        { key: 'data',     label: 'By data',  desc: 'shared with everyone who has the same data source', chip: 'bg-[#EEF2FF] text-[#4F46E5] border border-[#C7D2FE]', groups: by('data') },
        { key: 'personal', label: 'Personal', desc: 'private to you', chip: 'bg-[#F5F3F0] text-[#78716C] border border-[#E7EAEE]', groups: by('personal') },
    ]
})

function scopeName(grp: any) {
    if (grp.scope_kind === 'org') return 'global · all agents'
    if (grp.scope_kind === 'user') return 'private'
    return grp.scope_kind
}
function preview(it: any) {
    const c = it.content || {}
    if (it.kind === 'mistake') return c.fix_shape || it.text || ''
    return c.template || c.meaning || it.text || ''
}

async function load() {
    try {
        const { data } = await useMyFetch<any>('/memory/shared', { method: 'GET' })
        const v: any = (data as any)?.value ?? data
        enabled.value = !!v?.enabled
        groups.value = Array.isArray(v?.groups) ? v.groups : []
    } catch (_) {
        enabled.value = false; groups.value = []
    } finally {
        loaded.value = true
    }
}

onMounted(load)
</script>
