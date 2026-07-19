<template>
  <div class="bg-[#FBFBFC] h-full overflow-y-auto text-[#1c1e22]">
    <div class="max-w-[1120px] mx-auto px-6 md:px-8 py-6">

      <!-- breadcrumb -->
      <div class="flex items-center gap-1.5 text-[13px] text-[#6b7280]">
        <NuxtLink to="/plugins" class="hover:text-[#1c1e22]">Plugins</NuxtLink>
        <Icon name="heroicons:chevron-right" class="w-3.5 h-3.5 text-[#9aa0aa]" />
        <NuxtLink to="/plugins?tab=skills" class="hover:text-[#1c1e22]">Skills</NuxtLink>
        <Icon name="heroicons:chevron-right" class="w-3.5 h-3.5 text-[#9aa0aa]" />
        <template v-if="category">
          <NuxtLink :to="`/plugins/skill-app/${encodeURIComponent(category)}`" class="hover:text-[#1c1e22]">{{ category }}</NuxtLink>
          <Icon name="heroicons:chevron-right" class="w-3.5 h-3.5 text-[#9aa0aa]" />
        </template>
        <span class="text-[#1c1e22] font-medium truncate">{{ name }}</span>
      </div>

      <div>
      <div v-if="loading" class="mt-10 flex items-center gap-2 text-[#9aa0aa]">
        <Icon name="heroicons:arrow-path" class="w-4 h-4 animate-spin" /> Loading skill…
      </div>

      <template v-else>
        <!-- ── HEADER ─────────────────────────────────────────── -->
        <div class="mt-6 flex items-start gap-4">
          <span class="w-14 h-14 rounded-2xl grid place-items-center shrink-0"
            style="background:linear-gradient(135deg,#FBEDE4,#F4E5DA);color:#C2541E;box-shadow:0 6px 20px -8px rgba(194,84,30,.35);border:1px solid #EEDDD0">
            <Icon name="heroicons:puzzle-piece" class="w-8 h-8" />
          </span>
          <div class="flex-1 min-w-0 pt-0.5">
            <div class="flex items-start justify-between gap-3">
              <div class="min-w-0">
                <h1 class="text-[23px] font-semibold tracking-tight" style="font-family:'Spectral',ui-serif,Georgia,serif">{{ name }} <span class="font-normal text-[#9aa0aa] text-[17px]">Skill</span></h1>
                <p class="mt-0.5 text-[14.5px] text-[#6b7280]">{{ description }}</p>
              </div>
              <div class="flex items-center gap-2 shrink-0">
                <span :class="statusPillClass" class="px-2.5 py-1 rounded-full text-[11px] font-bold uppercase tracking-wide">{{ statusLabel }}</span>
                <button type="button"
                  class="inline-flex items-center gap-1.5 rounded-[9px] bg-[#C2541E] text-white px-[15px] py-[9px] text-[13.5px] font-semibold hover:bg-[#A8330F] disabled:opacity-70"
                  :disabled="startingChat" @click="tryNow">
                  <Icon name="heroicons:chat-bubble-left-right" class="w-4 h-4" /> Try now
                </button>
              </div>
            </div>
          </div>
        </div>

        <!-- ── HOW TO USE callout ─────────────────────────────── -->
        <div class="mt-6 rounded-[18px] p-5 border border-[#E7EAEE] flex items-center gap-3.5"
          style="background:linear-gradient(120deg,#efe7df,#e9e6f0)">
          <span class="w-10 h-10 rounded-[11px] bg-white/70 grid place-items-center text-[#C2541E] shrink-0">
            <Icon name="heroicons:sparkles" class="w-[22px] h-[22px]" />
          </span>
          <div class="min-w-0">
            <div class="text-[14px] font-semibold text-[#1c1e22]">Used automatically</div>
            <div class="text-[13px] text-[#6b7280]">Ask in any chat or report — the agent picks this skill when the task fits. No setup needed.</div>
          </div>
          <button type="button" :disabled="startingChat" @click="tryNow"
            class="ml-auto shrink-0 inline-flex items-center gap-1.5 rounded-lg bg-white border border-[#E7EAEE] px-3.5 py-2 text-[13px] font-semibold text-[#1c1e22] hover:border-[#E8C9B5]">
            Try now <Icon name="heroicons:arrow-right" class="w-3.5 h-3.5" />
          </button>
        </div>

        <!-- ── INSTRUCTIONS (SKILL.md) ────────────────────────── -->
        <div class="mt-8">
          <div class="flex items-baseline gap-2 pb-2.5 border-b border-[#E7EAEE]">
            <h2 class="text-[19px] font-semibold" style="font-family:'Spectral',ui-serif,Georgia,serif">Instructions</h2>
          </div>
          <div class="mt-3 rounded-[14px] border border-[#E7EAEE] bg-[#F5F6F8] p-5 max-h-[60vh] overflow-y-auto">
            <MDC v-if="skillMd" :value="skillMd" class="markdown-content" />
            <div v-else class="text-[13px] text-[#9aa0aa]">No SKILL.md body available for this skill.</div>
          </div>
        </div>

        <!-- ── INFORMATION ────────────────────────────────────── -->
        <div class="mt-8">
          <h2 class="text-[19px] font-semibold pb-2.5 border-b border-[#E7EAEE]"
            style="font-family:'Spectral',ui-serif,Georgia,serif">Information</h2>
          <dl class="text-[13.5px]">
            <div v-for="row in infoRows" :key="row.k" class="flex py-[11px] border-b border-[#EEF0F3]">
              <dt class="w-[150px] shrink-0 text-[#9aa0aa]">{{ row.k }}</dt>
              <dd class="text-[#1c1e22] font-medium">{{ row.v }}</dd>
            </div>
          </dl>
        </div>
      </template>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'

definePageMeta({ auth: true, layout: 'default' })

const route = useRoute()
const router = useRouter()
const id = computed(() => String(route.params.id || ''))

const detail = ref<any>(null)
const loading = ref(true)

const name = computed(() => detail.value?.name || 'Skill')
const description = computed(() => detail.value?.description || '')
const skillMd = computed(() => detail.value?.skill_md || '')
const category = computed(() => detail.value?.category || '')

const scopeLabel = computed(() => {
  const s = (detail.value?.scope || 'personal').toLowerCase()
  if (s === 'org' || s === 'organization') return 'Organization'
  if (s === 'global') return 'Global'
  return 'Personal'
})
const status = computed(() => (detail.value?.status || 'active').toLowerCase())
const statusLabel = computed(() => {
  if (status.value === 'active') return 'Enabled'
  if (status.value === 'archived') return 'Archived'
  return status.value.charAt(0).toUpperCase() + status.value.slice(1)
})
const statusPillClass = computed(() => {
  if (status.value === 'active') return 'bg-[#EAF6EE] text-[#2F7D52]'
  if (status.value === 'archived') return 'bg-gray-100 text-gray-500'
  return 'bg-[#FBEDE4] text-[#A8330F]'
})
const updatedLabel = computed(() => {
  const iso = detail.value?.valid_at
  if (!iso) return '—'
  try { return new Date(iso).toLocaleDateString() } catch { return String(iso) }
})
const infoRows = computed(() => {
  const rows = [
    { k: 'Capabilities', v: 'Interactive, Instructions' },
    { k: 'Developer', v: 'CityAgent' },
  ]
  if (category.value) rows.push({ k: 'Category', v: category.value })
  rows.push({ k: 'Scope', v: scopeLabel.value })
  rows.push({ k: 'Status', v: statusLabel.value })
  rows.push({ k: 'Updated', v: updatedLabel.value })
  return rows
})

// Try now → start a fresh chat where the skill applies.
const startingChat = ref(false)
async function tryNow() {
  if (startingChat.value) return
  startingChat.value = true
  try {
    const { data } = await useMyFetch<any>('/reports', {
      method: 'POST',
      body: { title: 'untitled report', files: [], data_sources: [] },
    })
    const rid = (data.value as any)?.id
    if (rid) await router.push(`/reports/${rid}`)
  } finally {
    startingChat.value = false
  }
}

async function load() {
  loading.value = true
  try {
    const { data } = await useMyFetch<any>(`/api/skills/${id.value}`, { method: 'GET' })
    detail.value = data.value || null
  } catch { detail.value = null } finally { loading.value = false }
}
onMounted(load)
</script>
