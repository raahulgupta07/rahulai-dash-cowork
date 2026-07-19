<template>
  <!-- Lives inside the fixed shell's bounded zone → just fill its height. -->
  <aside
    class="shrink-0 h-full border-r border-[#E7EAEE] bg-[#EEF0F3] flex flex-col transition-[width] duration-150"
    :class="collapsed ? 'w-12' : 'w-64'"
  >
    <!-- ===== Brand / logo (top of rail) ===== -->
    <div class="shrink-0 flex items-center px-3 py-3" :class="collapsed ? 'justify-center' : ''">
      <button
        type="button"
        @click="router.push('/reports/new')"
        class="flex items-center gap-2 min-w-0"
        title="City Agent Insights"
      >
        <img src="/assets/logo-mark.png" class="w-6 h-6 shrink-0" alt="City Agent Insights" />
        <span v-if="!collapsed" class="text-[14px] font-bold text-[#1c1e22] truncate">City Agent <span class="text-[#C2541E]">Insights</span></span>
      </button>
      <button
        v-if="!collapsed"
        @click="toggleCollapsed"
        class="ml-auto shrink-0 flex items-center justify-center w-8 h-8 rounded-md text-gray-400 hover:text-gray-700 hover:bg-gray-100 transition-colors"
        title="Collapse chat history"
      >
        <UIcon name="heroicons-chevron-double-left" class="w-4 h-4" />
      </button>
    </div>

    <!-- ===== Collapsed: icon-only rail ===== -->
    <template v-if="collapsed">
      <div class="flex flex-col items-center gap-1 py-2">
        <button
          @click="createNewReport"
          :disabled="creatingReport"
          class="flex items-center justify-center w-8 h-8 rounded-md text-white bg-[#C2541E] hover:bg-[#A8330F] disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          title="New report"
        >
          <Spinner v-if="creatingReport" class="animate-spin w-[18px] h-[18px]" />
          <UIcon v-else name="heroicons-plus-circle" class="w-5 h-5" />
        </button>
        <button
          @click="toggleCollapsed"
          class="flex items-center justify-center w-8 h-8 rounded-md text-gray-500 hover:text-gray-900 hover:bg-gray-100 transition-colors"
          title="Expand chat history"
        >
          <UIcon name="heroicons-bars-3" class="w-5 h-5" />
        </button>
      </div>
    </template>

    <!-- ===== Expanded ===== -->
    <template v-else>
      <!-- Chat | Cowork segmented toggle (Claude Home|Code analog). Sits at the
           very top, above New report. The Cowork segment only renders when
           HYBRID_COWORK is on for the org → OFF = plain Chat rail, no regression. -->
      <div v-if="coworkEnabled && !insightsWorkUnifyEnabled" class="px-2.5 pt-2.5">
        <div class="flex items-center gap-1 p-0.5 rounded-lg bg-[#E7EAEE]">
          <button
            type="button"
            @click="goChat"
            class="flex-1 flex items-center justify-center gap-1.5 rounded-md px-2 py-1.5 text-[12.5px] transition-colors"
            :class="!isCowork ? 'bg-white text-[#1c1e22] font-semibold shadow-sm' : 'text-[#8a7f6f] hover:text-[#1c1e22]'"
          >
            <UIcon name="heroicons-chat-bubble-left-right" class="w-3.5 h-3.5" /> Insights
          </button>
          <button
            type="button"
            @click="goCowork"
            class="flex-1 flex items-center justify-center gap-1.5 rounded-md px-2 py-1.5 text-[12.5px] transition-colors"
            :class="isCowork ? 'bg-white text-[#A8330F] font-semibold shadow-sm' : 'text-[#8a7f6f] hover:text-[#1c1e22]'"
          >
            <UIcon name="heroicons-rectangle-stack" class="w-3.5 h-3.5" /> Work
          </button>
        </div>
      </div>

      <!-- Primary nav (roomier, ChatGPT-style rows) -->
      <div class="px-2.5 pb-1.5 space-y-0.5">
        <!-- New (reuses the old New-report action) -->
        <button
          @click="createNewReport"
          :disabled="creatingReport"
          class="w-full flex items-center gap-2.5 px-2.5 py-1.5 rounded-lg text-[13.5px] transition-colors text-[#565b64] hover:bg-[#F5F6F8] hover:text-[#1c1e22] disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <span class="w-4 h-4 shrink-0 flex items-center justify-center">
            <Spinner v-if="creatingReport" class="animate-spin" />
            <UIcon v-else name="heroicons-plus-circle" />
          </span>
          <span class="flex-1 min-w-0 truncate text-start">{{ isCowork ? 'New task' : 'New' }}</span>
        </button>

        <!-- Projects (Insights/Work unify) -->
        <NuxtLink
          v-if="insightsWorkUnifyEnabled"
          to="/projects"
          class="flex items-center gap-2.5 px-2.5 py-1.5 rounded-lg text-[13.5px] transition-colors"
          :class="(route.path || '').startsWith('/projects')
            ? 'bg-[#E3E6EB] text-[#1c1e22] font-medium'
            : 'text-[#565b64] hover:bg-[#F5F6F8] hover:text-[#1c1e22]'"
        >
          <UIcon name="heroicons-folder" class="w-4 h-4 shrink-0" />
          <span class="flex-1 min-w-0 truncate">Projects</span>
        </NuxtLink>

        <!-- Artifacts (gallery of generated outputs) -->
        <NuxtLink
          v-if="insightsWorkUnifyEnabled"
          to="/artifacts"
          class="flex items-center gap-2.5 px-2.5 py-1.5 rounded-lg text-[13.5px] transition-colors"
          :class="(route.path || '').startsWith('/artifacts')
            ? 'bg-[#E3E6EB] text-[#1c1e22] font-medium'
            : 'text-[#565b64] hover:bg-[#F5F6F8] hover:text-[#1c1e22]'"
        >
          <UIcon name="heroicons-squares-2x2" class="w-4 h-4 shrink-0" />
          <span class="flex-1 min-w-0 truncate">Workspace</span>
        </NuxtLink>

        <!-- Scheduled (recurring/auto-run tasks) -->
        <NuxtLink
          v-if="insightsWorkUnifyEnabled"
          to="/scheduled-tasks"
          class="flex items-center gap-2.5 px-2.5 py-1.5 rounded-lg text-[13.5px] transition-colors"
          :class="(route.path || '').startsWith('/scheduled-tasks')
            ? 'bg-[#E3E6EB] text-[#1c1e22] font-medium'
            : 'text-[#565b64] hover:bg-[#F5F6F8] hover:text-[#1c1e22]'"
        >
          <UIcon name="heroicons-clock" class="w-4 h-4 shrink-0" />
          <span class="flex-1 min-w-0 truncate">Scheduled</span>
        </NuxtLink>

        <!-- Agent Studio (Studio Agents + Data Agents) -->
        <NuxtLink
          v-if="insightsWorkUnifyEnabled && !fileAgentEnabled"
          to="/agent-studio"
          class="flex items-center gap-2.5 px-2.5 py-1.5 rounded-lg text-[13.5px] transition-colors"
          :class="(route.path || '').startsWith('/agent-studio')
            ? 'bg-[#E3E6EB] text-[#1c1e22] font-medium'
            : 'text-[#565b64] hover:bg-[#F5F6F8] hover:text-[#1c1e22]'"
        >
          <UIcon name="heroicons-rectangle-group" class="w-4 h-4 shrink-0" />
          <span class="flex-1 min-w-0 truncate">Agent Studio</span>
        </NuxtLink>

        <!-- Plugins — tools + skills gallery (ChatGPT-Work-style); Departments live inside as a tab -->
        <NuxtLink
          to="/plugins"
          class="flex items-center gap-2.5 px-2.5 py-1.5 rounded-lg text-[13.5px] transition-colors"
          :class="(route.path || '').startsWith('/plugins')
            ? 'bg-[#E3E6EB] text-[#1c1e22] font-medium'
            : 'text-[#565b64] hover:bg-[#F5F6F8] hover:text-[#1c1e22]'"
        >
          <UIcon name="heroicons-puzzle-piece" class="w-4 h-4 shrink-0" />
          <span class="flex-1 min-w-0 truncate">Plugins</span>
        </NuxtLink>

        <!-- Data Agent Hub retired — its connector marketplace now lives inside
             the member Plugins page (/plugins). /data-agents redirects there. -->
      </div>

      <!-- Search -->
      <div class="px-2.5 pb-2">
        <div class="relative">
          <UIcon
            name="heroicons-magnifying-glass"
            class="absolute start-2.5 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400 pointer-events-none"
          />
          <input
            v-model="searchTerm"
            type="text"
            placeholder="Search"
            class="w-full ps-8 pe-2 py-1.5 text-[13px] rounded-md border border-gray-200 bg-gray-50 focus:bg-white focus:outline-none focus:ring-1 focus:ring-[#C2541E] focus:border-[#C2541E] transition-colors"
          />
        </div>
      </div>

      <!-- Scheduled task list REMOVED from the rail (it ate too much space and is
           redundant with the "Scheduled" nav item + /scheduled-tasks page). -->

      <!-- List -->
      <div class="flex-1 overflow-y-auto px-1.5 pb-3">
        <!-- Loading -->
        <div v-if="loading && rows.length === 0" class="py-10 flex items-center justify-center text-gray-400">
          <Spinner class="w-4 h-4 me-2" />
          <span class="text-xs">Loading</span>
        </div>

        <!-- Empty -->
        <div v-else-if="groupedRows.length === 0" class="py-10 px-2 text-center text-xs text-gray-400">
          {{ searchTerm ? 'No matches' : 'No chats yet' }}
        </div>

        <!-- Grouped rows -->
        <template v-else>
          <div v-for="group in groupedRows" :key="group.label" class="mb-2">
            <div class="px-2.5 pt-2 pb-1">
              <span class="text-[10px] font-semibold text-gray-400 uppercase tracking-wider">{{ group.label }}</span>
            </div>
            <ul>
              <li
                v-for="row in group.rows"
                :key="row.id"
                class="group relative"
              >
                <!-- Inline rename -->
                <div
                  v-if="renamingId === row.id"
                  class="flex items-center gap-1 px-2 py-1.5"
                >
                  <input
                    :ref="el => registerRenameInput(row.id, el)"
                    v-model="renameDraft"
                    type="text"
                    class="flex-1 min-w-0 px-2 py-1 text-[13px] rounded border border-[#C2541E] focus:outline-none focus:ring-1 focus:ring-[#C2541E]"
                    @keydown.enter.prevent="commitRename(row)"
                    @keydown.esc.prevent="cancelRename"
                    @blur="commitRename(row)"
                  />
                </div>

                <!-- Normal row -->
                <button
                  v-else
                  @click="openRow(row)"
                  class="w-full flex items-center gap-2 px-2.5 py-1.5 rounded-md text-start transition-colors"
                  :class="row.id === activeId
                    ? 'bg-[#E3E6EB] text-gray-900 font-medium'
                    : 'text-gray-700 hover:bg-gray-100'"
                >
                  <UIcon
                    :name="rowIcon(row)"
                    class="w-4 h-4 shrink-0"
                    :class="row.id === activeId ? 'text-gray-600' : 'text-gray-400'"
                  />
                  <span class="flex-1 min-w-0 truncate text-[13px]">{{ row.title || 'untitled report' }}</span>
                  <UIcon
                    v-if="row.studio_id"
                    name="heroicons-film"
                    class="w-3.5 h-3.5 shrink-0 text-gray-400"
                    title="Agent Studio"
                  />
                  <span class="shrink-0 text-[10px] text-gray-400 group-hover:hidden">{{ row.relativeTime }}</span>
                </button>

                <!-- Hover actions (hidden while renaming) -->
                <div
                  v-if="renamingId !== row.id"
                  class="absolute end-1.5 top-1/2 -translate-y-1/2 hidden group-hover:flex items-center gap-0.5"
                >
                  <button
                    @click.stop="startRename(row)"
                    class="flex items-center justify-center w-6 h-6 rounded text-gray-400 hover:text-gray-700 hover:bg-gray-200/70 transition-colors"
                    title="Rename"
                  >
                    <UIcon name="heroicons-pencil" class="w-3.5 h-3.5" />
                  </button>
                  <button
                    @click.stop="deleteRow(row)"
                    class="flex items-center justify-center w-6 h-6 rounded text-gray-400 hover:text-red-600 hover:bg-gray-200/70 transition-colors"
                    title="Delete"
                  >
                    <UIcon name="heroicons-trash" class="w-3.5 h-3.5" />
                  </button>
                </div>
              </li>
            </ul>
          </div>
        </template>
      </div>
    </template>

    <!-- User profile dock — pinned to the bottom of the rail. -->
    <ProfileDock v-if="!collapsed" class="mt-auto" />
  </aside>
</template>

<script setup lang="ts">
  import Spinner from '~/components/Spinner.vue'
  import ProfileDock from '~/components/nav/ProfileDock.vue'

  interface RailReport {
    id: string
    title?: string | null
    created_at?: string
    updated_at?: string
    studio_id?: string | null
    type?: string
    mode?: string | null
  }

  // Per-item row icon: Work (cowork) rows get the queue-list glyph, everything
  // else keeps the existing chat-bubble icon.
  const rowIcon = (row: RailReport): string =>
    row.mode === 'cowork' ? 'heroicons-queue-list' : 'heroicons-chat-bubble-left-right'

  const route = useRoute()
  const router = useRouter()
  // New chat reuses the live AgentSelector context (selected agents + active studio).
  const { selectedAgentObjects, selectedStudioId } = useAgent()

  // ---- Chat | Cowork toggle (Claude Home|Code analog) ----------------------
  // The rail is shared between /reports/:id (Chat) and /cowork (Cowork). The
  // toggle reflects the current route and switches between the two surfaces.
  // The Cowork segment is gated by HYBRID_COWORK — fetched once, fail-soft.
  // Shared state set by the report detail page to the open report's mode, so the
  // toggle stays on Cowork while you're inside a cowork RUN (path is /reports/:id
  // there, not /cowork). Reset to '' on unmount → chat reports read as Chat.
  const activeReportMode = useState<string>('activeReportMode', () => '')
  const isCowork = computed(() => {
    const p = route.path || ''
    if (p.startsWith('/cowork')) return true
    // a real report detail (not /reports/new) whose mode is cowork
    return /^\/reports\/(?!new)[^/]+/.test(p) && activeReportMode.value === 'cowork'
  })
  const coworkEnabled = ref(false)
  // When the inline composer Insights|Work toggle is active (INSIGHTS_WORK_UNIFY),
  // the rail toggle is redundant → hidden (single source of truth).
  const insightsWorkUnifyEnabled = ref(false)
  // HYBRID_DATA_AGENT_HUB — new additive /data-agents nav entry. OFF → hidden.
  const dataAgentHubEnabled = ref(false)
  // HYBRID_FILE_AGENT — when ON, the Agent Studio rail item is hidden and all
  // agents live under Plugins ▸ Agents instead. OFF → rail renders as today.
  const fileAgentEnabled = ref(false)
  // HYBRID_ORG_CHART — OS Step-3 Departments org-chart shell. OFF → item hidden.
  const orgChartEnabled = ref(false)
  const goChat = () => { if (isCowork.value) router.push('/reports/new') }
  const goCowork = () => { if (!isCowork.value) router.push('/cowork') }
  const loadCoworkFlag = async () => {
    try {
      const res: any = await useMyFetch('/organization/hybrid-flags', { method: 'GET' })
      const rows: any[] = (res?.data?.value as any[]) || []
      coworkEnabled.value = !!rows.find(r => r?.env_name === 'HYBRID_COWORK')?.effective
      insightsWorkUnifyEnabled.value = !!rows.find(r => r?.env_name === 'HYBRID_INSIGHTS_WORK_UNIFY')?.effective
      dataAgentHubEnabled.value = !!rows.find(r => r?.env_name === 'HYBRID_DATA_AGENT_HUB')?.effective
      fileAgentEnabled.value = !!rows.find(r => r?.env_name === 'HYBRID_FILE_AGENT')?.effective
      orgChartEnabled.value = !!rows.find(r => r?.env_name === 'HYBRID_ORG_CHART')?.effective
    } catch {
      coworkEnabled.value = false
      insightsWorkUnifyEnabled.value = false
      dataAgentHubEnabled.value = false
      fileAgentEnabled.value = false
      orgChartEnabled.value = false
    }
  }

  const COLLAPSE_KEY = 'dash_chat_rail_collapsed'

  const rows = ref<RailReport[]>([])
  const loading = ref(false)
  const searchTerm = ref('')
  const creatingReport = ref(false)
  const collapsed = ref(false)

  // ---- Scheduled (live active tasks) ----------------------------------------
  const scheduledTasks = ref<any[]>([])
  // Active tasks only, capped for the rail.
  const activeScheduled = computed(() =>
    scheduledTasks.value.filter(t => t?.is_active).slice(0, 4)
  )
  const openScheduled = () => { router.push('/scheduled-tasks') }
  // Minimal short cadence label for the chip (e.g. "Daily", "Mon", "Hourly").
  const shortCadence = (cron?: string): string => {
    if (!cron) return ''
    const parts = cron.split(' ')
    if (parts.length < 5) return 'Custom'
    const [min, hour, dom, , dow] = parts
    if (min.startsWith('*/') && hour === '*') return 'Hourly'
    if (min !== '*' && hour.startsWith('*/')) return 'Hourly'
    if (min !== '*' && hour !== '*' && !hour.startsWith('*/')) {
      if (dow === '*' && dom === '*') return 'Daily'
      if (dow !== '*') {
        const map: Record<string, string> = { '0': 'Sun', '1': 'Mon', '2': 'Tue', '3': 'Wed', '4': 'Thu', '5': 'Fri', '6': 'Sat' }
        return map[dow.split(',')[0]] || 'Weekly'
      }
      return 'Monthly'
    }
    return 'Custom'
  }
  const fetchScheduled = async () => {
    try {
      const response: any = await useMyFetch('/scheduled-prompts', {
        method: 'GET',
        query: { filter: 'my', limit: 20 },
      })
      if (response?.error?.value) throw response.error.value
      const body = response?.data?.value as any
      scheduledTasks.value = Array.isArray(body?.scheduled_prompts) ? body.scheduled_prompts : []
    } catch {
      // fail-soft — never break the rail
      scheduledTasks.value = []
    }
  }

  // The report id currently being viewed — drives active-row highlight.
  const activeId = computed(() => (route.params.id as string) || '')

  // ---- Collapse state (persisted) -------------------------------------------
  onMounted(() => {
    try {
      collapsed.value = localStorage.getItem(COLLAPSE_KEY) === '1'
    } catch {}
    fetchReports()
    loadCoworkFlag()
    fetchScheduled()
    window.addEventListener('report:titled', onReportTitled as EventListener)
  })
  onUnmounted(() => {
    window.removeEventListener('report:titled', onReportTitled as EventListener)
  })

  // Live auto-title: the report page dispatches this on the first question so the
  // matching rail row updates instantly (no refetch needed).
  function onReportTitled(e: Event) {
    const d = (e as CustomEvent).detail || {}
    if (!d.id || !d.title) return
    const hit = rows.value.find(r => r.id === d.id)
    if (hit) hit.title = d.title
  }

  const toggleCollapsed = () => {
    collapsed.value = !collapsed.value
    try {
      localStorage.setItem(COLLAPSE_KEY, collapsed.value ? '1' : '0')
    } catch {}
  }

  // ---- Fetch -----------------------------------------------------------------
  const fetchReports = async () => {
    loading.value = true
    try {
      const response: any = await useMyFetch('/reports', {
        method: 'GET',
        query: { filter: 'my', limit: 50 },
      })
      if (response?.error?.value) throw response.error.value
      const body = response?.data?.value as any
      rows.value = Array.isArray(body?.reports) ? body.reports : []
    } catch {
      // 404 / network / shape errors -> empty, never crash the layout.
      rows.value = []
    } finally {
      loading.value = false
    }
  }

  // Refetch when navigating between report pages so a newly created chat appears
  // and the active row updates.
  watch(() => route.params.id, () => {
    fetchReports()
  })

  // ---- Date bucketing + relative time ----------------------------------------
  const parseDate = (r: RailReport): Date | null => {
    const iso = r.created_at || r.updated_at
    if (!iso) return null
    const d = new Date(iso)
    return isNaN(d.getTime()) ? null : d
  }

  const relativeTime = (d: Date | null): string => {
    if (!d) return ''
    const diff = Date.now() - d.getTime()
    const mins = Math.floor(diff / 60000)
    if (mins < 1) return 'now'
    if (mins < 60) return `${mins}m`
    const hours = Math.floor(mins / 60)
    if (hours < 24) return `${hours}h`
    const days = Math.floor(hours / 24)
    if (days < 7) return `${days}d`
    const weeks = Math.floor(days / 7)
    if (weeks < 5) return `${weeks}w`
    const months = Math.floor(days / 30)
    if (months < 12) return `${months}mo`
    return `${Math.floor(days / 365)}y`
  }

  const startOfDay = (d: Date) => new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime()

  const bucketOf = (d: Date | null): string => {
    if (!d) return 'Older'
    const today = startOfDay(new Date())
    const dayMs = 86400000
    const day = startOfDay(d)
    if (day === today) return 'Today'
    if (day === today - dayMs) return 'Yesterday'
    if (day > today - 7 * dayMs) return 'Previous 7 days'
    return 'Older'
  }

  const BUCKET_ORDER = ['Today', 'Yesterday', 'Previous 7 days', 'Older']

  // Collapse repeated reports that share the same (normalized) title — and same
  // data source when that field exists — keeping only the most-recent one.
  // Runs BEFORE search/grouping so the filter operates on the deduped set.
  // "untitled report" placeholders are treated as DISTINCT (never collapsed
  // into one) — only identical NON-placeholder titles are merged.
  const dedupedRows = computed(() => {
    const sortKey = (r: RailReport) => {
      const d = parseDate(r)
      return d ? d.getTime() : 0
    }
    const dataSourceOf = (r: any): string =>
      r?.data_source_id ?? r?.dataSourceId ?? r?.data_source ?? r?.studio_id ?? ''

    const seen = new Map<string, RailReport>()
    const result: RailReport[] = []
    for (const r of rows.value) {
      const raw = (r.title || '').trim()
      const norm = raw.toLowerCase()
      // Null/empty/placeholder titles stay distinct — push through untouched.
      if (!norm || norm === 'untitled report') {
        result.push(r)
        continue
      }
      const key = `${norm}::${dataSourceOf(r)}`
      const prev = seen.get(key)
      if (!prev) {
        seen.set(key, r)
        result.push(r)
      } else if (sortKey(r) > sortKey(prev)) {
        // Newer duplicate wins — swap it into the kept slot, preserving order.
        const idx = result.indexOf(prev)
        if (idx !== -1) result[idx] = r
        seen.set(key, r)
      }
    }
    return result
  })

  // Client-side title filter (operates on the deduped set).
  const filteredRows = computed(() => {
    const q = searchTerm.value.trim().toLowerCase()
    if (!q) return dedupedRows.value
    return dedupedRows.value.filter(r => (r.title || 'untitled report').toLowerCase().includes(q))
  })

  const groupedRows = computed(() => {
    const buckets: Record<string, Array<RailReport & { relativeTime: string }>> = {}
    for (const r of filteredRows.value) {
      const d = parseDate(r)
      const label = bucketOf(d)
      ;(buckets[label] ||= []).push({ ...r, relativeTime: relativeTime(d) })
    }
    return BUCKET_ORDER
      .filter(label => buckets[label]?.length)
      .map(label => ({ label, rows: buckets[label] }))
  })

  // ---- Navigation ------------------------------------------------------------
  const openRow = (row: RailReport) => {
    if (row.id === activeId.value) return
    router.push(`/reports/${row.id}`)
  }

  // ---- New chat (lazy creation: report is created on first message, not now) ----
  const createNewReport = async () => {
    // In Cowork mode the "New task" button returns to the Cowork launcher;
    // in Chat mode it opens a fresh report exactly as before (unchanged).
    if (isCowork.value) { await router.push('/cowork'); return }
    await router.push('/reports/new')
  }

  // ---- Inline rename ---------------------------------------------------------
  const renamingId = ref<string | null>(null)
  const renameDraft = ref('')
  const renameInputs = new Map<string, HTMLInputElement>()
  let renameCommitting = false

  const registerRenameInput = (id: string, el: any) => {
    if (el) renameInputs.set(id, el as HTMLInputElement)
    else renameInputs.delete(id)
  }

  const startRename = async (row: RailReport) => {
    renamingId.value = row.id
    renameDraft.value = row.title || ''
    await nextTick()
    const el = renameInputs.get(row.id)
    el?.focus()
    el?.select()
  }

  const cancelRename = () => {
    renamingId.value = null
    renameDraft.value = ''
  }

  const commitRename = async (row: RailReport) => {
    // @blur and @keydown.enter can both fire — guard against a double submit.
    if (renameCommitting || renamingId.value !== row.id) return
    const next = renameDraft.value.trim()
    if (!next || next === (row.title || '')) {
      cancelRename()
      return
    }
    renameCommitting = true
    try {
      const response: any = await useMyFetch(`/reports/${row.id}`, {
        method: 'PUT',
        body: JSON.stringify({ title: next }),
      })
      if (response?.error?.value) throw response.error.value
      // Optimistic local update + refresh to stay in sync with server ordering.
      const hit = rows.value.find(r => r.id === row.id)
      if (hit) hit.title = next
      await fetchReports()
    } catch {
      // leave the list as-is on failure
    } finally {
      renameCommitting = false
      cancelRename()
    }
  }

  // ---- Delete ----------------------------------------------------------------
  const deleteRow = async (row: RailReport) => {
    const label = row.title || 'untitled report'
    if (!window.confirm(`Delete "${label}"?`)) return
    try {
      const response: any = await useMyFetch(`/reports/${row.id}`, { method: 'DELETE' })
      if (response?.error?.value) throw response.error.value
      rows.value = rows.value.filter(r => r.id !== row.id)
      // If we deleted the open chat, fall back to the library.
      if (row.id === activeId.value) await router.push('/reports')
      else await fetchReports()
    } catch {
      // ignore — keep the row visible on failure
    }
  }
</script>
