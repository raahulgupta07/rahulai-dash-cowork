<template>
  <div class="bg-[#FBFBFC] h-full overflow-hidden flex flex-col">
    <div class="px-6 md:px-8 py-6 text-sm bg-[#FBFBFC] flex-1 overflow-y-auto">

      <div class="max-w-[1120px] mx-auto">

        <!-- Header -->
        <div class="flex items-start gap-4 mb-1">
          <div class="min-w-0 flex-1">
            <h1 class="text-[28px] leading-tight font-medium text-[#1c1e22] flex items-center gap-1.5" style="font-family: 'Spectral', ui-serif, Georgia, serif">
              <GoBackChevron v-if="isExcel" />
              {{ $t('scheduled.title') }}
              <span v-if="taskCount" class="text-[13px] font-normal text-[#9aa0aa] ms-1" style="font-family: ui-sans-serif, system-ui, sans-serif">{{ taskCount }}</span>
            </h1>
            <p class="text-[13.5px] text-[#6b7280] mt-1.5 max-w-[520px]">Run tasks on a schedule or whenever you need them.</p>
          </div>

          <!-- Sort by (client-side over the existing list) -->
          <div class="hidden sm:flex items-center gap-1.5 shrink-0 mt-1 text-[13px] text-[#6b7280]">
            <span>Sort by</span>
            <select
              v-model="sortBy"
              class="rounded-lg border border-[#E7EAEE] bg-white px-3 py-2 text-[13px] text-[#1c1e22] outline-none focus:border-[#C2541E]"
            >
              <option value="next">Next run</option>
              <option value="name">Name</option>
            </select>
          </div>

          <!-- New task -->
          <button
            @click="newTaskClick"
            :disabled="creatingTask"
            class="shrink-0 mt-1 inline-flex items-center gap-1.5 rounded-lg bg-[#C2541E] hover:bg-[#A8330F] px-3.5 py-2 text-[13px] font-medium text-white transition-colors disabled:opacity-50 disabled:cursor-not-allowed whitespace-nowrap"
          >
            <Spinner v-if="creatingTask" class="w-4 h-4 animate-spin" />
            <UIcon v-else name="i-heroicons-plus" class="w-4 h-4" />
            {{ creatingTask ? $t('scheduled.creating') : $t('scheduled.newTask') }}
          </button>
        </div>

        <!-- Search -->
        <div class="mt-4 relative">
          <UIcon name="i-heroicons-magnifying-glass" class="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-[#9aa0aa]" />
          <input
            v-model="search"
            type="text"
            placeholder="Search scheduled tasks…"
            class="w-full pl-10 pr-3 py-2.5 text-[13px] rounded-xl border border-[#E7EAEE] bg-white text-[#1c1e22] placeholder:text-[#9aa0aa] focus:outline-none focus:border-[#C2541E] transition-colors"
          />
        </div>

        <!-- Status filter (kept) -->
        <div class="mt-3 flex items-center gap-2 flex-wrap mb-2">
          <button
            v-for="opt in statusOptions"
            :key="opt.value"
            type="button"
            @click="statusFilter = opt.value"
            class="px-3.5 py-1.5 rounded-full text-[13px] font-medium border transition-colors"
            :class="statusFilter === opt.value ? 'bg-[#C2541E] text-white border-[#C2541E]' : 'bg-white text-[#565b64] border-[#E7EAEE] hover:bg-[#F5F6F8]'"
          >{{ opt.label }}</button>
        </div>

        <!-- Info banners (static, dismissible) -->
        <div v-if="!cloudBannerDismissed" class="mt-4 flex gap-3 items-start bg-white border border-[#E7EAEE] rounded-lg px-4 py-3.5">
          <span class="text-[10.5px] font-bold text-[#6C5CE0] bg-[#F1EDFB] border border-[#E0D8F5] rounded-md px-2 py-0.5 shrink-0">New</span>
          <p class="text-[13px] text-[#6b7280] m-0">
            <b class="text-[#1c1e22] font-semibold">Run scheduled tasks in the cloud.</b>
            Create a task and check in from your phone or browser. Some tasks still need your computer on.
          </p>
          <button @click="cloudBannerDismissed = true" class="ms-auto text-[#9aa0aa] hover:text-[#1c1e22] shrink-0">
            <UIcon name="i-heroicons-x-mark" class="w-4 h-4" />
          </button>
        </div>

        <div v-if="!awakeBannerDismissed" class="mt-3 flex gap-3 items-center bg-white border border-[#E7EAEE] rounded-lg px-4 py-3.5">
          <UIcon name="i-heroicons-information-circle" class="w-4 h-4 text-[#9aa0aa] shrink-0" />
          <p class="text-[13px] text-[#6b7280] m-0">Tasks set to run on your computer only run while it's awake and online.</p>
          <label class="ms-auto flex items-center gap-2 text-[13px] text-[#6b7280] font-medium cursor-pointer select-none shrink-0">
            Keep awake
            <button
              type="button"
              @click="keepAwake = !keepAwake"
              :aria-pressed="keepAwake"
              class="relative inline-flex h-5 w-9 items-center rounded-full transition-colors"
              :class="keepAwake ? 'bg-[#C2541E]' : 'bg-[#D8D2C7]'"
            >
              <span class="inline-block h-4 w-4 transform rounded-full bg-white shadow transition-transform" :class="keepAwake ? 'translate-x-4' : 'translate-x-0.5'" />
            </button>
          </label>
          <button @click="awakeBannerDismissed = true" class="text-[#9aa0aa] hover:text-[#1c1e22] shrink-0">
            <UIcon name="i-heroicons-x-mark" class="w-4 h-4" />
          </button>
        </div>

        <!-- Loading -->
        <div v-if="isLoading" class="mt-6 text-xs text-[#9aa0aa] inline-flex items-center">
          <Spinner class="me-1" /> {{ $t('scheduled.loading') }}
        </div>

        <template v-else>
          <!-- Task cards -->
          <div v-if="sortedTasks.length" class="mt-5 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 items-start">
            <div
              v-for="task in sortedTasks"
              :key="task.id"
              class="relative bg-white border border-[#E7EAEE] rounded-lg px-4 py-4 transition-colors hover:border-[#E8C9B5]"
              :class="task.is_active ? '' : 'opacity-70'"
            >
              <div class="flex items-start gap-2">
                <UIcon name="i-heroicons-clock" class="w-4 h-4 text-[#6b7280] mt-1 shrink-0" />
                <div class="min-w-0 flex-1">
                  <div class="text-[15px] font-semibold text-[#1c1e22] line-clamp-2">{{ task.prompt?.content || $t('scheduled.untitledTask') }}</div>
                  <span v-if="task.user_name" class="block text-[11px] text-[#9aa0aa] mt-0.5">{{ $t('scheduled.by', { name: task.user_name }) }}</span>
                </div>

                <!-- kebab -->
                <button
                  type="button"
                  @click.stop="toggleMenu(task.id)"
                  class="shrink-0 w-8 h-8 rounded-lg border border-transparent text-[#6b7280] flex items-center justify-center hover:bg-[#EEF0F3] hover:border-[#E7EAEE]"
                >
                  <UIcon name="i-heroicons-ellipsis-vertical" class="w-5 h-5" />
                </button>
              </div>

              <div class="mt-3 flex items-center gap-2 ps-6">
                <span
                  v-if="task.is_active"
                  class="inline-flex items-center gap-1.5 text-[12px] font-semibold text-[#2E7D5B] bg-[#E7F1EB] border border-[#CDE5D8] rounded-full px-2.5 py-1"
                >
                  <UIcon name="i-heroicons-clock" class="w-3 h-3" />
                  {{ getCronLabel(task.cron_schedule) }}
                </span>
                <span
                  v-else
                  class="inline-flex items-center gap-1.5 text-[12px] font-semibold text-[#6b7280] bg-[#F5F6F8] border border-[#E7EAEE] rounded-full px-2.5 py-1"
                >
                  <UIcon name="i-heroicons-pause" class="w-3 h-3" />
                  {{ $t('scheduled.paused') }} · {{ getCronLabel(task.cron_schedule) }}
                </span>
                <span v-if="task.last_run_at" class="text-[12px] text-[#9aa0aa]">
                  {{ $t('scheduled.lastRun', { time: formatRelativeTime(task.last_run_at) }) }}
                </span>
              </div>

              <!-- kebab menu -->
              <div
                v-if="openMenuId === task.id"
                @click.stop
                class="absolute top-12 right-4 z-20 bg-white border border-[#E7EAEE] rounded-lg shadow-lg p-1.5 min-w-[168px]"
              >
                <button class="menu-item" @click="runNow(task)">
                  <UIcon name="i-heroicons-play" class="w-4 h-4 text-[#6b7280]" /> Run now
                </button>
                <button class="menu-item" @click="pauseTask(task)">
                  <UIcon :name="task.is_active ? 'i-heroicons-pause' : 'i-heroicons-play'" class="w-4 h-4 text-[#6b7280]" />
                  {{ task.is_active ? 'Pause' : 'Resume' }}
                </button>
                <button class="menu-item" @click="editTask(task)">
                  <UIcon name="i-heroicons-pencil-square" class="w-4 h-4 text-[#6b7280]" /> Edit
                </button>
                <hr class="border-0 border-t border-[#F0EADF] my-1 mx-0.5" />
                <button class="menu-item text-[#B23636]" @click="deleteTask(task)">
                  <UIcon name="i-heroicons-trash" class="w-4 h-4 text-[#B23636]" /> Delete
                </button>
              </div>
            </div>
          </div>

          <!-- Empty state -->
          <div v-else class="mt-8 flex flex-col items-center justify-center text-center py-14">
            <UIcon name="i-heroicons-clock" class="w-16 h-16 text-[#B7AF9F] mb-3" />
            <div class="text-[15px] font-medium text-[#1c1e22]" style="font-family: 'Spectral', ui-serif, Georgia, serif">{{ $t('scheduled.empty') }}</div>
            <div class="text-[12.5px] text-[#9aa0aa] mt-1 max-w-[340px]">{{ $t('scheduled.emptyDescription') }}</div>
          </div>

          <!-- Results summary -->
          <div v-if="tasks.length > 0" class="mt-4 text-center text-[11px] text-[#9aa0aa]">
            {{ $t(pagination.total === 1 ? 'scheduled.showingOne' : 'scheduled.showingMany', { shown: tasks.length, total: pagination.total }) }}
          </div>

          <!-- Load more -->
          <div v-if="pagination.has_next" class="mt-3 text-center">
            <button
              @click="loadMore"
              :disabled="isLoadingMore"
              class="text-xs px-3 py-1.5 rounded-lg border border-[#E7EAEE] hover:bg-[#FBFBFC] text-[#6b6b6b] disabled:opacity-50"
            >
              <template v-if="isLoadingMore"><Spinner class="w-3 h-3 inline me-1" /> {{ $t('scheduled.loading') }}</template>
              <template v-else>{{ $t('scheduled.loadMore') }}</template>
            </button>
          </div>
        </template>

        <!-- Wavy divider -->
        <svg class="w-full h-3.5 my-6 text-[#E7EAEE]" viewBox="0 0 900 14" preserveAspectRatio="none">
          <path d="M0 7 Q 11 0 22 7 T 44 7 T 66 7 T 88 7 T 110 7 T 132 7 T 154 7 T 176 7 T 198 7 T 220 7 T 242 7 T 264 7 T 286 7 T 308 7 T 330 7 T 352 7 T 374 7 T 396 7 T 418 7 T 440 7 T 462 7 T 484 7 T 506 7 T 528 7 T 550 7 T 572 7 T 594 7 T 616 7 T 638 7 T 660 7 T 682 7 T 704 7 T 726 7 T 748 7 T 770 7 T 792 7 T 814 7 T 836 7 T 858 7 T 880 7 T 900 7" fill="none" stroke="currentColor" stroke-width="2" />
        </svg>

        <!-- Templates gallery -->
        <p class="text-[11px] font-bold tracking-[0.07em] uppercase text-[#9aa0aa] mb-3.5 mx-0.5">Start from a template</p>
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-x-6 gap-y-2.5">
          <button
            v-for="tpl in templates"
            :key="tpl.name"
            @click="prefillFromTemplate(tpl)"
            :disabled="creatingTask"
            class="group flex gap-3.5 p-3 rounded-xl border border-transparent text-left transition-colors hover:bg-white hover:border-[#E7EAEE] disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <span class="w-9 h-9 rounded-[10px] bg-[#EEF0F3] border border-[#E7EAEE] flex items-center justify-center text-[#6b7280] shrink-0 transition-colors group-hover:bg-[#FBEFE4] group-hover:border-[#E8C9B5] group-hover:text-[#C2541E]">
              <UIcon :name="tpl.icon" class="w-[18px] h-[18px]" />
            </span>
            <span class="min-w-0">
              <b class="block text-[14px] font-semibold text-[#1c1e22]">{{ tpl.name }}</b>
              <span class="block text-[12.5px] text-[#6b7280] leading-snug mt-0.5 mb-2">{{ tpl.description }}</span>
              <span class="inline-flex items-center gap-1.5 text-[11.5px] text-[#9aa0aa]">
                <UIcon name="i-heroicons-clock" class="w-3 h-3" /> {{ tpl.schedule }}
              </span>
            </span>
          </button>
        </div>
      </div>
    </div>

    <!-- Scheduled Prompt Modal -->
    <ScheduledPromptModal
      v-if="modalReportId"
      v-model="showModal"
      :report-id="modalReportId"
      :scheduled-prompt="editingTask"
      :draft-content="draftContent"
      @saved="onTaskSaved"
    />
  </div>
</template>

<script setup lang="ts">
import GoBackChevron from '@/components/excel/GoBackChevron.vue'
import Spinner from '~/components/Spinner.vue'
import ScheduledPromptModal from '~/components/ScheduledPromptModal.vue'

definePageMeta({ auth: true })

const toast = useToast()
const { t } = useI18n()
const { isExcel } = useExcel()
const { selectedAgentObjects } = useAgent()

const tasks = ref<any[]>([])
const isLoading = ref(true)
const isLoadingMore = ref(false)
const currentPage = ref(1)
const pagination = ref({ total: 0, page: 1, limit: 20, total_pages: 0, has_next: false, has_prev: false })
const searchTerm = ref('')
const togglingId = ref<string | null>(null)

// Client-side controls (this reskin)
const search = ref('')                       // filters the fetched `tasks` list by title
const sortBy = ref<'next' | 'name'>('next')  // client-side sort over `tasks`
const keepAwake = ref(true)                  // cosmetic banner toggle (no backend)
const cloudBannerDismissed = ref(false)
const awakeBannerDismissed = ref(false)
const openMenuId = ref<string | null>(null)
const draftContent = ref('')                 // seeds the create modal (template prefill)

// Segmented status filter (client-side over fetched tasks)
const statusFilter = ref<'all' | 'active' | 'paused'>('all')
const statusOptions = computed(() => [
  { value: 'all' as const, label: t('scheduled.filterAll', 'All') },
  { value: 'active' as const, label: t('scheduled.active') },
  { value: 'paused' as const, label: t('scheduled.paused') },
])
const filteredTasks = computed(() => {
  let list = tasks.value
  const q = search.value.trim().toLowerCase()
  if (q) list = list.filter((tk: any) => (tk.prompt?.content || '').toLowerCase().includes(q))
  if (statusFilter.value === 'active') list = list.filter((tk: any) => tk.is_active)
  else if (statusFilter.value === 'paused') list = list.filter((tk: any) => !tk.is_active)
  return list
})
const sortedTasks = computed(() => {
  const arr = [...filteredTasks.value]
  if (sortBy.value === 'name') {
    arr.sort((a: any, b: any) => (a.prompt?.content || '').localeCompare(b.prompt?.content || ''))
  } else {
    arr.sort((a: any, b: any) => {
      const ta = a.last_run_at ? new Date(a.last_run_at).getTime() : 0
      const tb = b.last_run_at ? new Date(b.last_run_at).getTime() : 0
      return tb - ta
    })
  }
  return arr
})

const taskCount = computed(() => pagination.value.total || tasks.value.length)

// Static template presets (seed the existing create flow — no new API)
const templates = [
  { name: 'Daily briefing', description: 'What needs your attention today across calendar, email, and messages.', schedule: 'Weekdays at 8:00', icon: 'i-heroicons-sun', prompt: 'Every weekday morning, give me a briefing of what needs my attention today across my calendar, email, and messages.' },
  { name: 'Monitor a topic', description: 'Watch for news or mentions of a topic, competitor, or keyword.', schedule: 'Every day at 9:00', icon: 'i-heroicons-eye', prompt: 'Once a day, check for news or mentions of a topic I care about and summarize anything new. Ask me which topic, competitor, or keyword to watch.' },
  { name: 'Meeting prep', description: 'A short brief before each meeting on your calendar, covering attendees, context, and agenda.', schedule: 'Weekdays at 8:00', icon: 'i-heroicons-calendar-days', prompt: 'Each weekday morning, prepare a short brief for the meetings on my calendar today, covering attendees, context, and agenda.' },
  { name: 'Weekly review', description: 'A Friday summary of what happened this week.', schedule: 'Every Friday at 16:00', icon: 'i-heroicons-clipboard-document-check', prompt: 'Every Friday afternoon, summarize what happened this week and highlight what still needs follow-up.' },
  { name: 'Content ideas', description: 'Draft a few post ideas each week from the latest news in your industry.', schedule: 'Every Monday at 9:00', icon: 'i-heroicons-light-bulb', prompt: 'Every Monday, draft a few post ideas based on the latest news in my industry.' },
  { name: 'Inbox triage', description: 'Categorize your inbox and draft replies to anything urgent.', schedule: 'Weekdays at 8:00', icon: 'i-heroicons-inbox-stack', prompt: 'Each weekday morning, categorize my inbox and draft replies to anything urgent.' },
]

// ---- kebab menu ----
function toggleMenu(id: string) {
  openMenuId.value = openMenuId.value === id ? null : id
}
function closeMenu() {
  openMenuId.value = null
}

// Real enable/disable toggle → PUT /reports/{report_id}/scheduled-prompts/{sp_id}
const toggleActive = async (task: any) => {
  if (togglingId.value) return
  togglingId.value = task.id
  const next = !task.is_active
  try {
    const response: any = await useMyFetch(`/reports/${task.report_id}/scheduled-prompts/${task.id}`, {
      method: 'PUT',
      body: JSON.stringify({ is_active: next }),
    })
    if (response.error?.value) throw new Error('toggle failed')
    task.is_active = next
  } catch {
    toast.add({ title: t('common.error'), description: t('scheduled.createFailed'), color: 'red' })
  } finally {
    togglingId.value = null
  }
}

// Kebab actions (wrappers over the existing wiring)
function pauseTask(task: any) {
  closeMenu()
  toggleActive(task)
}
function editTask(task: any) {
  closeMenu()
  openTask(task)
}
const runNow = async (task: any) => {
  closeMenu()
  try {
    const response: any = await useMyFetch(`/reports/${task.report_id}/scheduled-prompts/${task.id}/trigger`, {
      method: 'POST',
    })
    if (response.error?.value) throw new Error('trigger failed')
    toast.add({ title: 'Run started', color: 'green' })
  } catch {
    toast.add({ title: t('common.error'), description: t('scheduled.createFailed'), color: 'red' })
  }
}
// Delete: mirrors the toggle's REST path (DELETE the scheduled prompt).
const deleteTask = async (task: any) => {
  closeMenu()
  try {
    const response: any = await useMyFetch(`/reports/${task.report_id}/scheduled-prompts/${task.id}`, {
      method: 'DELETE',
    })
    if (response.error?.value) throw new Error('delete failed')
    tasks.value = tasks.value.filter((tk: any) => tk.id !== task.id)
    if (pagination.value.total > 0) pagination.value.total -= 1
  } catch {
    toast.add({ title: t('common.error'), description: t('scheduled.createFailed'), color: 'red' })
  }
}

// Scheduled prompt modal (shared for create + edit)
const showModal = ref(false)
const modalReportId = ref<string | null>(null)
const editingTask = ref<any | null>(null)
const creatingTask = ref(false)

const openTask = (task: any) => {
  editingTask.value = task
  modalReportId.value = task.report_id
  showModal.value = true
}

const openNewTask = async () => {
  if (creatingTask.value) return
  creatingTask.value = true
  try {
    const dataSourceIds = selectedAgentObjects.value.map((a: any) => a.id)
    const response = await useMyFetch('/reports', {
      method: 'POST',
      body: JSON.stringify({
        title: t('scheduled.defaultTitle'),
        files: [],
        data_sources: dataSourceIds,
      }),
    })
    if ((response as any).error?.value) throw new Error('Report creation failed')
    const data = ((response as any).data?.value) as any
    editingTask.value = null
    modalReportId.value = data.id
    showModal.value = true
  } catch {
    toast.add({ title: t('common.error'), description: t('scheduled.createFailed'), color: 'red' })
  } finally {
    creatingTask.value = false
  }
}

// "New task" button — blank create flow.
function newTaskClick() {
  draftContent.value = ''
  openNewTask()
}
// Template card — seed the create modal, then run the same create flow.
function prefillFromTemplate(tpl: { prompt: string }) {
  draftContent.value = tpl.prompt
  openNewTask()
}

const onTaskSaved = () => {
  showModal.value = false
  currentPage.value = 1
  fetchTasks(1, searchTerm.value)
}

const fetchTasks = async (page: number = 1, search: string = '') => {
  if (page === 1) isLoading.value = true
  try {
    const response = await useMyFetch('/scheduled-prompts', {
      method: 'GET',
      query: {
        page,
        limit: pagination.value.limit,
        filter: 'my',
        search: search?.trim() || undefined,
      },
    })
    if (response.status.value === 'success' && response.data.value) {
      const data = response.data.value as any
      if (page === 1) {
        tasks.value = data.scheduled_prompts
      } else {
        tasks.value = [...tasks.value, ...data.scheduled_prompts]
      }
      pagination.value = data.meta
    } else {
      throw new Error('Could not fetch scheduled tasks')
    }
  } catch (error) {
    console.error('Error fetching scheduled tasks:', error)
    if (page === 1) tasks.value = []
  } finally {
    isLoading.value = false
    isLoadingMore.value = false
  }
}

const loadMore = async () => {
  isLoadingMore.value = true
  currentPage.value++
  await fetchTasks(currentPage.value, searchTerm.value)
}

function formatRelativeTime(dateStr: string): string {
  const date = new Date(dateStr)
  const diff = Math.max(0, Date.now() - date.getTime())
  const mins = Math.floor(diff / 60000)
  if (mins < 60) return t('queries.timeMinutesAgo', { n: mins })
  const hrs = Math.floor(mins / 60)
  if (hrs < 24) return t('queries.timeHoursAgo', { n: hrs })
  const days = Math.floor(hrs / 24)
  return t('queries.timeDaysAgo', { n: days })
}

const { getCronLabel } = useCronLabel()

let _searchTimer: any = null
watch(searchTerm, () => {
  if (_searchTimer) clearTimeout(_searchTimer)
  _searchTimer = setTimeout(() => {
    currentPage.value = 1
    fetchTasks(1, searchTerm.value)
  }, 300)
})

onMounted(async () => {
  window.addEventListener('click', closeMenu)
  await nextTick()
  await fetchTasks(1, '')
})

onBeforeUnmount(() => {
  window.removeEventListener('click', closeMenu)
})
</script>

<style scoped>
.line-clamp-2 {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.menu-item {
  display: flex;
  align-items: center;
  gap: 0.625rem;
  width: 100%;
  text-align: left;
  padding: 0.5rem 0.625rem;
  border-radius: 0.5rem;
  font-size: 13.5px;
  color: #1c1e22;
  transition: background-color 0.12s;
}
.menu-item:hover {
  background: #F5F6F8;
}
</style>
