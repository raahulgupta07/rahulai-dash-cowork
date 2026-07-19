<template>
  <!--
    Project detail — Claude-shape: the layout already owns the global left nav
    (TopNav + AppRail), so this page renders only the CENTRE (breadcrumb ->
    title -> composer -> recent tasks) + a RIGHT context panel (add files /
    memory / context files / scheduled). Self-contained, fail-soft: any 404
    (flag off / not built yet) degrades to an empty state, never a crash.
  -->
  <div class="h-full overflow-y-auto bg-[#FBFBFC] text-[#1c1e22] text-sm">
    <div class="max-w-6xl mx-auto px-4 md:px-8 py-6">

      <!-- breadcrumb -->
      <div class="flex items-center gap-1.5 text-[13px] text-[#6b7280]" :class="compactOn ? 'mb-3' : 'mb-5'">
        <button @click="navigateTo('/projects')" class="hover:text-[#A8330F] transition-colors">Projects</button>
        <span class="text-[#C9C2B6]">/</span>
        <span class="text-[#1c1e22] font-medium truncate">{{ project?.name || 'Untitled project' }}</span>
      </div>

      <!-- Loading -->
      <div v-if="loading" class="flex flex-col items-center justify-center py-20">
        <Spinner class="h-4 w-4 text-[#9aa0aa]" />
        <p class="text-sm text-[#6b7280] mt-2">Loading project…</p>
      </div>

      <div v-else class="grid grid-cols-1 lg:grid-cols-[1fr_340px] gap-6 items-start">

        <!-- ── CENTRE ─────────────────────────────────────── -->
        <div class="min-w-0">
          <!-- folder header: glyph tile + serif title + subtitle + stat meta-row -->
          <div class="flex items-start" :class="compactOn ? 'gap-2.5' : 'gap-3.5'">
            <div class="shrink-0 bg-[#FBEFE4] border border-[#E8C9B5] flex items-center justify-center text-[#C2541E]" :class="compactOn ? 'w-[34px] h-[34px] rounded-[10px]' : 'w-[46px] h-[46px] rounded-[13px]'">
              <UIcon name="i-heroicons-folder" :class="compactOn ? 'w-[17px] h-[17px]' : 'w-[22px] h-[22px]'" />
            </div>
            <div class="min-w-0">
              <h1
                class="font-medium text-[#1c1e22] tracking-tight leading-[1.1] truncate"
                :class="compactOn ? 'text-[20px]' : 'text-[29px]'"
                style="font-family: 'Spectral', ui-serif, Georgia, serif"
              >
                {{ project?.name || 'Untitled project' }}
              </h1>
              <p class="text-[13.5px] text-[#6b7280] max-w-2xl" :class="compactOn ? 'mt-0.5 truncate' : 'mt-2 leading-relaxed'">
                {{ project?.notes || 'A home for the files, tasks and outputs of a piece of work — with memory that carries across every task inside it.' }}
              </p>
              <div class="flex flex-wrap gap-x-4 gap-y-1.5 text-[12px] text-[#9aa0aa]" :class="compactOn ? 'mt-1.5' : 'mt-3'">
                <span class="inline-flex items-center gap-1.5"><UIcon name="i-heroicons-list-bullet" class="w-3.5 h-3.5" /><b class="text-[#6b7280] font-semibold tabular-nums">{{ tasks.length }}</b> tasks</span>
                <span class="inline-flex items-center gap-1.5"><UIcon name="i-heroicons-document" class="w-3.5 h-3.5" /><b class="text-[#6b7280] font-semibold tabular-nums">{{ files.length }}</b> files</span>
                <span class="inline-flex items-center gap-1.5"><UIcon name="i-heroicons-chart-bar" class="w-3.5 h-3.5" /><b class="text-[#6b7280] font-semibold tabular-nums">{{ outputs.length }}</b> outputs</span>
                <span v-if="project?.updated_at" class="inline-flex items-center gap-1.5"><UIcon name="i-heroicons-clock" class="w-3.5 h-3.5" /> updated {{ new Date(project.updated_at).toLocaleDateString() }}</span>
              </div>
            </div>
          </div>

          <!-- composer -->
          <template v-if="leadDefaultOn">
            <!-- Lead Agent one-box composer: context bar + single textarea + one
                 control row. Gated entirely on HYBRID_LEAD_DEFAULT; every handler
                 below (cycleAutonomy/selectedModel/selectedSource/triggerUpload/
                 startTask/schedule) is reused unchanged from the classic branch. -->
            <div :class="compactOn ? 'mt-4' : 'mt-6'">
              <!-- Attached one-box: the Plugins picker sits above; the "Working on"
                   context row is fused as a gray header on top of the input, all inside
                   one border. Every handler (removeActiveDataSource/clearActiveStudio/
                   startTask/cycleAutonomy/selectedModel/triggerUpload) is unchanged. -->

              <!-- one-box: "Working on" context header fused to the input, one border.
                   The Plugins picker lives ON the header (DataSourceSelector #trigger). -->
              <div class="rounded-2xl border border-[#E7EAEE] bg-white overflow-hidden focus-within:border-[#C2541E] transition-colors">
                <!-- Active-context header: what this task is attached to — project ·
                     plugins · agent (Lead Agent, or a chosen studio) · data. Flat text, no capsules.
                     Auto collapses to ONE "All data · Auto" item. -->
                <div class="px-4 py-2.5 bg-[#F5F6F8] border-b border-[#E7EAEE] flex items-center gap-2.5 text-[13px] overflow-x-auto">
                  <span class="inline-flex items-center gap-1.5 shrink-0">
                    <UIcon name="i-heroicons-folder" class="w-3.5 h-3.5 text-[#C2541E]" />
                    <span class="max-w-[42vw] sm:max-w-[160px] truncate font-semibold text-[#1c1e22]">{{ project?.name || 'Untitled project' }}</span>
                  </span>
                  <div class="shrink-0">
                    <DataSourceSelector
                      ref="leadDsSelectorRef"
                      tabbed
                      v-model:selectedDataSources="leadPickerSources"
                      v-model:selectedStudioId="selectedStudioId"
                      :reportDataSources="leadSeedSources"
                      @update:autoActive="v => pluginAutoActive = v"
                    >
                      <template #trigger>
                        <span class="flex items-center">
                          <span class="w-5 h-5 rounded-md bg-[#3B7AF0] ring-2 ring-[#F5F6F8] flex items-center justify-center relative z-30">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-3 h-3 text-white"><path d="M14 3v4a1 1 0 0 0 1 1h4" /><path d="M17 21H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h7l5 5v11a2 2 0 0 1-2 2z" /><line x1="9" y1="13" x2="15" y2="13" /><line x1="9" y1="17" x2="13" y2="17" /></svg>
                          </span>
                          <span class="w-5 h-5 rounded-md bg-[#E4574C] ring-2 ring-[#F5F6F8] flex items-center justify-center relative -ms-1.5 z-20">
                            <svg viewBox="0 0 24 24" class="w-3.5 h-3.5 text-white"><text x="12" y="16" text-anchor="middle" font-size="8" font-weight="700" fill="currentColor" font-family="ui-sans-serif,system-ui,sans-serif">PDF</text></svg>
                          </span>
                          <span class="w-5 h-5 rounded-md bg-[#1F9D57] ring-2 ring-[#F5F6F8] flex items-center justify-center relative -ms-1.5 z-10">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-3 h-3 text-white"><rect x="4" y="4" width="16" height="16" rx="1" /><line x1="4" y1="10" x2="20" y2="10" /><line x1="4" y1="15" x2="20" y2="15" /><line x1="12" y1="4" x2="12" y2="20" /></svg>
                          </span>
                        </span>
                        <span class="font-semibold ms-2">Plugins</span>
                        <span v-if="!pluginAutoActive && leadPickerSources.length" class="text-[#9aa0aa] font-normal ms-1">({{ leadPickerSources.length }})</span>
                      </template>
                    </DataSourceSelector>
                  </div>
                  <span v-if="activeStudio" class="inline-flex items-center gap-1.5 shrink-0 text-[#6b7280]">
                    <UIcon name="i-heroicons-bolt" class="w-3.5 h-3.5 text-[#C2541E]" />
                    <span class="max-w-[42vw] sm:max-w-[160px] truncate">{{ activeStudio.name }}</span>
                    <button type="button" class="text-gray-400 hover:text-gray-700 leading-none" @click="clearActiveStudio">
                      <UIcon name="i-heroicons-x-mark" class="w-3 h-3" />
                    </button>
                  </span>
                  <span v-else class="inline-flex items-center gap-1.5 shrink-0 text-[#6b7280]">
                    <UIcon name="i-heroicons-bolt" class="w-3.5 h-3.5 text-[#C2541E]" /> Lead Agent
                  </span>
                  <!-- Data: Auto → one item; else per-source (cap 3 + overflow) -->
                  <span v-if="pluginAutoActive" class="inline-flex items-center gap-1.5 shrink-0 text-[#6b7280]">
                    <UIcon name="i-heroicons-bolt" class="w-3.5 h-3.5 text-[#C2541E]" /> All data · Auto
                  </span>
                  <template v-else>
                    <span v-for="d in leadPickerSources.slice(0,3)" :key="d.id" class="inline-flex items-center gap-1.5 shrink-0 text-[#6b7280]">
                      <UIcon name="i-heroicons-circle-stack" class="w-3.5 h-3.5 text-[#9aa0aa]" />
                      <span class="max-w-[42vw] sm:max-w-[160px] truncate">{{ d.name || d.label || 'Data agent' }}</span>
                      <button type="button" class="text-gray-400 hover:text-gray-700 leading-none" @click="removeActiveDataSource(d.id)">
                        <UIcon name="i-heroicons-x-mark" class="w-3 h-3" />
                      </button>
                    </span>
                    <span v-if="leadPickerSources.length > 3" class="shrink-0 text-gray-400">+{{ leadPickerSources.length - 3 }} more</span>
                    <span v-if="!leadPickerSources.length" class="shrink-0 text-gray-400">no data</span>
                  </template>
                </div>

                <textarea
                  ref="composerEl"
                  v-model="prompt"
                  rows="3"
                  :disabled="creatingTask"
                  placeholder="Ask a question, or give a task…"
                  class="w-full resize-none bg-transparent px-4 pt-3.5 pb-2 text-[15px] text-[#1c1e22] placeholder-[#9aa0aa] focus:outline-none disabled:opacity-60"
                  @keydown.enter.exact.prevent="startTask()"
                />
                <div class="flex items-center justify-between px-3 pb-3">
                  <div class="flex items-center gap-1.5 text-[12px]">
                    <button
                      @click="triggerUpload"
                      :disabled="uploading"
                      class="inline-flex items-center justify-center h-7 w-7 rounded-lg text-[#6b7280] hover:bg-[#EEF0F3] hover:text-[#A8330F] transition-colors disabled:opacity-50"
                      title="Attach a file to this project"
                    >
                      <Spinner v-if="uploading" class="h-3.5 w-3.5" /><UIcon v-else name="i-heroicons-plus" class="w-4 h-4" />
                    </button>

                    <div v-if="workUi" class="inline-flex items-center rounded-lg bg-[#EEF0F3] border border-[#E7EAEE] p-0.5">
                      <button
                        @click="mode = 'chat'"
                        class="px-2 py-0.5 text-[12px] rounded-md transition-colors"
                        :class="mode === 'chat' ? 'bg-white text-[#1c1e22] shadow-sm' : 'text-[#6b7280]'"
                        title="Ask a question — opens the chat"
                      >Chat</button>
                      <button
                        @click="mode = 'cowork'"
                        class="px-2 py-0.5 text-[12px] rounded-md transition-colors"
                        :class="mode === 'cowork' ? 'bg-white text-[#1c1e22] shadow-sm' : 'text-[#6b7280]'"
                        title="Give a durable workforce task — runs here"
                      >Task</button>
                    </div>

                    <button
                      v-if="workUi && mode === 'cowork'"
                      @click="cycleAutonomy"
                      class="inline-flex items-center gap-1 h-7 px-2 rounded-lg text-[#3a352c] hover:bg-[#EEF0F3] transition-colors"
                      title="How much the workforce may do on its own"
                    >
                      <UIcon :name="AUT_ICON[autonomy]" class="w-3.5 h-3.5 text-[#A8330F]" />
                      <span class="text-[#A8330F]">{{ autonomy }}</span>
                      <UIcon name="i-heroicons-chevron-down" class="w-3 h-3 text-[#9aa0aa]" />
                    </button>

                    <span class="w-px h-4 bg-[#E7EAEE]"></span>

                    <button
                      v-if="schedulesOn"
                      @click="schedFormOpen = true"
                      class="inline-flex items-center justify-center h-7 w-7 rounded-lg text-[#6b7280] hover:bg-[#EEF0F3] hover:text-[#A8330F] transition-colors"
                      title="Schedule this as a recurring task"
                    >
                      <UIcon name="i-heroicons-clock" class="w-4 h-4" />
                    </button>
                  </div>

                  <div class="flex items-center gap-1.5">
                    <label v-if="runtimeOn && workUi && mode === 'cowork'" class="inline-flex items-center gap-1 text-[12px] text-[#6b7280]">
                      <UIcon name="i-heroicons-cpu-chip" class="w-3.5 h-3.5 text-[#A8330F]" />
                      <select
                        v-model="selectedModel"
                        class="bg-transparent border border-[#E7EAEE] rounded-lg px-2 py-1 text-[12px] text-[#1c1e22] focus:outline-none focus:border-[#C2541E]/50 max-w-[160px]"
                        title="Model this task runs on"
                      >
                        <option v-for="m in taskModels" :key="m.id" :value="m.id">{{ m.label }}</option>
                      </select>
                    </label>
                    <button
                      @click="startTask()"
                      :disabled="creatingTask || !prompt.trim()"
                      class="inline-flex items-center justify-center h-8 w-8 rounded-full bg-[#C2541E] text-white hover:bg-[#A8330F] transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
                      title="Send"
                    >
                      <Spinner v-if="creatingTask" class="h-3.5 w-3.5" />
                      <UIcon v-else name="i-heroicons-arrow-up" class="w-4 h-4" />
                    </button>
                  </div>
                </div>
              </div>

              <p class="mt-1 px-1 text-[12px] text-[#9aa0aa]">
                City Agent can make mistakes - double-check results.
              </p>
            </div>
          </template>
          <template v-else>
          <div :class="compactOn ? 'mt-4' : 'mt-6'">
            <div class="rounded-lg bg-white border border-[#E7EAEE] focus-within:border-[#C2541E]/50 transition-colors shadow-sm">
              <textarea
                ref="composerEl"
                v-model="prompt"
                rows="3"
                :disabled="creatingTask"
                :placeholder="workUi ? 'Give this project a task — it uses this project’s files & memory…' : 'Write a message…'"
                class="w-full resize-none bg-transparent px-4 pt-3.5 pb-2 text-[15px] text-[#1c1e22] placeholder-[#9aa0aa] focus:outline-none disabled:opacity-60"
                @keydown.enter.exact.prevent="startTask()"
              />
              <div class="flex items-center justify-between px-3 pb-3">
                <div class="flex items-center gap-2 text-[12px]">
                  <button
                    @click="triggerUpload"
                    :disabled="uploading"
                    class="inline-flex items-center justify-center h-7 w-7 rounded-lg text-[#6b7280] hover:bg-[#EEF0F3] hover:text-[#A8330F] transition-colors disabled:opacity-50"
                    title="Attach a file to this project"
                  >
                    <Spinner v-if="uploading" class="h-3.5 w-3.5" /><UIcon v-else name="i-heroicons-plus" class="w-4 h-4" />
                  </button>

                  <!-- v1.333.0: OpenHands Coder lane toggle removed. -->

                  <div v-if="!leadDefaultOn" class="inline-flex items-center rounded-lg bg-[#EEF0F3] border border-[#E7EAEE] p-0.5">
                    <button
                      @click="mode = 'chat'"
                      class="px-2.5 py-1 text-[12px] rounded-md transition-colors"
                      :class="mode === 'chat' ? 'bg-white text-[#1c1e22] shadow-sm' : 'text-[#6b7280]'"
                    >Chat</button>
                    <button
                      @click="mode = 'cowork'"
                      class="px-2.5 py-1 text-[12px] rounded-md transition-colors"
                      :class="mode === 'cowork' ? 'bg-white text-[#1c1e22] shadow-sm' : 'text-[#6b7280]'"
                    >Cowork</button>
                  </div>
                </div>
                <button
                  @click="startTask()"
                  :disabled="creatingTask || !prompt.trim()"
                  class="inline-flex items-center gap-1.5 px-3.5 py-2 text-[13px] font-medium rounded-xl bg-[#C2541E] text-white hover:bg-[#A8330F] transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
                >
                  <Spinner v-if="creatingTask" class="h-3.5 w-3.5" />
                  <template v-else-if="workUi && mode === 'cowork'">
                    <UIcon name="i-heroicons-bolt" class="w-4 h-4" /> Start task
                  </template>
                  <template v-else>
                    <UIcon name="i-heroicons-paper-airplane" class="w-4 h-4" /> Send
                  </template>
                </button>
              </div>
            </div>

            <!-- autonomy chip (Cowork-first, gated) — visual in Phase 1, wired to
                 approval_mode in Phase 4. -->
            <div v-if="workUi && mode === 'cowork'" class="mt-3 flex items-center gap-2 px-1">
              <button
                @click="cycleAutonomy"
                class="inline-flex items-center gap-1.5 px-2.5 py-1.5 text-[13px] font-medium rounded-lg text-[#3a352c] hover:bg-[#EEF0F3] transition-colors"
                title="How much the workforce may do on its own"
              >
                <UIcon :name="AUT_ICON[autonomy]" class="w-4 h-4 text-[#A8330F]" />
                <span class="text-[#A8330F]">{{ autonomy }}</span>
                <UIcon name="i-heroicons-chevron-down" class="w-3.5 h-3.5 text-[#9aa0aa]" />
              </button>
            </div>

            <!-- Durable Task Runtime pickers (model + data) — only when the
                 runtime is on. Cowork tasks then run via /api/tasks with a live
                 progress panel below. Off → the classic /reports path is used. -->
            <div v-if="runtimeOn && workUi && mode === 'cowork'" class="mt-3 flex flex-wrap items-center gap-2 px-1">
              <label class="inline-flex items-center gap-1.5 text-[12px] text-[#6b7280]">
                <UIcon name="i-heroicons-cpu-chip" class="w-4 h-4 text-[#A8330F]" />
                <select
                  v-model="selectedModel"
                  class="bg-white border border-[#E7EAEE] rounded-lg px-2 py-1 text-[12px] text-[#1c1e22] focus:outline-none focus:border-[#C2541E]/50 max-w-[220px]"
                  title="Model this task runs on"
                >
                  <option v-for="m in taskModels" :key="m.id" :value="m.id">{{ m.label }}</option>
                </select>
              </label>
              <label class="inline-flex items-center gap-1.5 text-[12px] text-[#6b7280]">
                <UIcon name="i-heroicons-circle-stack" class="w-4 h-4 text-[#A8330F]" />
                <select
                  v-model="selectedSource"
                  class="bg-white border border-[#E7EAEE] rounded-lg px-2 py-1 text-[12px] text-[#1c1e22] focus:outline-none focus:border-[#C2541E]/50 max-w-[220px]"
                  title="Data source this task analyzes"
                >
                  <option value="">No data (knowledge only)</option>
                  <option v-for="d in dataSources" :key="d.id" :value="d.id">{{ d.name }}</option>
                </select>
              </label>
            </div>

            <p class="mt-2 px-1 text-[13px] text-[#9aa0aa]">
              <template v-if="workUi && mode === 'cowork'">
                {{ leadDefaultOn ? 'Lead Agent' : 'Cowork' }} · {{ autonomy }} —
                <template v-if="leadDefaultOn">the Lead Agent designs the team and {{ AUT_HINT[autonomy] }}.</template>
                <template v-else>{{ AUT_HINT[autonomy] }}.</template>
              </template>
              <template v-else>Give a task — it picks up this project's files &amp; memory automatically.</template>
            </p>
          </div>
          </template>

          <!-- hidden upload input -->
          <input ref="fileInput" type="file" multiple class="hidden" @change="onFilesPicked" />

          <!-- Active durable task — RIGHT-SIDE drawer (Teleported over a dim scrim).
               Live progress from the event log (replay + poll). Scrim / ✕ close it. -->
          <Teleport to="body">
            <Transition
              enter-active-class="transition-opacity duration-200 ease-out"
              enter-from-class="opacity-0" leave-active-class="transition-opacity duration-200 ease-in"
              leave-to-class="opacity-0">
              <div v-if="activeTask" @click="closeTask"
                   class="fixed inset-0 z-[80] bg-[#1E1810]/40 backdrop-blur-[2px]"></div>
            </Transition>
            <Transition
              enter-active-class="transition-transform duration-300 ease-out"
              enter-from-class="translate-x-full" leave-active-class="transition-transform duration-200 ease-in"
              leave-to-class="translate-x-full">
              <aside v-if="activeTask" role="dialog" aria-label="Task trace"
                     class="fixed top-0 right-0 bottom-0 z-[90] w-[min(560px,94vw)] flex flex-col bg-[#F5F6F8] border-l border-[#E7EAEE] shadow-[-20px_0_50px_-20px_rgba(30,24,16,0.5)]">
                <!-- header -->
                <div class="flex items-center gap-3 px-5 py-4 border-b border-[#E7EAEE] bg-white shrink-0">
                  <Spinner v-if="!isTerminal(taskStatus)" class="h-4 w-4 text-[#C2541E] shrink-0" />
                  <UIcon v-else :name="taskStatus === 'done' ? 'i-heroicons-check-circle' : 'i-heroicons-exclamation-triangle'"
                         class="w-5 h-5 shrink-0" :class="taskStatus === 'done' ? 'text-[#2E7D5B]' : 'text-[#A8330F]'" />
                  <div class="min-w-0 flex-1">
                    <div class="truncate text-[16px] font-medium text-[#1c1e22]" style="font-family:'Spectral',ui-serif,Georgia,serif" :title="activeTask.title">{{ activeTask.title || 'Task' }}</div>
                    <div class="text-[11.5px] text-[#9aa0aa]">{{ taskStatus || 'trace' }}</div>
                  </div>
                  <button v-if="activeTask.result_report_id" @click="navigateTo('/reports/' + activeTask.result_report_id)"
                          class="text-[12px] text-[#C2541E] hover:text-[#A8330F] inline-flex items-center gap-0.5 shrink-0">Open in chat <UIcon name="i-heroicons-arrow-right" class="w-3.5 h-3.5" /></button>
                  <button @click="closeTask" title="Close"
                          class="shrink-0 w-8 h-8 rounded-lg border border-[#E7EAEE] bg-white text-[#9aa0aa] hover:text-[#C2541E] hover:border-[#E8C9B5] flex items-center justify-center"><UIcon name="i-heroicons-x-mark" class="w-4 h-4" /></button>
                </div>
                <!-- Unified transparent-trace renderer (W2): Understood header,
                     per-step trace with inline outputs, answer, approval gate
                     (POST /tasks/{id}/approvals/{cid}). Reuses taskEvents/status. -->
                <div class="flex-1 overflow-y-auto px-5 py-4">
                  <WorkTrace :events="taskEvents" :task-id="activeTask.id" :status="taskStatus" />
                </div>
              </aside>
            </Transition>
          </Teleport>

          <!-- recent tasks — status-dot timeline (Awaiting=purple · Running=amber pulse · Done=green) -->
          <div :class="compactOn ? 'mt-6' : 'mt-8'">
            <div class="flex items-center gap-2.5 mb-3">
              <h2 class="text-[12px] font-semibold uppercase tracking-wide text-[#9aa0aa]">Recent tasks</h2>
              <span v-if="tasks.length" class="text-[11px] font-semibold text-[#6b7280] bg-[#EEF0F3] border border-[#E7EAEE] rounded-full px-2 py-0.5 tabular-nums">{{ tasks.length }}</span>
              <span class="flex-1 h-px bg-[#E7EAEE]"></span>
            </div>
            <div v-if="tasks.length === 0" class="rounded-xl border border-dashed border-[#E7EAEE] py-8 text-center text-[13px] text-[#9aa0aa]">
              No tasks yet — write a message above to start.
            </div>
            <ul v-else :class="compactOn ? 'space-y-1.5' : 'space-y-2.5'">
              <li
                v-for="t in tasksShown"
                :key="t.id"
                @click="openTrace(t)"
                class="group flex items-center gap-3 bg-white border border-[#E7EAEE] cursor-pointer hover:border-[#E8C9B5] hover:shadow-sm transition-all"
                :class="[
                  compactOn ? 'px-3 py-2 rounded-[10px]' : 'px-4 py-3.5 rounded-[13px]',
                  activeTask && activeTask.id === t.id ? 'border-[#C2541E] shadow-[0_0_0_3px_#FBEFE4]' : ''
                ]"
              >
                <!-- status dot -->
                <span
                  class="shrink-0 h-2.5 w-2.5 rounded-full"
                  :class="
                    (t.status||'').toLowerCase().includes('fail')||(t.status||'').toLowerCase().includes('error') ? 'bg-[#A8330F] shadow-[0_0_0_3px_#F6E3DD]'
                    : (t.status||'').toLowerCase().includes('done')||(t.status||'').toLowerCase().includes('complete')||(t.status||'').toLowerCase().includes('success') ? 'bg-[#2E7D5B] shadow-[0_0_0_3px_#E7F1EB]'
                    : (t.status||'').toLowerCase().includes('run')||(t.status||'').toLowerCase().includes('progress')||(t.status||'').toLowerCase().includes('active') ? 'bg-[#B4772E] shadow-[0_0_0_3px_#FBF0E1] animate-pulse'
                    : 'bg-[#6C5CE0] shadow-[0_0_0_3px_#F1EDFB]'
                  "
                ></span>
                <span class="min-w-0 flex-1">
                  <span class="block truncate text-[14px] font-medium text-[#1c1e22]" :title="t.title">{{ t.title || 'untitled task' }}</span>
                  <span v-if="!compactOn" class="block mt-0.5 text-[11.5px] text-[#9aa0aa] truncate">{{ t.status || '—' }}</span>
                </span>
                <span
                  class="shrink-0 text-[10.5px] font-semibold uppercase tracking-wide px-2 py-1 rounded-full"
                  :class="
                    (t.status||'').toLowerCase().includes('fail')||(t.status||'').toLowerCase().includes('error') ? 'bg-[#F6E3DD] text-[#A8330F]'
                    : (t.status||'').toLowerCase().includes('done')||(t.status||'').toLowerCase().includes('complete')||(t.status||'').toLowerCase().includes('success') ? 'bg-[#E7F1EB] text-[#2E7D5B]'
                    : (t.status||'').toLowerCase().includes('run')||(t.status||'').toLowerCase().includes('progress')||(t.status||'').toLowerCase().includes('active') ? 'bg-[#FBF0E1] text-[#B4772E]'
                    : 'bg-[#F1EDFB] text-[#6C5CE0]'
                  "
                >{{
                  (t.status||'').toLowerCase().includes('fail')||(t.status||'').toLowerCase().includes('error') ? 'Failed'
                  : (t.status||'').toLowerCase().includes('done')||(t.status||'').toLowerCase().includes('complete')||(t.status||'').toLowerCase().includes('success') ? 'Done'
                  : (t.status||'').toLowerCase().includes('run')||(t.status||'').toLowerCase().includes('progress')||(t.status||'').toLowerCase().includes('active') ? 'Running'
                  : 'Awaiting'
                }}</span>
                <!-- Door 2: jump straight to the full chat/report page (bypasses the inline trace). -->
                <button
                  type="button"
                  @click.stop="openChat(t)"
                  title="Open in chat"
                  class="shrink-0 inline-flex items-center gap-1 text-[11px] font-medium text-[#6b7280] hover:text-[#C2541E] px-2 py-1 rounded-md hover:bg-[#FBEFE4] transition-colors"
                >
                  <UIcon name="i-heroicons-chat-bubble-left-right" class="w-3.5 h-3.5" />Chat
                </button>
                <UIcon name="i-heroicons-chevron-right" class="shrink-0 w-4 h-4 text-[#C9C2B6] group-hover:text-[#C2541E] transition-colors" />
              </li>
            </ul>
            <button
              v-if="compactOn && tasks.length > TASKS_PREVIEW"
              @click="tasksExpanded = !tasksExpanded"
              class="mt-2 inline-flex items-center gap-1 text-[12px] font-medium text-[#6b7280] hover:text-[#C2541E] px-1 py-0.5 transition-colors"
            >
              <UIcon name="i-heroicons-chevron-down" class="w-3.5 h-3.5 transition-transform" :class="tasksExpanded ? 'rotate-180' : ''" />
              {{ tasksExpanded ? 'Show fewer' : `Show ${tasks.length - TASKS_PREVIEW} more` }}
            </button>
          </div>
        </div>

        <!-- ── RIGHT CONTEXT PANEL ────────────────────────── -->
        <aside :class="compactOn ? 'space-y-2 sticky top-0 max-h-[calc(100vh-3rem)] overflow-y-auto' : 'space-y-4'">

          <!-- add context (compact: dropped — duplicate of the Files upload) -->
          <div v-if="!compactOn" class="rounded-lg bg-[#EEF0F3] border border-[#E7EAEE] p-4">
            <UIcon name="i-heroicons-hand-raised" class="w-5 h-5 text-[#6b7280] mb-2" />
            <p class="font-medium text-[#1c1e22] mb-1">Add context for your project</p>
            <p class="text-[13px] text-[#6b7280] leading-relaxed mb-3">
              Upload documents, data and other files for the agent to reference in every task here.
            </p>
            <button
              @click="triggerUpload"
              :disabled="uploading"
              class="inline-flex items-center gap-1.5 px-3 py-1.5 text-[13px] font-medium rounded-lg bg-white border border-[#E7EAEE] text-[#1c1e22] hover:border-[#C2541E]/40 transition-colors disabled:opacity-50"
            >
              <Spinner v-if="uploading" class="h-3.5 w-3.5" /><UIcon v-else name="i-heroicons-arrow-up-tray" class="w-4 h-4" /> Upload files
            </button>
          </div>

          <!-- instructions (Cowork-first, gated) -->
          <div v-if="workUi" class="rounded-lg bg-white border border-[#E7EAEE]" :class="compactOn ? '' : 'p-4'">
            <div class="flex items-center justify-between" :class="compactOn ? 'px-3.5 py-2.5 cursor-pointer select-none' : 'mb-1'" @click="compactOn && railToggle('instr')">
              <p class="font-medium text-[#1c1e22] flex items-center gap-1.5"><UIcon name="i-heroicons-document-text" class="w-4 h-4" /> Instructions</p>
              <span class="flex items-center gap-1.5">
                <span v-if="compactOn && instrText.trim()" class="w-1.5 h-1.5 rounded-full bg-[#C2541E]"></span>
                <span v-if="!compactOn" class="text-[9px] font-bold tracking-wide text-white bg-[#C2541E] px-1.5 py-0.5 rounded">NEW</span>
                <UIcon v-if="compactOn" name="i-heroicons-chevron-down" class="w-3.5 h-3.5 text-[#9aa0aa] transition-transform" :class="railOpen === 'instr' ? 'rotate-180' : ''" />
              </span>
            </div>
            <div v-show="!compactOn || railOpen === 'instr'" :class="compactOn ? 'px-3.5 pb-3' : ''">
            <p class="text-[13px] text-[#6b7280] leading-relaxed">Tone, format &amp; rules the workforce follows on every task here.</p>

            <!-- editable instructions (plan P6, gated) -->
            <template v-if="workspaceOn">
              <textarea
                v-model="instrText"
                @input="instrDirty = true"
                rows="3"
                placeholder="e.g. Always report figures in MMK. Keep summaries under 5 bullets."
                class="mt-3 w-full resize-none rounded-lg border border-[#E7EAEE] bg-white px-2.5 py-1.5 text-[13px] text-[#1c1e22] placeholder-[#9aa0aa] focus:outline-none focus:border-[#C2541E]/40"
              ></textarea>
              <div v-if="instrDirty" class="mt-2 flex items-center gap-2">
                <button
                  @click="saveInstructions"
                  :disabled="savingInstr"
                  class="inline-flex items-center gap-1.5 px-2.5 py-1.5 text-[13px] font-medium rounded-lg bg-[#C2541E] text-white hover:bg-[#A8330F] transition-colors disabled:opacity-40"
                >
                  <Spinner v-if="savingInstr" class="h-3.5 w-3.5" /><UIcon v-else name="i-heroicons-check" class="w-4 h-4" /> Save
                </button>
                <button @click="loadInstructions" class="text-[12px] text-[#9aa0aa] hover:text-[#1c1e22]">Cancel</button>
              </div>
            </template>
            </div>
          </div>

          <!-- memory -->
          <div class="rounded-lg bg-white border border-[#E7EAEE]" :class="compactOn ? '' : 'p-4'">
            <div class="flex items-center justify-between" :class="compactOn ? 'px-3.5 py-2.5 cursor-pointer select-none' : 'mb-1'" @click="compactOn && railToggle('mem')">
              <p class="font-medium text-[#1c1e22] flex items-center gap-1.5"><UIcon name="i-heroicons-cpu-chip" class="w-4 h-4 text-[#C2541E]" /> Project memory</p>
              <span class="flex items-center gap-1.5">
                <span v-if="workspaceOn" class="text-[11px] text-[#9aa0aa]">{{ memories.length }}</span>
                <span v-else class="inline-flex items-center gap-1 text-[11px] text-[#9aa0aa]"><UIcon name="i-heroicons-lock-closed" class="w-3.5 h-3.5" /> Only you</span>
                <UIcon v-if="compactOn" name="i-heroicons-chevron-down" class="w-3.5 h-3.5 text-[#9aa0aa] transition-transform" :class="railOpen === 'mem' ? 'rotate-180' : ''" />
              </span>
            </div>
            <div v-show="!compactOn || railOpen === 'mem'" :class="compactOn ? 'px-3.5 pb-3' : ''">
            <p class="text-[13px] text-[#6b7280] leading-relaxed">
              Notes + past task outcomes are recalled on every task in this project.
            </p>

            <!-- editable memory (plan P3, gated) -->
            <template v-if="workspaceOn">
              <ul v-if="memories.length" class="mt-3 space-y-1.5">
                <li
                  v-for="m in memories"
                  :key="m.id"
                  class="group flex items-start gap-2 px-2.5 py-2 rounded-lg bg-[#F5F6F8] border border-[#EEF0F3]"
                >
                  <UIcon name="i-heroicons-bookmark" class="w-3.5 h-3.5 text-[#C2541E] mt-0.5 shrink-0" />
                  <span class="min-w-0 flex-1 text-[13px] text-[#1c1e22] leading-snug break-words">{{ m.text }}</span>
                  <button
                    @click="deleteMemory(m.id)"
                    title="Remove"
                    class="opacity-0 group-hover:opacity-100 transition-opacity text-[#9aa0aa] hover:text-[#C2541E] shrink-0"
                  >
                    <UIcon name="i-heroicons-x-mark" class="w-4 h-4" />
                  </button>
                </li>
              </ul>
              <div class="mt-3 flex items-start gap-2">
                <textarea
                  v-model="memText"
                  rows="2"
                  placeholder="Add a note the workforce should always remember…"
                  class="min-w-0 flex-1 resize-none rounded-lg border border-[#E7EAEE] bg-white px-2.5 py-1.5 text-[13px] text-[#1c1e22] placeholder-[#9aa0aa] focus:outline-none focus:border-[#C2541E]/40"
                  @keydown.meta.enter.prevent="addMemory"
                  @keydown.ctrl.enter.prevent="addMemory"
                ></textarea>
                <button
                  @click="addMemory"
                  :disabled="savingMem || !memText.trim()"
                  class="shrink-0 inline-flex items-center gap-1 px-2.5 py-1.5 text-[13px] font-medium rounded-lg bg-[#C2541E] text-white hover:bg-[#A8330F] transition-colors disabled:opacity-40"
                >
                  <Spinner v-if="savingMem" class="h-3.5 w-3.5" /><UIcon v-else name="i-heroicons-plus" class="w-4 h-4" />
                </button>
              </div>
            </template>
            </div>
          </div>

          <!-- Cowork-first feature cards (gated, additive) -->
          <template v-if="workUi">
            <div class="rounded-lg bg-white border border-[#E7EAEE]" :class="compactOn ? '' : 'p-4'">
              <div class="flex items-center justify-between" :class="compactOn ? 'px-3.5 py-2.5 cursor-pointer select-none' : 'mb-1'" @click="compactOn && railToggle('data')">
                <p class="font-medium text-[#1c1e22] flex items-center gap-1.5"><UIcon name="i-heroicons-circle-stack" class="w-4 h-4" /> Connected data</p>
                <span class="flex items-center gap-1.5">
                  <span v-if="workspaceOn" class="text-[11px] text-[#9aa0aa]">{{ pinnedSources.length }}</span>
                  <UIcon v-if="compactOn" name="i-heroicons-chevron-down" class="w-3.5 h-3.5 text-[#9aa0aa] transition-transform" :class="railOpen === 'data' ? 'rotate-180' : ''" />
                </span>
              </div>
              <div v-show="!compactOn || railOpen === 'data'" :class="compactOn ? 'px-3.5 pb-3' : ''">
              <p class="text-[13px] text-[#6b7280] leading-relaxed">Governed BI &amp; data sources scoped to this project.</p>

              <!-- editable pins (plan P4, gated) -->
              <template v-if="workspaceOn">
                <ul v-if="pinnedSources.length" class="mt-3 space-y-1.5">
                  <li
                    v-for="p in pinnedSources"
                    :key="p.id"
                    class="group flex items-center gap-2 px-2.5 py-2 rounded-lg bg-[#F5F6F8] border border-[#EEF0F3]"
                  >
                    <UIcon name="i-heroicons-circle-stack" class="w-3.5 h-3.5 text-[#C2541E] shrink-0" />
                    <span class="min-w-0 flex-1 truncate text-[13px] text-[#1c1e22]" :title="p.name">{{ p.name || 'source' }}</span>
                    <button
                      @click="unpinSource(p.id)"
                      title="Unpin"
                      class="opacity-0 group-hover:opacity-100 transition-opacity text-[#9aa0aa] hover:text-[#C2541E] shrink-0"
                    >
                      <UIcon name="i-heroicons-x-mark" class="w-4 h-4" />
                    </button>
                  </li>
                </ul>

                <!-- add picker -->
                <div class="mt-3">
                  <button
                    v-if="!pinPickerOpen"
                    @click="pinPickerOpen = true"
                    :disabled="!pinnableSources.length"
                    class="inline-flex items-center gap-1.5 px-2.5 py-1.5 text-[13px] font-medium rounded-lg bg-white border border-[#E7EAEE] text-[#1c1e22] hover:border-[#C2541E]/40 transition-colors disabled:opacity-40"
                  >
                    <UIcon name="i-heroicons-plus" class="w-4 h-4" /> Pin a data source
                  </button>
                  <div v-else class="space-y-1">
                    <p class="text-[11px] text-[#9aa0aa] mb-1">Pick a source to pin:</p>
                    <button
                      v-for="d in pinnableSources"
                      :key="d.id"
                      @click="pinSource(d.id)"
                      :disabled="pinning"
                      class="w-full flex items-center gap-2 px-2.5 py-1.5 rounded-lg border border-[#EEF0F3] hover:bg-[#F5F6F8] text-left transition-colors disabled:opacity-50"
                    >
                      <UIcon name="i-heroicons-circle-stack" class="w-3.5 h-3.5 text-[#6b7280] shrink-0" />
                      <span class="min-w-0 flex-1 truncate text-[13px] text-[#1c1e22]">{{ d.name }}</span>
                    </button>
                    <button @click="pinPickerOpen = false" class="text-[11px] text-[#9aa0aa] hover:text-[#1c1e22] mt-1">Cancel</button>
                  </div>
                </div>
              </template>
              </div>
            </div>
            <div class="rounded-lg bg-white border border-[#E7EAEE]" :class="compactOn ? '' : 'p-4'">
              <div class="flex items-center justify-between" :class="compactOn ? 'px-3.5 py-2.5 cursor-pointer select-none' : ''" @click="compactOn && railToggle('wf')">
                <p class="font-medium text-[#1c1e22] flex items-center gap-1.5" :class="compactOn ? '' : 'mb-1'"><UIcon name="i-heroicons-user-group" class="w-4 h-4" /> Workforce</p>
                <span v-if="compactOn" class="flex items-center gap-1.5">
                  <span class="text-[11px]" :class="autoTeamOn ? 'text-[#15803d]' : 'text-[#9aa0aa]'">{{ autoTeamOn ? 'auto' : 'single' }}</span>
                  <UIcon name="i-heroicons-chevron-down" class="w-3.5 h-3.5 text-[#9aa0aa] transition-transform" :class="railOpen === 'wf' ? 'rotate-180' : ''" />
                </span>
              </div>
              <div v-show="!compactOn || railOpen === 'wf'" :class="compactOn ? 'px-3.5 pb-3' : ''">
              <p class="text-[13px] text-[#6b7280] leading-relaxed">Auto-designed team of sub-agents for each task.</p>
              <p class="mt-2 inline-flex items-center gap-1.5 text-[12px] font-medium" :class="autoTeamOn ? 'text-[#15803d]' : 'text-[#9aa0aa]'">
                <span class="w-1.5 h-1.5 rounded-full" :class="autoTeamOn ? 'bg-[#15803d]' : 'bg-[#c9c3b8]'"></span>
                {{ autoTeamOn ? 'Auto-team enabled' : 'Single agent' }}
              </p>
              </div>
            </div>
            <div class="rounded-lg bg-white border border-[#E7EAEE]" :class="compactOn ? '' : 'p-4'">
              <div class="flex items-center justify-between" :class="compactOn ? 'px-3.5 py-2.5 cursor-pointer select-none' : 'mb-1'" @click="compactOn && railToggle('skills')">
                <p class="font-medium text-[#1c1e22] flex items-center gap-1.5"><UIcon name="i-heroicons-sparkles" class="w-4 h-4" /> Skills</p>
                <span class="flex items-center gap-1.5">
                  <span v-if="skillsCount !== null" class="text-[11px] text-[#9aa0aa]">{{ skillsCount }}</span>
                  <UIcon v-if="compactOn" name="i-heroicons-chevron-down" class="w-3.5 h-3.5 text-[#9aa0aa] transition-transform" :class="railOpen === 'skills' ? 'rotate-180' : ''" />
                </span>
              </div>
              <div v-show="!compactOn || railOpen === 'skills'" :class="compactOn ? 'px-3.5 pb-3' : ''">
              <p class="text-[13px] text-[#6b7280] leading-relaxed">Skills this project's tasks may use.</p>
              <button
                @click="navigateTo('/skills')"
                class="mt-2 inline-flex items-center gap-1.5 text-[12px] font-medium text-[#C2541E] hover:underline"
              >
                Manage skills <UIcon name="i-heroicons-arrow-right" class="w-3.5 h-3.5" />
              </button>
              </div>
            </div>
            <div v-if="schedulesOn" class="rounded-lg bg-white border border-[#E7EAEE]" :class="compactOn ? '' : 'p-4'">
              <div class="flex items-center justify-between" :class="compactOn ? 'px-3.5 py-2.5 cursor-pointer select-none' : 'mb-1'" @click="compactOn && railToggle('sched')">
                <p class="font-medium text-[#1c1e22] flex items-center gap-1.5"><UIcon name="i-heroicons-clock" class="w-4 h-4 text-[#C2541E]" /> Scheduled</p>
                <span class="flex items-center gap-1.5">
                  <span class="text-[11px] text-[#9aa0aa]">{{ schedules.length }}</span>
                  <UIcon v-if="compactOn" name="i-heroicons-chevron-down" class="w-3.5 h-3.5 text-[#9aa0aa] transition-transform" :class="railOpen === 'sched' ? 'rotate-180' : ''" />
                </span>
              </div>
              <div v-show="!compactOn || railOpen === 'sched'" :class="compactOn ? 'px-3.5 pb-3' : ''">
              <p class="text-[13px] text-[#6b7280] leading-relaxed">Recurring tasks — e.g. “every Monday 8am”.</p>

              <ul v-if="schedules.length" class="mt-3 space-y-1.5">
                <li
                  v-for="s in schedules"
                  :key="s.id"
                  class="group flex items-start gap-2 px-2.5 py-2 rounded-lg bg-[#F5F6F8] border border-[#EEF0F3]"
                >
                  <UIcon name="i-heroicons-clock" class="w-3.5 h-3.5 text-[#C2541E] mt-0.5 shrink-0" />
                  <span class="min-w-0 flex-1">
                    <span class="block text-[13px] text-[#1c1e22] leading-snug break-words">{{ s.title || s.prompt }}</span>
                    <span class="block text-[11px] text-[#9aa0aa] font-mono">{{ s.cron_expr }}</span>
                  </span>
                  <button
                    @click="deleteSchedule(s.id)"
                    title="Remove"
                    class="opacity-0 group-hover:opacity-100 transition-opacity text-[#9aa0aa] hover:text-[#C2541E] shrink-0"
                  >
                    <UIcon name="i-heroicons-x-mark" class="w-4 h-4" />
                  </button>
                </li>
              </ul>

              <div class="mt-3">
                <button
                  v-if="!schedFormOpen"
                  @click="schedFormOpen = true"
                  class="inline-flex items-center gap-1.5 px-2.5 py-1.5 text-[13px] font-medium rounded-lg bg-white border border-[#E7EAEE] text-[#1c1e22] hover:border-[#C2541E]/40 transition-colors"
                >
                  <UIcon name="i-heroicons-plus" class="w-4 h-4" /> Schedule a task
                </button>
                <div v-else class="space-y-2">
                  <input
                    v-model="schedPrompt"
                    placeholder="Task to run, e.g. Weekly sales summary"
                    class="w-full rounded-lg border border-[#E7EAEE] bg-white px-2.5 py-1.5 text-[13px] text-[#1c1e22] placeholder-[#9aa0aa] focus:outline-none focus:border-[#C2541E]/40"
                  />
                  <div class="flex items-center gap-2">
                    <input
                      v-model="schedCron"
                      placeholder="cron, e.g. 0 8 * * 1"
                      class="min-w-0 flex-1 rounded-lg border border-[#E7EAEE] bg-white px-2.5 py-1.5 text-[13px] font-mono text-[#1c1e22] focus:outline-none focus:border-[#C2541E]/40"
                    />
                    <button
                      @click="addSchedule"
                      :disabled="addingSched || !schedPrompt.trim() || !schedCron.trim()"
                      class="shrink-0 inline-flex items-center gap-1 px-2.5 py-1.5 text-[13px] font-medium rounded-lg bg-[#C2541E] text-white hover:bg-[#A8330F] transition-colors disabled:opacity-40"
                    >
                      <Spinner v-if="addingSched" class="h-3.5 w-3.5" /><UIcon v-else name="i-heroicons-plus" class="w-4 h-4" />
                    </button>
                  </div>
                  <button @click="schedFormOpen = false" class="text-[11px] text-[#9aa0aa] hover:text-[#1c1e22]">Cancel</button>
                </div>
              </div>
              </div>
            </div>
          </template>

          <!-- files (+ drop hint) -->
          <div class="rounded-lg bg-white border border-[#E7EAEE]" :class="compactOn ? '' : 'p-4'">
            <div class="flex items-center justify-between" :class="compactOn ? 'px-3.5 py-2.5 cursor-pointer select-none' : 'mb-2.5'" @click="compactOn && railToggle('files')">
              <p class="font-medium text-[#1c1e22] flex items-center gap-1.5"><UIcon name="i-heroicons-document-duplicate" class="w-4 h-4 text-[#C2541E]" /> Files</p>
              <span class="flex items-center gap-1.5">
                <span class="text-[11px] text-[#9aa0aa]">{{ files.length }}</span>
                <UIcon v-if="compactOn" name="i-heroicons-chevron-down" class="w-3.5 h-3.5 text-[#9aa0aa] transition-transform" :class="railOpen === 'files' ? 'rotate-180' : ''" />
              </span>
            </div>
            <div v-show="!compactOn || railOpen === 'files'" :class="compactOn ? 'px-3.5 pb-3' : ''">
            <div v-if="files.length === 0" class="text-[13px] text-[#9aa0aa]">
              No files yet.
            </div>
            <ul v-else class="space-y-1.5">
              <li
                v-for="f in files"
                :key="f.id"
                class="flex items-center gap-2 px-2 py-1.5 rounded-lg border border-[#EEF0F3] hover:bg-[#F5F6F8] transition-colors"
              >
                <UIcon name="i-heroicons-document" class="w-4 h-4 text-[#6b7280]" />
                <span class="min-w-0 flex-1 truncate text-[13px] text-[#1c1e22]" :title="f.filename">
                  {{ f.filename || 'file' }}
                </span>
                <span v-if="f.size" class="text-[10px] text-[#9aa0aa] shrink-0">{{ humanSize(f.size) }}</span>
              </li>
            </ul>
            <button
              @click="triggerUpload"
              :disabled="uploading"
              class="mt-3 w-full rounded-xl border border-dashed border-[#E7EAEE] py-4 text-center text-[12px] text-[#9aa0aa] hover:border-[#E8C9B5] hover:bg-[#FBFBFC] transition-colors disabled:opacity-50"
            >
              <Spinner v-if="uploading" class="h-4 w-4 mx-auto mb-1" /><UIcon v-else name="i-heroicons-arrow-up-tray" class="w-4 h-4 mx-auto mb-1 text-[#9aa0aa]" />
              <span class="block font-semibold text-[#6b7280]">Drop files here</span>
              auto-attaches to this project
            </button>
            </div>
          </div>

          <!-- outputs -->
          <div v-if="outputs.length" class="rounded-lg bg-white border border-[#E7EAEE]" :class="compactOn ? '' : 'p-4'">
            <div class="flex items-center justify-between" :class="compactOn ? 'px-3.5 py-2.5 cursor-pointer select-none' : ''" @click="compactOn && railToggle('out')">
              <p class="font-medium text-[#1c1e22] flex items-center gap-1.5" :class="compactOn ? '' : 'mb-2.5'"><UIcon name="i-heroicons-chart-bar-square" class="w-4 h-4 text-[#C2541E]" /> Outputs</p>
              <span v-if="compactOn" class="flex items-center gap-1.5">
                <span class="text-[11px] text-[#9aa0aa]">{{ outputs.length }}</span>
                <UIcon name="i-heroicons-chevron-down" class="w-3.5 h-3.5 text-[#9aa0aa] transition-transform" :class="railOpen === 'out' ? 'rotate-180' : ''" />
              </span>
            </div>
            <div v-show="!compactOn || railOpen === 'out'" :class="compactOn ? 'px-3.5 pb-3' : ''">
            <ul class="space-y-1.5">
              <li
                v-for="o in outputs"
                :key="o.id"
                @click="o.report_id && navigateTo('/reports/' + o.report_id)"
                class="flex items-center gap-2 px-2 py-1.5 rounded-lg transition-colors"
                :class="o.report_id ? 'cursor-pointer hover:bg-[#F5F6F8]' : ''"
              >
                <UIcon :name="outputIcon(o.content_type, o.filename)" class="w-5 h-5 text-[#6b7280]" />
                <span class="min-w-0 flex-1 truncate text-[13px] text-[#1c1e22]" :title="o.filename">
                  {{ o.filename || 'output' }}
                </span>
                <UIcon v-if="o.report_id" name="i-heroicons-arrow-right" class="w-3.5 h-3.5 text-[#C2541E] shrink-0" />
              </li>
            </ul>
            </div>
          </div>
        </aside>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, nextTick } from 'vue'
import Spinner from '@/components/Spinner.vue'
import DataSourceSelector from '@/components/prompt/DataSourceSelector.vue'
import WorkTrace from '~/components/work/WorkTrace.vue'
import { useAgent } from '~/composables/useAgent'

definePageMeta({
  layout: 'default',
  auth: true,
})

const route = useRoute()
const projectId = route.params.id as string

interface FileItem { id: string; filename?: string; content_type?: string; size?: number; created_at?: string }
interface OutputItem { id: string; filename?: string; content_type?: string; created_at?: string; report_id?: string }
interface TaskItem { id: string; title?: string; status?: string; updated_at?: string }

const loading = ref(true)
const project = ref<any>(null)
const files = ref<FileItem[]>([])
const outputs = ref<OutputItem[]>([])
const tasks = ref<TaskItem[]>([])

// Project memory (plan P3) — folder-pinned notes recalled on every task here.
// Gated on workspaceOn; when off the card stays a static placeholder.
interface MemItem { id: string; mem_key?: string; text?: string; updated_at?: string }
const memories = ref<MemItem[]>([])
const memText = ref('')
const savingMem = ref(false)

// Folder-pinned data sources (plan P4) — a task run here binds to these when it
// names none. Gated on workspaceOn.
interface PinItem { id: string; name?: string; type?: string }
const pinnedSources = ref<PinItem[]>([])
const pinPickerOpen = ref(false)
const pinning = ref(false)

// Placeholder cards wired (plan P6) — instructions / scheduled / skills / workforce.
const schedulesOn = ref(false)
const autoTeamOn = ref(false)
const instrText = ref('')
const instrDirty = ref(false)
const savingInstr = ref(false)
interface SchedItem { id: string; title?: string; prompt?: string; cron_expr?: string; next_run_at?: string; enabled?: boolean }
const schedules = ref<SchedItem[]>([])
const schedFormOpen = ref(false)
const schedPrompt = ref('')
const schedCron = ref('0 8 * * 1')
const addingSched = ref(false)
const skillsCount = ref<number | null>(null)

const fileInput = ref<HTMLInputElement | null>(null)
const composerEl = ref<HTMLTextAreaElement | null>(null)
const prompt = ref('')
// Default CHAT: a question typed on the folder page opens the report chat
// (project files still bound via project_id). The composer toggle flips to
// 'cowork' for durable workforce tasks.
const mode = ref<'chat' | 'cowork'>('chat')
const uploading = ref(false)
const creatingTask = ref(false)

// ── Durable Task Runtime (gated on TASK_RUNTIME). When on, a Cowork task runs
//    via /api/tasks with a model + data-source picker and a live progress panel.
const runtimeOn = ref(false)
const taskModels = ref<{ id: string; slug: string; label: string }[]>([])
const selectedModel = ref('auto')
const dataSources = ref<{ id: string; name: string }[]>([])
const selectedSource = ref('')          // '' = knowledge-only
const activeTask = ref<any>(null)
const taskStatus = ref<string>('')
const taskEvents = ref<{ seq: number; type: string; data: any }[]>([])
const taskAnswer = ref('')
const pendingCid = ref('')
const approving = ref(false)
let pollHandle: any = null

const TERMINAL = new Set(['done', 'failed'])
function isTerminal(s?: string): boolean { return TERMINAL.has((s || '').toLowerCase()) }

function eventSummary(e: { type: string; data: any }): string {
  const d = e?.data || {}
  if (e.type === 'answer') return String(d.content || '').slice(0, 140)
  if (e.type === 'status') return String(d.status || d.reason || '')
  if (e.type === 'model') return d.requested ? `model ${d.requested}` : ''
  if (e.type === 'plan' && Array.isArray(d.steps)) return d.steps.slice(0, 3).join(' · ')
  if (e.type === 'report.created') return 'report created'
  if (e.type === 'memory.written') return 'saved to project memory'
  if (typeof d === 'object') { const t = d.title || d.message || d.name || d.tool || ''; return String(t).slice(0, 120) }
  return ''
}

// Phase 1 — Cowork-first UI, gated by HYBRID_WORK_PROJECT_UI. When OFF, workUi
// stays false and every new element below is v-if'd out → page byte-identical.
const workUi = ref(false)
// Project Folder workspace — gated on HYBRID_PROJECT_WORKSPACE. When ON, a task
// run from this folder navigates to the report/chat screen once its report is
// born (carrying ?task= so the chat can show the auto-plan). OFF → task stays
// inline exactly as before (byte-identical).
const workspaceOn = ref(false)
// Lead-Agent default — gated on HYBRID_LEAD_DEFAULT. When ON, the Cowork toggle
// is framed as the Lead-Agent path (title/hint only; the composer already
// defaults `mode` to 'cowork' regardless of this flag). OFF → byte-identical.
const leadDefaultOn = ref(false)
// Compact one-viewport layout — gated on HYBRID_PROJECT_COMPACT. When ON the right
// rail folds to accordion rows (one open at a time), the 'Add context' promo card
// hides, tasks render dense (first 6 + Show more) and the header tightens.
// OFF → every :class/v-if below resolves to today's markup (byte-identical).
const compactOn = ref(false)
const railOpen = ref('')
function railToggle(k: string) { railOpen.value = railOpen.value === k ? '' : k }
const tasksExpanded = ref(false)
const TASKS_PREVIEW = 6
const tasksShown = computed(() => (compactOn.value && !tasksExpanded.value) ? tasks.value.slice(0, TASKS_PREVIEW) : tasks.value)

// ── Lead Agent Plugins picker (HYBRID_LEAD_DEFAULT) — Codex-style 3-tab picker +
//    "Working on" active-context strip, mirroring the home composer (PromptBoxV2).
//    The DataSourceSelector owns its own data-source fetch + selection; we consume
//    its v-model/emits to drive the strip and to bind the task's data. Studio name
//    resolves from the shared useAgent() studios list. No report exists yet, so the
//    picker's own persist path is a no-op (reportId is left unset).
const { studios: wkStudios } = useAgent()
const selectedStudioId = ref('')
const pluginAutoActive = ref(true)
const leadPickerSources = ref<any[]>([])
const leadDsSelectorRef = ref<any | null>(null)
// The picker seeds programmatically on mount (a single visible org source arrives
// pre-pinned) — without a touch gate that seed would bind e.g. Power BI to a
// folder CHAT the user never asked for. Only a change AFTER the settle window
// counts as an explicit user pick (same arm pattern as the report page).
const pickerArmed = ref(false)
const pickerTouched = ref(false)
onMounted(() => { setTimeout(() => { pickerArmed.value = true }, 2000) })
watch([leadPickerSources, selectedStudioId], () => { if (pickerArmed.value) pickerTouched.value = true })
const activeStudio = computed<any>(() => ((wkStudios.value as any[]) || []).find((s: any) => String(s.id) === String(selectedStudioId.value)) || null)
// Seed the picker from the folder's pinned data sources (fail-soft — connector-kind
// pins seed as chips; the picker defaults to Auto when there are none).
const leadSeedSources = computed<any[]>(() => (pinnedSources.value || []).map((p: any) => ({ id: p.id, name: p.name })))
function removeActiveDataSource(id: any) {
  leadPickerSources.value = leadPickerSources.value.filter((d: any) => String(d?.id) !== String(id))
}
function clearActiveStudio() { selectedStudioId.value = '' }
const autonomy = ref<'Manual' | 'Auto' | 'Skip'>('Manual')
const AUT_ICON: Record<string, string> = { Manual: 'i-heroicons-hand-raised', Auto: 'i-heroicons-bolt', Skip: 'i-heroicons-forward' }
const AUT_HINT: Record<string, string> = {
  Manual: 'the workforce plans, then asks approval before each consequential step',
  Auto: 'runs and only gates the risky actions',
  Skip: 'runs free, no pauses',
}
function cycleAutonomy() {
  const o = ['Manual', 'Auto', 'Skip'] as const
  autonomy.value = o[(o.indexOf(autonomy.value) + 1) % 3]
}
async function loadFlag() {
  try {
    const resp = await useMyFetch('/organization/hybrid-flags', { method: 'GET' })
    const rows = ((resp as any)?.data?.value as any[]) || []
    const row = rows.find((r) => r.key === 'WORK_PROJECT_UI' || r.env_name === 'HYBRID_WORK_PROJECT_UI')
    workUi.value = !!row?.effective
    const rt = rows.find((r) => r.key === 'TASK_RUNTIME' || r.env_name === 'HYBRID_TASK_RUNTIME')
    runtimeOn.value = !!rt?.effective
    const pw = rows.find((r) => r.key === 'PROJECT_WORKSPACE' || r.env_name === 'HYBRID_PROJECT_WORKSPACE')
    workspaceOn.value = !!pw?.effective
    const sc = rows.find((r) => r.key === 'PROJECT_SCHEDULED' || r.env_name === 'HYBRID_PROJECT_SCHEDULED')
    schedulesOn.value = !!sc?.effective
    const at = rows.find((r) => r.key === 'AUTO_TEAM' || r.env_name === 'HYBRID_AUTO_TEAM')
    autoTeamOn.value = !!at?.effective
    const ld = rows.find((r) => r.key === 'LEAD_DEFAULT' || r.env_name === 'HYBRID_LEAD_DEFAULT')
    leadDefaultOn.value = !!ld?.effective
    const pc = rows.find((r) => r.key === 'PROJECT_COMPACT' || r.env_name === 'HYBRID_PROJECT_COMPACT')
    compactOn.value = !!pc?.effective
  } catch {
    workUi.value = false
  }
}

async function loadTaskModels() {
  const d = await safeGet('/tasks/models')  // 404 when runtime off → []
  taskModels.value = asArray(d)
  if (!taskModels.value.length) taskModels.value = [{ id: 'auto', slug: 'auto', label: 'Auto (recommended)' }]
}
async function loadDataSources() {
  const d = await safeGet('/data_sources')
  dataSources.value = asArray(d).map((x: any) => ({ id: x.id, name: x.name || x.type || 'source' }))
}

function asArray(data: any): any[] {
  return Array.isArray(data) ? data : (data?.items || data?.files || data?.outputs || data?.tasks || [])
}

function humanSize(n?: number): string {
  if (!n || n < 0) return ''
  const u = ['B', 'KB', 'MB', 'GB']
  let i = 0
  let v = n
  while (v >= 1024 && i < u.length - 1) { v /= 1024; i++ }
  return `${v.toFixed(v < 10 && i > 0 ? 1 : 0)}${u[i]}`
}

function outputIcon(ct?: string, name?: string): string {
  const s = `${ct || ''} ${name || ''}`.toLowerCase()
  if (s.includes('sheet') || s.includes('xlsx') || s.includes('csv') || s.includes('excel')) return 'i-heroicons-table-cells'
  if (s.includes('presentation') || s.includes('pptx') || s.includes('deck') || s.includes('slides')) return 'i-heroicons-presentation-chart-bar'
  if (s.includes('pdf')) return 'i-heroicons-document-text'
  if (s.includes('word') || s.includes('docx') || s.includes('document')) return 'i-heroicons-document-text'
  if (s.includes('image') || s.includes('png') || s.includes('jpg')) return 'i-heroicons-photo'
  return 'i-heroicons-document'
}

function statusClass(status?: string): string {
  const s = (status || '').toLowerCase()
  if (s.includes('done') || s.includes('complete') || s.includes('success')) return 'bg-[#E6F0E6] text-[#3F7A3F]'
  if (s.includes('run') || s.includes('progress') || s.includes('active')) return 'bg-[#FBF1DD] text-[#8A5A12]'
  if (s.includes('fail') || s.includes('error')) return 'bg-[#F6E3DD] text-[#A8330F]'
  return 'bg-[#EEF0F3] text-[#6b7280]'
}

function statusDot(status?: string): string {
  const s = (status || '').toLowerCase()
  if (s.includes('done') || s.includes('complete') || s.includes('success')) return 'bg-[#3F7A3F]'
  if (s.includes('run') || s.includes('progress') || s.includes('active')) return 'bg-[#C2541E]'
  if (s.includes('fail') || s.includes('error')) return 'bg-[#A8330F]'
  return 'bg-[#C9C2B6]'
}

async function safeGet(path: string): Promise<any> {
  try {
    const resp = await useMyFetch(path, { method: 'GET' })
    if ((resp as any)?.error?.value) return null
    return (resp as any)?.data?.value ?? null
  } catch {
    return null
  }
}

async function loadProject() {
  project.value = (await safeGet(`/projects/${projectId}`)) || { id: projectId, name: '' }
}
async function loadFiles() {
  files.value = asArray(await safeGet(`/projects/${projectId}/files`))
}
async function loadOutputs() {
  outputs.value = asArray(await safeGet(`/projects/${projectId}/outputs`))
}
async function loadTasks() {
  tasks.value = asArray(await safeGet(`/projects/${projectId}/tasks`))
}
async function loadMemory() {
  if (!workspaceOn.value) { memories.value = []; return }  // 404 when off
  memories.value = asArray(await safeGet(`/projects/${projectId}/memory`))
}
async function addMemory() {
  const t = memText.value.trim()
  if (!t || savingMem.value) return
  savingMem.value = true
  try {
    await useMyFetch(`/projects/${projectId}/memory`, {
      method: 'POST',
      body: { text: t, mem_key: null },
    })
    memText.value = ''
    await loadMemory()
  } finally {
    savingMem.value = false
  }
}
async function deleteMemory(id: string) {
  try {
    await useMyFetch(`/projects/${projectId}/memory/${id}`, { method: 'DELETE' })
  } catch {}
  await loadMemory()
}
async function loadPinnedSources() {
  if (!workspaceOn.value) { pinnedSources.value = []; return }  // 404 when off
  pinnedSources.value = asArray(await safeGet(`/projects/${projectId}/data-sources`))
}
async function pinSource(id: string) {
  if (!id || pinning.value) return
  pinning.value = true
  try {
    await useMyFetch(`/projects/${projectId}/data-sources`, {
      method: 'POST',
      body: { data_source_id: id },
    })
    pinPickerOpen.value = false
    await loadPinnedSources()
  } finally {
    pinning.value = false
  }
}
async function unpinSource(id: string) {
  try {
    await useMyFetch(`/projects/${projectId}/data-sources/${id}`, { method: 'DELETE' })
  } catch {}
  await loadPinnedSources()
}
// org data sources available to pin, minus those already pinned
const pinnableSources = computed(() => {
  const have = new Set(pinnedSources.value.map((p) => p.id))
  return dataSources.value.filter((d) => !have.has(d.id))
})

// ── P6: instructions ──────────────────────────────────────────────
async function loadInstructions() {
  if (!workspaceOn.value) return
  const d = await safeGet(`/projects/${projectId}/instructions`)
  instrText.value = (d && d.text) || ''
  instrDirty.value = false
}
async function saveInstructions() {
  if (savingInstr.value) return
  savingInstr.value = true
  try {
    await useMyFetch(`/projects/${projectId}/instructions`, {
      method: 'PUT',
      body: { text: instrText.value },
    })
    instrDirty.value = false
  } finally {
    savingInstr.value = false
  }
}

// ── P6: scheduled tasks (existing /tasks/schedules backend) ────────
async function loadSchedules() {
  if (!workspaceOn.value || !schedulesOn.value) { schedules.value = []; return }
  schedules.value = asArray(await safeGet(`/tasks/schedules?project_id=${projectId}`))
}
async function addSchedule() {
  const p = schedPrompt.value.trim()
  const c = schedCron.value.trim()
  if (!p || !c || addingSched.value) return
  addingSched.value = true
  try {
    await useMyFetch('/tasks/schedules', {
      method: 'POST',
      body: { prompt: p, cron_expr: c, project_id: projectId, mode: 'cowork', autonomy: 'manual' },
    })
    schedPrompt.value = ''
    schedCron.value = '0 8 * * 1'
    schedFormOpen.value = false
    await loadSchedules()
  } finally {
    addingSched.value = false
  }
}
async function deleteSchedule(id: string) {
  try {
    await useMyFetch(`/tasks/schedules/${id}`, { method: 'DELETE' })
  } catch {}
  await loadSchedules()
}

// ── P6: skills count (read-only, links to /skills) ────────────────
async function loadSkillsCount() {
  if (!workUi.value) return
  const d = await safeGet('/skills')
  const rows = asArray(d)
  skillsCount.value = rows.length
}

function triggerUpload() {
  fileInput.value?.click()
}

function focusComposer() {
  composerEl.value?.focus()
}

async function onFilesPicked(e: Event) {
  const input = e.target as HTMLInputElement
  const picked = Array.from(input.files || [])
  if (picked.length === 0) return
  uploading.value = true
  try {
    for (const file of picked) {
      try {
        // 1. upload the raw file
        const fd = new FormData()
        fd.append('file', file)
        const up = await useMyFetch('/files', { method: 'POST', body: fd })
        if ((up as any)?.error?.value) continue
        const upRes = (up as any)?.data?.value
        if (!upRes?.id) continue
        // 2. attach it to this project
        await useMyFetch(`/projects/${projectId}/files`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ file_id: upRes.id }),
        })
      } catch {
        // skip this file, keep going
      }
    }
    await loadFiles()
  } finally {
    uploading.value = false
    if (input) input.value = ''
  }
}

async function startTask() {
  if (creatingTask.value) return
  const msg = prompt.value.trim()
  if (!msg) return
  // Durable Task Runtime path: a Cowork task runs via /api/tasks with a live
  // progress panel right here. Chat, or runtime-off, falls through to /reports.
  if (runtimeOn.value && workUi.value && mode.value === 'cowork') {
    creatingTask.value = true
    try {
      const resp = await useMyFetch('/tasks', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt: msg,
          project_id: projectId,
          autonomy: autonomy.value.toLowerCase(),
          model_slug: selectedModel.value,
          mode: 'cowork',
          lane: 'native',
          // Lead Agent one-box composer sources come from the Plugins picker (Auto →
          // [] lets the Lead Agent auto-pick; the folder's data is still bound via
          // project_id server-side). Classic composer keeps the single-source select.
          data_sources: leadDefaultOn.value
            ? (pluginAutoActive.value ? [] : leadPickerSources.value.map((d: any) => d.id).filter(Boolean))
            : (selectedSource.value ? [selectedSource.value] : []),
        }),
      })
      if ((resp as any)?.error?.value) throw new Error('create failed')
      const data = (resp as any)?.data?.value
      if (data?.id) {
        prompt.value = ''
        beginTask(data)
        loadTasks()
      }
    } catch {
      // fail-soft: stay on the page
    } finally {
      creatingTask.value = false
    }
    return
  }
  creatingTask.value = true
  try {
    const resp = await useMyFetch('/reports', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        title: msg ? msg.slice(0, 80) : 'untitled report',
        project_id: projectId,
        // Folder chat grounds on the FOLDER's files by default. An external source
        // binds only when the user explicitly touched the picker — the picker's
        // programmatic mount-seed (single org source pre-pinned) must not attach
        // Power BI etc. to a folder question.
        data_sources: leadDefaultOn.value
          ? (pickerTouched.value && !pluginAutoActive.value
              ? leadPickerSources.value.map((d: any) => d.id).filter(Boolean)
              : [])
          : (selectedSource.value ? [selectedSource.value] : []),
      }),
    })
    if ((resp as any)?.error?.value) throw new Error('create failed')
    const data = (resp as any)?.data?.value
    if (data?.id) {
      // Backend ignores body new_message — the report page sends the first
      // message itself from the ?new_message query (same handoff PromptBoxV2 uses).
      await navigateTo({
        path: `/reports/${data.id}`,
        query: { new_message: msg, mode: mode.value },
      })
    }
  } catch {
    // fail-soft: stay on the page
  } finally {
    creatingTask.value = false
  }
}

// Open a task from the Recent-tasks list. Unified rows (workspace on) carry a
// `kind` + `report_id`: a report opens directly; a Work task opens its bound
// report if it has one, else resumes the inline live watch (P1 auto-navigates
// once its report is born). Old rows (flag off) have only `id` -> report id.
// Door 1 (card body): open the inline durable-trace panel. A Work task shows its
// live/replayed WorkTrace here (carrying any existing report id so the header's
// "Open in chat" appears immediately). A pure report row has no durable trace,
// so it falls back to the chat page.
function openTrace(t: any) {
  if (t?.kind === 'work_task') {
    return beginTask({ id: t.id, status: t.status, result_report_id: t.report_id || t.result_report_id })
  }
  return openChat(t)
}

// Door 2 (Chat button / panel header): go to the full chat/report page. If a Work
// task has no report yet, fall back to the inline trace (nothing to open in chat).
function openChat(t: any) {
  const rid = t?.report_id || t?.result_report_id || (t?.kind !== 'work_task' ? t?.id : null)
  if (rid) return navigateTo('/reports/' + rid)
  return beginTask({ id: t.id, status: t.status })
}

function stopPolling() { if (pollHandle) { clearInterval(pollHandle); pollHandle = null } }

function beginTask(task: any) {
  stopPolling()
  activeTask.value = task
  taskStatus.value = task.status || 'queued'
  taskEvents.value = []
  taskAnswer.value = ''
  pendingCid.value = ''
  pollTask()  // immediate first pull
  pollHandle = setInterval(pollTask, 2000)
}

async function pollTask() {
  const t = activeTask.value
  if (!t) return
  const last = taskEvents.value.length ? taskEvents.value[taskEvents.value.length - 1].seq : -1
  const d = await safeGet(`/tasks/${t.id}/events?after=${last}`)
  if (!d) return
  taskStatus.value = d.status || taskStatus.value
  for (const e of (d.events || [])) {
    taskEvents.value.push(e)
    if (e.type === 'answer') taskAnswer.value = String(e.data?.content || '')
    if (e.type === 'cowork.approval_request') pendingCid.value = e.data?.confirmation_id || pendingCid.value
    if (e.type === 'report.created' && e.data?.report_id) {
      // Once the report is born, keep watching the durable trace INLINE (Door 1)
      // and just surface its id so the header's "Open in chat" (Door 3) lights up.
      // No auto-handoff — the user chooses trace vs chat.
      activeTask.value = { ...activeTask.value, result_report_id: e.data.report_id }
    }
  }
  if (taskStatus.value === 'running') pendingCid.value = ''  // cleared once it resumes
  if (isTerminal(taskStatus.value)) { stopPolling(); loadOutputs(); loadTasks() }
}

async function respondApproval(approved: boolean) {
  if (!activeTask.value || !pendingCid.value || approving.value) return
  approving.value = true
  try {
    await useMyFetch(`/tasks/${activeTask.value.id}/approvals/${pendingCid.value}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ approved }),
    })
    pendingCid.value = ''
    await pollTask()
  } catch {
    // fail-soft
  } finally {
    approving.value = false
  }
}

function closeTask() { stopPolling(); activeTask.value = null }

onMounted(async () => {
  loading.value = true
  await loadFlag()
  try {
    // project header first so the shell renders fast; the rest fill in parallel.
    await loadProject()
    const jobs = [loadFiles(), loadOutputs(), loadTasks()]
    if (workspaceOn.value) jobs.push(loadMemory(), loadPinnedSources(), loadInstructions(), loadSchedules())
    if (workUi.value) jobs.push(loadSkillsCount())
    // pin picker needs the org data-source list even when the task runtime is off
    if (workspaceOn.value && !runtimeOn.value) jobs.push(loadDataSources())
    if (runtimeOn.value) jobs.push(loadTaskModels(), loadDataSources())
    await Promise.all(jobs)
    // Lead Agent: default the data picker to the folder's pinned source instead
    // of "No data (knowledge only)" — the Lead Agent already has it in scope.
    if (leadDefaultOn.value && pinnedSources.value.length && !selectedSource.value) {
      const pinned = pinnedSources.value[0]
      if (!dataSources.value.some((d) => d.id === pinned.id)) {
        dataSources.value = [{ id: pinned.id, name: pinned.name || 'Data source' }, ...dataSources.value]
      }
      selectedSource.value = pinned.id
    }
  } finally {
    loading.value = false
    await nextTick()
    focusComposer()
  }
})

onUnmounted(stopPolling)
</script>
