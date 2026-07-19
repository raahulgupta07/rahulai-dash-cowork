<template>
  <!--
    Projects listing — warm CityAgent surface. Self-contained (no child
    components) to avoid Nuxt auto-import restarts. Every fetch is fail-soft:
    a 404 (feature flag off) degrades to an empty state, never a crash.
  -->
  <div class="flex justify-center px-6 md:px-8 text-sm bg-[#FBFBFC] h-full overflow-y-auto">
    <div class="w-full max-w-[1120px] py-6 text-[#1c1e22]">

      <!-- Header -->
      <div class="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
        <div>
          <h1
            class="text-2xl font-semibold tracking-tight text-[#1c1e22]"
            style="font-family: 'Spectral', ui-serif, Georgia, serif"
          >
            Projects
          </h1>
          <p class="mt-1 text-[#6b7280] text-sm">
            A home for the files, tasks and outputs of a piece of work — with memory that carries across every task inside it.
          </p>
        </div>

        <div class="flex items-center gap-2 shrink-0">
          <!-- Sort -->
          <select
            v-model="sortBy"
            class="rounded-lg border border-[#E7EAEE] bg-white px-3 py-2 text-[13px] text-[#1c1e22]"
          >
            <option value="updated">Last updated</option>
            <option value="name">Name</option>
          </select>

          <!-- New project -->
          <button
            @click="openCreate"
            class="inline-flex items-center gap-1.5 rounded-lg bg-[#C2541E] hover:bg-[#A8330F] px-3.5 py-2 text-[13px] font-medium text-white transition-colors"
          >
            <UIcon name="i-heroicons-plus" class="w-4 h-4" /> New project
          </button>
        </div>
      </div>

      <!-- Search (full-width, below the header row) -->
      <div class="relative mt-4 mb-4">
        <UIcon
          name="i-heroicons-magnifying-glass"
          class="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-[#9aa0aa]"
        />
        <input
          v-model="search"
          type="text"
          placeholder="Search projects"
          class="w-full pl-10 pr-3 py-2.5 text-[13px] rounded-xl border border-[#E7EAEE] bg-white text-[#1c1e22] placeholder:text-[#9aa0aa] focus:outline-none focus:border-[#C2541E] transition-colors"
        />
      </div>

      <!-- Loading -->
      <div v-if="loading" class="flex flex-col items-center justify-center py-20">
        <Spinner class="h-4 w-4 text-[#9aa0aa]" />
        <p class="text-sm text-[#6b7280] mt-2">Loading projects…</p>
      </div>

      <!-- Empty state -->
      <div
        v-else-if="filteredProjects.length === 0"
        class="flex flex-col items-center justify-center py-24 text-center"
      >
        <UIcon name="i-heroicons-folder" class="w-10 h-10 text-[#9aa0aa] mb-3" />
        <p class="text-[15px] text-[#1c1e22] font-medium">
          {{ projects.length === 0 ? 'No projects yet — create one' : 'No projects match your search' }}
        </p>
        <p class="text-[13px] text-[#6b7280] mt-1 max-w-sm">
          A project keeps your files, tasks and outputs together, and remembers what happened across them.
        </p>
        <button
          v-if="projects.length === 0"
          @click="openCreate"
          class="mt-5 inline-flex items-center gap-1.5 px-4 py-2 text-[13px] font-medium rounded-lg bg-[#C2541E] text-white hover:bg-[#A8330F] transition-colors"
        >
          <UIcon name="i-heroicons-plus" class="w-4 h-4" /> New project
        </button>
      </div>

      <!-- Grid (OFF state — byte-identical to before) -->
      <div
        v-else-if="!folderV2On"
        class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3"
      >
        <div
          v-for="p in filteredProjects"
          :key="p.id"
          @click="navigateTo('/projects/' + p.id)"
          class="group cursor-pointer bg-white border border-[#E7EAEE] rounded-xl p-4 hover:border-[#C2541E]/40 hover:shadow-[0_2px_12px_rgba(194,84,30,0.08)] transition-all"
        >
          <div class="flex items-start gap-2.5">
            <UIcon name="i-heroicons-folder" class="w-5 h-5 text-[#6b7280] mt-0.5" />
            <div class="min-w-0 flex-1">
              <h3 class="text-[15px] font-semibold text-[#1c1e22] truncate group-hover:text-[#A8330F] transition-colors">
                {{ p.name || 'Untitled project' }}
              </h3>
              <p v-if="p.notes" class="mt-1 text-[13px] text-[#6b7280] leading-snug line-clamp-2">
                {{ p.notes }}
              </p>
            </div>
            <span class="shrink-0 flex items-center gap-0.5 opacity-0 group-hover:opacity-100 transition-opacity">
              <button
                @click.stop="openEdit(p)"
                title="Edit project"
                class="w-7 h-7 rounded-lg flex items-center justify-center text-[#9aa0aa] hover:text-[#A8330F] hover:bg-[#FBEFE4] transition-colors"
              ><UIcon name="i-heroicons-pencil-square" class="w-4 h-4" /></button>
              <button
                @click.stop="openDelete(p)"
                title="Delete project"
                class="w-7 h-7 rounded-lg flex items-center justify-center text-[#9aa0aa] hover:text-[#A8330F] hover:bg-[#F6E3DD] transition-colors"
              ><UIcon name="i-heroicons-trash" class="w-4 h-4" /></button>
            </span>
          </div>

          <div class="mt-3.5 pt-3 border-t border-[#EEF0F3] flex items-center justify-between text-[12px] text-[#9aa0aa]">
            <span>
              {{ p.file_count || 0 }} {{ (p.file_count === 1) ? 'file' : 'files' }}<template v-if="p.output_count != null"> · {{ p.output_count }} {{ p.output_count === 1 ? 'output' : 'outputs' }}</template>
            </span>
            <span>Updated {{ relTime(p.updated_at || p.created_at) }}</span>
          </div>
        </div>
      </div>

      <!-- Grid v2 (flag ON — redesigned folder cards, honest data only) -->
      <div
        v-else
        class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3"
      >
        <div
          v-for="p in filteredProjects"
          :key="p.id"
          @click="navigateTo('/projects/' + p.id)"
          class="group cursor-pointer bg-white border border-[#E7EAEE] rounded-lg p-5 flex flex-col gap-3 hover:-translate-y-0.5 hover:shadow-[0_10px_28px_rgba(33,27,20,0.08)] hover:border-[#C2541E]/40 transition-all"
        >
          <div class="flex items-start gap-3">
            <span class="shrink-0 w-10 h-10 rounded-xl bg-[#C2541E] flex items-center justify-center">
              <UIcon name="i-heroicons-folder" class="w-5 h-5 text-white" />
            </span>
            <div class="min-w-0 flex-1">
              <h3 class="text-[15px] font-semibold text-[#1c1e22] leading-snug truncate group-hover:text-[#A8330F] transition-colors">
                {{ p.name || 'Untitled project' }}
              </h3>
              <p v-if="p.notes" class="mt-1 text-[13px] text-[#6b7280] leading-snug line-clamp-2">
                {{ p.notes }}
              </p>
            </div>
            <span class="shrink-0 flex items-center gap-0.5 opacity-0 group-hover:opacity-100 transition-opacity">
              <button
                @click.stop="openEdit(p)"
                title="Edit project"
                class="w-7 h-7 rounded-lg flex items-center justify-center text-[#9aa0aa] hover:text-[#A8330F] hover:bg-[#FBEFE4] transition-colors"
              ><UIcon name="i-heroicons-pencil-square" class="w-4 h-4" /></button>
              <button
                @click.stop="openDelete(p)"
                title="Delete project"
                class="w-7 h-7 rounded-lg flex items-center justify-center text-[#9aa0aa] hover:text-[#A8330F] hover:bg-[#F6E3DD] transition-colors"
              ><UIcon name="i-heroicons-trash" class="w-4 h-4" /></button>
            </span>
          </div>

          <div class="mt-auto pt-3 border-t border-[#EEF0F3] flex items-center gap-3 text-[12px] text-[#9aa0aa]">
            <span class="inline-flex items-center gap-1">
              <UIcon name="i-heroicons-document" class="w-3.5 h-3.5" />
              {{ p.file_count || 0 }}
            </span>
            <span v-if="p.output_count != null" class="inline-flex items-center gap-1">
              <UIcon name="i-heroicons-squares-2x2" class="w-3.5 h-3.5" />
              {{ p.output_count }}
            </span>
            <span class="ml-auto">Updated {{ relTime(p.updated_at || p.created_at) }}</span>
          </div>
        </div>

        <!-- New project card -->
        <button
          @click="openCreate"
          class="group cursor-pointer bg-transparent border border-dashed border-[#E7EAEE] rounded-lg p-5 flex flex-col items-center justify-center gap-2 min-h-[150px] text-[#9aa0aa] hover:border-[#C2541E]/50 hover:text-[#A8330F] transition-colors"
        >
          <UIcon name="i-heroicons-plus" class="w-6 h-6" />
          <span class="text-[13px] font-medium">New project</span>
          <span class="text-[12px] text-[#9aa0aa] group-hover:text-[#A8330F]/70">Start a folder</span>
        </button>
      </div>
    </div>

    <!-- Create modal -->
    <div
      v-if="showCreate"
      class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/30"
      @click.self="showCreate = false"
    >
      <div class="w-full max-w-md bg-[#FBFBFC] border border-[#E7EAEE] rounded-lg shadow-xl p-6">
        <h2
          class="text-[22px] font-medium text-[#1c1e22]"
          style="font-family: 'Spectral', ui-serif, Georgia, serif"
        >
          Create a project
        </h2>
        <p class="mt-1 text-[13px] text-[#6b7280]">
          Give it a goal — every task you run inside will remember it.
        </p>

        <div class="mt-5">
          <label class="block text-[13px] font-medium text-[#1c1e22] mb-1.5">What are you working on?</label>
          <input
            v-model="form.name"
            type="text"
            placeholder="e.g. Q3 board deck"
            class="w-full px-3 py-2 text-[14px] bg-white border border-[#E7EAEE] rounded-lg text-[#1c1e22] placeholder:text-[#9aa0aa] focus:outline-none focus:ring-2 focus:ring-[#C2541E]/40 focus:border-[#C2541E]"
            @keydown.enter="create"
          />
        </div>

        <div class="mt-4">
          <label class="block text-[13px] font-medium text-[#1c1e22] mb-1.5">What are you trying to achieve?</label>
          <textarea
            v-model="form.notes"
            rows="3"
            placeholder="Describe the outcome you want…"
            class="w-full px-3 py-2 text-[14px] bg-white border border-[#E7EAEE] rounded-lg text-[#1c1e22] placeholder:text-[#9aa0aa] focus:outline-none focus:ring-2 focus:ring-[#C2541E]/40 focus:border-[#C2541E] resize-none"
          ></textarea>
        </div>

        <div class="mt-6 flex items-center justify-end gap-2">
          <button
            @click="showCreate = false"
            :disabled="creating"
            class="px-3.5 py-2 text-[13px] font-medium rounded-lg text-[#6b7280] hover:bg-[#EEF0F3] transition-colors disabled:opacity-50"
          >
            Cancel
          </button>
          <button
            @click="create"
            :disabled="creating || !form.name.trim()"
            class="inline-flex items-center gap-2 px-4 py-2 text-[13px] font-medium rounded-lg bg-[#C2541E] text-white hover:bg-[#A8330F] transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <Spinner v-if="creating" class="h-3.5 w-3.5" />
            Create project
          </button>
        </div>
      </div>
    </div>

    <!-- Edit modal -->
    <div
      v-if="editTarget"
      class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/30"
      @click.self="editTarget = null"
    >
      <div class="w-full max-w-md bg-[#FBFBFC] border border-[#E7EAEE] rounded-lg shadow-xl p-6">
        <h2
          class="text-[22px] font-medium text-[#1c1e22]"
          style="font-family: 'Spectral', ui-serif, Georgia, serif"
        >
          Edit project
        </h2>

        <div class="mt-5">
          <label class="block text-[13px] font-medium text-[#1c1e22] mb-1.5">Name</label>
          <input
            v-model="editForm.name"
            type="text"
            class="w-full px-3 py-2 text-[14px] bg-white border border-[#E7EAEE] rounded-lg text-[#1c1e22] placeholder:text-[#9aa0aa] focus:outline-none focus:ring-2 focus:ring-[#C2541E]/40 focus:border-[#C2541E]"
            @keydown.enter="saveEdit"
          />
        </div>

        <div class="mt-4">
          <label class="block text-[13px] font-medium text-[#1c1e22] mb-1.5">Description</label>
          <textarea
            v-model="editForm.notes"
            rows="3"
            placeholder="Describe the outcome you want…"
            class="w-full px-3 py-2 text-[14px] bg-white border border-[#E7EAEE] rounded-lg text-[#1c1e22] placeholder:text-[#9aa0aa] focus:outline-none focus:ring-2 focus:ring-[#C2541E]/40 focus:border-[#C2541E] resize-none"
          ></textarea>
        </div>

        <div class="mt-6 flex items-center justify-end gap-2">
          <button
            @click="editTarget = null"
            :disabled="savingEdit"
            class="px-3.5 py-2 text-[13px] font-medium rounded-lg text-[#6b7280] hover:bg-[#EEF0F3] transition-colors disabled:opacity-50"
          >
            Cancel
          </button>
          <button
            @click="saveEdit"
            :disabled="savingEdit || !editForm.name.trim()"
            class="inline-flex items-center gap-2 px-4 py-2 text-[13px] font-medium rounded-lg bg-[#C2541E] text-white hover:bg-[#A8330F] transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <Spinner v-if="savingEdit" class="h-3.5 w-3.5" />
            Save changes
          </button>
        </div>
      </div>
    </div>

    <!-- Delete modal (two-step confirmation) -->
    <div
      v-if="deleteTarget"
      class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/30"
      @click.self="closeDelete"
    >
      <div class="w-full max-w-md bg-[#FBFBFC] border border-[#E7EAEE] rounded-lg shadow-xl p-6">
        <div class="flex items-start gap-3">
          <span class="shrink-0 w-9 h-9 rounded-full bg-[#F6E3DD] flex items-center justify-center">
            <UIcon name="i-heroicons-trash" class="w-4.5 h-4.5 text-[#A8330F]" />
          </span>
          <div class="min-w-0">
            <h2
              class="text-[20px] font-medium text-[#1c1e22]"
              style="font-family: 'Spectral', ui-serif, Georgia, serif"
            >
              {{ deleteStage === 1 ? 'Delete this project?' : 'Are you absolutely sure?' }}
            </h2>
            <p class="mt-1.5 text-[13px] text-[#6b7280] leading-relaxed">
              <template v-if="deleteStage === 1">
                “<b class="text-[#1c1e22]">{{ deleteTarget.name || 'Untitled project' }}</b>” and its task list will disappear from Projects. Files and past chats stay in the workspace.
              </template>
              <template v-else>
                Final check — this removes “<b class="text-[#1c1e22]">{{ deleteTarget.name || 'Untitled project' }}</b>” from Projects for everyone in the org. This can't be undone from the UI.
              </template>
            </p>
          </div>
        </div>

        <div class="mt-6 flex items-center justify-end gap-2">
          <button
            @click="closeDelete"
            :disabled="deleting"
            class="px-3.5 py-2 text-[13px] font-medium rounded-lg text-[#6b7280] hover:bg-[#EEF0F3] transition-colors disabled:opacity-50"
          >
            Cancel
          </button>
          <button
            @click="confirmDelete"
            :disabled="deleting"
            class="inline-flex items-center gap-2 px-4 py-2 text-[13px] font-medium rounded-lg text-white transition-colors disabled:opacity-50"
            :class="deleteStage === 1 ? 'bg-[#C2541E] hover:bg-[#A8330F]' : 'bg-[#A8330F] hover:bg-[#8C2508]'"
          >
            <Spinner v-if="deleting" class="h-3.5 w-3.5" />
            {{ deleteStage === 1 ? 'Delete' : 'Yes, delete project' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import Spinner from '@/components/Spinner.vue'

definePageMeta({
  layout: 'default',
  auth: true,
})

interface Project {
  id: string
  name: string
  notes?: string
  created_at?: string
  updated_at?: string
  file_count?: number
  output_count?: number | null
}

const projects = ref<Project[]>([])
const loading = ref(true)
const search = ref('')
const sortBy = ref<'updated' | 'name'>('updated')

// Flag-gated v2 grid redesign. Default OFF → the OFF-state markup below is
// byte-identical to before. Read exactly like projects/[id].vue::loadFlag.
const folderV2On = ref(false)
async function loadFlag() {
  try {
    const resp = await useMyFetch('/organization/hybrid-flags', { method: 'GET' })
    const rows = ((resp as any)?.data?.value as any[]) || []
    const row = rows.find((r) => r.key === 'WORK_PROJECT_UI' || r.env_name === 'HYBRID_WORK_PROJECT_UI')
    folderV2On.value = !!row?.effective
  } catch {
    folderV2On.value = false
  }
}

const showCreate = ref(false)
const creating = ref(false)
const form = reactive({ name: '', notes: '' })

function relTime(ts?: string): string {
  if (!ts) return 'recently'
  const then = new Date(ts).getTime()
  if (isNaN(then)) return 'recently'
  const diff = Date.now() - then
  const s = Math.max(1, Math.floor(diff / 1000))
  if (s < 60) return 'just now'
  const m = Math.floor(s / 60)
  if (m < 60) return `${m}m ago`
  const h = Math.floor(m / 60)
  if (h < 24) return `${h}h ago`
  const d = Math.floor(h / 24)
  if (d < 30) return `${d}d ago`
  const mo = Math.floor(d / 30)
  if (mo < 12) return `${mo}mo ago`
  return `${Math.floor(mo / 12)}y ago`
}

const filteredProjects = computed(() => {
  const q = search.value.trim().toLowerCase()
  let list = projects.value.slice()
  if (q) {
    list = list.filter(
      (p) =>
        (p.name || '').toLowerCase().includes(q) ||
        (p.notes || '').toLowerCase().includes(q),
    )
  }
  if (sortBy.value === 'name') {
    list.sort((a, b) => (a.name || '').localeCompare(b.name || ''))
  } else {
    list.sort((a, b) => {
      const ta = new Date(a.updated_at || a.created_at || 0).getTime() || 0
      const tb = new Date(b.updated_at || b.created_at || 0).getTime() || 0
      return tb - ta
    })
  }
  return list
})

async function fetchProjects() {
  loading.value = true
  try {
    const resp = await useMyFetch('/projects', { method: 'GET' })
    const data = (resp as any)?.data?.value
    projects.value = Array.isArray(data) ? data : (data?.projects || data?.items || [])
  } catch (e) {
    projects.value = []
  } finally {
    loading.value = false
  }
}

function openCreate() {
  form.name = ''
  form.notes = ''
  showCreate.value = true
}

async function create() {
  if (creating.value || !form.name.trim()) return
  creating.value = true
  try {
    const resp = await useMyFetch('/projects', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: form.name.trim(), notes: form.notes.trim() }),
    })
    if ((resp as any)?.error?.value) throw new Error('create failed')
    const created = (resp as any)?.data?.value
    if (created?.id) {
      projects.value = [created, ...projects.value]
      showCreate.value = false
      await navigateTo('/projects/' + created.id)
    } else {
      // Fail-soft: refresh the list so a created row still appears.
      showCreate.value = false
      await fetchProjects()
    }
  } catch (e) {
    // Keep the modal open so the user can retry.
  } finally {
    creating.value = false
  }
}

// ── Edit (name + notes → PUT /projects/{id}) ────────────────────────────────
const editTarget = ref<Project | null>(null)
const editForm = reactive({ name: '', notes: '' })
const savingEdit = ref(false)

function openEdit(p: Project) {
  editForm.name = p.name || ''
  editForm.notes = p.notes || ''
  editTarget.value = p
}

async function saveEdit() {
  if (savingEdit.value || !editTarget.value || !editForm.name.trim()) return
  savingEdit.value = true
  try {
    const resp = await useMyFetch('/projects/' + editTarget.value.id, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: editForm.name.trim(), notes: editForm.notes }),
    })
    if ((resp as any)?.error?.value) throw new Error('update failed')
    const updated = (resp as any)?.data?.value
    projects.value = projects.value.map((p) =>
      p.id === editTarget.value!.id ? { ...p, ...(updated?.id ? updated : { name: editForm.name.trim(), notes: editForm.notes }) } : p,
    )
    editTarget.value = null
  } catch (e) {
    // Keep the modal open so the user can retry.
  } finally {
    savingEdit.value = false
  }
}

// ── Delete (two-step confirmation → DELETE /projects/{id}) ──────────────────
const deleteTarget = ref<Project | null>(null)
const deleteStage = ref(1)
const deleting = ref(false)

function openDelete(p: Project) {
  deleteTarget.value = p
  deleteStage.value = 1
}

function closeDelete() {
  if (deleting.value) return
  deleteTarget.value = null
  deleteStage.value = 1
}

async function confirmDelete() {
  if (!deleteTarget.value || deleting.value) return
  if (deleteStage.value === 1) {
    // First confirmation — arm the final one.
    deleteStage.value = 2
    return
  }
  deleting.value = true
  try {
    const resp = await useMyFetch('/projects/' + deleteTarget.value.id, { method: 'DELETE' })
    if ((resp as any)?.error?.value) throw new Error('delete failed')
    projects.value = projects.value.filter((p) => p.id !== deleteTarget.value!.id)
    deleteTarget.value = null
    deleteStage.value = 1
  } catch (e) {
    // Keep the modal open so the user can retry.
  } finally {
    deleting.value = false
  }
}

onMounted(() => {
  fetchProjects()
  loadFlag()
})
</script>
