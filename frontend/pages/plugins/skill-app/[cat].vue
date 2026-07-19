<template>
  <div class="bg-[#FBFBFC] h-full overflow-y-auto text-[#1c1e22]">
    <div class="max-w-[1120px] mx-auto px-6 md:px-8 py-6">

      <!-- breadcrumb -->
      <div class="flex items-center gap-1.5 text-[13px] text-[#6b7280]">
        <NuxtLink to="/plugins" class="hover:text-[#1c1e22]">Plugins</NuxtLink>
        <Icon name="heroicons:chevron-right" class="w-3.5 h-3.5 text-[#9aa0aa]" />
        <NuxtLink to="/plugins?tab=skills" class="hover:text-[#1c1e22]">Skills</NuxtLink>
        <Icon name="heroicons:chevron-right" class="w-3.5 h-3.5 text-[#9aa0aa]" />
        <span class="text-[#1c1e22] font-medium truncate">{{ cat }}</span>
      </div>

      <div>

      <div v-if="loading" class="mt-10 flex items-center gap-2 text-[#9aa0aa]">
        <Icon name="heroicons:arrow-path" class="w-4 h-4 animate-spin" /> Loading app…
      </div>

      <template v-else>
        <!-- ── HEADER ─────────────────────────────────────────── -->
        <div class="mt-6 flex items-start gap-4">
          <span class="w-14 h-14 rounded-2xl grid place-items-center shrink-0 text-white"
            :style="{ background: cfg.grad, boxShadow:'0 6px 20px -8px rgba(0,0,0,.35)' }" v-html="cfg.icon"></span>
          <div class="flex-1 min-w-0 pt-0.5">
            <div class="flex items-start justify-between gap-3">
              <div class="min-w-0">
                <h1 class="text-[23px] font-semibold tracking-tight" style="font-family:'Spectral',ui-serif,Georgia,serif">{{ cat }} <span class="font-normal text-[#9aa0aa] text-[17px]">App</span></h1>
                <p class="mt-0.5 text-[14.5px] text-[#6b7280]">{{ cfg.tagline }}</p>
              </div>
              <div class="flex items-center gap-2 shrink-0">
                <button type="button"
                  class="inline-flex items-center gap-1.5 rounded-[9px] bg-[#C2541E] text-white px-[15px] py-[9px] text-[13.5px] font-semibold hover:bg-[#A8330F] disabled:opacity-70"
                  :disabled="startingChat" @click="tryNow()">
                  <Icon name="heroicons:chat-bubble-left-right" class="w-4 h-4" /> Try now
                </button>
              </div>
            </div>
          </div>
        </div>

        <!-- ── HERO: example prompts ──────────────────────────── -->
        <div class="mt-6 rounded-[18px] p-5 border border-[#E7EAEE]"
          style="background:linear-gradient(120deg,#efe7df,#e9e6f0)">
          <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <button v-for="(s, i) in starters" :key="i" type="button"
              :disabled="startingChat" @click="tryNow(s)"
              class="group text-left rounded-[13px] bg-white border border-[#E7EAEE] p-3.5 hover:border-[#E8C9B5] disabled:opacity-70 transition-colors">
              <div class="text-[11px] font-semibold uppercase tracking-wide text-[#C2541E]">{{ cat }}</div>
              <div class="mt-1.5 flex items-start gap-2">
                <span class="text-[13px] text-[#1c1e22] leading-snug flex-1">{{ s }}</span>
                <Icon name="heroicons:arrow-right" class="w-3.5 h-3.5 text-[#9aa0aa] group-hover:text-[#C2541E] shrink-0 mt-0.5" />
              </div>
            </button>
          </div>
        </div>

        <!-- ── DESCRIPTION ────────────────────────────────────── -->
        <p class="mt-6 text-[15px] text-[#6b7280] leading-relaxed max-w-[760px]">
          This app bundles {{ skills.length }} {{ cat }} skills. Your agent picks the right one automatically for
          each task — toggle any off to exclude it. Every skill is grounded on your connected data.
        </p>

        <!-- ── SKILLS ─────────────────────────────────────────── -->
        <div class="mt-8">
          <div class="flex items-baseline gap-2 pb-2.5 border-b border-[#E7EAEE]">
            <h2 class="text-[19px] font-semibold" style="font-family:'Spectral',ui-serif,Georgia,serif">Skills</h2>
            <span class="text-[#9aa0aa] text-[15px]">{{ skills.length }}</span>
            <button type="button" class="ml-auto text-[13px] font-semibold text-[#C2541E] hover:underline"
              @click="enableAll">Enable all</button>
          </div>

          <div v-if="!skills.length" class="mt-4 text-[13px] text-[#9aa0aa]">No skills in this app yet.</div>

          <div v-else class="mt-2">
            <button v-for="sk in skills" :key="sk.id" type="button"
              @click="openSpec(sk)"
              class="w-full text-left flex items-center gap-3 py-3 border-b border-[#EEF0F3] hover:bg-[#F5F6F8] rounded-lg px-2 -mx-2 transition-colors">
              <span class="w-[38px] h-[38px] rounded-[11px] grid place-items-center shrink-0"
                style="background:linear-gradient(135deg,#FBEDE4,#F4E5DA);color:#C2541E">
                <Icon name="heroicons:puzzle-piece" class="w-5 h-5" />
              </span>
              <div class="min-w-0 flex-1">
                <div class="text-[14px] font-semibold text-[#1c1e22] truncate">{{ sk.name }}</div>
                <div class="text-[13px] text-[#9aa0aa] truncate">{{ sk.description || 'No description' }}</div>
              </div>
              <span class="shrink-0" @click.stop>
                <button type="button" role="switch" :aria-checked="isEnabled(sk.id)"
                  @click="toggleSkill(sk)"
                  class="relative inline-flex h-[22px] w-[38px] items-center rounded-full transition-colors"
                  :class="isEnabled(sk.id) ? 'bg-[#C2541E]' : 'bg-[#D7DBE0]'">
                  <span class="inline-block h-[16px] w-[16px] rounded-full bg-white shadow transform transition-transform"
                    :class="isEnabled(sk.id) ? 'translate-x-[19px]' : 'translate-x-[3px]'" />
                </button>
              </span>
            </button>
          </div>
        </div>

        <!-- ── INFORMATION ────────────────────────────────────── -->
        <div class="mt-8">
          <h2 class="text-[19px] font-semibold pb-2.5 border-b border-[#E7EAEE]"
            style="font-family:'Spectral',ui-serif,Georgia,serif">Information</h2>
          <dl class="text-[13.5px]">
            <div v-for="row in infoRows" :key="row.k" class="flex py-[11px] border-b border-[#EEF0F3]">
              <dt class="w-[150px] shrink-0 text-[#9aa0aa]">{{ row.k }}</dt>
              <dd class="text-[#1c1e22] font-medium" :class="row.cls">{{ row.v }}</dd>
            </div>
          </dl>
        </div>
      </template>

      </div>
    </div>

    <!-- ── SPEC MODAL ───────────────────────────────────────── -->
    <div v-if="specSkill" class="fixed inset-0 z-[100] flex items-start justify-center p-4 sm:p-8 overflow-y-auto"
      @click.self="closeSpec">
      <div class="fixed inset-0 bg-black/40" @click="closeSpec" />
      <div class="relative w-full max-w-[720px] rounded-[16px] bg-white border border-[#E7EAEE] shadow-2xl mt-6">
        <!-- header -->
        <div class="flex items-start gap-3 p-6 pb-4">
          <span class="w-12 h-12 rounded-[13px] grid place-items-center shrink-0"
            style="background:linear-gradient(135deg,#FBEDE4,#F4E5DA);color:#C2541E">
            <Icon name="heroicons:puzzle-piece" class="w-6 h-6" />
          </span>
          <div class="min-w-0 flex-1 pt-0.5">
            <div class="flex items-center gap-2">
              <h2 class="text-[22px] font-semibold text-[#1c1e22] truncate" style="font-family:'Spectral',ui-serif,Georgia,serif">
                {{ specSkill.name }}
              </h2>
              <span class="text-[#9aa0aa] text-[17px]" style="font-family:'Spectral',ui-serif,Georgia,serif">Skill</span>
            </div>
            <p v-if="specSkill.description" class="text-[13.5px] text-[#6b7280] mt-0.5 line-clamp-2">{{ specSkill.description }}</p>
          </div>
          <div class="flex items-center gap-2 shrink-0">
            <button type="button" role="switch" :aria-checked="isEnabled(specSkill.id)"
              @click="toggleSkill(specSkill)"
              class="relative inline-flex h-[22px] w-[38px] items-center rounded-full transition-colors"
              :class="isEnabled(specSkill.id) ? 'bg-[#C2541E]' : 'bg-[#D7DBE0]'">
              <span class="inline-block h-[16px] w-[16px] rounded-full bg-white shadow transform transition-transform"
                :class="isEnabled(specSkill.id) ? 'translate-x-[19px]' : 'translate-x-[3px]'" />
            </button>
            <button type="button" @click="closeSpec" class="w-8 h-8 grid place-items-center rounded-lg text-gray-400 hover:bg-[#F5F6F8]">
              <Icon name="heroicons:x-mark" class="w-5 h-5" />
            </button>
          </div>
        </div>

        <!-- body -->
        <div class="px-6">
          <div class="text-[13px] font-semibold text-[#1c1e22] mb-2">Instructions</div>
          <div class="rounded-lg bg-[#F5F6F8] border border-[#E7EAEE] p-4 max-h-[55vh] overflow-y-auto">
            <div v-if="specLoading" class="flex items-center gap-2 text-[13px] text-[#9aa0aa]">
              <Icon name="heroicons:arrow-path" class="w-4 h-4 animate-spin" /> Loading…
            </div>
            <template v-else>
              <MDC v-if="skillMd" :value="skillMd" class="markdown-content" />
              <div v-else class="text-[13px] text-[#9aa0aa]">No SKILL.md body available.</div>
            </template>
          </div>
        </div>

        <!-- footer -->
        <div class="flex items-center justify-end gap-2 p-6 pt-4">
          <button type="button" :disabled="startingChat" @click="tryNow()"
            class="inline-flex items-center gap-1.5 rounded-[9px] bg-[#C2541E] text-white px-[15px] py-[9px] text-[13.5px] font-semibold hover:bg-[#A8330F] disabled:opacity-70">
            <Icon name="heroicons:chat-bubble-left-right" class="w-4 h-4" /> Try now
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, onBeforeUnmount } from 'vue'

definePageMeta({ auth: true, layout: 'default' })

interface SkillItem {
  id: string
  name: string
  description?: string
  category?: string
}

interface CatConfig {
  grad: string
  icon: string
  tagline: string
  starters: string[]
}

const route = useRoute()
const router = useRouter()
const toast = useToast()

const cat = computed(() => decodeURIComponent(String(route.params.cat || '')))

// ── CATEGORY CONFIG ──────────────────────────────────────────
const _svg = (path: string) =>
  `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" width="24" height="24">${path}</svg>`

const CONFIG: Record<string, CatConfig> = {
  'Analytics': {
    grad: 'linear-gradient(135deg,#C2541E,#A8330F)',
    icon: _svg('<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>'),
    tagline: 'Turn raw data into decisions your team can act on.',
    starters: ['Show me last month’s KPI trends', 'Which segment is growing fastest?', 'Build a dashboard from my data'],
  },
  'Analytics & BI': {
    grad: 'linear-gradient(135deg,#C2541E,#A8330F)',
    icon: _svg('<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>'),
    tagline: 'Self-serve BI — metrics, dashboards and drill-downs on demand.',
    starters: ['Summarize this quarter’s performance', 'Compare this year vs last year', 'What changed most week over week?'],
  },
  'Finance': {
    grad: 'linear-gradient(135deg,#2F7D52,#1f5c3c)',
    icon: _svg('<path d="M12 1v22M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/>'),
    tagline: 'Close faster, forecast sharper, report with confidence.',
    starters: ['Build a P&L for last quarter', 'Forecast next quarter revenue', 'Where did costs overrun budget?'],
  },
  'Operations': {
    grad: 'linear-gradient(135deg,#B4772E,#8a5a1f)',
    icon: _svg('<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>'),
    tagline: 'Keep the engine running — throughput, quality and cost under control.',
    starters: ['Where are the bottlenecks this week?', 'Show me on-time delivery rate', 'Which sites are underperforming?'],
  },
  'Marketing': {
    grad: 'linear-gradient(135deg,#B23A6E,#7d2249)',
    icon: _svg('<path d="M3 11l18-8v18L3 13v-2z"/><path d="M11.6 16.8A3 3 0 1 1 7 13.5"/>'),
    tagline: 'Grow demand — measure campaigns and double down on what works.',
    starters: ['Which campaign drove the most signups?', 'What’s our CAC by channel?', 'Show funnel conversion this month'],
  },
  'HR': {
    grad: 'linear-gradient(135deg,#5A4FCF,#3d349e)',
    icon: _svg('<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>'),
    tagline: 'People analytics — hiring, retention and headcount at a glance.',
    starters: ['What’s our attrition rate this year?', 'Show headcount by department', 'Where is time-to-hire slowest?'],
  },
  'People & HR': {
    grad: 'linear-gradient(135deg,#5A4FCF,#3d349e)',
    icon: _svg('<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>'),
    tagline: 'People analytics — hiring, retention and headcount at a glance.',
    starters: ['What’s our attrition rate this year?', 'Show headcount by department', 'Where is time-to-hire slowest?'],
  },
  'Sales': {
    grad: 'linear-gradient(135deg,#1F8A70,#12604d)',
    icon: _svg('<path d="M23 6l-9.5 9.5-5-5L1 18"/><path d="M17 6h6v6"/>'),
    tagline: 'Close more — pipeline health, win rates and forecast accuracy.',
    starters: ['What’s in the pipeline this quarter?', 'Which reps are ahead of quota?', 'Show win rate by stage'],
  },
  'IT': {
    grad: 'linear-gradient(135deg,#1F6F8B,#124a5e)',
    icon: _svg('<rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/>'),
    tagline: 'Keep systems healthy — tickets, uptime and spend in one view.',
    starters: ['Show open tickets by priority', 'What’s our mean time to resolve?', 'Where is cloud spend rising?'],
  },
  'Legal': {
    grad: 'linear-gradient(135deg,#6B5B4A,#463a2d)',
    icon: _svg('<path d="M12 3v18M3 7h18M6 7l-3 6a3 3 0 0 0 6 0L6 7zM18 7l-3 6a3 3 0 0 0 6 0l-3-6z"/>'),
    tagline: 'Contracts, matters and risk — tracked and searchable.',
    starters: ['How many contracts renew this quarter?', 'Show open matters by owner', 'Which agreements are past SLA?'],
  },
  'Product': {
    grad: 'linear-gradient(135deg,#7A4FCF,#54329e)',
    icon: _svg('<path d="M12 2l9 5v10l-9 5-9-5V7l9-5z"/><path d="M3.3 7L12 12l8.7-5M12 22V12"/>'),
    tagline: 'Ship what matters — adoption, retention and feature impact.',
    starters: ['Which features drive retention?', 'Show weekly active users', 'What’s the adoption of the new release?'],
  },
  'CX': {
    grad: 'linear-gradient(135deg,#C2541E,#8a3512)',
    icon: _svg('<path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/>'),
    tagline: 'Delight customers — satisfaction, response times and churn signals.',
    starters: ['What’s our current CSAT?', 'Show tickets by sentiment', 'Which accounts are at churn risk?'],
  },
  'Customer Experience': {
    grad: 'linear-gradient(135deg,#C2541E,#8a3512)',
    icon: _svg('<path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/>'),
    tagline: 'Delight customers — satisfaction, response times and churn signals.',
    starters: ['What’s our current CSAT?', 'Show tickets by sentiment', 'Which accounts are at churn risk?'],
  },
  'ESG': {
    grad: 'linear-gradient(135deg,#3E8E3E,#256025)',
    icon: _svg('<path d="M11 20A7 7 0 0 1 4 13c0-6 7-11 7-11s7 5 7 11a7 7 0 0 1-7 7z"/><path d="M11 20v-8"/>'),
    tagline: 'Sustainability metrics — emissions, compliance and impact.',
    starters: ['What’s our carbon footprint trend?', 'Show emissions by facility', 'Are we on track to targets?'],
  },
  'Documents': {
    grad: 'linear-gradient(135deg,#5C6570,#3a4148)',
    icon: _svg('<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M9 13h6M9 17h6"/>'),
    tagline: 'Understand and generate documents — grounded on your files.',
    starters: ['Summarize this document', 'Extract key figures from the report', 'Draft an exec summary'],
  },
  'fallback': {
    grad: 'linear-gradient(135deg,#8A8175,#5c554c)',
    icon: _svg('<path d="M20.5 11H19V7a2 2 0 0 0-2-2h-4V3.5a2.5 2.5 0 0 0-5 0V5H4a2 2 0 0 0-2 2v3.8h1.5a2.2 2.2 0 0 1 0 4.4H2V19a2 2 0 0 0 2 2h3.8v-1.5a2.2 2.2 0 0 1 4.4 0V21H17a2 2 0 0 0 2-2v-4h1.5a2.5 2.5 0 0 0 0-5z"/>'),
    tagline: 'Reusable playbooks your agents pick automatically',
    starters: ['Get started with a {cat} task', 'Summarize the latest {cat} data', 'What can this app do?'],
  },
}

const cfg = computed<CatConfig>(() => CONFIG[cat.value] || CONFIG.fallback)
const starters = computed(() => cfg.value.starters.map((s) => s.replace(/\{cat\}/g, cat.value)))

// ── STATE ────────────────────────────────────────────────────
const loading = ref(true)
const skills = ref<SkillItem[]>([])
const enabled = reactive<Record<string, boolean>>({})

const isEnabled = (id: string) => enabled[id] !== false

const infoRows = computed(() => [
  { k: 'Skills', v: `${skills.value.length} in this app`, cls: '' },
  { k: 'Capabilities', v: 'Interactive, Instructions', cls: '' },
  { k: 'Developer', v: 'CityAgent', cls: '' },
  { k: 'Scope', v: 'Global', cls: '' },
  { k: 'Status', v: '● Enabled', cls: 'text-[#2F7D52]' },
])

// ── LOAD ─────────────────────────────────────────────────────
async function load() {
  loading.value = true
  try {
    const { data } = await useMyFetch<SkillItem[]>('/api/skills', { method: 'GET' })
    const all = (data.value as SkillItem[]) || []
    const filtered = all.filter((s) => (s.category || 'General') === cat.value)
    filtered.sort((a, b) => (a.name || '').localeCompare(b.name || ''))
    skills.value = filtered
    for (const s of filtered) enabled[s.id] = true
  } catch {
    skills.value = []
  } finally {
    loading.value = false
  }
}
onMounted(load)

// ── TOGGLES ──────────────────────────────────────────────────
async function toggleSkill(sk: SkillItem) {
  const next = !isEnabled(sk.id)
  enabled[sk.id] = next
  const path = next ? `/api/skills/${sk.id}/activate` : `/api/skills/${sk.id}/deactivate`
  try {
    const { error } = await useMyFetch(path, { method: 'POST' })
    if (error?.value) throw error.value
  } catch {
    enabled[sk.id] = !next // revert
    toast.add({ title: next ? 'Failed to enable skill' : 'Failed to disable skill', color: 'red' })
  }
}

async function enableAll() {
  for (const s of skills.value) {
    enabled[s.id] = true
    // fire-and-forget, fail-soft
    useMyFetch(`/api/skills/${s.id}/activate`, { method: 'POST' }).catch(() => {})
  }
}

// ── SPEC MODAL ───────────────────────────────────────────────
const specSkill = ref<SkillItem | null>(null)
const skillMd = ref('')
const specLoading = ref(false)

async function openSpec(sk: SkillItem) {
  specSkill.value = sk
  skillMd.value = ''
  specLoading.value = true
  try {
    const { data } = await useMyFetch<any>(`/api/skills/${sk.id}`, { method: 'GET' })
    skillMd.value = (data.value as any)?.skill_md || ''
  } catch {
    skillMd.value = ''
  } finally {
    specLoading.value = false
  }
}

function closeSpec() {
  specSkill.value = null
  skillMd.value = ''
}

function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape' && specSkill.value) closeSpec()
}
onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))

// ── TRY NOW ──────────────────────────────────────────────────
const startingChat = ref(false)
async function tryNow(prompt?: string) {
  if (startingChat.value) return
  startingChat.value = true
  try {
    const { data } = await useMyFetch<any>('/reports', {
      method: 'POST',
      body: { title: 'untitled report', files: [], data_sources: [] },
    })
    const rid = (data.value as any)?.id
    if (rid) await router.push({ path: '/reports/' + rid, query: prompt ? { q: prompt } : {} })
  } finally {
    startingChat.value = false
  }
}
</script>
