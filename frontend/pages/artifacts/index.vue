<template>
  <!--
    Artifacts gallery — every generated output (dashboards / decks / etc.)
    across all reports, one place. Self-contained (no child components -> no
    Nuxt auto-import restart). Fail-soft: a 404 (flag off) degrades to an
    empty state, never a crash. Read-only; click a card -> open its report.
  -->
  <div class="flex justify-center px-6 md:px-8 text-sm bg-[#FBFBFC] h-full overflow-y-auto">
    <div class="w-full max-w-[1120px] py-6 text-[#1c1e22]">

      <!-- Header -->
      <div class="mb-2">
        <h1
          class="text-[32px] font-medium text-[#1c1e22] tracking-tight"
          style="font-family: 'Spectral', ui-serif, Georgia, serif"
        >
          Workspace
        </h1>
        <p class="mt-2 text-[#6b7280] leading-relaxed max-w-2xl">
          Every dashboard, deck and output the agent has generated — collected in one place.
        </p>
      </div>

      <!-- Search (full-width, own line) -->
      <div class="relative mt-4 mb-4">
        <UIcon
          name="i-heroicons-magnifying-glass"
          class="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-[#9aa0aa]"
        />
        <input
          v-model="search"
          type="text"
          placeholder="Search artifacts"
          class="w-full pl-10 pr-3 py-2.5 text-[13px] rounded-xl border border-[#E7EAEE] bg-white text-[#1c1e22] placeholder:text-[#9aa0aa] focus:outline-none focus:border-[#C2541E] transition-colors"
        />
      </div>

      <!-- Type filter (shared pill style) -->
      <div class="flex items-center gap-2 flex-wrap mb-5">
        <button
          v-for="f in typeFilters"
          :key="f.key"
          @click="activeType = f.key"
          class="px-3.5 py-1.5 rounded-full text-[13px] font-medium border transition-colors"
          :class="activeType === f.key
            ? 'bg-[#C2541E] text-white border-[#C2541E]'
            : 'bg-white text-[#565b64] border-[#E7EAEE] hover:bg-[#F5F6F8]'"
        >
          {{ f.label }}
          <span
            class="ms-1.5"
            :class="activeType === f.key ? 'text-white/80' : 'text-[#9aa0aa]'"
          >{{ countFor(f.key) }}</span>
        </button>
      </div>

      <!-- Loading -->
      <div v-if="loading" class="flex flex-col items-center justify-center py-20">
        <Spinner class="h-4 w-4 text-[#9aa0aa]" />
        <p class="text-sm text-[#6b7280] mt-2">Loading artifacts…</p>
      </div>

      <!-- Empty -->
      <div
        v-else-if="filtered.length === 0"
        class="flex flex-col items-center justify-center py-24 text-center"
      >
        <UIcon name="i-heroicons-squares-2x2" class="w-10 h-10 text-[#9aa0aa] mb-3" />
        <p class="text-[15px] text-[#1c1e22] font-medium">No artifacts yet</p>
        <p class="text-[13px] text-[#9aa0aa] mt-1 max-w-sm">
          Generate a dashboard, deck or report inside a task and it shows up here.
        </p>
      </div>

      <!-- Grid -->
      <div v-else>
        <!-- All: grouped into folders by type -->
        <template v-if="activeType === 'all'">
          <div v-for="g in groups" :key="g.key">
            <!-- folder header -->
            <div class="flex items-center gap-2 mt-6 mb-3">
              <span class="text-[12px] font-bold uppercase tracking-[0.08em] text-[#9aa0aa]">{{ g.name }}</span>
              <span class="text-[11px] px-2 py-0.5 rounded-full bg-[#EEF0F3] text-[#6b7280]">{{ g.items.length }}</span>
            </div>
            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
              <button
                v-for="a in g.items"
                :key="a.id"
                @click="navigateTo('/reports/' + a.report_id)"
                class="group flex flex-col rounded-2xl border border-[#E7EAEE] bg-white overflow-hidden hover:border-[#9aa0aa] hover:shadow-sm transition-all text-start"
              >
                <!-- Preview band (uniform page-peek + summary across all types) -->
                <div class="relative h-[112px] w-full shrink-0 bg-[#F5F6F8] flex justify-center pt-3.5 overflow-hidden">
                  <span
                    v-if="liveArtifactsEnabled && isLiveMode(a.mode) && bucketOf(a.mode) === 'dashboards'"
                    class="absolute top-2 end-2 z-10 flex items-center gap-1 text-[8px] font-extrabold tracking-wider text-[#A8330F] bg-white/85 border border-[#E8C9B5] rounded-full px-1.5 py-0.5"
                  ><span class="w-1.5 h-1.5 rounded-full bg-[#C2541E] animate-pulse"></span>LIVE</span>
                  <span class="absolute top-2 start-2.5 z-10 w-7 h-7 rounded-lg flex items-center justify-center text-white text-[8px] font-extrabold shadow" :class="badgeBg(a.mode)">{{ badgeText(a.mode) }}</span>
                  <div class="w-[168px] bg-white border border-[#E7EAEE] border-b-0 rounded-t-md shadow-sm px-3 pt-2.5">
                    <div class="text-[8.5px] font-extrabold uppercase tracking-wider mb-1" :class="badgeInk(a.mode)">{{ peekLabel(a.mode) }}</div>
                    <div class="text-[11px] leading-[1.55] text-[#1c1e22] line-clamp-5" style="font-family: 'Spectral', ui-serif, Georgia, serif">{{ peekText(a) }}</div>
                  </div>
                  <div class="absolute bottom-0 left-0 right-0 h-6 bg-gradient-to-t from-[#F5F6F8] to-transparent"></div>
                </div>

                <!-- Body (uniform) -->
                <div class="p-3 flex flex-col gap-1.5 flex-1">
                  <span class="text-[13.5px] font-semibold text-[#1c1e22] leading-snug line-clamp-2 min-h-[37px]">{{ a.title || 'Untitled artifact' }}</span>
                  <div class="flex items-center gap-1.5 text-[11px] text-[#9aa0aa] mt-auto min-w-0">
                    <span class="text-[8.5px] font-extrabold uppercase tracking-wide px-1.5 py-0.5 rounded text-white shrink-0" :class="chipClass(a.mode)">{{ modeLabel(a.mode) }}</span>
                    <span class="truncate">{{ a.report_title || 'report' }}</span>
                    <span class="shrink-0 ms-auto">{{ timeAgo(a.updated_at || a.created_at) }}</span>
                  </div>
                </div>
              </button>
            </div>
          </div>
        </template>

        <!-- Specific type: one flat grid, no folder headers -->
        <div v-else class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <button
            v-for="a in filtered"
            :key="a.id"
            @click="navigateTo('/reports/' + a.report_id)"
            class="group flex flex-col rounded-2xl border border-[#E7EAEE] bg-white overflow-hidden hover:border-[#9aa0aa] hover:shadow-sm transition-all text-start"
          >
            <div class="relative h-[112px] w-full shrink-0 bg-[#F5F6F8] flex justify-center pt-3.5 overflow-hidden">
              <span
                v-if="liveArtifactsEnabled && isLiveMode(a.mode) && bucketOf(a.mode) === 'dashboards'"
                class="absolute top-2 end-2 z-10 flex items-center gap-1 text-[8px] font-extrabold tracking-wider text-[#A8330F] bg-white/85 border border-[#E8C9B5] rounded-full px-1.5 py-0.5"
              ><span class="w-1.5 h-1.5 rounded-full bg-[#C2541E] animate-pulse"></span>LIVE</span>
              <span class="absolute top-2 start-2.5 z-10 w-7 h-7 rounded-lg flex items-center justify-center text-white text-[8px] font-extrabold shadow" :class="badgeBg(a.mode)">{{ badgeText(a.mode) }}</span>
              <div class="w-[168px] bg-white border border-[#E7EAEE] border-b-0 rounded-t-md shadow-sm px-3 pt-2.5">
                <div class="text-[8.5px] font-extrabold uppercase tracking-wider mb-1" :class="badgeInk(a.mode)">{{ peekLabel(a.mode) }}</div>
                <div class="text-[11px] leading-[1.55] text-[#1c1e22] line-clamp-5" style="font-family: 'Spectral', ui-serif, Georgia, serif">{{ peekText(a) }}</div>
              </div>
              <div class="absolute bottom-0 left-0 right-0 h-6 bg-gradient-to-t from-[#F5F6F8] to-transparent"></div>
            </div>

            <div class="p-3 flex flex-col gap-1.5 flex-1">
              <span class="text-[13.5px] font-semibold text-[#1c1e22] leading-snug line-clamp-2 min-h-[37px]">{{ a.title || 'Untitled artifact' }}</span>
              <div class="flex items-center gap-1.5 text-[11px] text-[#9aa0aa] mt-auto min-w-0">
                <span class="text-[8.5px] font-extrabold uppercase tracking-wide px-1.5 py-0.5 rounded text-white shrink-0" :class="chipClass(a.mode)">{{ modeLabel(a.mode) }}</span>
                <span class="truncate">{{ a.report_title || 'report' }}</span>
                <span class="shrink-0 ms-auto">{{ timeAgo(a.updated_at || a.created_at) }}</span>
              </div>
            </div>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import Spinner from '@/components/Spinner.vue'

definePageMeta({
  layout: 'default',
  auth: true,
})

interface Artifact {
  id: string
  report_id: string
  report_title?: string
  title?: string
  mode: string
  status?: string
  has_preview?: boolean
  created_at?: string
  updated_at?: string
}

const loading = ref(true)
const artifacts = ref<Artifact[]>([])
const search = ref('')
const activeType = ref('all')

// HYBRID_LIVE_ARTIFACTS — gates the "Live" pill on dashboard cards. Fail-soft:
// flag off / fetch fails → OFF → no pill. Read like composables/useAppNav.ts.
const liveArtifactsEnabled = ref(false)
async function loadLiveArtifactsFlag() {
  try {
    const { data } = await useMyFetch<any[]>('/api/organization/hybrid-flags')
    const rows = (data.value as any[]) || []
    const row = rows.find(r => r?.env_name === 'HYBRID_LIVE_ARTIFACTS')
    liveArtifactsEnabled.value = !!row?.effective
  } catch {
    liveArtifactsEnabled.value = false
  }
}

// A live-backed artifact = a dashboard (page/dashboard) or an explore analysis.
function isLiveMode(mode: string): boolean {
  const m = (mode || '').toLowerCase()
  return m === 'page' || m === 'dashboard' || m === 'explore'
}

const typeFilters = [
  { key: 'all', label: 'All', icon: 'i-heroicons-squares-2x2' },
  { key: 'reports', label: 'Reports', icon: 'i-heroicons-document-text' },
  { key: 'dashboards', label: 'Dashboards', icon: 'i-heroicons-chart-bar-square' },
  { key: 'presentations', label: 'Presentations', icon: 'i-heroicons-presentation-chart-bar' },
  { key: 'spreadsheets', label: 'Spreadsheets', icon: 'i-heroicons-table-cells' },
]

// Map each artifact's `mode` into one of the 4 gallery buckets.
// Real modes seen from GET /artifacts: 'page' (dashboard), 'slides' (deck),
// 'explore' (analysis). Spreadsheets (xlsx/workbook) have no artifact mode today
// so that bucket is a graceful count=0 empty-state; anything unclassified
// (explore/report/unknown) falls into Reports so nothing drops out of "All".
function bucketOf(mode: string): string {
  const m = (mode || '').toLowerCase()
  if (m === 'slides' || m === 'deck') return 'presentations'
  if (m === 'page' || m === 'dashboard') return 'dashboards'
  if (m === 'xlsx' || m === 'workbook' || m === 'excel' || m === 'sheet' || m === 'spreadsheet') return 'spreadsheets'
  return 'reports'
}

function asArray(data: any): any[] {
  return Array.isArray(data) ? data : (data?.items || [])
}

function modeLabel(mode: string): string {
  if (mode === 'slides') return 'Deck'
  if (mode === 'explore') return 'Explore'
  return 'Dashboard'
}

// Meta chip color by type bucket (explore = neutral gray).
function chipClass(mode: string): string {
  const b = bucketOf(mode)
  if (b === 'dashboards') return 'bg-[#C2541E]'
  if (b === 'presentations') return 'bg-[#D9730D]'
  if (b === 'spreadsheets') return 'bg-[#1F9D57]'
  return (mode || '').toLowerCase() === 'explore' ? 'bg-[#6b7280]' : 'bg-[#3B7AF0]'
}

// Unified card band = colored type badge + page-peek label + a real summary
// line drawn ONLY from API fields (never invented numbers).
function badgeBg(mode: string): string {
  const b = bucketOf(mode)
  if (b === 'dashboards') return 'bg-[#C2541E]'
  if (b === 'presentations') return 'bg-[#D9730D]'
  if (b === 'spreadsheets') return 'bg-[#1F9D57]'
  return 'bg-[#3B7AF0]'
}
function badgeInk(mode: string): string {
  const b = bucketOf(mode)
  if (b === 'dashboards') return 'text-[#C2541E]'
  if (b === 'presentations') return 'text-[#D9730D]'
  if (b === 'spreadsheets') return 'text-[#1F9D57]'
  return 'text-[#3B7AF0]'
}
function badgeText(mode: string): string {
  const b = bucketOf(mode)
  if (b === 'dashboards') return 'DB'
  if (b === 'presentations') return 'PPT'
  if (b === 'spreadsheets') return 'XLS'
  return 'DOC'
}
function peekLabel(mode: string): string {
  const b = bucketOf(mode)
  if (b === 'dashboards') return 'Dashboard'
  if (b === 'presentations') return 'Slide deck'
  if (b === 'spreadsheets') return 'Excel workbook'
  return 'Document'
}
function peekText(a: any): string {
  const req = (a?.report_title || '').trim()
  const t = (a?.title || '').trim()
  if (req && t && req.toLowerCase() !== t.toLowerCase()) return `${t} — ${req}`
  return t || req || 'Generated output'
}

function countFor(key: string): number {
  if (key === 'all') return artifacts.value.length
  return artifacts.value.filter(a => bucketOf(a.mode) === key).length
}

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

const filtered = computed(() => {
  const q = search.value.trim().toLowerCase()
  return artifacts.value.filter(a => {
    if (activeType.value !== 'all' && bucketOf(a.mode) !== activeType.value) return false
    if (!q) return true
    return `${a.title || ''} ${a.report_title || ''}`.toLowerCase().includes(q)
  })
})

// When "All" is active: group the filtered artifacts into folders by type,
// in a fixed order, dropping any empty group.
const TYPE_ORDER = [
  { key: 'dashboards', name: 'Dashboards' },
  { key: 'presentations', name: 'Presentations' },
  { key: 'reports', name: 'Reports' },
  { key: 'spreadsheets', name: 'Spreadsheets' },
]
const groups = computed(() =>
  TYPE_ORDER
    .map(t => ({ ...t, items: filtered.value.filter(a => bucketOf(a.mode) === t.key) }))
    .filter(g => g.items.length > 0)
)

async function load() {
  loading.value = true
  try {
    const resp = await useMyFetch('/artifacts', { method: 'GET' })
    if ((resp as any)?.error?.value) {
      artifacts.value = []
      return
    }
    artifacts.value = asArray((resp as any)?.data?.value)
  } catch {
    artifacts.value = []
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadLiveArtifactsFlag()
  load()
})
</script>
