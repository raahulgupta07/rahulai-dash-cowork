<template>
  <div class="bg-[#FBFBFC] h-full overflow-y-auto text-[#1c1e22]">
    <div class="max-w-[1120px] mx-auto px-6 md:px-8 py-6">

      <!-- breadcrumb (adapts to where we came from) -->
      <div class="flex items-center gap-1.5 text-[13px] text-[#6b7280]">
        <template v-if="context === 'plugins'">
          <NuxtLink to="/plugins" class="hover:text-[#1c1e22]">Plugins</NuxtLink>
          <Icon name="heroicons:chevron-right" class="w-3.5 h-3.5 text-[#9aa0aa]" />
          <NuxtLink to="/plugins?tab=departments" class="hover:text-[#1c1e22]">Departments</NuxtLink>
        </template>
        <template v-else>
          <NuxtLink to="/departments" class="hover:text-[#1c1e22]">Departments</NuxtLink>
        </template>
        <Icon name="heroicons:chevron-right" class="w-3.5 h-3.5 text-[#9aa0aa]" />
        <span class="text-[#1c1e22] font-medium">{{ name }}</span>
      </div>

      <!-- header / hero -->
      <div class="mt-6 flex items-start gap-4">
        <span class="w-14 h-14 rounded-xl grid place-items-center text-white shrink-0" :style="deptGradient">
          <Icon :name="icon" class="w-7 h-7" />
        </span>
        <div class="flex-1 min-w-0 pt-0.5">
          <div class="flex items-start justify-between gap-3">
            <div class="min-w-0">
              <h1 class="text-[23px] font-semibold tracking-tight truncate" style="font-family:'Spectral',ui-serif,Georgia,serif">{{ name }}</h1>
              <p class="mt-0.5 text-[14.5px] text-[#6b7280]">{{ meta.tagline }}</p>
            </div>
            <div class="shrink-0">
              <button @click="tryNow()"
                class="inline-flex items-center gap-1.5 rounded-lg bg-[#C2541E] text-white px-4 py-2 text-[13px] font-semibold hover:bg-[#A8330F]">
                <Icon name="heroicons:play" class="w-4 h-4" /> Try now
              </button>
            </div>
          </div>
        </div>
      </div>

      <!-- starter prompts band -->
      <div class="mt-6 rounded-2xl border border-[#E8C9B5] p-5 md:p-6"
        style="background: linear-gradient(140deg,#FBEFE4 0%,#F4E5DA 45%,#FFFFFF 100%);">
        <div class="flex flex-col items-center gap-2.5">
          <button v-for="(q, i) in meta.starters" :key="i" @click="tryNow(q)"
            class="group w-full max-w-[640px] flex items-center gap-2.5 rounded-full bg-white border border-[#E7EAEE] px-4 py-2.5 text-left hover:border-[#E8C9B5] transition-colors shadow-sm">
            <span class="w-4 h-4 rounded grid place-items-center text-white shrink-0" :style="deptGradient">
              <Icon :name="icon" class="w-3 h-3" />
            </span>
            <span class="text-[13px] font-bold text-[#C2541E] shrink-0">{{ name }}</span>
            <span class="text-[13.5px] text-[#1c1e22] min-w-0 flex-1">{{ q }}</span>
            <span class="w-6 h-6 rounded-full bg-[#F5F6F8] grid place-items-center shrink-0 group-hover:bg-[#EEE1D6]">
              <Icon name="heroicons:arrow-right" class="w-3.5 h-3.5 text-[#6b7280]" />
            </span>
          </button>
        </div>
      </div>

      <!-- description -->
      <p class="mt-6 text-[14px] leading-[1.75] text-[#6b7280]">{{ meta.description }}</p>

      <!-- Team -->
      <div class="mt-8">
        <h2 class="text-[16px] font-semibold">Team</h2>
        <p class="mt-0.5 text-[13px] text-[#9aa0aa]">how a {{ name }} run works</p>
        <div class="mt-3 flex flex-col sm:flex-row items-stretch gap-3">
          <div class="flex-1 rounded-2xl border border-[#E7EAEE] bg-white p-4">
            <div class="flex items-center gap-2">
              <span class="w-8 h-8 rounded-lg grid place-items-center text-white shrink-0" :style="deptGradient">
                <Icon name="heroicons:user-circle" class="w-5 h-5" />
              </span>
              <span class="text-[14px] font-semibold">Lead</span>
            </div>
            <p class="mt-2 text-[13px] text-[#6b7280] leading-relaxed">Reads your question, pulls connected data, runs the playbook, drafts the answer.</p>
          </div>
          <div class="hidden sm:flex items-center text-[#9aa0aa] shrink-0">
            <Icon name="heroicons:arrow-right" class="w-5 h-5" />
          </div>
          <div class="flex-1 rounded-2xl border border-[#E7EAEE] bg-white p-4">
            <div class="flex items-center gap-2">
              <span class="w-8 h-8 rounded-lg grid place-items-center text-white shrink-0" style="background: linear-gradient(135deg,#2F7D52,#1f5c3c)">
                <Icon name="heroicons:check-badge" class="w-5 h-5" />
              </span>
              <span class="text-[14px] font-semibold">Reviewer</span>
            </div>
            <p class="mt-2 text-[13px] text-[#6b7280] leading-relaxed">Checks figures against source data, tightens the draft, signs off the final answer.</p>
          </div>
        </div>
      </div>

      <!-- Skills (click a row → modal, stays on this screen) -->
      <div class="mt-8">
        <h2 class="text-[16px] font-semibold">Skills <span class="text-[#9aa0aa] font-normal">{{ skills.length }}</span></h2>
        <div class="mt-2 border-t border-[#E7EAEE]"></div>
        <div v-if="loadingSkills" class="py-6 text-[13px] text-[#9aa0aa]">Loading skills…</div>
        <div v-else-if="!skills.length" class="py-6 text-[13px] text-[#9aa0aa]">No skills in this department yet.</div>
        <template v-else>
          <div class="grid grid-cols-1 md:grid-cols-2 gap-x-8">
            <button v-for="s in visibleSkills" :key="s.id" type="button" @click="openSpec(s)"
              class="w-full text-left flex items-start gap-3 py-3 border-b border-[#EEF0F3] hover:bg-[#F5F6F8] rounded-lg px-2 -mx-2 transition-colors">
              <span class="w-9 h-9 rounded-[11px] bg-white border border-[#E7EAEE] grid place-items-center text-[#C2541E] shrink-0">
                <Icon :name="icon" class="w-5 h-5" />
              </span>
              <div class="min-w-0 flex-1">
                <div class="text-[14px] font-medium truncate">{{ s.name }}</div>
                <div class="text-[13px] text-[#6b7280] line-clamp-2">{{ s.description }}</div>
              </div>
              <Icon name="heroicons:arrow-right" class="w-3.5 h-3.5 text-[#9aa0aa] shrink-0 mt-1.5" />
            </button>
          </div>
          <button v-if="skills.length > 12" @click="showAllSkills = !showAllSkills"
            class="mt-3 text-[13px] font-medium text-[#C2541E] hover:text-[#A8330F]">
            {{ showAllSkills ? 'Show fewer' : `Show all ${skills.length}` }}
          </button>
        </template>
      </div>

      <!-- Works with -->
      <div v-if="dataSources.length" class="mt-8">
        <h2 class="text-[16px] font-semibold">Works with</h2>
        <div class="mt-2 border-t border-[#E7EAEE]"></div>
        <div class="flex items-center gap-3 py-3 border-b border-[#EEF0F3]" v-for="d in dataSources" :key="d.id">
          <span class="w-9 h-9 rounded-[11px] bg-white border border-[#E7EAEE] grid place-items-center overflow-hidden shrink-0">
            <DataSourceIcon :type="d.type" class="w-5 h-5" />
          </span>
          <div class="min-w-0 flex-1">
            <div class="text-[14px] font-medium truncate">{{ d.name }}</div>
            <div class="text-[13px] text-[#6b7280]">data agent</div>
          </div>
          <span class="shrink-0 inline-flex items-center gap-1.5 rounded-lg border border-[#CFE0CF] px-3 py-1 text-[12.5px] font-semibold text-[#2F6F4F] bg-[#EEF5EE]">
            <Icon name="heroicons:check" class="w-3.5 h-3.5" /> Connected
          </span>
        </div>
      </div>

    </div>

    <!-- ── SKILL SPEC MODAL (opens in place; ✕ closes, stays on page) ─────────── -->
    <div v-if="specSkill" class="fixed inset-0 z-[100] flex items-start justify-center p-4 sm:p-8 overflow-y-auto"
      @click.self="closeSpec">
      <div class="fixed inset-0 bg-black/40" @click="closeSpec" />
      <div class="relative w-full max-w-[720px] rounded-[16px] bg-white border border-[#E7EAEE] shadow-2xl mt-6">
        <!-- header -->
        <div class="flex items-start gap-3 p-6 pb-4">
          <span class="w-12 h-12 rounded-[13px] grid place-items-center shrink-0"
            style="background:linear-gradient(135deg,#FBEDE4,#F4E5DA);color:#C2541E">
            <Icon :name="icon" class="w-6 h-6" />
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
              <div v-else class="text-[13px] text-[#6b7280] whitespace-pre-line">{{ specSkill.description || 'No instructions available for this skill.' }}</div>
            </template>
          </div>
        </div>

        <!-- footer -->
        <div class="flex items-center justify-end gap-2 p-6 pt-4">
          <button type="button" :disabled="startingSkill" @click="tryNowSkill(specSkill)"
            class="inline-flex items-center gap-1.5 rounded-[9px] bg-[#C2541E] text-white px-[15px] py-[9px] text-[13.5px] font-semibold hover:bg-[#A8330F] disabled:opacity-70">
            <Icon :name="startingSkill ? 'heroicons:arrow-path' : 'heroicons:chat-bubble-left-right'" class="w-4 h-4" :class="{ 'animate-spin': startingSkill }" /> Try now
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import DataSourceIcon from '~/components/DataSourceIcon.vue'
import { DEPT_ICON, DEPT_META, deptFromSlug, deptSlug } from '~/composables/useDepartments'

const props = defineProps<{
  slug: string
  context: 'plugins' | 'departments'
}>()

const router = useRouter()

const name = ref('')
const icon = computed(() => DEPT_ICON[name.value] || 'heroicons:rectangle-group')
const meta = computed(() => DEPT_META[name.value] || { tagline: '', description: '', starters: [] })
const deptGradient = 'background: linear-gradient(135deg,#C2541E,#A8330F);'

interface Skill { id: string; name: string; description?: string; category?: string }
const skills = ref<Skill[]>([])
const loadingSkills = ref(true)
const showAllSkills = ref(false)
const visibleSkills = computed(() => showAllSkills.value ? skills.value : skills.value.slice(0, 12))

interface Ds { id: string; name: string; type: string }
const dataSources = ref<Ds[]>([])

// Flag guard (fail-soft off → /reports/new).
async function flagOn(): Promise<boolean> {
  try {
    const { data } = await useMyFetch<any[]>('/organization/hybrid-flags')
    const rows = (data.value as any[]) || []
    return !!rows.find((r) => r?.env_name === 'HYBRID_ORG_CHART')?.effective
  } catch { return false }
}

async function loadSkills() {
  loadingSkills.value = true
  try {
    const { data } = await useMyFetch<Skill[]>('/skills')
    const rows = (data.value as Skill[]) || []
    skills.value = rows.filter((s) => (s?.category || '').trim() === name.value)
  } catch { skills.value = [] } finally { loadingSkills.value = false }
}

async function loadDataSources() {
  try {
    const { data } = await useMyFetch<any>('/data_sources')
    const rows = (Array.isArray(data.value) ? data.value : (data.value?.items || [])) as any[]
    dataSources.value = rows
      .filter((r) => r?.id && r?.name)
      .map((r) => ({ id: r.id, name: r.name, type: r.type || r.connector_kind || 'spreadsheet' }))
  } catch { dataSources.value = [] }
}

function tryNow(question?: string) {
  const tag = `[${name.value}] `
  const text = question ? tag + question : tag
  startChat(text)
}
async function startChat(text: string) {
  try {
    const { data } = await useMyFetch<any>('/reports', { method: 'POST', body: { title: `${name.value} chat` } })
    const rid = (data.value as any)?.id
    if (rid) await navigateTo(`/reports/${rid}?prompt=${encodeURIComponent(text)}`)
  } catch { /* stay on the page */ }
}

// ── SKILL SPEC MODAL ─────────────────────────────────────────
const specSkill = ref<Skill | null>(null)
const skillMd = ref('')
const specLoading = ref(false)

async function openSpec(sk: Skill) {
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

// First sentence of the skill description → grounds the "use this skill" prompt.
function firstSentence(text?: string): string {
  const t = (text || '').trim()
  if (!t) return ''
  const m = t.match(/^.*?[.!?](\s|$)/)
  return (m ? m[0] : t).trim()
}

const startingSkill = ref(false)
async function tryNowSkill(sk: Skill) {
  if (startingSkill.value) return
  startingSkill.value = true
  try {
    const gist = firstSentence(sk.description)
    const text = `[${name.value}] use the ${sk.name} skill${gist ? ': ' + gist : ''}`
    const { data } = await useMyFetch<any>('/reports', { method: 'POST', body: { title: `${name.value} chat` } })
    const rid = (data.value as any)?.id
    if (rid) await navigateTo(`/reports/${rid}?prompt=${encodeURIComponent(text)}`)
  } catch { /* stay on the page */ } finally { startingSkill.value = false }
}

onMounted(async () => {
  if (!(await flagOn())) { router.replace('/reports/new'); return }
  const resolved = deptFromSlug(props.slug)
  if (!resolved) {
    router.replace(props.context === 'plugins' ? '/plugins?tab=departments' : '/departments')
    return
  }
  name.value = resolved
  // Normalize a case-variant slug to the canonical one in the URL.
  const base = props.context === 'plugins' ? '/plugins/department' : '/departments'
  if (props.slug !== deptSlug(resolved)) router.replace(`${base}/${deptSlug(resolved)}`)
  await Promise.all([loadSkills(), loadDataSources()])
})
</script>
