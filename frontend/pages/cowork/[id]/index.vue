<template>
  <!-- Cowork RUN page. The shared ChatHistoryRail (Chat|Cowork toggle · New task ·
       History) is injected on the LEFT by layouts/default.vue for any /cowork/*
       route — this page owns the CENTER transcript + composer and the RIGHT
       mission-control board. Chat + reports pages are UNTOUCHED; this is additive
       and reuses the report page's SSE reader + the shared ~/utils/stepMap. -->
  <div class="h-full flex min-h-0">
    <!-- ================= CENTER: task transcript + composer ================= -->
    <main class="flex-1 min-w-0 flex flex-col bg-[#F5F6F8]">
      <!-- header -->
      <div class="px-6 pt-3 pb-3 border-b border-[#E7EAEE] flex items-center gap-2.5 shrink-0">
        <span class="w-[22px] h-[22px] rounded-md bg-[#2E7D5B] text-white text-[13px] font-extrabold inline-flex items-center justify-center">✳</span>
        <h1 class="text-[14.5px] font-bold text-[#1c1e22] truncate" style="font-family: ui-serif, Georgia, serif">
          {{ report && report.title ? report.title : 'Cowork task' }}
        </h1>
        <span class="inline-flex items-center gap-1.5 text-[11.5px] font-bold rounded-full px-2.5 py-1"
          :style="{ background: statusDotBg, color: statusColor }">
          <span class="w-[7px] h-[7px] rounded-full" :class="statusLabel === 'Working' ? 'cw-pulse' : ''" :style="{ background: statusColor }"></span>{{ statusLabel }}
        </span>
      </div>

      <!-- detach-to-background banner (appears mid-run) -->
      <transition name="cw-slide">
        <div v-if="showDetach" class="mx-6 mt-3 flex items-center gap-2.5 rounded-xl border border-[#2E7D5B] bg-[#E6F2EA] px-3.5 py-2.5 text-[12.5px] text-[#1c1e22]">
          <UIcon name="i-heroicons-arrow-right-circle" class="w-4 h-4 text-[#2E7D5B] shrink-0" />
          <span>Running in background — <b class="text-[#2E7D5B]">close the laptop, we'll notify you</b> when it's delivered.</span>
          <button class="ml-auto text-[#9E978A] hover:text-[#1c1e22]" title="Dismiss" @click="showDetach = false; detachDismissed = true">✕</button>
        </div>
      </transition>

      <!-- transcript -->
      <div ref="scrollEl" class="flex-1 overflow-y-auto px-6 py-5">
        <!-- empty hero -->
        <div v-if="!messages.length && !streaming" class="max-w-[520px] mx-auto text-center py-12">
          <div class="w-[46px] h-[46px] rounded-xl bg-[#2E7D5B] inline-flex items-center justify-center text-white text-[26px] mb-3.5">✳</div>
          <h2 class="text-[26px] font-semibold text-[#1c1e22] mb-2" style="font-family: ui-serif, Georgia, serif">What should CityAgent get done?</h2>
          <p class="text-[#6b7280]">Describe an outcome. Plan → approve → workforce → delivered files.</p>
        </div>

        <div class="max-w-[760px] mx-auto space-y-5">
          <template v-for="m in messages" :key="m.id">
            <!-- user task bubble (right-aligned, bordered box — NOT a colored bubble) -->
            <div v-if="m.role === 'user'" class="flex justify-end gap-2.5 flex-row-reverse">
              <div class="w-[29px] h-[29px] rounded-full bg-[#1c1e22] text-white text-[12.5px] font-bold inline-flex items-center justify-center shrink-0">{{ userInitial }}</div>
              <div class="max-w-[560px] rounded-xl bg-white border border-[#E7EAEE] px-3.5 py-2.5 text-[13.5px] leading-relaxed text-[#1c1e22] whitespace-pre-wrap">
                {{ m.prompt && m.prompt.content }}
              </div>
            </div>

            <!-- agent turn: CityAgent avatar + thought process + final answer -->
            <div v-else class="flex gap-3">
              <div class="w-[29px] h-[29px] rounded-full shrink-0 cw-cava"></div>
              <div class="flex-1 min-w-0 space-y-3">
                <!-- Thought process (collapsible) -->
                <div v-if="renderSteps(m).length" class="cw-thought">
                  <div class="flex items-center gap-2 text-[13px] font-semibold cursor-pointer select-none" @click="toggleSteps(m)">
                    <UIcon v-if="m.status === 'in_progress'" name="i-heroicons-clock" class="w-4 h-4 text-[#D9922E]" />
                    <UIcon v-else name="i-heroicons-check-circle" class="w-4 h-4 text-[#2E7D5B]" />
                    <span>{{ m.status === 'in_progress' ? 'Thinking…' : 'Thought process' }} · {{ renderSteps(m).length }} steps · {{ m.status === 'in_progress' ? (stepsDoneCount(m) + '/' + renderSteps(m).length) : 'Done' }}</span>
                    <UIcon name="i-heroicons-chevron-right" class="w-3.5 h-3.5 text-[#9E978A] transition-transform" :class="isStepsOpen(m) ? 'rotate-90' : ''" />
                  </div>
                  <div v-if="isStepsOpen(m)" class="mt-3 pl-1">
                    <div v-for="(s, i) in renderSteps(m)" :key="s.id + ':' + i" class="flex gap-3 pb-3 last:pb-0 relative">
                      <div class="relative shrink-0 w-[11px] flex justify-center">
                        <span class="w-[9px] h-[9px] rounded-full mt-[3px]"
                          :style="{ background: s.status === 'done' || isDone(s) ? '#2E7D5B' : s.status === 'run' ? '#D9922E' : s.status === 'err' ? '#C0492F' : '#E1D8C7' }"></span>
                        <span v-if="i < renderSteps(m).length - 1" class="absolute top-[12px] -bottom-[13px] left-1/2 -translate-x-1/2 w-[2px] bg-[#E7EAEE]"></span>
                      </div>
                      <div class="min-w-0 flex-1">
                        <div class="text-[13.5px] text-[#1c1e22] flex items-center gap-1.5 flex-wrap">
                          <UIcon :name="iconName(s)" class="w-3.5 h-3.5 text-[#9E978A] shrink-0" />
                          <span class="truncate">{{ stepCleanTitle(s) }}</span>
                          <span v-if="s.department" class="text-[10px] text-[#9E978A]">· {{ s.department }}</span>
                        </div>
                        <div class="flex items-center gap-2 mt-1">
                          <span v-if="stepSkillName(s)" class="text-[11px] font-mono bg-[#F5F6F8] border border-[#E7EAEE] rounded px-1.5">{{ stepSkillName(s) }}</span>
                          <span v-if="s.recoveredLabel" class="text-[10px] font-semibold rounded bg-[#FBEFD9] text-[#8A5A1E] px-1.5 py-0.5">{{ s.recoveredLabel }}</span>
                          <span v-if="s.durationMs" class="text-[11px] font-mono text-[#9E978A]">{{ Math.round(s.durationMs) }}ms</span>
                        </div>
                        <div v-if="s.why" class="text-[12px] text-[#6b7280] mt-1 leading-snug">{{ s.why }}</div>
                      </div>
                    </div>
                  </div>
                </div>

                <!-- final answer (flush markdown, no card) -->
                <div v-if="finalAnswer(m)" class="markdown-wrapper text-[13.5px] leading-relaxed text-[#1c1e22]" dir="auto">
                  <MarkdownRender
                    :content="finalAnswer(m)"
                    :final="m.status !== 'in_progress'"
                    :typewriter="m.status === 'in_progress'"
                    :render-code-blocks-as-pre="true"
                    class="markdown-content"
                  />
                </div>
                <div v-else-if="m.status === 'in_progress' && !renderSteps(m).length" class="flex items-center gap-2 text-[12px] text-[#9E978A]">
                  <Spinner class="h-3.5 w-3.5" /> Working…
                </div>
                <div v-else-if="m.status === 'error'" class="text-[13px] text-[#C0492F]">
                  Something went wrong on this task. Try again.
                </div>
              </div>
            </div>
          </template>

          <!-- Inline approval cards (Allow / Deny) for the running turn -->
          <div v-if="pendingApprovals.length" class="space-y-2 pl-[41px]">
            <div v-for="card in pendingApprovals" :key="card.id"
              class="rounded-xl border-[1.4px] border-[#D9922E] bg-[#FBEFD9] p-3.5">
              <div class="flex items-center gap-2 text-[13px] font-extrabold text-[#1c1e22]">
                <UIcon name="i-heroicons-lock-closed" class="w-4 h-4 text-[#D9922E]" /> Approve action
              </div>
              <div class="text-[12px] text-[#6b7280] mt-1 mb-2.5">
                {{ card.summary }} <b v-if="card.tool" class="text-[#1c1e22] font-mono text-[11.5px]">· {{ card.tool }}</b>
                <span v-if="card.outward" class="ml-1 text-[10px] font-semibold rounded bg-[#F3D9C2] text-[#8A4B1E] px-1.5 py-0.5">sends outward</span>
                <span v-if="card.unsafe" class="ml-1 text-[10px] font-semibold rounded bg-[#F6D6CE] text-[#8A2A15] px-1.5 py-0.5">flagged unsafe</span>
              </div>
              <div class="flex items-center gap-2 flex-wrap">
                <button class="rounded-lg bg-[#C2541E] text-white px-3.5 py-1.5 text-[12.5px] font-bold hover:bg-[#A8330F] disabled:opacity-40"
                  :disabled="card.resolving" @click="respondApproval(card.id, true, card.always)">✓ Allow</button>
                <button class="rounded-lg bg-white border border-[#E1D8C7] text-[#1c1e22] px-3.5 py-1.5 text-[12.5px] font-bold hover:bg-[#F5F6F8] disabled:opacity-40"
                  :disabled="card.resolving" @click="respondApproval(card.id, false)">Deny</button>
                <label v-if="card.tool" class="ml-auto flex items-center gap-1.5 text-[11.5px] text-[#6b7280] cursor-pointer">
                  <input type="checkbox" v-model="card.always" class="accent-[#C2541E]" /> Always allow this tool for this run
                </label>
                <label class="flex items-center gap-1.5 text-[11.5px] text-[#6b7280] cursor-pointer" :class="!card.tool ? 'ml-auto' : ''">
                  <input type="checkbox" v-model="alwaysAllow" class="accent-[#C2541E]" /> Always allow this run
                </label>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- steer bar (only while running) -->
      <div class="px-6">
        <transition name="cw-slide">
          <div v-if="streaming" class="max-w-[760px] mx-auto flex items-center gap-2.5 rounded-xl border border-[#E1D8C7] bg-white px-3 py-2 mb-2 shadow-sm">
            <span class="flex-1 text-[12.5px] text-[#6b7280]">{{ takeoverNote || 'Redirect the run, or take the wheel…' }}</span>
            <button class="rounded-lg bg-[#FBEFD9] text-[#8A5A1E] px-3 py-1.5 text-[11.5px] font-bold" @click="takeOver">Take over</button>
            <button class="rounded-lg px-3 py-1.5 text-[11.5px] font-bold text-[#C0492F]" style="background:rgba(192,73,47,.14)" @click="stopRun">Stop</button>
          </div>
        </transition>
      </div>

      <!-- ================= COMPOSER (cowork grammar) ================= -->
      <div class="px-6 pb-6 pt-1 shrink-0">
        <div class="max-w-[760px] mx-auto rounded-2xl border border-[#E1D8C7] bg-white shadow-sm p-2">
          <div v-if="uploadedFiles.length" class="flex flex-wrap gap-1.5 px-2 pt-1.5">
            <span v-for="f in uploadedFiles" :key="f.id || f.name" class="inline-flex items-center gap-1.5 text-[11px] font-medium bg-[#F3ECE1] text-[#5C554B] rounded-lg px-2 py-1">
              <UIcon name="i-heroicons-document" class="w-3 h-3" />{{ f.name || f.filename }}
            </span>
          </div>
          <textarea
            ref="composer"
            v-model="taskText"
            rows="2"
            placeholder="Ask for a follow-up or a change…"
            class="w-full resize-none border-0 bg-transparent px-3 py-2.5 text-[15px] text-[#1c1e22] placeholder-[#9E978A] focus:outline-none focus:ring-0"
            @keydown.meta.enter="submitFollowup"
          />
          <div class="flex items-center gap-2 px-2 pb-1">
            <!-- agent pill -->
            <span class="inline-flex items-center gap-1.5 text-[12.5px] font-semibold text-[#2E7D5B] px-1.5 py-1">
              <UIcon name="i-heroicons-pencil-square" class="w-3.5 h-3.5" /> Cowork
            </span>
            <!-- MoA -->
            <button v-if="moaEnabled" class="rounded-md px-1.5 py-1 text-gray-500 hover:text-gray-900 hover:bg-gray-50" title="Mixture-of-Agents" @click="pickModel('moa','Mixture-of-Agents')">
              <UIcon name="i-heroicons-squares-2x2" class="w-4 h-4" :class="selectedModel.id === 'moa' ? 'text-[#C2541E]' : ''" />
            </button>
            <!-- deep toggle -->
            <button class="rounded-md px-1.5 py-1 hover:bg-gray-50" :class="deepOn ? 'text-[#C2541E]' : 'text-gray-500 hover:text-gray-900'" title="Deep analysis" @click="deepOn = !deepOn">
              <UIcon name="i-heroicons-sparkles" class="w-4 h-4" />
            </button>
            <!-- suggest -->
            <button class="rounded-md px-1.5 py-1 text-gray-500 hover:text-gray-900 hover:bg-gray-50" title="Suggest a task" @click="suggestTask">
              <UIcon name="i-heroicons-light-bulb" class="w-4 h-4" />
            </button>

            <div class="ml-auto flex items-center gap-1">
              <!-- autonomy indicator -->
              <span class="hidden sm:inline-flex items-center gap-1 text-[11px] text-[#9E978A] mr-1" :title="'Autonomy: ' + approvalLabel">
                <UIcon name="i-heroicons-hand-raised" class="w-3.5 h-3.5" />{{ approvalLabel }}
              </span>
              <!-- attach -->
              <div class="relative">
                <button class="rounded-md px-1.5 py-1 text-gray-500 hover:text-gray-900 hover:bg-gray-50" title="Attach files to this task's folder" @click="showUpload = !showUpload; showModel = false">
                  <UIcon name="i-heroicons-paper-clip" class="w-4 h-4" />
                </button>
                <div v-if="showUpload" class="absolute bottom-[calc(100%+6px)] right-0 z-20 w-72 rounded-xl border border-[#E7EAEE] bg-white shadow-lg p-2">
                  <FileUploadComponent v-if="id" :report_id="id" @update:uploadedFiles="onFiles" />
                </div>
              </div>
              <!-- schedule (visual) -->
              <button class="rounded-md px-1.5 py-1 text-gray-500 hover:text-gray-900 hover:bg-gray-50" title="Schedule (coming soon)">
                <UIcon name="i-heroicons-clock" class="w-4 h-4" />
              </button>
              <!-- model chip -->
              <div class="relative">
                <button class="inline-flex items-center gap-1 rounded-lg border border-[#E7EAEE] px-2 py-1 text-[12px] text-[#6b7280] hover:text-[#1c1e22] hover:bg-[#F5F6F8] max-w-[180px]" @click="showModel = !showModel; showUpload = false">
                  <span class="font-medium truncate" :title="modelLabel">{{ modelLabel }}</span>
                  <UIcon name="i-heroicons-chevron-down" class="w-3.5 h-3.5 text-[#9E978A] flex-shrink-0" />
                </button>
                <div v-if="showModel" class="absolute bottom-[calc(100%+6px)] right-0 z-20 w-64 max-h-72 overflow-y-auto rounded-xl border border-[#E7EAEE] bg-white shadow-lg p-1.5">
                  <div class="px-2.5 pt-1.5 pb-1 text-[10px] font-bold uppercase tracking-wide text-[#9E978A]">Model</div>
                  <button v-if="autoEnabled" class="w-full flex items-center gap-2 rounded-lg px-2.5 py-2 text-left hover:bg-[#F5F6F8]" :class="selectedModel.id === 'auto' ? 'bg-[#FBF0E7]' : ''" @click="pickModel('auto', 'Auto')"><UIcon name="i-heroicons-bolt" class="w-4 h-4 text-[#C2541E]" /><span class="text-[12.5px] font-semibold text-[#1c1e22]">Auto</span></button>
                  <button v-if="moaEnabled" class="w-full flex items-center gap-2 rounded-lg px-2.5 py-2 text-left hover:bg-[#F5F6F8]" :class="selectedModel.id === 'moa' ? 'bg-[#FBF0E7]' : ''" @click="pickModel('moa', 'Mixture-of-Agents')"><UIcon name="i-heroicons-squares-2x2" class="w-4 h-4 text-[#C2541E]" /><span class="text-[12.5px] font-semibold text-[#1c1e22]">Mixture-of-Agents</span></button>
                  <button v-for="mo in models" :key="mo.id" class="w-full flex items-center gap-2 rounded-lg px-2.5 py-2 text-left hover:bg-[#F5F6F8]" :class="selectedModel.id === mo.id ? 'bg-[#FBF0E7]' : ''" @click="pickModel(mo.id, mo.name || mo.model_id)"><span class="text-[12.5px] text-[#1c1e22]">{{ mo.name || mo.model_id }}</span></button>
                  <div v-if="!models.length && !autoEnabled && !moaEnabled" class="px-2.5 py-2 text-[11px] text-[#9E978A]">No models — add one in Settings → Models</div>
                </div>
              </div>
              <button class="inline-flex items-center justify-center rounded-full w-9 h-9 text-white disabled:opacity-40" style="background:#C2541E"
                :disabled="streaming || !taskText.trim()" @click="submitFollowup">
                <UIcon v-if="!streaming" name="i-heroicons-arrow-up" class="w-4 h-4" />
                <Spinner v-else class="h-4 w-4" />
              </button>
            </div>
          </div>
        </div>
        <p class="text-center text-[11px] text-[#9E978A] mt-2">CityAgent can make mistakes — double-check results.</p>
      </div>
    </main>

    <!-- ================= RIGHT: mission control + live canvas ================= -->
    <aside class="w-[336px] shrink-0 border-l border-[#E7EAEE] bg-[#FCFAF5] flex flex-col p-3 gap-3 overflow-y-auto">
      <!-- Autonomy dial -->
      <div class="rounded-xl border border-[#E7EAEE] bg-white p-3">
        <div class="text-[10.5px] font-extrabold uppercase tracking-wide text-[#9E978A] mb-2">Autonomy</div>
        <div class="flex bg-[#F5F6F8] border border-[#E7EAEE] rounded-lg p-[3px] gap-0.5">
          <button v-for="opt in approvalOptions" :key="opt.value"
            class="flex-1 text-center text-[11.5px] font-bold py-1.5 rounded-md"
            :class="approval === opt.value ? 'bg-[#C2541E] text-white' : 'text-[#9E978A]'"
            @click="setApproval(opt.value)">{{ opt.label }}</button>
        </div>
        <div class="text-[11px] text-[#6b7280] mt-1.5 leading-snug">{{ autonomyHint }}</div>
      </div>

      <!-- Make an output (HYBRID_INSIGHTS_WORK_UNIFY) — same output-generation grid as
           the chat/report page's cowork panel, routed through THIS task's chat/turn
           (runTurn) instead of the report page's handleExampleClick. Reuses the shared
           DashboardOutputCustomizeModal component below for the customize step. -->
      <div v-if="workUnifyEnabled" class="rounded-xl border border-[#E7EAEE] bg-white p-3">
        <div class="flex items-center justify-between text-[10.5px] font-extrabold uppercase tracking-wide text-[#9E978A] mb-2">
          <span>Make an output</span><span class="normal-case tracking-normal text-[10px] text-[#9E978A]">tap &rarr; generate</span>
        </div>
        <div class="grid grid-cols-2 gap-1.5">
          <button @click="openOutputModal('dashboard')" class="relative text-left rounded-lg border border-[#E7EAEE] p-2 bg-[#F4F7FF] transition hover:-translate-y-px hover:shadow-md">
            <svg width="14" height="14" fill="none" stroke="#3B6FE0" stroke-width="1.9" viewBox="0 0 24 24"><rect x="3" y="11" width="4" height="9"/><rect x="10" y="6" width="4" height="14"/><rect x="17" y="3" width="4" height="17"/></svg>
            <div class="mt-1 text-[10.5px] font-semibold text-[#2C53A8] leading-tight">Dashboard</div>
          </button>
          <button @click="openOutputModal('slides')" class="relative text-left rounded-lg border border-[#E7EAEE] p-2 bg-[#FFF4EF] transition hover:-translate-y-px hover:shadow-md">
            <svg width="14" height="14" fill="none" stroke="#D2603A" stroke-width="1.8" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="13" rx="1.5"/><path d="M8 21h8M12 17v4"/></svg>
            <div class="mt-1 text-[10.5px] font-semibold text-[#C2541E] leading-tight">Slides</div>
          </button>
          <button @click="openOutputModal('report')" class="relative text-left rounded-lg border border-[#E7EAEE] p-2 bg-[#F6F4FF] transition hover:-translate-y-px hover:shadow-md">
            <svg width="14" height="14" fill="none" stroke="#7A5CD0" stroke-width="1.8" viewBox="0 0 24 24"><path d="M6 3h9l5 5v13H6z"/><path d="M15 3v5h5"/></svg>
            <div class="mt-1 text-[10.5px] font-semibold text-[#5A41A8] leading-tight">Doc</div>
          </button>
          <button @click="openOutputModal('excel')" class="relative text-left rounded-lg border border-[#E7EAEE] p-2 bg-[#EEFAF1] transition hover:-translate-y-px hover:shadow-md">
            <svg width="14" height="14" fill="none" stroke="#1E9E57" stroke-width="1.8" viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M8 8l8 8M16 8l-8 8"/></svg>
            <div class="mt-1 text-[10.5px] font-semibold text-[#157A43] leading-tight">Excel</div>
          </button>
        </div>
      </div>

      <!-- Schedule this task (HYBRID_INSIGHTS_WORK_UNIFY) — reuses the report page's
           ScheduledPromptModal + /reports/{id}/scheduled-prompts endpoints, draft-mode
           pinned to 'cowork' so a scheduled run replays as a cowork task, not chat. -->
      <div v-if="workUnifyEnabled" class="rounded-xl border border-[#E7EAEE] bg-white p-3">
        <div class="flex items-center justify-between text-[10.5px] font-extrabold uppercase tracking-wide text-[#9E978A] mb-2">
          <span>Schedule</span>
          <button class="text-[#C2541E] font-bold text-[10.5px] normal-case tracking-normal" @click="openNewSchedule">＋ new</button>
        </div>
        <div v-if="scheduledPrompts.length" class="space-y-1.5">
          <button v-for="sp in scheduledPrompts" :key="sp.id" @click="editScheduledPrompt(sp)"
            class="w-full flex items-center gap-2 text-left rounded-lg border border-[#E7EAEE] px-2 py-1.5 hover:bg-[#F5F6F8]">
            <UIcon name="i-heroicons-clock" class="w-3.5 h-3.5 text-[#9E978A] shrink-0" />
            <span class="text-[12px] text-[#1c1e22] truncate flex-1">{{ sp.prompt?.content || 'Scheduled task' }}</span>
            <span class="text-[10px] font-bold" :style="{ color: sp.is_active ? '#2E7D5B' : '#9E978A' }">{{ sp.is_active ? 'on' : 'off' }}</span>
          </button>
        </div>
        <p v-else class="text-[12px] text-[#9E978A]">Run this task automatically on a schedule.</p>
      </div>

      <!-- Progress -->
      <div class="rounded-xl border border-[#E7EAEE] bg-white p-3">
        <div class="flex items-center justify-between text-[10.5px] font-extrabold uppercase tracking-wide text-[#9E978A] mb-2">
          <span>Progress</span><span class="font-mono normal-case tracking-normal text-[11px] text-[#1c1e22]">{{ elapsedLabel }}</span>
        </div>
        <div class="h-[7px] rounded-full bg-[#F5F6F8] overflow-hidden mb-2">
          <div class="h-full rounded-full transition-all" :style="{ width: progressPct + '%', background: statusColor }"></div>
        </div>
        <div class="flex items-center justify-between text-[12px]">
          <span class="font-bold" :style="{ color: statusColor }">{{ statusLabel }}</span>
          <span class="text-[#6b7280]">{{ doneCount }} / {{ activeSteps.length }} steps</span>
        </div>
        <div v-if="phaseLabel" class="flex items-center gap-1.5 mt-1.5 text-[11.5px] text-[#6b7280]">
          <span class="w-1.5 h-1.5 rounded-full" :style="{ background: statusColor }"></span>{{ phaseLabel }}
        </div>
      </div>

      <!-- Activity (honest counts — cost/tokens are not exposed in the stream) -->
      <div class="rounded-xl border border-[#E7EAEE] bg-white p-3">
        <div class="text-[10.5px] font-extrabold uppercase tracking-wide text-[#9E978A] mb-2">Activity</div>
        <div class="flex items-baseline gap-1.5">
          <span class="font-mono text-[17px] font-extrabold text-[#1c1e22]">{{ toolCallCount }}</span>
          <span class="text-[10.5px] text-[#9E978A]">tool calls this run</span>
        </div>
        <div class="flex justify-between text-[10.5px] text-[#9E978A] font-mono mt-1.5">
          <span>{{ activeSteps.length }} steps</span><span>{{ usedSkills.length }} skills</span>
        </div>
      </div>

      <!-- Workforce -->
      <div class="rounded-xl border border-[#E7EAEE] bg-white p-3">
        <div class="flex items-center justify-between text-[10.5px] font-extrabold uppercase tracking-wide text-[#9E978A] mb-2">
          <span>Workforce</span>
          <NuxtLink to="/skills" class="text-[#C2541E] font-bold text-[10.5px] normal-case tracking-normal">＋ skills</NuxtLink>
        </div>
        <div v-if="workforce.length" class="space-y-2.5">
          <div v-for="w in workforce" :key="w.name">
            <div class="flex items-center gap-2">
              <span class="w-6 h-6 rounded-md bg-[#F5F6F8] border border-[#E7EAEE] inline-flex items-center justify-center shrink-0">
                <UIcon name="i-heroicons-cpu-chip" class="w-3.5 h-3.5 text-[#C2541E]" />
              </span>
              <span class="text-[12.5px] font-bold text-[#1c1e22] truncate">{{ w.name }}</span>
              <span v-if="w.department" class="text-[10px] text-[#9E978A]">· {{ w.department }}</span>
              <span class="ml-auto text-[11px] font-bold" :style="{ color: w.status === 'done' ? '#2E7D5B' : '#9E978A' }">{{ w.status === 'run' || w.status === 'running' ? 'working' : w.status }}</span>
            </div>
            <div v-if="w.skills && w.skills.length" class="flex flex-wrap gap-1.5 mt-2 pl-8">
              <span v-for="sk in w.skills" :key="sk" class="inline-flex items-center gap-1.5 text-[11px] font-semibold bg-[#F5F6F8] border border-[#E7EAEE] rounded-full px-2 py-0.5">
                <span class="w-1.5 h-1.5 rounded-full bg-[#C2541E]"></span>{{ sk }}
              </span>
            </div>
          </div>
        </div>
        <p v-else class="text-[12px] text-[#9E978A]">Skills appear as they run.</p>
      </div>

      <!-- Deliverable (Live Canvas) -->
      <div class="rounded-xl border border-[#E7EAEE] bg-white p-3">
        <div class="flex items-center justify-between text-[10.5px] font-extrabold uppercase tracking-wide text-[#9E978A] mb-2">
          <span>Deliverable</span><span class="font-mono normal-case tracking-normal text-[11px] text-[#1c1e22]">{{ deliverableAccepted ? 'accepted ✓' : (latestOutput ? 'ready' : 'live preview') }}</span>
        </div>
        <div class="rounded-lg bg-[#F5F6F8] border border-[#E7EAEE] flex items-center justify-center py-6">
          <div class="w-[120px] h-[156px] bg-white border border-[#E1D8C7] rounded-sm shadow-md relative overflow-hidden p-3">
            <div class="h-[4px] bg-[#C2541E] w-[58%] rounded-sm mb-1"></div>
            <div class="h-[2.5px] bg-[#c4bcad] w-[40%] rounded-sm mb-2.5"></div>
            <div class="flex gap-[3px] mb-2.5" :style="{ opacity: latestOutput ? 1 : 0.25 }">
              <div v-for="n in 4" :key="n" class="flex-1 h-4 bg-[#F6E7DA] rounded-sm"></div>
            </div>
            <div v-for="n in 3" :key="'r'+n" class="h-[3px] bg-[#e5ded2] rounded-sm my-1"></div>
            <div class="flex items-end gap-[3px] h-[36px] mt-2">
              <i v-for="(h, k) in [30,18,26,22,10]" :key="'b'+k" class="flex-1 bg-[#C2541E] rounded-t-sm block" :style="{ height: (latestOutput ? h : 0) + 'px', transition: 'height .5s' }"></i>
            </div>
            <div v-if="latestOutput" class="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 rotate-[-12deg] font-black text-[13px] text-[#2E7D5B] border-2 border-[#2E7D5B] rounded-md px-2.5 py-0.5" style="opacity:.9">✓</div>
          </div>
        </div>
        <div v-if="latestOutput" class="flex items-center gap-2 mt-2.5">
          <span class="text-[11px] text-[#6b7280] flex-1 truncate">{{ latestOutput.filename }}</span>
          <button class="rounded-md border border-[#E1D8C7] bg-white text-[#1c1e22] px-2.5 py-1 text-[11px] font-bold" @click="reviseDeliverable">Revise</button>
          <button class="rounded-md bg-[#C2541E] text-white px-2.5 py-1 text-[11px] font-bold" @click="deliverableAccepted = true">✓ Accept</button>
        </div>
      </div>

      <!-- Outputs -->
      <div class="rounded-xl border border-[#E7EAEE] bg-white p-3">
        <div class="flex items-center justify-between text-[10.5px] font-extrabold uppercase tracking-wide text-[#9E978A] mb-2">
          <span>Outputs</span><span class="font-mono normal-case tracking-normal text-[11px] text-[#1c1e22]">{{ outputs.length }}</span>
        </div>
        <div v-if="outputs.length" class="flex flex-col gap-1.5">
          <div v-for="f in outputs" :key="f.id" class="flex items-center gap-2 rounded-lg border border-[#E7EAEE] bg-[#FCFAF5] px-2.5 py-2">
            <span class="w-[25px] h-[25px] rounded-md bg-[#F5F6F8] border border-[#E7EAEE] inline-flex items-center justify-center shrink-0">
              <UIcon name="i-heroicons-document-text" class="w-3.5 h-3.5 text-[#C2541E]" />
            </span>
            <span class="flex-1 text-[12px] text-[#1c1e22] truncate">{{ f.filename || 'file' }}</span>
            <button class="text-[#9E978A] hover:text-[#1c1e22] px-1" title="Preview" @click="previewFile(f)">👁</button>
            <button class="text-[#9E978A] hover:text-[#1c1e22] px-1" title="Download" @click="download(f)">↓</button>
          </div>
        </div>
        <p v-else class="text-[12px] text-[#9E978A]">Delivered files show up here.</p>
      </div>

      <!-- Working folder -->
      <div class="rounded-xl border border-[#E7EAEE] bg-white p-3">
        <div class="text-[10.5px] font-extrabold uppercase tracking-wide text-[#9E978A] mb-2">Working folder</div>
        <div v-if="reportFiles.length" class="flex flex-col gap-1.5">
          <button v-for="f in reportFiles" :key="f.id" @click="download(f)"
            class="flex items-center gap-2 text-left rounded-lg border border-[#E7EAEE] px-2 py-1.5 hover:bg-[#F5F6F8]">
            <UIcon name="i-heroicons-document" class="w-3.5 h-3.5 text-[#9E978A] shrink-0" />
            <span class="text-[12px] text-[#3b4250] truncate flex-1">{{ f.filename || 'file' }}</span>
            <UIcon name="i-heroicons-arrow-down-tray" class="w-3.5 h-3.5 text-[#9E978A] shrink-0" />
          </button>
        </div>
        <p v-else class="text-[12px] text-[#9E978A]">Files you attach or the task uses appear here.</p>
      </div>

      <!-- Project files (Phase 5, HYBRID_INSIGHTS_WORK_UNIFY + HYBRID_PROJECTS) -->
      <div v-if="workUnifyEnabled && projectsEnabled && report?.project_id" class="rounded-xl border border-[#E7EAEE] bg-white p-3">
        <div class="text-[10.5px] font-extrabold uppercase tracking-wide text-[#9E978A] mb-2">Project files</div>
        <div v-if="projectFiles.length" class="flex flex-col gap-1.5">
          <button v-for="f in projectFiles" :key="f.id" @click="download(f)"
            class="flex items-center gap-2 text-left rounded-lg border border-[#E7EAEE] px-2 py-1.5 hover:bg-[#F5F6F8]">
            <UIcon name="i-heroicons-document" class="w-3.5 h-3.5 text-[#9E978A] shrink-0" />
            <span class="text-[12px] text-[#3b4250] truncate flex-1">{{ f.filename || 'file' }}</span>
            <UIcon name="i-heroicons-arrow-down-tray" class="w-3.5 h-3.5 text-[#9E978A] shrink-0" />
          </button>
        </div>
        <p v-else class="text-[12px] text-[#9E978A]">No files in this project yet.</p>
      </div>

      <!-- Context -->
      <div class="rounded-xl border border-[#E7EAEE] bg-white p-3">
        <div class="text-[10.5px] font-extrabold uppercase tracking-wide text-[#9E978A] mb-2">Context</div>
        <div v-if="contextLog.length" class="space-y-1.5">
          <div v-for="(s, i) in contextLog" :key="i" class="flex items-center gap-1.5 text-[12px] text-[#6b7280]">
            <UIcon :name="iconName(s)" class="w-3.5 h-3.5 text-[#9E978A] shrink-0" />
            <span class="truncate">{{ stepCleanTitle(s) }}</span>
          </div>
        </div>
        <p v-else class="text-[12px] text-[#9E978A]">Sources, tools & decisions log here.</p>
      </div>
    </aside>

    <!-- Make-an-output customize modal (HYBRID_INSIGHTS_WORK_UNIFY) — shared component,
         same one the report page's cowork panel uses. -->
    <DashboardOutputCustomizeModal
      v-if="workUnifyEnabled"
      :open="outputModalOpen"
      :variant="outputModalVariant"
      :prefill="outputModalPrefill"
      @close="outputModalOpen = false"
      @generate="onOutputGenerate"
    />

    <!-- Schedule this task modal (HYBRID_INSIGHTS_WORK_UNIFY) — shared component, same
         one the report page uses; draft-mode pinned to 'cowork'. -->
    <ScheduledPromptModal
      v-if="workUnifyEnabled"
      v-model="showScheduleModal"
      :reportId="id"
      :scheduledPrompt="editingScheduledPrompt"
      :initialDataSources="report?.data_sources || []"
      :draftContent="taskText"
      :draftMode="'cowork' as any"
      @saved="loadScheduledPrompts"
    />
  </div>
</template>

<script setup lang="ts">
// Cowork RUN page (/cowork/[id]). A DEDICATED cowork surface — task transcript +
// live mission-control board + cowork composer. It reuses the report page's SSE
// streaming pattern (startStreaming) and the shared stepMap reducer — NO parallel
// engine. The report page + chat are UNTOUCHED; this is additive, fail-soft.
import { MarkdownRender } from 'markstream-vue'
import 'markstream-vue/index.css'
import { reduceStepEvent, blocksToSteps } from '~/utils/stepMap'

const route = useRoute()
const id = String(route.params.id || '')

const report = ref<any>(null)
const messages = ref<any[]>([])
const reportFiles = ref<any[]>([])
// Project files (Phase 5, gated HYBRID_INSIGHTS_WORK_UNIFY AND HYBRID_PROJECTS).
const projectsEnabled = ref(false)
const projectFiles = ref<any[]>([])
const streaming = ref(false)
const scrollEl = ref<HTMLElement | null>(null)
const composer = ref<HTMLTextAreaElement | null>(null)
let controller: AbortController | null = null

// ── Composer state ──────────────────────────────────────────────────────────
const taskText = ref('')
const models = ref<any[]>([])
const autoEnabled = ref(false)
const moaEnabled = ref(false)
const deepOn = ref(true)
const selectedModel = ref<{ id: string; label: string }>({ id: 'auto', label: 'Auto' })
const modelLabel = computed(() => selectedModel.value.label)
const showModel = ref(false)
const showUpload = ref(false)
const uploadedFiles = ref<any[]>([])
const approval = ref<'manual' | 'auto' | 'skip'>('manual')
const alwaysAllow = ref(false)
const approvalOptions = [
  { value: 'manual' as const, label: 'Manual', hint: 'Manual — approve every action before it runs.' },
  { value: 'auto' as const, label: 'Auto', hint: 'Auto — runs safe steps, pauses only for outward or unsafe actions.' },
  { value: 'skip' as const, label: 'Skip', hint: 'Skip — no checks. Fastest, least safe.' },
]
const approvalLabel = computed(() => approvalOptions.find(o => o.value === approval.value)?.label || 'Manual')
const autonomyHint = computed(() => approvalOptions.find(o => o.value === approval.value)?.hint || '')

const sessionData = (() => { try { return useAuth().data } catch { return ref(null) } })()
const userInitial = computed(() => {
  try {
    const u: any = (sessionData as any)?.value
    const n = String(u?.name || u?.email || 'You')
    return (n.trim()[0] || 'Y').toUpperCase()
  } catch { return 'Y' }
})

// ── Cowork approval cards (SSE-driven) ─────────────────────────────────────
const pendingApprovals = ref<any[]>([])

// ── Steer + detach ──────────────────────────────────────────────────────────
const showDetach = ref(false)
const detachDismissed = ref(false)
let detachTimer: any = null
const takeoverNote = ref('')
function takeOver() {
  takeoverNote.value = 'You have the wheel — type a redirect below.'
  nextTick(() => composer.value?.focus())
  setTimeout(() => { takeoverNote.value = '' }, 4000)
}
function stopRun() {
  try { controller?.abort() } catch {}
  const ls = lastSystem.value
  if (ls && ls.status === 'in_progress') ls.status = 'stopped'
  finishStream()
}

// ── Elapsed timer ──────────────────────────────────────────────────────────
const elapsedMs = ref(0)
let elapsedStart = 0
let elapsedTimer: any = null
const elapsedLabel = computed(() => {
  const s = Math.floor(elapsedMs.value / 1000)
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
})
function startTimer() {
  elapsedStart = Date.now() - elapsedMs.value
  if (elapsedTimer) clearInterval(elapsedTimer)
  elapsedTimer = setInterval(() => { elapsedMs.value = Date.now() - elapsedStart }, 500)
}
function stopTimer() { if (elapsedTimer) { clearInterval(elapsedTimer); elapsedTimer = null } }

function pickModel(mid: string, label: string) { selectedModel.value = { id: mid, label }; showModel.value = false }
function onFiles(f: any[]) { uploadedFiles.value = f || [] }

const _suggestExamples = [
  'Turn this into a one-page executive summary',
  'Add a chart comparing the last two periods',
  'Draft a short email to the CFO with the highlights',
]
const _suggestIdx = ref(0)
function suggestTask() {
  taskText.value = _suggestExamples[_suggestIdx.value % _suggestExamples.length]
  _suggestIdx.value++
  nextTick(() => composer.value?.focus())
}

async function setApproval(v: 'manual' | 'auto' | 'skip') {
  approval.value = v
  try { await useMyFetch(`/reports/${id}`, { method: 'PUT', body: JSON.stringify({ approval_mode: v }) }) } catch {}
}

// ── Step / answer helpers (reuse stepMap) ──────────────────────────────────
function stepsFor(m: any): any[] {
  try {
    if (Array.isArray(m?.steps) && m.steps.length) return m.steps
    return blocksToSteps(m?.completion_blocks || [])
  } catch { return [] }
}
// FIX 3: dedupe consecutive identical-title steps in the COWORK render only (a
// self-fixing retry can emit two "Ran skill · X" rows in a row). Never mutates
// the shared step list — returns fresh copies.
function renderSteps(m: any): any[] {
  const raw = stepsFor(m)
  const out: any[] = []
  for (const s of raw) {
    const prev = out[out.length - 1]
    if (prev && String(prev.title) === String(s.title) && prev.kind === s.kind) {
      if (isDone(s)) { prev.status = s.status; prev.durationMs = s.durationMs || prev.durationMs }
      continue
    }
    out.push({ ...s })
  }
  return out
}
function isDone(s: any): boolean {
  const st = String(s?.status || '').toLowerCase()
  return st === 'done' || st === 'success' || st === 'completed'
}
function stepsDoneCount(m: any): number { return renderSteps(m).filter(isDone).length }

// FIX 2: for solo runs the skill name is baked into the step TITLE
// ("Loaded skill · X" / "Ran skill · X"), NOT in AgentStep.skills[] (which only
// fills for run_team subagents). Parse the title so chips still show.
function stepSkillName(s: any): string {
  const m = String(s?.title || '').match(/^(?:Loaded skill|Ran skill)\s*·\s*(.+)$/i)
  if (m) return m[1].trim()
  if (Array.isArray(s?.skills) && s.skills.length) return String(s.skills[0])
  return ''
}
function stepCleanTitle(s: any): string {
  const t = String(s?.title || '').trim()
  const m = t.match(/^(Loaded skill|Ran skill|Sub-agent)\s*·/i)
  if (m) return m[1]
  return t || 'Step'
}

function finalAnswer(m: any): string {
  try {
    const blocks = m?.completion_blocks || []
    for (let i = blocks.length - 1; i >= 0; i--) {
      const b = blocks[i]
      if (!b || b.status === 'error' || b.source_type === 'plan') continue
      if (b?.tool_execution?.tool_name === 'clarify') continue
      const c = b.content || b?.plan_decision?.final_answer || b?.plan_decision?.assistant
      if (c && String(c).trim()) return String(c)
    }
    return ''
  } catch { return '' }
}
function iconName(s: any): string {
  const raw = String(s?.icon || '')
  if (raw.includes(':')) return 'i-' + raw.replace(':', '-')
  return 'i-heroicons-cog-6-tooth'
}

// ── Collapsible thought-process open state ─────────────────────────────────
const expandedSteps = ref<Record<string, boolean>>({})
function isStepsOpen(m: any): boolean {
  if (m.id in expandedSteps.value) return expandedSteps.value[m.id]
  return m.status === 'in_progress'
}
function toggleSteps(m: any) { expandedSteps.value = { ...expandedSteps.value, [m.id]: !isStepsOpen(m) } }

// ── Right board computeds (live from steps + files) ─────────────────────────
const lastSystem = computed<any>(() => [...messages.value].reverse().find(m => m.role === 'system'))
const activeSteps = computed<any[]>(() => lastSystem.value ? renderSteps(lastSystem.value) : [])
const doneCount = computed(() => activeSteps.value.filter(isDone).length)
const toolCallCount = computed(() => activeSteps.value.filter(s => s.kind === 'tool' || s.kind === 'subagent').length)
const progressPct = computed(() => {
  const t = activeSteps.value.length
  if (!t) return streaming.value ? 8 : 0
  // reserve headroom while running so the bar isn't 100% before the answer lands
  const denom = streaming.value ? t + 1 : t
  return Math.min(100, Math.round((doneCount.value / denom) * 100))
})
const statusLabel = computed(() => {
  if (pendingApprovals.value.length) return 'Waiting'
  if (streaming.value) return 'Working'
  const ls = lastSystem.value
  if (ls && ls.status && ls.status !== 'in_progress' && ls.status !== 'error') return 'Delivered'
  if (ls && ls.status === 'error') return 'Error'
  return 'Idle'
})
const statusColor = computed(() => {
  const l = statusLabel.value
  if (l === 'Working') return '#C2541E'
  if (l === 'Waiting') return '#D9922E'
  if (l === 'Delivered') return '#2E7D5B'
  if (l === 'Error') return '#C0492F'
  return '#9E978A'
})
const statusDotBg = computed(() => {
  const l = statusLabel.value
  if (l === 'Working') return '#FBF1E2'
  if (l === 'Waiting') return '#FBEFD9'
  if (l === 'Delivered') return '#E6F2EA'
  if (l === 'Error') return '#FDECEC'
  return '#F3ECE1'
})
const phaseLabel = computed(() => {
  const steps = activeSteps.value
  if (!steps.length) return ''
  if (statusLabel.value === 'Delivered') return 'Delivered'
  const running = [...steps].reverse().find(s => String(s.status) === 'run')
  return stepCleanTitle(running || steps[steps.length - 1])
})
const usedSkills = computed<string[]>(() => {
  const set = new Set<string>()
  for (const s of activeSteps.value) {
    const n = stepSkillName(s)
    if (n) set.add(n)
    if (Array.isArray(s.skills)) s.skills.forEach((x: any) => set.add(String(x)))
  }
  return Array.from(set)
})
const workforce = computed<any[]>(() => {
  const subs = activeSteps.value.filter(s => s.kind === 'subagent')
  if (subs.length) {
    return subs.map(s => ({ name: stepCleanTitle(s), department: s.department, skills: s.skills || [], status: s.status }))
  }
  if (activeSteps.value.length) {
    return [{ name: 'CityAgent', department: '', skills: usedSkills.value.slice(0, 8), status: streaming.value ? 'run' : 'done' }]
  }
  return []
})
const _DOC_EXT = /\.(pptx|xlsx|docx|pdf|csv)$/i
const outputs = computed<any[]>(() => (reportFiles.value || []).filter((f: any) => _DOC_EXT.test(f?.filename || '')))
const latestOutput = computed<any>(() => outputs.value.length ? outputs.value[outputs.value.length - 1] : null)
const contextLog = computed<any[]>(() => activeSteps.value.filter(s => s.kind === 'tool'))

// ── Deliverable accept/revise ──────────────────────────────────────────────
const deliverableAccepted = ref(false)
function reviseDeliverable() {
  taskText.value = 'Revise the deliverable: '
  nextTick(() => composer.value?.focus())
}

// ── Phase 4: Make-an-output + Schedule (HYBRID_INSIGHTS_WORK_UNIFY) ─────────
// Both additions reuse existing report-page components/endpoints — no new
// engine. Flag OFF => neither renders (see loadWorkUnifyFlag below).
const workUnifyEnabled = ref(false)

const outputModalOpen = ref(false)
const outputModalVariant = ref<'dashboard' | 'report' | 'slides' | 'excel'>('dashboard')
const outputModalPrefill = computed(() => taskText.value || (report.value as any)?.title || '')
function openOutputModal(variant: 'dashboard' | 'report' | 'slides' | 'excel') {
  outputModalVariant.value = variant
  outputModalOpen.value = true
}
// Route the build through THIS task's chat/turn (runTurn = the cowork
// equivalent of the report page's handleExampleClick) instead of a silent
// offline generate endpoint — same pattern as reports/[id]/index.vue::onOutputGenerate.
function onOutputGenerate(opts: any) {
  outputModalOpen.value = false
  const v = opts?.variant
  const fallback = (report.value as any)?.title || 'this task'
  const mods = [
    opts.format && opts.format !== 'auto' && `(${opts.format})`,
    opts.length && opts.length,
    opts.depth && `${opts.depth} depth`,
  ].filter(Boolean).join(', ')
  const leadByVariant: Record<string, string> = {
    dashboard: 'Build an interactive dashboard',
    slides: 'Create a slide deck',
    report: 'Write a narrative doc',
    excel: 'Build an Excel workbook with the underlying data',
  }
  const lead = leadByVariant[v] || 'Build an output'
  let prompt = mods ? `${lead}, ${mods}` : lead
  prompt += opts.describe ? ` — focus: ${opts.describe}` : ` for ${fallback}`
  if (opts.language && opts.language !== 'English') prompt += `. Respond in ${opts.language}.`
  runTurn(prompt.replace(/\s+/g, ' ').trim())
}

// ── Schedule this task (reuses ScheduledPromptModal + /reports/{id}/scheduled-prompts) ──
const scheduledPrompts = ref<any[]>([])
const showScheduleModal = ref(false)
const editingScheduledPrompt = ref<any>(null)
async function loadScheduledPrompts() {
  try {
    const { data } = await useMyFetch(`/reports/${id}/scheduled-prompts`)
    scheduledPrompts.value = (data.value as any[]) || []
  } catch { scheduledPrompts.value = [] }
}
function openNewSchedule() {
  editingScheduledPrompt.value = null
  showScheduleModal.value = true
}
function editScheduledPrompt(sp: any) {
  editingScheduledPrompt.value = sp
  showScheduleModal.value = true
}
async function loadWorkUnifyFlag() {
  try {
    const res: any = await useMyFetch('/organization/hybrid-flags', { method: 'GET' })
    const rows: any[] = (res?.data?.value as any[]) || []
    workUnifyEnabled.value = !!rows.find(r => r?.env_name === 'HYBRID_INSIGHTS_WORK_UNIFY')?.effective
    projectsEnabled.value = !!rows.find(r => r?.env_name === 'HYBRID_PROJECTS')?.effective
    if (workUnifyEnabled.value) await loadScheduledPrompts()
    if (workUnifyEnabled.value && projectsEnabled.value) await loadProjectFiles()
  } catch { workUnifyEnabled.value = false }
}

// Project files (Phase 5): the report's config.project_id points at a Project
// folder -- list its attached files for the "Project files" card.
async function loadProjectFiles() {
  const pid = (report.value as any)?.project_id
  if (!pid) { projectFiles.value = []; return }
  try {
    const { data } = await useMyFetch(`/projects/${pid}/files`)
    projectFiles.value = Array.isArray(data.value) ? data.value : []
  } catch { projectFiles.value = [] }
}

// ── Data loads ──────────────────────────────────────────────────────────────
async function loadReport() {
  try {
    const { data } = await useMyFetch(`/reports/${id}`)
    report.value = data.value || null
    const am = (report.value as any)?.approval_mode
    if (am === 'manual' || am === 'auto' || am === 'skip') approval.value = am
  } catch { report.value = null }
}
async function loadFiles() {
  try {
    const { data } = await useMyFetch(`/reports/${id}/files`)
    reportFiles.value = Array.isArray(data.value) ? data.value : []
  } catch { reportFiles.value = [] }
}
async function loadCompletions() {
  try {
    const { data } = await useMyFetch(`/reports/${id}/completions?limit=50`)
    const list = (data.value as any)?.completions || []
    if (!list.length) return // keep whatever live transcript we have
    messages.value = list.map((c: any) => ({
      id: c.id,
      role: c.role,
      status: c.status,
      prompt: c.prompt,
      completion_blocks: (c.completion_blocks || []).map((b: any) => ({
        id: b.id,
        block_index: b.block_index,
        status: b.status,
        content: b.content,
        reasoning: b.reasoning,
        source_type: b.source_type,
        plan_decision: b.plan_decision,
        tool_execution: b.tool_execution,
      })),
      files: c.files || [],
    }))
  } catch { /* keep whatever we have */ }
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
  const q = String(route.query.model_id || '')
  if (q) {
    const m = models.value.find(x => x.id === q)
    if (q === 'auto') selectedModel.value = { id: 'auto', label: 'Auto' }
    else if (q === 'moa') selectedModel.value = { id: 'moa', label: 'Mixture-of-Agents' }
    else if (m) selectedModel.value = { id: m.id, label: m.name || m.model_id }
  } else if (autoEnabled.value) {
    selectedModel.value = { id: 'auto', label: 'Auto' }
  } else if (models.value.length) {
    selectedModel.value = { id: models.value[0].id, label: models.value[0].name || models.value[0].model_id }
  }
}

function scrollToBottom() {
  nextTick(() => { const el = scrollEl.value; if (el) el.scrollTop = el.scrollHeight })
}

// Auth is a Bearer header (not a cookie) so a bare <a download> would 401 — fetch
// the bytes through useMyFetch and save the blob (mirrors the report page).
async function download(f: any) {
  try {
    const { data } = await useMyFetch('/files/' + f.id + '/content', { responseType: 'blob' } as any)
    const blob = data.value as Blob | null
    if (!blob) return
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = f.filename || 'download'
    document.body.appendChild(a)
    a.click()
    a.remove()
    setTimeout(() => URL.revokeObjectURL(url), 1500)
  } catch { /* ignore */ }
}
async function previewFile(f: any) {
  try {
    const { data } = await useMyFetch('/files/' + f.id + '/content', { responseType: 'blob' } as any)
    const blob = data.value as Blob | null
    if (!blob) return
    const url = URL.createObjectURL(blob)
    window.open(url, '_blank')
    setTimeout(() => URL.revokeObjectURL(url), 30000)
  } catch { /* ignore */ }
}

// ── Approval answer (POST to confirmation registry) ─────────────────────────
// `always` (Phase 3): "Always allow this tool for this run" — server appends
// the tool name to the report's allow-set, so later calls to the SAME tool
// this run skip the pause entirely (no card, no wait).
async function respondApproval(cid: string, approved: boolean, always?: boolean) {
  const card = pendingApprovals.value.find((c: any) => c.id === cid)
  if (card) card.resolving = true
  try {
    await useMyFetch('/artifacts/confirm/' + cid, { method: 'POST', body: JSON.stringify({ approved, always: !!always }) })
    pendingApprovals.value = pendingApprovals.value.filter((c: any) => c.id !== cid)
  } catch (e) { if (card) card.resolving = false }
}

// ── Submit + stream ─────────────────────────────────────────────────────────
function submitFollowup() {
  const text = taskText.value.trim()
  if (!text || streaming.value) return
  taskText.value = ''
  runTurn(text)
}

function runTurn(text: string) {
  pendingApprovals.value = []
  deliverableAccepted.value = false
  messages.value.push({ id: `user-${Date.now()}`, role: 'user', prompt: { content: text } })
  const sysId = `system-${Date.now()}`
  messages.value.push({ id: sysId, role: 'system', status: 'in_progress', completion_blocks: [], steps: [] })
  scrollToBottom()

  const requestBody = {
    prompt: {
      content: text,
      mentions: [],
      mode: 'cowork',
      model_id: selectedModel.value.id || null,
    },
    stream: true,
  }
  streaming.value = true
  elapsedMs.value = 0
  startTimer()
  detachDismissed.value = false
  showDetach.value = false
  if (detachTimer) clearTimeout(detachTimer)
  detachTimer = setTimeout(() => { if (streaming.value && !detachDismissed.value) showDetach.value = true }, 1600)
  controller = new AbortController()
  startStreaming(requestBody, sysId)
}

function sysById(sysId: string): any | undefined {
  return messages.value.find(m => m.id === sysId)
}

// FIX 1: the report page flips a tool step to a terminal state on `tool.finished`
// (keyed by tool_execution_id / tool_name / block_id). reduceStepEvent keys tool
// steps by tool_id/id, so a `tool.finished` that only carries tool_execution_id/
// tool_name would never tick the step → "0/N steps" forever. Reconcile here.
function markStepFinished(sys: any, p: any) {
  const steps: any[] = sys?.steps || []
  const tid = String(p?.tool_id || p?.id || p?.tool_execution_id || '')
  let step = tid ? steps.find(s => s.id === tid) : null
  if (!step && p?.tool_name) {
    step = [...steps].reverse().find(s => s.badge === p.tool_name && String(s.status) === 'run')
      || [...steps].reverse().find(s => s.badge === p.tool_name)
  }
  if (step) {
    const st = String(p?.status || '').toLowerCase()
    step.status = (!st || st === 'success' || st === 'done' || st === 'completed') ? 'done' : (st === 'stopped' ? 'warn' : 'err')
    if (step.ts && !step.durationMs) step.durationMs = p?.duration_ms || Math.max(0, Date.now() - step.ts)
  }
}

function handleEvent(sysId: string, eventType: string | null, payload: any) {
  const sys = sysById(sysId)
  if (!sys || !eventType) return
  try { sys.steps = reduceStepEvent(sys.steps || [], eventType, payload) } catch {}

  switch (eventType) {
    case 'completion.started':
      sys.status = 'in_progress'
      if (payload?.system_completion_id) sys.system_completion_id = payload.system_completion_id
      break
    case 'report:updated':
      if (payload?.title && report.value && (report.value.title || '') !== payload.title) report.value.title = payload.title
      break
    case 'block.upsert': {
      const block = payload?.block
      if (!block) break
      if (!sys.completion_blocks) sys.completion_blocks = []
      const i = sys.completion_blocks.findIndex((b: any) => b.id === block.id)
      if (i >= 0) Object.assign(sys.completion_blocks[i], block)
      else sys.completion_blocks.push(block)
      break
    }
    case 'block.delta.text':
      if (payload?.block_id && payload?.field && payload?.text) {
        const b = sys.completion_blocks?.find((x: any) => x.id === payload.block_id)
        if (b) { if (payload.field === 'content') b.content = payload.text; else if (payload.field === 'reasoning') b.reasoning = payload.text }
      }
      break
    case 'block.delta.token':
      if (payload?.block_id && payload?.field && payload?.token) {
        const b = sys.completion_blocks?.find((x: any) => x.id === payload.block_id)
        if (b) {
          const t = String(payload.token || '')
          if (payload.field === 'content') b.content = (b.content || '') + t
          else if (payload.field === 'reasoning') b.reasoning = (b.reasoning || '') + t
        }
      }
      break
    case 'tool.finished':
      // Reconcile the live step to a terminal state (see markStepFinished note).
      markStepFinished(sys, payload)
      break
    case 'cowork.approval_request': {
      const cid = payload?.confirmation_id
      if (cid && !pendingApprovals.value.some((c: any) => c.id === cid)) {
        // "Always allow this run" → auto-approve without a card.
        if (alwaysAllow.value) { respondApproval(cid, true); break }
        pendingApprovals.value.push({
          id: cid,
          tool: payload.tool_name,
          outward: !!payload.outward,
          unsafe: !!payload.unsafe,
          summary: payload.summary || ('Run ' + payload.tool_name),
          resolving: false,
          always: false,
        })
      }
      break
    }
    case 'cowork.approval_resolved': {
      const rid = payload?.confirmation_id
      if (rid) pendingApprovals.value = pendingApprovals.value.filter((c: any) => c.id !== rid)
      else if (payload?.tool_name) pendingApprovals.value = pendingApprovals.value.filter((c: any) => c.tool !== payload.tool_name)
      break
    }
    case 'completion.finished':
      sys.status = 'success'
      break
    case 'completion.error':
      sys.status = 'error'
      break
    default:
      break
  }
}

async function startStreaming(requestBody: any, sysId: string) {
  try {
    const raw: any = await useMyFetch(`/reports/${id}/completions`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(requestBody),
      signal: controller?.signal,
      stream: true,
    } as any)
    const res: Response = (raw?.data?.value ?? raw?.data) as unknown as Response
    if (!res?.ok || !res?.body) throw new Error(`Stream HTTP error: ${res?.status}`)

    const reader = res.body!.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    let currentEvent: string | null = null

    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      if (controller?.signal.aborted) break
      buffer += decoder.decode(value, { stream: true })

      let nl: number
      while ((nl = buffer.indexOf('\n')) >= 0) {
        const line = buffer.slice(0, nl).trimEnd()
        buffer = buffer.slice(nl + 1)
        if (line.startsWith('event:')) {
          currentEvent = line.slice(6).trim()
        } else if (line.startsWith('data:')) {
          const dataStr = line.slice(5).trim()
          if (dataStr === '[DONE]') {
            finishStream()
            // FIX 4: reload the persisted terminal blocks + final answer so the
            // transcript matches what's in the DB (proper done states + answer),
            // then refresh produced files for the Outputs / Live Canvas.
            await loadCompletions()
            await loadFiles()
            scrollToBottom()
            return
          }
          try {
            const parsed = JSON.parse(dataStr)
            const payload = parsed.data ?? parsed
            handleEvent(sysId, currentEvent, payload)
            scrollToBottom()
          } catch { /* non-JSON data line */ }
        }
      }
    }
    // Stream ended without [DONE] — settle any still-running turn.
    const sys = sysById(sysId)
    if (sys && sys.status === 'in_progress') sys.status = 'success'
    finishStream()
    await loadCompletions()
    await loadFiles()
  } catch (err: any) {
    const sys = sysById(sysId)
    if (sys && err?.name !== 'AbortError') sys.status = 'error'
    finishStream()
  }
}

function finishStream() {
  streaming.value = false
  controller = null
  pendingApprovals.value = []
  showDetach.value = false
  if (detachTimer) { clearTimeout(detachTimer); detachTimer = null }
  stopTimer()
}

onMounted(async () => {
  // loadReport() first -- loadWorkUnifyFlag()'s Project-files load reads
  // report.value.project_id, so it must not race the report fetch.
  await loadReport()
  await Promise.all([loadCompletions(), loadFiles(), loadModels(), loadWorkUnifyFlag()])
  scrollToBottom()
  const nm = route.query.new_message
  if (nm && messages.value.length === 0) {
    runTurn(String(nm))
  }
})

onBeforeUnmount(() => {
  stopTimer()
  if (detachTimer) clearTimeout(detachTimer)
  try { controller?.abort() } catch {}
})
</script>

<style scoped>
.cw-cava {
  background: conic-gradient(from 210deg, #2E7D5B, #3E6F9E, #C2541E, #D9922E, #2E7D5B);
}
.cw-pulse { animation: cw-pulse 1.1s infinite; }
@keyframes cw-pulse { 0%, 100% { opacity: 1 } 50% { opacity: .35 } }
.cw-slide-enter-active, .cw-slide-leave-active { transition: opacity .25s ease, transform .25s ease; }
.cw-slide-enter-from, .cw-slide-leave-to { opacity: 0; transform: translateY(-6px); }
</style>
