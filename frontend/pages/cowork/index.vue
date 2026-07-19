<template>
  <div class="h-full flex flex-col">
    <!-- Feature-off (fail-soft) -->
    <div v-if="featureOff" class="max-w-2xl mx-auto px-6 py-16 text-center">
      <UIcon name="i-heroicons-rectangle-stack" class="w-7 h-7 text-[#9aa0aa] mx-auto mb-2" />
      <p class="text-sm text-[#6b6b6b]">Cowork is not enabled on this server.</p>
    </div>

    <!-- The left rail (New task · Projects · History + the Chat|Cowork toggle) is
         the shared ChatHistoryRail, rendered by layouts/default.vue on /cowork.
         This page owns only the center + right panels. -->
    <div v-else class="flex-1 flex min-h-0">
      <!-- ================= CENTER: empty state + composer ================= -->
      <main class="flex-1 min-w-0 flex flex-col">
        <div class="flex-1 flex items-center justify-center px-6">
          <div class="max-w-xl text-center">
            <div class="text-[30px] text-[#C2541E] leading-none mb-3">✳</div>
            <h1 class="text-[26px] font-semibold text-[#1c1e22] mb-2" style="font-family: ui-serif, Georgia, serif">
              What should CityAgent get done?
            </h1>
            <p class="text-sm text-[#6b7280]">
              Describe an outcome. It plans the steps, checks in with you at the approval gate,
              dispatches a workforce, and delivers files.
            </p>
          </div>
        </div>

        <div class="px-6 pb-6">
          <div class="max-w-2xl mx-auto">
            <!-- Unified composer (one component everywhere). Cowork launcher just
                 mounts PromptBoxV2 in Work mode; it self-creates the report + routes. -->
            <PromptBoxV2 :initialMode="'cowork'" />
          </div>
          <p class="text-center text-[11px] text-[#9E978A] mt-2">
            CityAgent can make mistakes — double-check results.
          </p>
        </div>
      </main>

      <!-- ================= RIGHT: Progress · Outputs · Context ================= -->
      <aside class="w-[300px] shrink-0 border-l border-[#E7EAEE] bg-white flex flex-col p-4 gap-3 overflow-y-auto">
        <div class="rounded-xl border border-[#E7EAEE] p-3.5">
          <div class="text-[14px] font-semibold text-[#1c1e22] mb-1">Progress</div>
          <p class="text-[12px] text-[#6b7280]">Steps appear here once a task starts.</p>
        </div>
        <div class="rounded-xl border border-[#E7EAEE] p-3.5">
          <div class="text-[14px] font-semibold text-[#1c1e22] mb-1">Outputs</div>
          <p class="text-[12px] text-[#6b7280]">Delivered files show up here.</p>
        </div>
        <div class="rounded-xl border border-[#E7EAEE] p-3.5">
          <div class="text-[14px] font-semibold text-[#1c1e22] mb-1">Context</div>
          <p class="text-[12px] text-[#6b7280]">Sources, tools & decisions log here.</p>
        </div>
        <p class="text-[11px] text-[#9E978A] px-1">
          The live Progress / Outputs / Context board opens when you start a task.
        </p>
      </aside>
    </div>

    <!-- New project modal (Phase 5, HYBRID_INSIGHTS_WORK_UNIFY + HYBRID_PROJECTS) -->
    <div v-if="newProjectModalOpen" class="fixed inset-0 z-50 flex items-center justify-center bg-black/30 px-4" @click.self="closeNewProjectModal">
      <div class="w-full max-w-md rounded-2xl bg-white shadow-xl p-5">
        <div class="text-[15px] font-semibold text-[#1c1e22] mb-3">New project</div>
        <template v-if="!newProjectId">
          <label class="block text-[11px] font-semibold text-[#6b7280] mb-1">Name</label>
          <input v-model="newProjectName" type="text" class="w-full rounded-lg border border-[#E7EAEE] px-3 py-2 text-[13px] mb-3" placeholder="e.g. Q3 board deck" />
          <label class="block text-[11px] font-semibold text-[#6b7280] mb-1">Notes (optional)</label>
          <textarea v-model="newProjectNotes" rows="3" class="w-full rounded-lg border border-[#E7EAEE] px-3 py-2 text-[13px] mb-1" placeholder="What is this project for?" />
        </template>
        <template v-else>
          <p class="text-[12px] text-[#6b7280] mb-2">"{{ newProjectName }}" created. Add files now, or skip and attach them later.</p>
          <input type="file" multiple class="block w-full text-[12px] mb-2" @change="onNewProjectFileInput" />
          <ul v-if="newProjectFiles.length" class="mb-2 space-y-1">
            <li v-for="f in newProjectFiles" :key="f.name" class="flex items-center gap-1.5 text-[11px] text-[#6b7280]">
              <Spinner v-if="f.status === 'uploading'" class="w-3 h-3 text-[#C2541E]" />
              <UIcon v-else-if="f.status === 'uploaded'" name="i-heroicons-check-circle" class="w-3.5 h-3.5 text-[#C2541E]" />
              <UIcon v-else name="i-heroicons-x-circle" class="w-3.5 h-3.5 text-red-500" />
              <span class="truncate">{{ f.name }}</span>
            </li>
          </ul>
        </template>
        <div class="flex items-center justify-end gap-2 mt-2">
          <button v-if="!newProjectId" class="rounded-lg border border-[#E1D8C7] px-3 py-1.5 text-[12px] font-semibold text-[#1c1e22]" @click="closeNewProjectModal">Cancel</button>
          <button v-if="!newProjectId" class="rounded-lg bg-[#C2541E] text-white px-3 py-1.5 text-[12px] font-semibold disabled:opacity-40" :disabled="!newProjectName.trim() || creatingProject" @click="createProject">Create</button>
          <button v-else class="rounded-lg bg-[#C2541E] text-white px-3 py-1.5 text-[12px] font-semibold" @click="closeNewProjectModal">Done</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import PromptBoxV2 from '@/components/prompt/PromptBoxV2.vue'
// Cowork launcher (hybrid HYBRID_COWORK). Fail-soft: renders a disabled state
// when the flag is off. Creates a mode='cowork' report and routes into the
// existing report experience (which carries the live workforce + panels).
const router = useRouter()

const featureOff = ref(false)
const taskText = ref('')
const creating = ref(false)
const showProjects = ref(false)
const showApproval = ref(false)
// Projects (Phase 5, gated HYBRID_INSIGHTS_WORK_UNIFY AND HYBRID_PROJECTS).
const workUnifyEnabled = ref(false)
const projectsEnabled = ref(false)
const projects = ref<any[]>([])
const loadingProjects = ref(false)
const selectedProject = ref<any>(null)
const newProjectModalOpen = ref(false)
const newProjectName = ref('')
const newProjectNotes = ref('')
const newProjectId = ref('')
const creatingProject = ref(false)
const newProjectFiles = ref<any[]>([])
// Model picker (all chat models — reuses the same list + Auto/MoA gates as the report composer).
const draftId = ref('')
const models = ref<any[]>([])
const autoEnabled = ref(false)
const moaEnabled = ref(false)
const selectedModel = ref<{ id: string, label: string }>({ id: 'auto', label: 'Auto' })
const showModel = ref(false)
const showUpload = ref(false)
const uploadedFiles = ref<any[]>([])
const modelLabel = computed(() => selectedModel.value.label)
const approval = ref<'manual' | 'auto' | 'skip'>('manual')
const history = ref<any[]>([])
const loadingHistory = ref(true)
const composer = ref<HTMLTextAreaElement | null>(null)

const approvalOptions = [
  { value: 'manual' as const, icon: '✋', label: 'Manual', desc: 'Pause before each action. Allow or deny every step.' },
  { value: 'auto' as const, icon: '⚡', label: 'Auto', desc: 'Runs on its own. Safety-checks each action, blocks unsafe. Costs more.' },
  { value: 'skip' as const, icon: '🏁', label: 'Skip', desc: 'Never pauses. Nothing is checked. Fastest, least safe.' },
]
const approvalLabel = computed(() => approvalOptions.find(o => o.value === approval.value)?.label || 'Manual')

function dotFor(t: any): string {
  if (t?.status === 'published') return '#1E874B'
  if (t?.last_run_at) return '#C2541E'
  return '#9E978A'
}

function focusComposer() {
  composer.value?.focus()
}

// Suggest an example task — fills the textarea (rotates through the examples),
// mirroring chat's sparkle "suggest" affordance. Always populates + focuses.
const _suggestExamples = [
  'Build the Q3 board deck from CRM and finance actuals',
  'Reconcile the June ledger and export a workbook',
  'Draft the variance email and send it to the CFO',
]
const _suggestIdx = ref(0)
function suggestTask() {
  taskText.value = _suggestExamples[_suggestIdx.value % _suggestExamples.length]
  _suggestIdx.value++
  nextTick(() => composer.value?.focus())
}

function openTask(id: string) {
  router.push({ path: `/reports/${id}` })
}

async function loadHistory() {
  loadingHistory.value = true
  try {
    const res: any = await useMyFetch('/reports?filter=my&mode=cowork&limit=50', { method: 'GET' })
    const data: any = res?.data?.value
    history.value = data?.reports || data?.items || []
  } catch {
    history.value = []
  } finally {
    loadingHistory.value = false
  }
}

function pickModel(id: string, label: string) {
  selectedModel.value = { id, label }
  showModel.value = false
}
function onFiles(f: any[]) { uploadedFiles.value = f || [] }

// ── Projects (Phase 5): pick or create a Work-mode folder ──────────────────
async function loadProjects() {
  if (!projectsEnabled.value) return
  loadingProjects.value = true
  try {
    const res: any = await useMyFetch('/projects', { method: 'GET' })
    projects.value = (res?.data?.value as any[]) || []
  } catch { projects.value = [] } finally { loadingProjects.value = false }
}
function pickProject(p: any) { selectedProject.value = p; showProjects.value = false }
function clearProject() { selectedProject.value = null; showProjects.value = false }
function openNewProjectModal() {
  newProjectName.value = ''
  newProjectNotes.value = ''
  newProjectId.value = ''
  newProjectFiles.value = []
  newProjectModalOpen.value = true
}
function closeNewProjectModal() { newProjectModalOpen.value = false }
async function createProject() {
  if (!newProjectName.value.trim() || creatingProject.value) return
  creatingProject.value = true
  try {
    const res: any = await useMyFetch('/projects', {
      method: 'POST',
      body: JSON.stringify({ name: newProjectName.value.trim(), notes: newProjectNotes.value.trim() || null }),
    })
    const data: any = res?.data?.value
    if (data?.id) {
      newProjectId.value = data.id
      projects.value = [data, ...projects.value]
      selectedProject.value = data
    }
  } catch (e) { console.error('Failed to create project', e) } finally { creatingProject.value = false }
}
async function onNewProjectFileInput(e: Event) {
  const input = e.target as HTMLInputElement
  const files = Array.from(input.files || [])
  input.value = ''
  for (const file of files) {
    const entry: any = { name: file.name, status: 'uploading' }
    newProjectFiles.value.push(entry)
    try {
      const formData = new FormData()
      formData.append('file', file)
      const res: any = await useMyFetch('/files', { method: 'POST', body: formData })
      const uploaded: any = res?.data?.value
      if (uploaded?.id && newProjectId.value) {
        await useMyFetch(`/projects/${newProjectId.value}/files`, { method: 'POST', body: JSON.stringify({ file_id: uploaded.id }) })
        entry.status = 'uploaded'
      } else {
        entry.status = 'error'
      }
    } catch { entry.status = 'error' }
  }
}

async function loadModels() {
  try {
    const res: any = await useMyFetch('/organization/hybrid-flags', { method: 'GET' })
    const rows: any[] = (res?.data?.value as any[]) || []
    autoEnabled.value = !!rows.find(r => r?.env_name === 'HYBRID_AUTO_MODEL')?.effective
    moaEnabled.value = !!rows.find(r => r?.env_name === 'HYBRID_MOA')?.effective
  } catch {}
  try {
    const res: any = await useMyFetch('/llm/models?is_enabled=true', { method: 'GET' })
    models.value = (res?.data?.value as any[]) || []
  } catch { models.value = [] }
  // Default: Auto when available, else the org's first enabled model.
  if (autoEnabled.value) selectedModel.value = { id: 'auto', label: 'Auto' }
  else if (models.value.length) selectedModel.value = { id: models.value[0].id, label: models.value[0].name || models.value[0].model_id }
}

// The task's own folder is a cowork report. Create it up-front (draft) so file
// uploads scope to it (FileUploadComponent captures report_id at setup, so it
// must exist before the uploader mounts). startTask reuses this SAME id — no
// second report. Empty drafts are hidden from the sidebar by the backend filter.
async function ensureDraft(): Promise<string> {
  if (draftId.value) return draftId.value
  try {
    const res: any = await useMyFetch('/reports', {
      method: 'POST',
      body: JSON.stringify({ title: 'New task', files: [], data_sources: [], mode: 'cowork', approval_mode: approval.value }),
    })
    const data: any = res?.data?.value
    if (data?.id) draftId.value = data.id
  } catch (e) { console.error('Failed to prepare task folder', e) }
  return draftId.value
}

async function startTask() {
  const text = taskText.value.trim()
  if (!text || creating.value) return
  creating.value = true
  try {
    const id = await ensureDraft()
    if (!id) throw new Error('Task creation failed')
    // Persist the chosen approval dial onto the draft (may have changed since
    // it was created). Uploaded files are already attached to this report.
    // Projects (Phase 5): also persist the picked project onto report.config.
    try {
      const body: any = { approval_mode: approval.value }
      if (workUnifyEnabled.value && projectsEnabled.value && selectedProject.value?.id) {
        body.project_id = selectedProject.value.id
      }
      await useMyFetch(`/reports/${id}`, { method: 'PUT', body: JSON.stringify(body) })
    } catch {}
    // Hand off to the dedicated Cowork RUN page (its own surface — Progress/
    // Workforce/Outputs board + task transcript + cowork composer). `?new_message`
    // drives the run page's auto-submit hook (cowork planner + approval gate);
    // the run page hardcodes mode='cowork'. `model_id` carries the picked model.
    const query: any = { new_message: text }
    if (selectedModel.value.id) query.model_id = selectedModel.value.id
    router.push({ path: `/cowork/${id}`, query })
  } catch (e) {
    console.error('Failed to start Cowork task', e)
  } finally {
    creating.value = false
  }
}

onMounted(async () => {
  try {
    const res: any = await useMyFetch('/organization/hybrid-flags', { method: 'GET' })
    const rows: any[] = (res?.data?.value as any[]) || []
    const row = rows.find(r => r?.env_name === 'HYBRID_COWORK')
    featureOff.value = !(row && row.effective)
    workUnifyEnabled.value = !!rows.find(r => r?.env_name === 'HYBRID_INSIGHTS_WORK_UNIFY')?.effective
    projectsEnabled.value = !!rows.find(r => r?.env_name === 'HYBRID_PROJECTS')?.effective
  } catch {
    featureOff.value = true
  }
  if (!featureOff.value) {
    await Promise.all([loadHistory(), loadModels(), ensureDraft(), loadProjects()])
  }
})
</script>
