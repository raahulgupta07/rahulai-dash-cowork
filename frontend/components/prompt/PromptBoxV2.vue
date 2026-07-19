<template>
    <div class="flex-shrink-0 p-3 pb-3 sm:p-4 sm:pb-8 bg-transparent">
    <template v-if="leadDefaultEnabled">
        <!-- ============================================================
             ONE-BOX LEAD-DEFAULT LAYOUT (HYBRID_LEAD_DEFAULT).
             Context bar (project + data chips) tucked above the box,
             textarea, ONE control row, hint below. Re-slots existing
             handlers/refs only — no new logic. -->

        <!-- ONE attached unit (ChatGPT-Work style): gray context HEADER + composer BODY share one outline. -->
        <div class="rounded-2xl border bg-white overflow-hidden transition-colors"
            :class="isDraggingFiles ? 'border-[#C2541E] border-2 bg-[#FBEFE4]/30' : 'border-[#E7EAEE] focus-within:border-[#C2541E]'">

        <!-- Context bar is now the HEADER inside the wrapper — folder ▾  Plugins  agent  data. -->
        <div class="px-4 py-2.5 bg-[#F5F6F8] border-b border-[#E7EAEE] flex items-center gap-2.5 text-[13px] overflow-x-auto">
            <UPopover :popper="popperLegacy">
                <button type="button" class="flex items-center gap-1 text-gray-700 hover:text-gray-900 shrink-0 whitespace-nowrap">
                    <Icon name="heroicons-folder" class="w-3.5 h-3.5" :class="wkSelectedProject ? 'text-[#C2541E]' : 'text-gray-400'" />
                    <span class="truncate max-w-[36vw] sm:max-w-[140px] font-semibold text-[#1c1e22]">{{ wkSelectedProject ? wkSelectedProject.name : 'Choose project' }}</span>
                    <Icon name="heroicons-chevron-down" class="w-3 h-3 text-gray-400" />
                </button>
                <template #panel="{ close }">
                    <div class="text-xs w-[min(88vw,272px)]">
                        <div class="flex items-center gap-2 px-2.5 py-2 border-b border-gray-100">
                            <Icon name="heroicons-magnifying-glass" class="w-3.5 h-3.5 text-gray-400 shrink-0" />
                            <input v-model="wkProjectQuery" type="text" placeholder="Search projects…" class="bg-transparent outline-none text-[13px] w-full" />
                        </div>
                        <div class="p-1.5 max-h-56 overflow-y-auto">
                            <div v-if="wkLoadingProjects" class="px-2 py-1.5 text-gray-400">Loading…</div>
                            <button v-for="p in wkFilteredProjects" :key="p.id" type="button"
                                class="w-full text-left px-2 py-1.5 rounded hover:bg-gray-100 flex items-center justify-between"
                                :class="wkSelectedProject?.id === p.id ? 'bg-[#FBF0E7]' : ''"
                                @click="() => { pickWkProject(p); close(); }">
                                <span class="truncate">{{ p.name }}</span>
                                <Icon v-if="wkSelectedProject?.id === p.id" name="heroicons-check" class="w-4 h-4 text-[#C2541E] shrink-0" />
                            </button>
                            <div v-if="!wkLoadingProjects && !wkFilteredProjects.length" class="px-2 py-3 text-center text-gray-400">No projects{{ wkProjectQuery ? ' match' : ' yet' }}</div>
                        </div>
                        <div class="p-1.5 border-t border-gray-100">
                            <button type="button" class="w-full text-left px-2 py-1.5 rounded hover:bg-gray-100 flex items-center gap-2 text-gray-700" @click="() => { openNewWkProject(); close(); }">
                                <Icon name="heroicons-plus" class="w-4 h-4 text-gray-500" /> New project
                            </button>
                            <button v-if="wkSelectedProject" type="button" class="w-full text-left px-2 py-1.5 rounded hover:bg-gray-100 flex items-center gap-2 text-gray-600" @click="() => { clearWkProject(); close(); }">
                                <Icon name="heroicons-x-mark" class="w-4 h-4 text-gray-400" /> Don't work in a project
                            </button>
                        </div>
                    </div>
                </template>
            </UPopover>

            <!-- Plugins cluster: 3 overlapping FILE-TYPE icon tiles + label.
                 Rendered as the DataSourceSelector's OWN trigger (#trigger slot) so the
                 3-tab panel opens natively + visible. -->
            <div class="shrink-0">
                <DataSourceSelector ref="dataSourceSelectorRef" tabbed v-model:selectedDataSources="selectedDataSources" v-model:selectedStudioId="selectedStudioId" :reportDataSources="reportDataSources" :reportId="report_id" @update:autoActive="v => pluginAutoActive = v" @binding-updated="emit('binding-updated')">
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
                        <span v-if="!pluginAutoActive && selectedDataSources.length" class="text-[#9aa0aa] font-normal ms-1">({{ selectedDataSources.length }})</span>
                    </template>
                </DataSourceSelector>
            </div>

            <!-- Agent chip (merged from old "Working on" strip) -->
            <span v-if="activeStudio" class="inline-flex items-center gap-1.5 text-[#6b7280] shrink-0 whitespace-nowrap">
                <span class="w-4 h-4 rounded bg-[#6C5CE0] text-white text-[8px] font-bold flex items-center justify-center">{{ (activeStudio.name || '?').slice(0,2).toUpperCase() }}</span>
                <span class="max-w-[32vw] sm:max-w-[140px] truncate">{{ activeStudio.name }}</span>
                <button type="button" class="text-gray-400 hover:text-gray-700 leading-none px-0.5" @click="clearActiveStudio">×</button>
            </span>
            <span v-else class="inline-flex items-center gap-1 text-[#6b7280] shrink-0 whitespace-nowrap">
                <Icon name="heroicons-bolt" class="w-3.5 h-3.5 text-[#C2541E]" /> Lead Agent
            </span>

            <!-- Data chip: Auto → one quiet label. Explicit picks are NOT listed here (the
                 "Plugins (N)" count + the right-rail Working folder already carry them). -->
            <span v-if="pluginAutoActive" class="inline-flex items-center gap-1 text-[#6b7280] shrink-0 whitespace-nowrap">
                <Icon name="heroicons-bolt" class="w-3.5 h-3.5 text-[#C2541E]" /> All data · Auto
            </span>
        </div>

        <!-- New-project modal (Work mode) -->
        <Teleport to="body">
            <div v-if="wkNewProjectOpen" class="fixed inset-0 z-[130] bg-black/30 flex items-center justify-center p-4" @click.self="wkNewProjectOpen = false">
                <div class="bg-white rounded-2xl shadow-xl w-full max-w-sm p-4">
                    <h3 class="text-sm font-semibold text-gray-900 mb-3">Create a project</h3>
                    <label class="block text-[11px] font-semibold text-gray-500 mb-1">What are you working on?</label>
                    <input v-model="wkNewProjectName" type="text" placeholder="e.g. Q3 board deck" class="w-full rounded-lg border border-gray-200 px-3 py-2 text-[13px] mb-2" />
                    <label class="block text-[11px] font-semibold text-gray-500 mb-1">What are you trying to achieve?</label>
                    <textarea v-model="wkNewProjectNotes" rows="3" placeholder="What is this project for? (optional)" class="w-full rounded-lg border border-gray-200 px-3 py-2 text-[13px] mb-3"></textarea>
                    <div class="flex justify-end gap-2">
                        <button type="button" class="rounded-lg border border-gray-200 px-3 py-1.5 text-[12px] font-semibold text-gray-700" @click="wkNewProjectOpen = false">Cancel</button>
                        <button type="button" class="rounded-lg bg-[#C2541E] text-white px-3 py-1.5 text-[12px] font-semibold disabled:opacity-40" :disabled="!wkNewProjectName.trim() || wkCreatingProject" @click="createWkProject">Create project</button>
                    </div>
                </div>
            </div>
        </Teleport>

        <!-- Composer BODY — outline/rounded/shadow now live on the wrapper above; this is the body. -->
        <div
            class="transition-colors relative"
            :class="props.compact ? 'text-sm' : ''"
            @dragenter="handleDragEnter"
            @dragleave="handleDragLeave"
            @dragover="handleDragOver"
            @drop="handleDrop"
            @paste="handlePaste"
        >
            <!-- Drop overlay -->
            <div
                v-if="isDraggingFiles"
                class="absolute inset-0 bg-[#FBEFE4]/80 rounded-2xl flex items-center justify-center z-10 pointer-events-none"
            >
                <div class="flex flex-col items-center text-[#A8330F]">
                    <Icon name="heroicons-cloud-arrow-up" class="w-8 h-8 mb-2" />
                    <span class="text-sm font-medium">{{ $t('prompt.dropFilesToUpload') }}</span>
                </div>
            </div>

            <!-- Input area -->
            <div :class="props.compact ? 'px-3 pt-2 pb-1' : 'px-3 pt-2.5 pb-3'">
                <div
                    v-if="isHydratingDataSources"
                    class="flex items-center justify-center py-6 space-x-2 text-xs text-gray-500"
                >
                    <Spinner class="w-4 h-4 text-gray-400" />
                    <span>{{ $t('prompt.loadingReportContext') }}</span>
                </div>
                <MentionInput
                    v-else
                    v-model="text"
                    @update:mentions="handleMentionsUpdate"
                    @update:depts="onInlineDepts"
                    @update:project="onInlineProject"
                    @submit="submit"
                    placeholder="Ask a question, or give a task…"
                    :rows="props.compact ? 1 : 2"
                    :compact="props.compact"
                    :selectedDataSourceIds="selectedDataSources.map(ds => ds.id)"
                    :slashDept="slashDeptEnabled"
                    :projects="wkProjects"
                />
            </div>

            <!-- Inline file chips -->
            <div v-if="uploadedFiles.length > 0" class="px-3 pb-2 flex flex-wrap gap-2">
                <div
                    v-for="file in uploadedFiles.filter(f => isImageFile(f))"
                    :key="file.id"
                    class="relative group"
                >
                    <div
                        class="w-12 h-12 rounded-lg overflow-hidden border border-gray-200 bg-gray-100"
                        :class="{ 'cursor-pointer hover:opacity-80': file.status === 'uploaded' }"
                        @click="file.status === 'uploaded' && openImagePreview(file)"
                    >
                        <img
                            v-if="file.status === 'processing' && file.file"
                            :src="getLocalImageUrl(file)"
                            class="w-full h-full object-cover opacity-50"
                        />
                        <AuthenticatedImage
                            v-else-if="file.status === 'uploaded' && file.id"
                            :file-id="file.id"
                            :alt="file.filename"
                            img-class="w-full h-full object-cover"
                        />
                        <div v-else class="w-full h-full flex items-center justify-center">
                            <Icon name="heroicons-photo" class="w-5 h-5 text-gray-400" />
                        </div>
                        <div v-if="file.status === 'processing'" class="absolute inset-0 flex items-center justify-center bg-white/60">
                            <Spinner class="w-4 h-4 text-[#C2541E]" />
                        </div>
                        <div v-if="file.status === 'error'" class="absolute inset-0 flex items-center justify-center bg-red-50/80">
                            <Icon name="heroicons-exclamation-circle" class="w-5 h-5 text-red-500" />
                        </div>
                    </div>
                    <button
                        @click="removeInlineFile(file)"
                        class="absolute -top-1.5 -end-1.5 w-5 h-5 rounded-full bg-gray-700 text-white flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity hover:bg-gray-900"
                        :disabled="file.status === 'processing'"
                    >
                        <Icon name="heroicons-x-mark" class="w-3 h-3" />
                    </button>
                </div>

                <!-- ChatGPT-Work-style attachment card: icon tile + name + type + hover × -->
                <div
                    v-for="file in uploadedFiles.filter(f => !isImageFile(f))"
                    :key="file.id"
                    class="relative group inline-flex items-center gap-2.5 ps-2 pe-3 py-1.5 bg-white border border-gray-200 rounded-xl shadow-sm max-w-[240px]"
                >
                    <span class="w-8 h-8 rounded-lg flex items-center justify-center shrink-0 text-white" :class="fileTileClass(file)">
                        <Spinner v-if="file.status === 'processing'" class="w-3.5 h-3.5 text-white" />
                        <Icon v-else-if="file.status === 'error'" name="heroicons-exclamation-circle" class="w-4 h-4" />
                        <Icon v-else name="heroicons-document-text" class="w-4 h-4" />
                    </span>
                    <span class="min-w-0">
                        <span class="block text-xs font-medium text-gray-800 truncate">{{ file.filename }}</span>
                        <span class="block text-[10px] uppercase tracking-wide text-gray-400">{{ fileExtLabel(file) }}</span>
                    </span>
                    <button
                        @click="removeInlineFile(file)"
                        class="absolute -top-1.5 -end-1.5 w-5 h-5 rounded-full bg-gray-700 text-white flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity hover:bg-gray-900"
                        :disabled="file.status === 'processing'"
                    >
                        <Icon name="heroicons-x-mark" class="w-3 h-3" />
                    </button>
                </div>
            </div>

            <!-- ONE control row -->
            <div
                :class="[props.compact ? 'px-3 pb-2 pt-1' : 'px-3 pb-3', 'flex items-center gap-1', { 'opacity-50 pointer-events-none': isHydratingDataSources }]"
            >
                <!-- ＋ attach -->
                <UTooltip text="Attach files" :popper="{ strategy: 'fixed', placement: 'bottom-start' }">
                    <button type="button" class="rounded-md w-7 h-7 flex items-center justify-center text-gray-500 hover:text-gray-900 hover:bg-gray-50 shrink-0" @click="fileUploadRef?.pick?.()">
                        <Icon name="heroicons-plus" class="w-5 h-5" />
                    </button>
                </UTooltip>
                <div class="hidden">
                    <FileUploadComponent ref="fileUploadRef" :report_id="report_id" @update:uploadedFiles="onFilesUploaded" />
                </div>

                <!-- ✋ Ask for approval (autonomy dial) -->
                <UPopover :popper="popperLegacy">
                    <button type="button" class="rounded-md px-2 py-1 text-xs flex items-center gap-1 whitespace-nowrap shrink-0 text-gray-500 hover:text-gray-900 hover:bg-gray-50">
                        <Icon name="heroicons-hand-raised" class="w-4 h-4" />
                        <span>{{ approvalDialLabel }}</span>
                    </button>
                    <template #panel="{ close }">
                        <div class="p-2 text-xs">
                            <div class="px-2 pt-1 pb-1.5 text-[10px] font-bold uppercase tracking-wide text-gray-400">Autonomy</div>
                            <div v-for="opt in approvalDialOptions" :key="opt.value"
                                class="px-2 py-1.5 rounded hover:bg-gray-100 cursor-pointer w-[220px]"
                                @click="() => { setApprovalMode(opt.value); close(); }"
                            >
                                <div class="flex items-center justify-between">
                                    <span class="font-medium">{{ opt.label }}</span>
                                    <Icon v-if="approvalMode === opt.value" name="heroicons-check" class="w-4 h-4 text-[#C2541E]" />
                                </div>
                                <div class="text-[11px] text-gray-500 mt-0.5 leading-snug">{{ opt.hint }}</div>
                            </div>
                        </div>
                    </template>
                </UPopover>

                <span class="w-px h-4 bg-gray-200 mx-1 shrink-0"></span>

                <!-- ⊞ workflow -->
                <UTooltip v-if="workflowsEnabled" text="Use a workflow" :popper="{ strategy: 'fixed', placement: 'bottom-start' }">
                    <button
                        type="button"
                        class="rounded-md px-2 py-1 text-xs flex items-center whitespace-nowrap shrink-0 text-gray-500 hover:text-gray-900 hover:bg-gray-50"
                        @click="showWorkflows = true"
                    >
                        <Icon name="heroicons-squares-2x2" class="w-4 h-4" />
                    </button>
                </UTooltip>
                <Teleport to="body">
                    <div v-if="showWorkflows" class="fixed inset-0 z-[120] bg-black/30 flex items-center justify-center p-4" @click.self="showWorkflows = false">
                        <div class="bg-[#FBFBFC] rounded-2xl shadow-xl w-full max-w-lg max-h-[80vh] overflow-y-auto p-4">
                            <WorkflowsWorkflowPicker @ran="onWorkflowRan" @close="showWorkflows = false" />
                        </div>
                    </div>
                </Teleport>

                <!-- ✳ suggest (re-slots the "learn from this chat" capture pill —
                     the only sparkle/suggest-shaped control that already existed) -->
                <UTooltip
                    v-if="continuousTrainingEnabled"
                    :text="learnFromChat ? $t('prompt.learnFromChatOn', 'Capturing teachable moments from this chat') : $t('prompt.learnFromChatOff', 'Not learning from this chat')"
                    :popper="{ strategy: 'fixed', placement: 'bottom-start' }"
                >
                    <button
                        type="button"
                        class="rounded-md px-2 py-1 text-xs flex items-center whitespace-nowrap shrink-0 transition-colors border"
                        :class="learnFromChat ? 'text-[#C2541E] bg-[#FBEFE4] hover:bg-[#F4E5DA] border-[#E8C9B5]' : 'text-gray-500 hover:text-gray-900 hover:bg-gray-50 border-transparent'"
                        @click="toggleLearnFromChat"
                    >
                        <Icon name="heroicons-sparkles" class="w-4 h-4" />
                    </button>
                </UTooltip>

                <!-- ⏰ schedule -->
                <UTooltip v-if="!props.hideScheduleButton" :text="$t('prompt.schedulePrompt')" :popper="{ strategy: 'fixed', placement: 'top' }">
                    <button
                        type="button"
                        class="text-gray-500 hover:text-gray-900 hover:bg-gray-50 rounded-md px-2 py-1 text-xs flex items-center shrink-0"
                        @click="openScheduleModal"
                    >
                        <Icon name="heroicons-clock" class="w-4 h-4" />
                    </button>
                </UTooltip>

                <div class="flex-1"></div>

                <!-- Model selector -->
                <UPopover :key="'model-' + (props.popoverOffset || 0)" :popper="popperLegacy">
                    <button class="text-gray-600 hover:text-gray-900 hover:bg-[#EEF0F3] rounded-md px-2 py-1 text-xs flex items-center gap-1 max-w-[180px]">
                        <span class="font-medium truncate" :title="selectedModelLabel">{{ selectedModelLabel }}</span>
                        <Icon name="heroicons-chevron-down" class="w-3.5 h-3.5 text-gray-400 flex-shrink-0" />
                    </button>
                    <template #panel="{ close }">
                        <div class="p-1.5 text-xs max-h-80 overflow-y-auto w-[300px]">
                            <div
                                v-if="autoModelEnabled"
                                class="relative px-2.5 py-2 rounded-lg cursor-pointer flex items-start gap-2.5 transition-colors mb-1 border-b border-[#E7EAEE] pb-2.5"
                                :class="selectedModel === 'auto' ? 'bg-[#FBEFE4]/60' : 'hover:bg-[#FBFBFC]'"
                                @click="() => { selectModel('auto'); close(); }"
                            >
                                <span v-if="selectedModel === 'auto'" class="absolute start-0 top-2 bottom-2 w-0.5 rounded-full bg-[#C2541E]"></span>
                                <div class="mt-0.5">
                                    <Icon name="heroicons-bolt" class="w-4 h-4 text-[#C2541E]" />
                                </div>
                                <div class="flex-1 min-w-0">
                                    <div class="flex items-center gap-1.5">
                                        <span class="font-semibold text-gray-900">Auto</span>
                                        <span class="text-[9px] font-semibold uppercase tracking-wide px-1.5 py-0.5 rounded shrink-0 bg-[#FBEFE4] text-[#C2541E]">Smart</span>
                                        <Icon v-if="selectedModel === 'auto'" name="heroicons-check" class="w-3.5 h-3.5 text-[#C2541E] ms-auto shrink-0" />
                                    </div>
                                    <p class="text-gray-500 text-[11px] leading-snug mt-0.5">Picks the best model for each question — fast for lookups, strong for deep analysis.</p>
                                </div>
                            </div>
                            <div
                                v-if="moaEnabled"
                                class="relative px-2.5 py-2 rounded-lg cursor-pointer flex items-start gap-2.5 transition-colors mb-1 border-b border-[#E7EAEE] pb-2.5"
                                :class="selectedModel === 'moa' ? 'bg-[#FBEFE4]/60' : 'hover:bg-[#FBFBFC]'"
                                @click="() => { selectModel('moa'); close(); }"
                            >
                                <span v-if="selectedModel === 'moa'" class="absolute start-0 top-2 bottom-2 w-0.5 rounded-full bg-[#C2541E]"></span>
                                <div class="mt-0.5">
                                    <Icon name="heroicons-squares-2x2" class="w-4 h-4 text-[#C2541E]" />
                                </div>
                                <div class="flex-1 min-w-0">
                                    <div class="flex items-center gap-1.5">
                                        <span class="font-semibold text-gray-900">Mixture-of-Agents</span>
                                        <span class="text-[9px] font-semibold uppercase tracking-wide px-1.5 py-0.5 rounded shrink-0 bg-[#FBEFE4] text-[#C2541E]">Ensemble</span>
                                        <Icon v-if="selectedModel === 'moa'" name="heroicons-check" class="w-3.5 h-3.5 text-[#C2541E] ms-auto shrink-0" />
                                    </div>
                                    <p class="text-gray-500 text-[11px] leading-snug mt-0.5">Several models weigh in, then one writes the answer — slower, higher confidence on hard questions.</p>
                                </div>
                            </div>
                            <div
                                v-for="m in models"
                                :key="m.id"
                                class="relative px-2.5 py-2 rounded-lg cursor-pointer flex items-start gap-2.5 transition-colors"
                                :class="selectedModel === m.id ? 'bg-[#FBEFE4]/60' : 'hover:bg-[#FBFBFC]'"
                                @click="() => { selectModel(m.id); close(); }"
                            >
                                <span v-if="selectedModel === m.id" class="absolute start-0 top-2 bottom-2 w-0.5 rounded-full bg-[#C2541E]"></span>
                                <div class="mt-0.5">
                                    <LLMProviderIcon :provider="m.provider?.provider_type || 'default'" :icon="true" class="w-4 h-4" />
                                </div>
                                <div class="flex-1 min-w-0">
                                    <div class="flex items-center gap-1.5">
                                        <span class="font-semibold text-gray-900 truncate" :title="m.name">{{ m.name }}</span>
                                        <span
                                            class="text-[9px] font-semibold uppercase tracking-wide px-1.5 py-0.5 rounded shrink-0"
                                            :class="modelMeta(m).tier === 'pro' ? 'bg-[#FBEFE4] text-[#C2541E]' : 'bg-[#eef6f0] text-[#3f9e6a]'"
                                        >{{ modelMeta(m).tierLabel }}</span>
                                        <Icon v-if="selectedModel === m.id" name="heroicons-check" class="w-3.5 h-3.5 text-[#C2541E] ms-auto shrink-0" />
                                    </div>
                                    <p class="text-gray-500 text-[11px] leading-snug mt-0.5">{{ modelMeta(m).desc }}</p>
                                    <div class="flex flex-wrap gap-1 mt-1.5">
                                        <span
                                            v-for="(c, i) in modelMeta(m).chips"
                                            :key="i"
                                            class="text-[10px] text-[#6b7280] bg-[#EEF0F3] border border-[#E7EAEE] rounded px-1.5 py-0.5"
                                        >{{ c }}</span>
                                    </div>
                                </div>
                            </div>
                            <div v-if="!models.length && !autoModelEnabled && !moaEnabled" class="px-2.5 py-3 text-[11px] text-gray-400">No models available — add one in Settings → Models</div>
                        </div>
                    </template>
                </UPopover>

                <!-- Send / Submitting / Stop -->
                <!-- HYBRID_QUEUE_STEER: run active + typed text → Queue / Steer. -->
                <div v-if="queueSteerActive && canSubmit" class="flex items-center gap-1 ms-1">
                    <button
                        type="button"
                        class="inline-flex items-center gap-1 h-7 px-2 rounded-full text-[11px] font-medium text-gray-600 bg-gray-100 hover:bg-gray-200 transition-colors"
                        title="Queue this to run after the current answer"
                        @click="emitQueueSteer('queue')"
                    >⏸ Queue</button>
                    <button
                        type="button"
                        class="inline-flex items-center gap-1 h-7 px-2 rounded-full text-[11px] font-medium text-white bg-[#C2541E] hover:bg-[#A8330F] transition-colors"
                        title="Steer the running answer with this now"
                        @click="emitQueueSteer('steer')"
                    >⚡ Steer</button>
                </div>
                <button
                    v-else-if="latestInProgressCompletion"
                    class="text-white bg-gray-500 hover:bg-gray-600 w-7 h-7 rounded-full flex items-center justify-center transition-colors ms-1"
                    :disabled="isStopping"
                    @click="$emit('stopGeneration')"
                >
                    <Icon name="heroicons-stop-solid" class="w-3.5 h-3.5" />
                </button>
                <button
                    v-else-if="isSubmitting && !props.hideSubmitButton"
                    class="text-white bg-gray-700 w-7 h-7 rounded-full flex items-center justify-center ms-1 cursor-wait"
                    disabled
                >
                    <Spinner class="w-3.5 h-3.5" />
                </button>
                <UTooltip v-else-if="!props.hideSubmitButton" :text="submitTooltip" :popper="{ strategy: 'fixed', placement: 'top' }" :disabled="canSubmit">
                    <button
                        class="text-white w-7 h-7 rounded-full flex items-center justify-center transition-colors ms-1"
                        :class="canSubmit ? 'bg-[#C2541E] hover:cursor-pointer hover:bg-[#A8330F]' : 'bg-gray-300 cursor-not-allowed'"
                        :disabled="!canSubmit"
                        @click="submit"
                    >
                        <Icon name="heroicons-arrow-up" class="w-3.5 h-3.5" />
                    </button>
                </UTooltip>
            </div>
        </div>
        </div>

        <!-- Hint line -->
        <div class="mt-0.5 px-1 text-[11px] text-gray-400">
            City Agent can make mistakes - double-check results.
        </div>

        <!-- F10: composer lock note — only while the decision is forming. -->
        <div v-if="props.decisionPending" class="mt-2 flex items-center gap-1.5 px-1 text-[11px] text-[#A8330F]">
            <span class="inline-block w-2.5 h-2.5 rounded-full border-2 border-[#E8C9B5] border-t-[#C2541E] animate-spin flex-none"></span>
            <span>Forming the decision — you can ask the next question once it&rsquo;s ready.</span>
        </div>
    </template>
    <template v-else>
        <!-- Query pills + Excel hint (above container) — hidden for now -->
        <div v-if="props.pendingTrainingBuild || (false && (props.queryList.length > 0 || props.scheduledPrompts.length > 0 || (isExcel && excelSelection && !excelSelectionDismissed)))" class="mb-2 flex items-center justify-between">
            <div v-if="props.queryList.length > 0 || props.scheduledPrompts.length > 0 || props.pendingTrainingBuild" class="flex items-center gap-2">
                <!-- Query pill with hover dropdown -->
                <div
                    v-if="props.queryList.length > 0"
                    class="relative"
                    @mouseenter="showQueryDropdown = true"
                    @mouseleave="showQueryDropdown = false"
                >
                    <button
                        class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border border-gray-200 bg-white text-xs text-gray-600 hover:bg-gray-50 transition-colors"
                    >
                        <Icon name="heroicons-circle-stack" class="w-3.5 h-3.5 text-gray-400" />
                        {{ props.queryList.length }} {{ props.queryList.length === 1 ? $t('prompt.query') : $t('prompt.queries') }}
                    </button>
                    <!-- Query dropdown on hover — pad-bridge eliminates the gap -->
                    <div
                        v-if="showQueryDropdown"
                        class="absolute start-0 bottom-full w-72 z-20"
                    >
                        <div class="bg-white border border-gray-200 rounded-lg shadow-lg py-1 mb-0">
                            <div
                                v-for="(q, i) in props.queryList"
                                :key="i"
                                class="px-3 py-2 hover:bg-gray-50 cursor-pointer"
                                @click="q.messageId && emit('scrollToMessage', q.messageId, q.stepId); showQueryDropdown = false"
                            >
                                <div class="text-xs text-gray-700 truncate">{{ q.label }}</div>
                                <div v-if="q.rowCount != null" class="text-[10px] text-gray-400 mt-0.5">{{ q.rowCount.toLocaleString() }} {{ $t('prompt.rows') }}</div>
                            </div>
                        </div>
                        <!-- Invisible bridge to cover gap between dropdown and pill -->
                        <div class="h-1"></div>
                    </div>
                </div>
                <!-- Scheduled prompts pill with hover dropdown -->
                <div
                    v-if="props.scheduledPrompts.length > 0"
                    class="relative"
                    @mouseenter="showScheduledDropdown = true"
                    @mouseleave="showScheduledDropdown = false"
                >
                    <button
                        class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border border-gray-200 bg-white text-xs text-gray-600 hover:bg-gray-50 transition-colors"
                    >
                        <Icon name="heroicons-clock" class="w-3.5 h-3.5 text-gray-400" />
                        {{ props.scheduledPrompts.length }} {{ $t('prompt.scheduled') }}
                    </button>
                    <div
                        v-if="showScheduledDropdown"
                        class="absolute start-0 bottom-full w-80 z-20"
                    >
                        <div class="bg-white border border-gray-200 rounded-lg shadow-lg py-1 mb-0">
                            <div
                                v-for="sp in props.scheduledPrompts"
                                :key="sp.id"
                                class="px-3 py-2 hover:bg-gray-50 cursor-pointer flex items-center gap-2"
                                @click.stop="emit('editScheduledPrompt', sp); showScheduledDropdown = false"
                            >
                                <div class="flex-shrink-0">
                                    <div
                                        class="w-2 h-2 rounded-full"
                                        :class="sp.is_active ? 'bg-green-400' : 'bg-gray-300'"
                                    />
                                </div>
                                <div class="flex-1 min-w-0">
                                    <div class="text-xs text-gray-700 truncate" :class="{ 'text-gray-400': !sp.is_active }">{{ sp.prompt?.content || $t('prompt.untitled') }}</div>
                                    <div class="text-[10px] text-gray-400 mt-0.5">{{ getCronLabel(sp.cron_schedule) }}</div>
                                </div>
                            </div>
                        </div>
                        <div class="h-1"></div>
                    </div>
                </div>
                <!-- Training instructions pill with hover dropdown -->
                <div
                    v-if="props.pendingTrainingBuild"
                    class="relative"
                    @mouseenter="showTrainingDropdown = true"
                    @mouseleave="showTrainingDropdown = false"
                >
                    <div class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border border-gray-200 bg-white text-xs text-gray-600">
                        <Icon name="heroicons-academic-cap" class="w-3.5 h-3.5 text-gray-400" />
                        {{ props.trainingInstructions.length }} {{ props.trainingInstructions.length === 1 ? $t('prompt.instruction') : $t('prompt.instructionsPlural') }}
                        <span v-if="props.pendingTrainingBuildDiff?.added_lines" class="font-mono text-green-600 ms-1">+{{ props.pendingTrainingBuildDiff.added_lines }}</span>
                        <span v-if="props.pendingTrainingBuildDiff?.removed_lines" class="font-mono text-red-500">-{{ props.pendingTrainingBuildDiff.removed_lines }}</span>
                        <span v-if="props.pendingTrainingBuild" class="text-gray-200">|</span>
                        <button
                            v-if="props.pendingTrainingBuild"
                            class="inline-flex items-center gap-1 text-[11px] text-sky-600 hover:text-sky-700 transition-colors disabled:opacity-60"
                            :disabled="isApprovingBuild || selectedInstructionIds.size === 0"
                            @click.stop="handleApproveTrainingBuild"
                        >
                            <Spinner v-if="isApprovingBuild" class="w-3 h-3 text-sky-600" />
                            {{ isApprovingBuild ? $t('prompt.approving', 'Publishing…') : $t('prompt.saveChanges', 'Save changes') }}
                        </button>
                    </div>
                    <div
                        v-if="showTrainingDropdown"
                        class="absolute start-0 bottom-full w-[28rem] z-20"
                    >
                        <div class="bg-white border border-gray-200 rounded-lg shadow-lg py-2 mb-0">
                            <div class="px-3 pb-1.5 flex items-center gap-1.5 text-[11px] text-gray-500">
                                <span class="font-medium text-gray-700">{{ $t('prompt.pendingChanges', 'Pending changes') }}</span>
                                <span class="text-gray-300">·</span>
                                <span>{{ props.trainingInstructions.length }} {{ props.trainingInstructions.length === 1 ? $t('prompt.changeSingular', 'change') : $t('prompt.changePlural', 'changes') }}</span>
                            </div>
                            <div class="max-h-[28rem] overflow-y-auto">
                                <PendingInstructionItem
                                    v-for="inst in props.trainingInstructions"
                                    :key="inst.instructionId"
                                    :inst="inst"
                                    :selected="selectedInstructionIds.has(inst.instructionId)"
                                    @update:selected="toggleInstructionSelection(inst.instructionId, $event)"
                                    @open="emit('editTrainingInstruction', inst); showTrainingDropdown = false"
                                    @accept="handleAcceptInstruction(inst)"
                                    @reject="handleRejectInstruction(inst)"
                                />
                            </div>
                            <div
                                v-if="props.pendingTrainingBuild"
                                class="flex items-center gap-2 px-3 pt-2 border-t border-gray-100 mt-1"
                            >
                                <button
                                    class="flex-1 inline-flex items-center justify-center gap-1 px-2 py-1 text-[11px] font-medium text-white bg-sky-600 hover:bg-sky-700 rounded transition-colors disabled:opacity-60"
                                    :disabled="isApprovingBuild || selectedInstructionIds.size === 0"
                                    @click.stop="handleApproveTrainingBuild"
                                >
                                    <Spinner v-if="isApprovingBuild" class="w-3 h-3 text-white me-1" />
                                    <Icon v-else name="heroicons-check" class="w-3 h-3" />
                                    {{ approveButtonText }}
                                </button>
                                <button
                                    class="inline-flex items-center justify-center gap-1 px-2 py-1 text-[11px] font-medium text-gray-700 bg-gray-50 hover:bg-gray-100 rounded transition-colors disabled:opacity-60"
                                    :disabled="isDiscardingBuild"
                                    @click.stop="handleDiscardTrainingBuild"
                                >
                                    <Icon name="heroicons-x-mark" class="w-3 h-3" />
                                    {{ isDiscardingBuild ? $t('prompt.rejecting', 'Rejecting…') : $t('prompt.rejectBuild', 'Reject') }}
                                </button>
                            </div>
                        </div>
                        <div class="h-1"></div>
                    </div>
                </div>
                <!-- View dashboard pill (only if artifacts exist) -->
                <button
                    v-if="props.hasArtifacts"
                    class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border border-gray-200 bg-white text-xs text-[#C2541E] hover:bg-[#F5F6F8] transition-colors"
                    @click="emit('viewDashboard')"
                >
                    {{ $t('prompt.viewDashboard') }}
                    <Icon name="heroicons-arrow-right" class="w-3.5 h-3.5 rtl-flip" />
                </button>
            </div>
            <div v-else></div>
            <button
                v-if="isExcel && excelSelection && !excelSelectionDismissed"
                class="text-gray-400 hover:text-gray-600 text-[11px] flex items-center gap-1 px-1.5 py-0.5 rounded hover:bg-gray-50 transition-colors"
                @click="addExcelSelectionToPrompt"
                :title="excelSelectionTooltip"
            >
                <span class="text-green-500">●</span>
                <span class="truncate max-w-[160px]">{{ excelSelectionLabel }}</span>
                <span class="text-gray-300 hover:text-gray-500 ms-0.5" @click.stop="excelSelectionDismissed = true">&times;</span>
            </button>
        </div>

        <!-- Sync-gate refuse banner: the picked source has no synced data. Block send
             and offer to sync it or switch source, rather than silently using another. -->
        <div
            v-if="!selectedSourceReady && unreadySource"
            class="mb-2 flex flex-wrap items-center gap-2 rounded-xl border border-[#E8C9B5] bg-[#FBEFE4] px-3 py-2 text-xs text-[#A8330F]"
        >
            <Icon name="heroicons-exclamation-triangle" class="w-4 h-4 flex-shrink-0" />
            <span class="flex-1 min-w-0">
                <span class="font-medium">{{ unreadySource.name }}</span> isn&rsquo;t ready — no synced data. I won&rsquo;t use another source.
            </span>
            <button
                type="button"
                class="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-white border border-[#E8C9B5] text-[#C2541E] hover:bg-[#F4E5DA] transition-colors"
                @click="syncUnreadySource"
            >
                <Icon name="heroicons-arrow-path" class="w-3.5 h-3.5" />
                Sync {{ unreadySource.name }}
            </button>
            <button
                type="button"
                class="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[#A8330F] hover:bg-white/60 transition-colors"
                @click="reopenSourcePicker"
            >
                Switch source
            </button>
        </div>

        <!-- Minimalist prompt container -->
        <div
            class="border rounded-2xl bg-white shadow-sm transition-colors relative"
            :class="[isDraggingFiles ? 'border-[#C2541E] border-2 bg-[#FBEFE4]/30' : mode === 'training' ? 'border-sky-300 focus-within:border-sky-400' : 'border-[#E7EAEE] focus-within:border-[#C2541E]', props.compact ? 'text-sm' : '']"
            @dragenter="handleDragEnter"
            @dragleave="handleDragLeave"
            @dragover="handleDragOver"
            @drop="handleDrop"
            @paste="handlePaste"
        >
            <!-- Drop overlay -->
            <div
                v-if="isDraggingFiles"
                class="absolute inset-0 bg-[#FBEFE4]/80 rounded-2xl flex items-center justify-center z-10 pointer-events-none"
            >
                <div class="flex flex-col items-center text-[#A8330F]">
                    <Icon name="heroicons-cloud-arrow-up" class="w-8 h-8 mb-2" />
                    <span class="text-sm font-medium">{{ $t('prompt.dropFilesToUpload') }}</span>
                </div>
            </div>

            <!-- Input area -->
            <div :class="props.compact ? 'px-3 pt-2 pb-1' : 'px-3 pt-2.5 pb-3'">
                <div
                    v-if="isHydratingDataSources"
                    class="flex items-center justify-center py-6 space-x-2 text-xs text-gray-500"
                >
                    <Spinner class="w-4 h-4 text-gray-400" />
                    <span>{{ $t('prompt.loadingReportContext') }}</span>
                </div>
                <MentionInput
                    v-else
                    v-model="text"
                    @update:mentions="handleMentionsUpdate"
                    @update:depts="onInlineDepts"
                    @update:project="onInlineProject"
                    @submit="submit"
                    :placeholder="placeholder"
                    :rows="props.compact ? 1 : 2"
                    :compact="props.compact"
                    :selectedDataSourceIds="selectedDataSources.map(ds => ds.id)"
                    :slashDept="slashDeptEnabled"
                    :projects="wkProjects"
                />
            </div>

            <!-- Inline file chips -->
            <div v-if="uploadedFiles.length > 0" class="px-3 pb-2 flex flex-wrap gap-2">
                <!-- Image files - show thumbnail preview -->
                <div
                    v-for="file in uploadedFiles.filter(f => isImageFile(f))"
                    :key="file.id"
                    class="relative group"
                >
                    <div
                        class="w-12 h-12 rounded-lg overflow-hidden border border-gray-200 bg-gray-100"
                        :class="{ 'cursor-pointer hover:opacity-80': file.status === 'uploaded' }"
                        @click="file.status === 'uploaded' && openImagePreview(file)"
                    >
                        <!-- Show local preview while uploading, authenticated image when uploaded -->
                        <img
                            v-if="file.status === 'processing' && file.file"
                            :src="getLocalImageUrl(file)"
                            class="w-full h-full object-cover opacity-50"
                        />
                        <AuthenticatedImage
                            v-else-if="file.status === 'uploaded' && file.id"
                            :file-id="file.id"
                            :alt="file.filename"
                            img-class="w-full h-full object-cover"
                        />
                        <div v-else class="w-full h-full flex items-center justify-center">
                            <Icon name="heroicons-photo" class="w-5 h-5 text-gray-400" />
                        </div>
                        <!-- Processing overlay -->
                        <div v-if="file.status === 'processing'" class="absolute inset-0 flex items-center justify-center bg-white/60">
                            <Spinner class="w-4 h-4 text-[#C2541E]" />
                        </div>
                        <!-- Error overlay -->
                        <div v-if="file.status === 'error'" class="absolute inset-0 flex items-center justify-center bg-red-50/80">
                            <Icon name="heroicons-exclamation-circle" class="w-5 h-5 text-red-500" />
                        </div>
                    </div>
                    <!-- Remove button -->
                    <button
                        @click="removeInlineFile(file)"
                        class="absolute -top-1.5 -end-1.5 w-5 h-5 rounded-full bg-gray-700 text-white flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity hover:bg-gray-900"
                        :disabled="file.status === 'processing'"
                    >
                        <Icon name="heroicons-x-mark" class="w-3 h-3" />
                    </button>
                </div>

                <!-- Non-image files - show chip style -->
                <div
                    v-for="file in uploadedFiles.filter(f => !isImageFile(f))"
                    :key="file.id"
                    class="relative group inline-flex items-center gap-2.5 ps-2 pe-3 py-1.5 bg-white border border-gray-200 rounded-xl shadow-sm max-w-[240px]"
                >
                    <span class="w-8 h-8 rounded-lg flex items-center justify-center shrink-0 text-white" :class="fileTileClass(file)">
                        <Spinner v-if="file.status === 'processing'" class="w-3.5 h-3.5 text-white" />
                        <Icon v-else-if="file.status === 'error'" name="heroicons-exclamation-circle" class="w-4 h-4" />
                        <Icon v-else name="heroicons-document-text" class="w-4 h-4" />
                    </span>
                    <span class="min-w-0">
                        <span class="block text-xs font-medium text-gray-800 truncate">{{ file.filename }}</span>
                        <span class="block text-[10px] uppercase tracking-wide text-gray-400">{{ fileExtLabel(file) }}</span>
                    </span>
                    <button
                        @click="removeInlineFile(file)"
                        class="absolute -top-1.5 -end-1.5 w-5 h-5 rounded-full bg-gray-700 text-white flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity hover:bg-gray-900"
                        :disabled="file.status === 'processing'"
                    >
                        <Icon name="heroicons-x-mark" class="w-3 h-3" />
                    </button>
                </div>
            </div>

            <!-- Bottom controls -->
            <div
                :class="[props.compact ? 'px-3 pb-2 pt-1' : 'px-3 pb-3', 'flex items-center justify-between', { 'opacity-50 pointer-events-none': isHydratingDataSources }]"
            >
                <div class="flex items-center space-x-1 relative">
                    <!-- ＋ attach (INSIGHTS_WORK_UNIFY): upload files directly — NO folder
                         required. Project/folder lives in the footer chip. Opens the
                         (teleported) file modal via the kept-mounted FileUploadComponent. -->
                    <UTooltip v-if="insightsWorkUnifyEnabled && mode !== 'cowork'" text="Attach files" :popper="{ strategy: 'fixed', placement: 'bottom-start' }">
                        <button type="button" class="rounded-md w-7 h-7 flex items-center justify-center text-gray-500 hover:text-gray-900 hover:bg-gray-50 shrink-0" @click="fileUploadRef?.pick?.()">
                            <Icon name="heroicons-plus" class="w-5 h-5" />
                        </button>
                    </UTooltip>

                    <!-- Inline Insights | Work segmented toggle (single source of truth;
                         rail toggle removed). Flag OFF renders nothing (legacy composer).
                         HYBRID_LEAD_DEFAULT ON also hides it — one box, the Lead Agent
                         decides how to run (see the "Lead Agent" chip near the model picker). -->
                    <div v-if="insightsWorkUnifyEnabled && !leadDefaultEnabled" class="flex items-center rounded-lg bg-gray-100 p-0.5 me-1 shrink-0">
                        <button type="button" @click="setWorkspaceMode(false)"
                            class="px-2.5 py-1 rounded-md text-xs font-medium transition-colors"
                            :class="!isWorkMode ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-500 hover:text-gray-700'">Insights</button>
                        <button type="button" @click="setWorkspaceMode(true)"
                            :title="leadDefaultEnabled ? 'Lead Agent designs & runs the team' : undefined"
                            class="px-2.5 py-1 rounded-md text-xs font-medium transition-colors"
                            :class="isWorkMode ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-500 hover:text-gray-700'">Work<span v-if="leadDefaultEnabled" class="text-[9px] text-gray-400 font-normal ms-0.5">· Lead</span></button>
                    </div>

                    <!-- Data source selector — Insights only (Work grounds via the ⊕
                         Project picker; flag OFF keeps it for the legacy composer). -->
                    <DataSourceSelector v-if="!(insightsWorkUnifyEnabled && mode === 'cowork')" ref="dataSourceSelectorRef" v-model:selectedDataSources="selectedDataSources" v-model:selectedStudioId="selectedStudioId" :reportDataSources="reportDataSources" :reportId="report_id" @binding-updated="emit('binding-updated')" />

                    <!-- New-project modal (Work mode) -->
                    <Teleport to="body">
                        <div v-if="wkNewProjectOpen" class="fixed inset-0 z-[130] bg-black/30 flex items-center justify-center p-4" @click.self="wkNewProjectOpen = false">
                            <div class="bg-white rounded-2xl shadow-xl w-full max-w-sm p-4">
                                <h3 class="text-sm font-semibold text-gray-900 mb-3">Create a project</h3>
                                <label class="block text-[11px] font-semibold text-gray-500 mb-1">What are you working on?</label>
                                <input v-model="wkNewProjectName" type="text" placeholder="e.g. Q3 board deck" class="w-full rounded-lg border border-gray-200 px-3 py-2 text-[13px] mb-2" />
                                <label class="block text-[11px] font-semibold text-gray-500 mb-1">What are you trying to achieve?</label>
                                <textarea v-model="wkNewProjectNotes" rows="3" placeholder="What is this project for? (optional)" class="w-full rounded-lg border border-gray-200 px-3 py-2 text-[13px] mb-3"></textarea>
                                <div class="flex justify-end gap-2">
                                    <button type="button" class="rounded-lg border border-gray-200 px-3 py-1.5 text-[12px] font-semibold text-gray-700" @click="wkNewProjectOpen = false">Cancel</button>
                                    <button type="button" class="rounded-lg bg-[#C2541E] text-white px-3 py-1.5 text-[12px] font-semibold disabled:opacity-40" :disabled="!wkNewProjectName.trim() || wkCreatingProject" @click="createWkProject">Create project</button>
                                </div>
                            </div>
                        </div>
                    </Teleport>

                    <!-- Use a workflow (HYBRID_WORKFLOWS_V2) -->
                    <UTooltip v-if="workflowsEnabled" text="Use a workflow" :popper="{ strategy: 'fixed', placement: 'bottom-start' }">
                        <button
                            type="button"
                            class="rounded-md px-2 py-1 text-xs flex items-center whitespace-nowrap shrink-0 text-gray-500 hover:text-gray-900 hover:bg-gray-50"
                            @click="showWorkflows = true"
                        >
                            <Icon name="heroicons-squares-2x2" class="w-4 h-4" />
                        </button>
                    </UTooltip>
                    <Teleport to="body">
                        <div v-if="showWorkflows" class="fixed inset-0 z-[120] bg-black/30 flex items-center justify-center p-4" @click.self="showWorkflows = false">
                            <div class="bg-[#FBFBFC] rounded-2xl shadow-xl w-full max-w-lg max-h-[80vh] overflow-y-auto p-4">
                                <WorkflowsWorkflowPicker @ran="onWorkflowRan" @close="showWorkflows = false" />
                            </div>
                        </div>
                    </Teleport>

                    <!-- Mode selector — hidden entirely when the inline Insights|Work
                         toggle owns mode (INSIGHTS_WORK_UNIFY on) to declutter the row. -->
                    <UPopover v-if="!insightsWorkUnifyEnabled" :key="'mode-' + (props.popoverOffset || 0)" :popper="popperLegacy">
                        <UTooltip :text="modeLabel" :popper="{ strategy: 'fixed', placement: 'bottom-start' }">
                            <button
                                class="rounded-md px-2 py-1 text-xs flex items-center whitespace-nowrap shrink-0"
                                :class="mode === 'training' ? 'text-sky-600 bg-sky-50 hover:bg-sky-100 border border-sky-200' : 'text-gray-500 hover:text-gray-900 hover:bg-gray-50'"
                            >
                                <Icon :name="modeIcon" class="w-4 h-4" />
                            </button>
                        </UTooltip>
                        <template #panel="{ close }">
                            <div class="p-2 text-xs">
                                <template v-if="mode !== 'cowork'">
                                <div class="px-2 py-1 rounded hover:bg-gray-100 cursor-pointer flex items-center justify-between w-[180px]" @click="() => { selectMode('chat'); close(); }">
                                    <div class="flex items-center">
                                        <Icon name="heroicons-chat-bubble-left-right" class="w-4 h-4 me-2" />
                                        {{ $t('prompt.chat') }}
                                    </div>
                                    <Icon v-if="mode === 'chat'" name="heroicons-check" class="w-4 h-4 text-[#C2541E]" />
                                </div>
                                <div class="px-2 py-1 rounded hover:bg-gray-100 cursor-pointer flex items-center justify-between" @click="() => { selectMode('deep'); close(); }">
                                    <div class="flex items-center">
                                        <Icon name="heroicons-light-bulb" class="w-4 h-4 me-2" />
                                        {{ $t('prompt.deepAnalytics') }}
                                    </div>
                                    <Icon v-if="mode === 'deep'" name="heroicons-check" class="w-4 h-4 text-[#C2541E]" />
                                </div>
                                <div v-if="canUseTrainingMode" class="px-2 py-1 rounded hover:bg-gray-100 cursor-pointer flex items-center justify-between" @click="() => { selectMode('training'); close(); }">
                                    <div class="flex items-center">
                                        <Icon name="heroicons-academic-cap" class="w-4 h-4 me-2" />
                                        {{ $t('prompt.training') }}
                                    </div>
                                    <Icon v-if="mode === 'training'" name="heroicons-check" class="w-4 h-4 text-[#C2541E]" />
                                </div>
                                </template>
                                <div v-else class="px-2 py-1 rounded flex items-center justify-between w-[180px]">
                                    <div class="flex items-center">
                                        <Icon name="heroicons-hand-raised" class="w-4 h-4 me-2" />
                                        Work task
                                    </div>
                                    <Icon name="heroicons-check" class="w-4 h-4 text-[#C2541E]" />
                                </div>
                            </div>
                        </template>
                    </UPopover>

                    <!-- Autonomy dial moved to the borderless footer row (below the box)
                         to declutter this control row — see the footer after the box. -->

                    <!-- HYBRID_CONTINUOUS_TRAINING: "Learn from this chat" capture pill.
                         Always-on indicator (separate from the training mode toggle above);
                         hidden entirely when the flag is off. -->
                    <UTooltip
                        v-if="continuousTrainingEnabled"
                        :text="learnFromChat ? $t('prompt.learnFromChatOn', 'Capturing teachable moments from this chat') : $t('prompt.learnFromChatOff', 'Not learning from this chat')"
                        :popper="{ strategy: 'fixed', placement: 'bottom-start' }"
                    >
                        <button
                            type="button"
                            class="rounded-md px-2 py-1 text-xs flex items-center whitespace-nowrap shrink-0 transition-colors border"
                            :class="learnFromChat ? 'text-[#C2541E] bg-[#FBEFE4] hover:bg-[#F4E5DA] border-[#E8C9B5]' : 'text-gray-500 hover:text-gray-900 hover:bg-gray-50 border-transparent'"
                            @click="toggleLearnFromChat"
                        >
                            <Icon name="heroicons-sparkles" class="w-4 h-4" />
                        </button>
                    </UTooltip>

                </div>

                <div class="flex items-center space-x-0.5">
                    <div v-if="props.showContextIndicator" class="flex items-center">
                        <UPopover
                            v-model:open="isUsagePopoverOpen"
                            mode="hover"
                            :popper="{ placement: 'top-end', strategy: 'fixed', modifiers: [{ name: 'preventOverflow', options: { boundary: 'viewport' } }] }"
                            :ui="{ width: 'w-auto', container: 'z-[90]' }"
                        >
                            <div
                                class="text-gray-400 hover:text-gray-900 rounded-md w-7 h-7 flex items-center justify-center transition-colors me-0.5"
                            >
                                <span class="sr-only">{{ usageIndicatorTooltip }}</span>
                                <Spinner v-if="isLoadingContextEstimate" class="w-4 h-4 text-gray-400" />
                                <UIcon
                                    v-else
                                    :name="contextIndicatorIcon"
                                    class="w-4 h-4"
                                />
                            </div>
                            <template #panel>
                                <div class="w-72 p-3 text-xs text-gray-700">
                                    <div class="flex items-center justify-between mb-2">
                                        <div class="font-medium text-gray-900">{{ $t('prompt.usageThisMonth') }}</div>
                                        <Spinner v-if="isRefreshingQuota" class="w-3.5 h-3.5 text-gray-400" />
                                    </div>

                                    <div class="space-y-2">
                                        <div>
                                            <div class="flex items-center justify-between gap-3">
                                                <span class="text-gray-500">{{ $t('prompt.context') }}</span>
                                                <span class="font-mono text-[11px] text-gray-900">{{ contextUsageValue }}</span>
                                            </div>
                                            <div class="mt-1 h-1 rounded-full bg-gray-100 overflow-hidden">
                                                <div
                                                    class="h-full rounded-full bg-gray-400"
                                                    :style="{ width: contextUsageBarWidth }"
                                                />
                                            </div>
                                        </div>

                                        <template v-if="quotaEnabled && usageQuota">
                                            <div>
                                                <div class="flex items-center justify-between gap-3">
                                                    <span class="text-gray-500">{{ $t('prompt.tokens') }}</span>
                                                    <span class="font-mono text-[11px] text-gray-900">{{ formatQuotaMetric(usageQuota.tokens) }}</span>
                                                </div>
                                                <div class="mt-1 h-1 rounded-full bg-gray-100 overflow-hidden">
                                                    <div
                                                        class="h-full rounded-full"
                                                        :class="quotaMetricBarClass(usageQuota.tokens)"
                                                        :style="{ width: quotaMetricBarWidth(usageQuota.tokens) }"
                                                    />
                                                </div>
                                            </div>

                                            <div class="grid grid-cols-2 gap-2">
                                                <div>
                                                    <div class="text-gray-500">{{ $t('prompt.queries') }}</div>
                                                    <div class="mt-0.5 font-mono text-[11px] text-gray-900">{{ formatQuotaMetric(usageQuota.queries) }}</div>
                                                </div>
                                                <div>
                                                    <div class="text-gray-500">{{ $t('prompt.data') }}</div>
                                                    <div class="mt-0.5 font-mono text-[11px] text-gray-900">{{ formatQuotaMetric(usageQuota.data_bytes, 'bytes') }}</div>
                                                </div>
                                            </div>

                                            <div v-if="quotaConnections.length" class="pt-2 border-t border-gray-100 space-y-1.5">
                                                <div class="text-[11px] font-medium text-gray-500">{{ $t('prompt.connections') }}</div>
                                                <div
                                                    v-for="connection in quotaConnections"
                                                    :key="connection.id"
                                                    class="space-y-0.5"
                                                >
                                                    <span class="truncate text-gray-600">{{ connection.name }}</span>
                                                    <div class="grid grid-cols-2 gap-2">
                                                        <div>
                                                            <div class="text-gray-500">{{ $t('prompt.queries') }}</div>
                                                            <div class="font-mono text-[11px] text-gray-900">{{ formatQuotaMetric(connection.queries) }}</div>
                                                        </div>
                                                        <div>
                                                            <div class="text-gray-500">{{ $t('prompt.data') }}</div>
                                                            <div class="font-mono text-[11px] text-gray-900">{{ formatQuotaMetric(connection.data_bytes, 'bytes') }}</div>
                                                        </div>
                                                    </div>
                                                </div>
                                                <div v-if="hiddenQuotaConnectionCount > 0" class="text-[11px] text-gray-400">
                                                    {{ $t('prompt.moreConnections', { count: hiddenQuotaConnectionCount }) }}
                                                </div>
                                            </div>
                                        </template>
                                    </div>
                                </div>
                            </template>
                        </UPopover>
                    </div>

                    <!-- Right-side controls clustered (so model name sits next to send, not floating) -->
                    <div class="flex items-center gap-1">
                    <!-- File attach — button hidden when unify on (folded into the ⊕
                         menu); kept mounted so ⊕→Attach can open() its teleported modal
                         and drag-drop uploads still work. -->
                    <div :class="insightsWorkUnifyEnabled ? 'hidden' : 'inline'">
                        <FileUploadComponent ref="fileUploadRef" :report_id="report_id" @update:uploadedFiles="onFilesUploaded" />
                    </div>

                    <!-- Schedule a prompt -->
                    <UTooltip v-if="!props.hideScheduleButton" :text="$t('prompt.schedulePrompt')" :popper="{ strategy: 'fixed', placement: 'top' }">
                        <button
                            class="text-gray-500 hover:text-gray-900 hover:bg-gray-50 rounded-md px-2 py-1 text-xs flex items-center"
                            @click="openScheduleModal"
                        >
                            <Icon name="heroicons-clock" class="w-4 h-4" />
                        </button>
                    </UTooltip>

                    <!-- Lead Agent affordance (HYBRID_LEAD_DEFAULT): the inline Insights|Work
                         toggle is hidden in this mode (one box), so a small non-interactive
                         chip tells the user the Lead Agent decides how to run this. -->
                    <div v-if="leadDefaultEnabled" class="flex items-center gap-1 text-[11px] font-medium text-[#C2541E] bg-[#FBEFE4] rounded-md px-1.5 py-1" title="Lead Agent designs & runs the team">
                        <Icon name="heroicons-sparkles" class="w-3.5 h-3.5" />
                        <span>Lead Agent</span>
                    </div>

                    <!-- Model selector -->
                    <UPopover :key="'model-' + (props.popoverOffset || 0)" :popper="popperLegacy">
                        <button class="text-gray-600 hover:text-gray-900 hover:bg-[#EEF0F3] rounded-md px-2 py-1 text-xs flex items-center gap-1 max-w-[180px]">
                            <span class="font-medium truncate" :title="selectedModelLabel">{{ selectedModelLabel }}</span>
                            <Icon name="heroicons-chevron-down" class="w-3.5 h-3.5 text-gray-400 flex-shrink-0" />
                        </button>
                        <template #panel="{ close }">
                            <div class="p-1.5 text-xs max-h-80 overflow-y-auto w-[300px]">
                                <!-- HYBRID_AUTO_MODEL: classifier picks the best model per question -->
                                <div
                                    v-if="autoModelEnabled"
                                    class="relative px-2.5 py-2 rounded-lg cursor-pointer flex items-start gap-2.5 transition-colors mb-1 border-b border-[#E7EAEE] pb-2.5"
                                    :class="selectedModel === 'auto' ? 'bg-[#FBEFE4]/60' : 'hover:bg-[#FBFBFC]'"
                                    @click="() => { selectModel('auto'); close(); }"
                                >
                                    <span v-if="selectedModel === 'auto'" class="absolute start-0 top-2 bottom-2 w-0.5 rounded-full bg-[#C2541E]"></span>
                                    <div class="mt-0.5">
                                        <Icon name="heroicons-bolt" class="w-4 h-4 text-[#C2541E]" />
                                    </div>
                                    <div class="flex-1 min-w-0">
                                        <div class="flex items-center gap-1.5">
                                            <span class="font-semibold text-gray-900">Auto</span>
                                            <span class="text-[9px] font-semibold uppercase tracking-wide px-1.5 py-0.5 rounded shrink-0 bg-[#FBEFE4] text-[#C2541E]">Smart</span>
                                            <Icon v-if="selectedModel === 'auto'" name="heroicons-check" class="w-3.5 h-3.5 text-[#C2541E] ms-auto shrink-0" />
                                        </div>
                                        <p class="text-gray-500 text-[11px] leading-snug mt-0.5">Picks the best model for each question — fast for lookups, strong for deep analysis.</p>
                                    </div>
                                </div>
                                <!-- HYBRID_MOA: a panel of models analyses, then an aggregator writes the answer -->
                                <div
                                    v-if="moaEnabled"
                                    class="relative px-2.5 py-2 rounded-lg cursor-pointer flex items-start gap-2.5 transition-colors mb-1 border-b border-[#E7EAEE] pb-2.5"
                                    :class="selectedModel === 'moa' ? 'bg-[#FBEFE4]/60' : 'hover:bg-[#FBFBFC]'"
                                    @click="() => { selectModel('moa'); close(); }"
                                >
                                    <span v-if="selectedModel === 'moa'" class="absolute start-0 top-2 bottom-2 w-0.5 rounded-full bg-[#C2541E]"></span>
                                    <div class="mt-0.5">
                                        <Icon name="heroicons-squares-2x2" class="w-4 h-4 text-[#C2541E]" />
                                    </div>
                                    <div class="flex-1 min-w-0">
                                        <div class="flex items-center gap-1.5">
                                            <span class="font-semibold text-gray-900">Mixture-of-Agents</span>
                                            <span class="text-[9px] font-semibold uppercase tracking-wide px-1.5 py-0.5 rounded shrink-0 bg-[#FBEFE4] text-[#C2541E]">Ensemble</span>
                                            <Icon v-if="selectedModel === 'moa'" name="heroicons-check" class="w-3.5 h-3.5 text-[#C2541E] ms-auto shrink-0" />
                                        </div>
                                        <p class="text-gray-500 text-[11px] leading-snug mt-0.5">Several models weigh in, then one writes the answer — slower, higher confidence on hard questions.</p>
                                    </div>
                                </div>
                                <div
                                    v-for="m in models"
                                    :key="m.id"
                                    class="relative px-2.5 py-2 rounded-lg cursor-pointer flex items-start gap-2.5 transition-colors"
                                    :class="selectedModel === m.id ? 'bg-[#FBEFE4]/60' : 'hover:bg-[#FBFBFC]'"
                                    @click="() => { selectModel(m.id); close(); }"
                                >
                                    <span v-if="selectedModel === m.id" class="absolute start-0 top-2 bottom-2 w-0.5 rounded-full bg-[#C2541E]"></span>
                                    <div class="mt-0.5">
                                        <LLMProviderIcon :provider="m.provider?.provider_type || 'default'" :icon="true" class="w-4 h-4" />
                                    </div>
                                    <div class="flex-1 min-w-0">
                                        <div class="flex items-center gap-1.5">
                                            <span class="font-semibold text-gray-900 truncate" :title="m.name">{{ m.name }}</span>
                                            <span
                                                class="text-[9px] font-semibold uppercase tracking-wide px-1.5 py-0.5 rounded shrink-0"
                                                :class="modelMeta(m).tier === 'pro' ? 'bg-[#FBEFE4] text-[#C2541E]' : 'bg-[#eef6f0] text-[#3f9e6a]'"
                                            >{{ modelMeta(m).tierLabel }}</span>
                                            <Icon v-if="selectedModel === m.id" name="heroicons-check" class="w-3.5 h-3.5 text-[#C2541E] ms-auto shrink-0" />
                                        </div>
                                        <p class="text-gray-500 text-[11px] leading-snug mt-0.5">{{ modelMeta(m).desc }}</p>
                                        <div class="flex flex-wrap gap-1 mt-1.5">
                                            <span
                                                v-for="(c, i) in modelMeta(m).chips"
                                                :key="i"
                                                class="text-[10px] text-[#6b7280] bg-[#EEF0F3] border border-[#E7EAEE] rounded px-1.5 py-0.5"
                                            >{{ c }}</span>
                                        </div>
                                    </div>
                                </div>
                                <div v-if="!models.length && !autoModelEnabled && !moaEnabled" class="px-2.5 py-3 text-[11px] text-gray-400">No models available — add one in Settings → Models</div>
                            </div>
                        </template>
                    </UPopover>

                    <!-- Send / Submitting / Stop -->
                    <!-- HYBRID_QUEUE_STEER: run active + typed text → Queue / Steer. -->
                    <div v-if="queueSteerActive && canSubmit" class="flex items-center gap-1 ms-1">
                        <button
                            type="button"
                            class="inline-flex items-center gap-1 h-7 px-2 rounded-full text-[11px] font-medium text-gray-600 bg-gray-100 hover:bg-gray-200 transition-colors"
                            title="Queue this to run after the current answer"
                            @click="emitQueueSteer('queue')"
                        >⏸ Queue</button>
                        <button
                            type="button"
                            class="inline-flex items-center gap-1 h-7 px-2 rounded-full text-[11px] font-medium text-white bg-[#C2541E] hover:bg-[#A8330F] transition-colors"
                            title="Steer the running answer with this now"
                            @click="emitQueueSteer('steer')"
                        >⚡ Steer</button>
                    </div>
                    <button
                        v-else-if="latestInProgressCompletion"
                        class="text-white bg-gray-500 hover:bg-gray-600 w-7 h-7 rounded-full flex items-center justify-center transition-colors ms-1"
                        :disabled="isStopping"
                        @click="$emit('stopGeneration')"
                    >
                        <Icon name="heroicons-stop-solid" class="w-3.5 h-3.5" />
                    </button>
                    <button
                        v-else-if="isSubmitting && !props.hideSubmitButton"
                        class="text-white w-7 h-7 rounded-full flex items-center justify-center ms-1 cursor-wait"
                        :class="mode === 'training' ? 'bg-sky-500' : 'bg-gray-700'"
                        disabled
                    >
                        <Spinner class="w-3.5 h-3.5" />
                    </button>
                    <UTooltip v-else-if="!props.hideSubmitButton" :text="submitTooltip" :popper="{ strategy: 'fixed', placement: 'top' }" :disabled="canSubmit">
                        <button
                            class="text-white w-7 h-7 rounded-full flex items-center justify-center transition-colors ms-1"
                            :class="canSubmit ? (mode === 'training' ? 'bg-sky-500 hover:cursor-pointer hover:bg-sky-600' : 'bg-[#C2541E] hover:cursor-pointer hover:bg-[#A8330F]') : 'bg-gray-300 cursor-not-allowed'"
                            :disabled="!canSubmit"
                            @click="submit"
                        >
                            <Icon name="heroicons-arrow-right" class="w-3.5 h-3.5 rtl-flip" />
                        </button>
                    </UTooltip>
                    </div>
                </div>
            </div>
        </div>

        <!-- Borderless footer (INSIGHTS_WORK_UNIFY): autonomy dial + the selected
             project chip. Keeps the control row clean (Claude-Cowork style). -->
        <div v-if="insightsWorkUnifyEnabled" class="mt-1.5 px-1 flex items-center gap-4 text-xs">
            <UPopover :popper="popperLegacy">
                <button type="button" class="flex items-center gap-1.5 text-gray-600 hover:text-gray-900">
                    <Icon name="heroicons-hand-raised" class="w-4 h-4" />
                    <span>{{ approvalDialLabel }}</span>
                    <Icon name="heroicons-chevron-down" class="w-3 h-3 text-gray-400" />
                </button>
                <template #panel="{ close }">
                    <div class="p-2 text-xs">
                        <div class="px-2 pt-1 pb-1.5 text-[10px] font-bold uppercase tracking-wide text-gray-400">Autonomy</div>
                        <div v-for="opt in approvalDialOptions" :key="opt.value"
                            class="px-2 py-1.5 rounded hover:bg-gray-100 cursor-pointer w-[220px]"
                            @click="() => { setApprovalMode(opt.value); close(); }"
                        >
                            <div class="flex items-center justify-between">
                                <span class="font-medium">{{ opt.label }}</span>
                                <Icon v-if="approvalMode === opt.value" name="heroicons-check" class="w-4 h-4 text-[#C2541E]" />
                            </div>
                            <div class="text-[11px] text-gray-500 mt-0.5 leading-snug">{{ opt.hint }}</div>
                        </div>
                    </div>
                </template>
            </UPopover>
            <!-- Project or folder — always-visible footer picker (optional). Files/
                 outputs/memory persist to the picked folder; 'None' = task-scoped. -->
            <UPopover :popper="popperLegacy">
                <button type="button" class="flex items-center gap-1.5 text-gray-600 hover:text-gray-900">
                    <Icon name="heroicons-folder" class="w-4 h-4" :class="wkSelectedProject ? 'text-[#C2541E]' : ''" />
                    <span class="truncate max-w-[160px]">{{ wkSelectedProject ? wkSelectedProject.name : 'Project or folder' }}</span>
                    <Icon name="heroicons-chevron-down" class="w-3 h-3 text-gray-400" />
                </button>
                <template #panel="{ close }">
                    <div class="p-1.5 text-xs w-64">
                        <div class="px-2 pt-1 pb-1 text-[10px] font-semibold uppercase tracking-wide text-gray-400">Project — optional</div>
                        <button type="button" class="w-full text-left px-2 py-1.5 rounded hover:bg-gray-100 flex items-center justify-between" :class="!wkSelectedProject ? 'text-gray-900' : 'text-gray-600'" @click="() => { clearWkProject(); close(); }">
                            <span>None — just this task</span>
                            <Icon v-if="!wkSelectedProject" name="heroicons-check" class="w-4 h-4 text-[#C2541E]" />
                        </button>
                        <div v-if="wkLoadingProjects" class="px-2 py-1.5 text-gray-400">Loading…</div>
                        <button v-for="p in wkProjects" :key="p.id" type="button"
                            class="w-full text-left px-2 py-1.5 rounded hover:bg-gray-100 flex items-center justify-between"
                            :class="wkSelectedProject?.id === p.id ? 'bg-[#FBF0E7]' : ''"
                            @click="() => { pickWkProject(p); close(); }">
                            <span class="truncate">{{ p.name }}</span>
                            <Icon v-if="wkSelectedProject?.id === p.id" name="heroicons-check" class="w-4 h-4 text-[#C2541E] shrink-0" />
                        </button>
                        <div v-if="isWorkMode" class="mt-1 pt-1 border-t border-gray-100">
                            <button type="button" class="w-full text-left px-2 py-1.5 rounded hover:bg-gray-100 flex items-center gap-2 text-gray-700" @click="() => { fileUploadRef?.pick?.(); close(); }">
                                <Icon name="heroicons-paper-clip" class="w-4 h-4 text-gray-500" /> Attach files
                            </button>
                        </div>
                        <button type="button" class="w-full text-left px-2 py-1.5 mt-1 rounded border border-gray-200 hover:bg-gray-50 text-gray-700" @click="() => { openNewWkProject(); close(); }">＋ New project</button>
                    </div>
                </template>
            </UPopover>
        </div>

        <!-- F10: composer lock note — only while the decision is forming. -->
        <div v-if="props.decisionPending" class="mt-2 flex items-center gap-1.5 px-1 text-[11px] text-[#A8330F]">
            <span class="inline-block w-2.5 h-2.5 rounded-full border-2 border-[#E8C9B5] border-t-[#C2541E] animate-spin flex-none"></span>
            <span>Forming the decision — you can ask the next question once it&rsquo;s ready.</span>
        </div>
    </template>

        <!-- Modals -->
        <InstructionsListModalComponent ref="instructionsListModalRef" />
        <ImagePreviewModal ref="imagePreviewModalRef" />
        <ScheduledPromptModal
            v-model="showScheduledPromptModal"
            :reportId="report_id || ''"
            :initialDataSources="selectedDataSources"
            :draftContent="scheduleDraftContent"
            :draftMode="scheduleDraftMode"
            :draftModel="scheduleDraftModel"
            @saved="emit('scheduledPromptSaved')"
        />
    </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount, watch, getCurrentInstance } from 'vue'
import { useRouter } from 'vue-router'
import { useAgent as useAgentComposable } from '~/composables/useAgent'

import DataSourceSelector from '@/components/prompt/DataSourceSelector.vue'
import LLMProviderIcon from '@/components/LLMProviderIcon.vue'
import FileUploadComponent from '@/components/FileUploadComponent.vue'
import MentionInput from '@/components/prompt/MentionInput.vue'
import Spinner from '@/components/Spinner.vue'
import ImagePreviewModal from '@/components/ImagePreviewModal.vue'
import InstructionsListModalComponent from '@/components/InstructionsListModalComponent.vue'
import PendingInstructionItem from '@/components/prompt/PendingInstructionItem.vue'
import { useCan } from '@/composables/usePermissions'
import { useOrgSettings } from '@/composables/useOrgSettings'
import { useExcel } from '@/composables/useExcel'

const props = defineProps({
    report_id: String,
    // HYBRID_AUTO_MODEL: the model the classifier last routed to (for the "Auto · <Model>" label).
    autoPicked: { type: Object, default: null },
    latestInProgressCompletion: Object,
    // F10: true while the backend is forming the post-answer decision. Locks the
    // composer (disable submit) + shows an inline note until the decision is ready.
    // Fail-open: defaults false, so when the feature is off the composer is unchanged.
    decisionPending: { type: Boolean, default: false },
    isStopping: Boolean,
    // Allow fine-tuning alignment if needed later
    popoverOffset: { type: Number, default: 16 },
    // Landing page prefill support
    textareaContent: { type: String, default: '' },
    showContextIndicator: { type: Boolean, default: false },
    initialSelectedDataSources: {
        type: Array,
        default: () => []
    },
    // The OPEN report's persisted data_sources binding (display-truth). Passed
    // straight through to DataSourceSelector so the composer picker on an existing
    // report reflects THAT report's bound sources, not the global sticky pick.
    reportDataSources: {
        type: Array,
        default: () => []
    },
    initialMode: {
        type: String as () => 'chat' | 'deep' | 'training' | 'cowork',
        default: 'chat'
    },
    // Query list for summary pills above input
    queryList: {
        type: Array as () => { id: string; label: string; rowCount?: number; messageId: string; stepId?: string }[],
        default: () => []
    },
    // Scheduled prompts for the pill above input
    scheduledPrompts: {
        type: Array as () => { id: string; prompt: any; cron_schedule: string; is_active: boolean }[],
        default: () => []
    },
    // Training instructions for the pill above input
    trainingInstructions: {
        type: Array as () => { instructionId: string; title: string; category: string; isEdit: boolean; lineCount: number }[],
        default: () => []
    },
    // Pending draft build (if any) to expose Approve / Discard actions in the pill
    pendingTrainingBuild: {
        type: Object as () => { id: string; status: string; total_instructions: number } | null,
        default: null
    },
    // Aggregate line diff for pendingTrainingBuild vs main build (loaded by parent)
    pendingTrainingBuildDiff: {
        type: Object as () => { added_lines: number; removed_lines: number } | null,
        default: null
    },
    // Parent-controlled flag: true while the publish API call is in flight.
    isPublishingBuild: { type: Boolean, default: false },
    // Whether the report has artifacts (for "View dashboard" pill)
    hasArtifacts: { type: Boolean, default: false },
    // Hide the schedule button (when embedded inside ScheduledPromptModal)
    hideScheduleButton: { type: Boolean, default: false },
    hideSubmitButton: { type: Boolean, default: false },
    compact: { type: Boolean, default: false },
    // Initial model to pre-select
    initialModel: { type: String, default: '' },
    // Active global studio to inherit into new reports (landing page only).
    // Mirrors initialSelectedDataSources: on the landing page (no report_id),
    // local selectedStudioId is kept in sync with this prop so createReport
    // sends studio_id. On the report page this prop is unused (report already
    // has a studio binding).
    initialSelectedStudioId: { type: String, default: '' },
    // Phase 3 (HYBRID_INSIGHTS_WORK_UNIFY): the report's persisted approval_mode,
    // for the Insights autonomy dial. Default 'skip' -> dial shows Skip until a
    // report explicitly carries something else (matches the backend default for
    // non-cowork reports; see report_service.create_report).
    initialApprovalMode: { type: String, default: 'skip' },
    // HYBRID_QUEUE_STEER: true when the flag is ON and a run is active. When true
    // and the user has typed text, the send button is replaced by Queue + Steer
    // buttons. Default false -> composer behaves exactly as today (byte-identical).
    queueSteerActive: { type: Boolean, default: false }
})

const emit = defineEmits(['submitCompletion','stopGeneration','update:modelValue','viewDashboard','scrollToMessage','editScheduledPrompt','deleteScheduledPrompt','scheduledPromptSaved','toggleScheduledPrompt','editTrainingInstruction','approveTrainingBuild','discardTrainingBuild','discardTrainingInstruction','openInstructions','update:selectedDataSources','update:mode','update:learnFromChat','binding-updated','queue','steer'])

function handleAcceptInstruction(inst: any) {
    if (!props.pendingTrainingBuild) return
    // Reuse the existing batch-approval emit with a single instruction id.
    emit('approveTrainingBuild', {
        buildId: props.pendingTrainingBuild.id,
        instructionIds: [inst.instructionId],
    })
}

function handleRejectInstruction(inst: any) {
    if (!props.pendingTrainingBuild) return
    // Tell parent to remove this instruction from the pending build (DELETE
    // /builds/{id}/contents/{instruction_id}). Parent owns the API call.
    emit('discardTrainingInstruction', {
        buildId: props.pendingTrainingBuild.id,
        instructionId: inst.instructionId,
    })
}

const isApprovingBuild = computed(() => props.isPublishingBuild)
const isDiscardingBuild = ref(false)
const selectedInstructionIds = ref<Set<string>>(new Set())

// Select all changes by default; preserve user selections across list updates.
watch(
    () => props.trainingInstructions,
    (next, prev) => {
        const prevIds = new Set((prev || []).map((i: any) => i.instructionId))
        const sel = new Set(selectedInstructionIds.value)
        for (const inst of next || []) {
            if (!prevIds.has(inst.instructionId)) sel.add(inst.instructionId)
        }
        const currentIds = new Set((next || []).map((i: any) => i.instructionId))
        for (const id of sel) {
            if (!currentIds.has(id)) sel.delete(id)
        }
        selectedInstructionIds.value = sel
    },
    { immediate: true, deep: true }
)

function toggleInstructionSelection(id: string, checked: boolean) {
    const next = new Set(selectedInstructionIds.value)
    if (checked) next.add(id)
    else next.delete(id)
    selectedInstructionIds.value = next
}

const approveButtonText = computed(() => {
    if (isApprovingBuild.value) return t('prompt.approving', 'Approving…')
    const n = selectedInstructionIds.value.size
    if (n === 0) return t('prompt.approveBuild', 'Approve & publish')
    if (n === 1) return t('prompt.approveOne', 'Publish 1 change')
    return t('prompt.approveMany', { n, default: `Publish ${n} changes` })
})

function handleApproveTrainingBuild() {
    if (!props.pendingTrainingBuild || isApprovingBuild.value) return
    if (selectedInstructionIds.value.size === 0) return
    emit('approveTrainingBuild', {
        buildId: props.pendingTrainingBuild.id,
        instructionIds: Array.from(selectedInstructionIds.value),
    })
}
async function handleDiscardTrainingBuild() {
    if (!props.pendingTrainingBuild || isDiscardingBuild.value) return
    isDiscardingBuild.value = true
    try {
        await Promise.resolve(emit('discardTrainingBuild', props.pendingTrainingBuild.id))
    } finally {
        isDiscardingBuild.value = false
        showTrainingDropdown.value = false
    }
}

const { t } = useI18n()
const text = ref('')
const placeholder = computed(() => mode.value === 'cowork' ? 'Describe a task or an outcome…' : (props.compact ? t('prompt.placeholderCompact') : t('prompt.placeholderDefault')))
// Default mode: an explicit parent initialMode (e.g. a saved report) always wins;
// otherwise a fresh composer opens in Work when Lead-default was cached ON last load
// (HYBRID_LEAD_DEFAULT), else Insights ('chat'). Synchronous cache read = no snap.
const mode = ref<'chat' | 'deep' | 'training' | 'cowork'>(props.initialMode || (readLeadDefaultCache() ? 'cowork' : 'chat'))
const selectedDataSources = ref<any[]>([...(props.initialSelectedDataSources || [])])
// Studios (hybrid Studios): when a studio is picked in the composer, carry its
// id into report creation so the chat runs inside that studio (inherits pinned
// sources + persona/instructions). Empty = no studio (plain data-source mode).
const selectedStudioId = ref<string>('')

// --- Knowledge grounding scope (bounded-context visibility) ---
const contextScope = ref({ tables_total: 0, tables_injected: 0, tables_cap: 0, metrics_total: 0, metrics_injected: 0, metrics_cap: 0 })
const trimmedTables = computed(() => Math.max(0, (contextScope.value.tables_total || 0) - (contextScope.value.tables_injected || 0)))
async function loadContextScope() {
    const ids = selectedDataSources.value.map((d: any) => d?.id).filter(Boolean)
    if (!ids.length) {
        contextScope.value = { tables_total: 0, tables_injected: 0, tables_cap: 0, metrics_total: 0, metrics_injected: 0, metrics_cap: 0 }
        return
    }
    try {
        const { data } = await useMyFetch(`/knowledge/context-scope?data_source_ids=${encodeURIComponent(ids.join(','))}`, { method: 'GET' })
        if (data.value) contextScope.value = data.value as any
    } catch { /* non-fatal */ }
}
watch(selectedDataSources, () => loadContextScope(), { immediate: true, deep: true })

// Emit whenever selected data sources change (for parent sync, e.g. agent panel).
// Defense-in-depth: only emit when the selected id-set ACTUALLY changed since the
// last emit, so a prop-driven re-render that yields the same selection is a no-op
// (no re-emit → no parent feedback loop).
let _lastEmittedDsKey = ''
function emitDsIfChanged(val: any) {
    const key = (val || []).map((d: any) => d?.id).filter(Boolean).sort().join(',')
    if (key === _lastEmittedDsKey) return
    _lastEmittedDsKey = key
    emit('update:selectedDataSources', val)
}
watch(selectedDataSources, (val) => {
    emitDsIfChanged(val)
}, { deep: true })
const isHydratingDataSources = ref(!!props.report_id && selectedDataSources.value.length === 0)
const uploadedFiles = ref<any[]>([])
const isCompactPrompt = ref(false)
const inlineMentions = ref<any[]>([])
const hasBootstrappedFromInitial = ref(selectedDataSources.value.length > 0)
const isDraggingFiles = ref(false)
const showQueryDropdown = ref(false)
const showScheduledDropdown = ref(false)
const showTrainingDropdown = ref(false)
const isSubmitting = ref(false)
const showScheduledPromptModal = ref(false)
const scheduleDraftContent = ref('')
const scheduleDraftMode = ref<'chat' | 'deep'>('chat')
const scheduleDraftModel = ref('')

const openScheduleModal = () => {
    scheduleDraftContent.value = text.value
    scheduleDraftMode.value = mode.value === 'training' ? 'chat' : mode.value
    scheduleDraftModel.value = selectedModel.value
    showScheduledPromptModal.value = true
}

const dayNames = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
function getCronLabel(cron: string): string {
    if (!cron) return ''
    const p = cron.split(' ')
    if (p.length < 5) return cron
    const [min, hour, dom, , dow] = p
    const fmtHour = (h: string) => {
        const n = parseInt(h)
        if (n === 0) return '12 AM'
        if (n < 12) return `${n} AM`
        if (n === 12) return '12 PM'
        return `${n - 12} PM`
    }
    if (min.startsWith('*/')) return `Every ${min.slice(2)} min`
    if (hour.startsWith('*/')) return `Every ${hour.slice(2)} hr`
    if (dow === '1-5') return `Weekdays at ${fmtHour(hour)}`
    if (dom !== '*' && dow === '*') return `Monthly on the ${dom}${ordSuffix(+dom)} at ${fmtHour(hour)}`
    if (dow !== '*') return `${dayNames[+dow] || dow}s at ${fmtHour(hour)}`
    if (hour !== '*') return `Daily at ${fmtHour(hour)}`
    return `Hourly`
}
function ordSuffix(n: number): string {
    if (n >= 11 && n <= 13) return 'th'
    const r = n % 10
    return r === 1 ? 'st' : r === 2 ? 'nd' : r === 3 ? 'rd' : 'th'
}
let dragCounter = 0 // Track enter/leave for nested elements

// Excel selection hint
const { isExcel, excelSelection } = useExcel()
const excelSelectionDismissed = ref(false)

const excelSelectionLabel = computed(() => {
    if (!excelSelection.value) return ''
    const addr = excelSelection.value.address.replace(/^.*!/, '') // strip sheet prefix from address
    const count = excelSelection.value.totalCellCount
    return `${addr} (${count} cell${count !== 1 ? 's' : ''})`
})

const excelSelectionTooltip = computed(() => {
    if (!excelSelection.value) return ''
    const s = excelSelection.value
    let tip = `${s.sheetName} ${s.address} — ${s.totalCellCount} cells`
    if (s.truncated) tip += ` (truncated to ${s.cellCount})`
    return tip + '\nClick to add to prompt'
})

// Re-show hint when selection changes
watch(excelSelection, () => {
    excelSelectionDismissed.value = false
})

function addExcelSelectionToPrompt() {
    if (!excelSelection.value) return
    const s = excelSelection.value
    const rows = s.selectionValues
    if (!rows || rows.length === 0) return

    // Build a compact markdown table
    const header = rows[0].map((v: any) => v == null ? '' : String(v))
    const separator = header.map(() => '---')
    const dataRows = rows.slice(1).map((row: readonly any[]) =>
        row.map((v: any) => v == null ? '' : String(v)).join(' | ')
    )
    const lines = [
        `[Excel: ${s.sheetName} ${s.address}]`,
        header.join(' | '),
        separator.join(' | '),
        ...dataRows
    ]
    if (s.truncated) lines.push(`... truncated (${s.totalCellCount} total cells)`)

    const snippet = lines.join('\n')
    text.value = text.value ? text.value + '\n\n' + snippet : snippet
    excelSelectionDismissed.value = true
}

// Watch for changes in initialSelectedDataSources (from agent selector)
// On landing page (no report_id): always sync with agent selector
// On report page: only bootstrap once, then use report's data sources
watch(() => props.initialSelectedDataSources, (newVal) => {
    if (!Array.isArray(newVal)) return

    // On landing page (no report_id), always sync with agent selector
    if (!props.report_id) {
        selectedDataSources.value = [...newVal]
        isHydratingDataSources.value = false
        return
    }

    // On report page, only bootstrap once
    if (hasBootstrappedFromInitial.value) return
    if (newVal.length === 0) return
    selectedDataSources.value = [...newVal]
    hasBootstrappedFromInitial.value = selectedDataSources.value.length > 0
    isHydratingDataSources.value = false
}, { deep: true })

// Watch for changes in initialSelectedStudioId (from the global studio selector).
// On the landing page (no report_id): always keep local selectedStudioId in sync
// so createReport sends studio_id when a studio is active.
// On the report page: do nothing — the report already owns its studio binding.
watch(() => props.initialSelectedStudioId, (newVal) => {
    if (props.report_id) return  // report page: leave untouched
    selectedStudioId.value = newVal || ''
}, { immediate: true })

type CompletionContextEstimate = {
    model_id: string
    model_name?: string
    prompt_tokens: number
    model_limit?: number
    remaining_tokens?: number
    near_limit?: boolean
    context_usage_pct?: number
}

const contextEstimate = ref<CompletionContextEstimate | null>(null)
const isLoadingContextEstimate = ref(false)
const contextEstimateError = ref<string | null>(null)
const hasRequestedContextEstimate = ref(false)
const numberFormatter = new Intl.NumberFormat()
const {
    usageQuota,
    refreshQuotaIfStale,
    markQuotaStale,
} = useUsageQuota()
const isRefreshingQuota = ref(false)
const isUsagePopoverOpen = ref(false)

function formatTokenCountShort(value: number | null | undefined): string {
    if (value === null || value === undefined) return ''
    if (value >= 1_000_000) {
        return `${(value / 1_000_000).toFixed(1).replace(/\.0$/, '')}M`
    }
    if (value >= 1_000) {
        return `${(value / 1_000).toFixed(1).replace(/\.0$/, '')}K`
    }
    return `${value}`
}

const contextEstimateShort = computed(() => {
    return formatTokenCountShort(contextEstimate.value?.prompt_tokens)
})

const contextUsagePercent = computed(() => {
    const pct = contextEstimate.value?.context_usage_pct
    if (pct === null || pct === undefined) return ''
    return `${Math.round(pct)}%`
})

const contextUsageBarWidth = computed(() => {
    const pct = contextEstimate.value?.context_usage_pct
    if (pct === null || pct === undefined) return '0%'
    return `${Math.max(0, Math.min(100, Math.round(pct)))}%`
})

const contextUsageValue = computed(() => {
    if (isLoadingContextEstimate.value) return t('prompt.estimating')
    if (contextEstimateError.value || !contextEstimate.value) return t('prompt.estimateUnavailable')
    const used = contextEstimateShort.value || numberFormatter.format(contextEstimate.value.prompt_tokens || 0)
    if (contextEstimate.value.model_limit) {
        return `${used} / ${formatTokenCountShort(contextEstimate.value.model_limit)}`
    }
    return used
})

const contextEstimateTooltip = computed(() => {
    if (!props.showContextIndicator) return ''
    if (isLoadingContextEstimate.value) return t('prompt.estimatingContext')
    if (contextEstimateError.value) return contextEstimateError.value
    if (!contextEstimate.value) return ''
    const pct = contextUsagePercent.value
    const promptShort = contextEstimateShort.value
    if (pct && promptShort) {
        return t('prompt.contextSizeTokens', { pct, tokens: promptShort })
    }
    if (pct) {
        return t('prompt.contextSizePct', { pct })
    }
    if (promptShort) return t('prompt.contextSizeShort', { tokens: promptShort })
    return t('prompt.contextSizeUnavailable')
})

const quotaEnabled = computed(() => usageQuota.value?.enabled === true)

const usageIndicatorTooltip = computed(() => {
    if (quotaEnabled.value) return t('prompt.usageThisMonth')
    return contextEstimateTooltip.value || (isLoadingContextEstimate.value ? t('prompt.estimating') : t('prompt.estimateUnavailable'))
})

const quotaConnections = computed(() => {
    return (usageQuota.value?.connections || []).slice(0, 4)
})

const hiddenQuotaConnectionCount = computed(() => {
    return Math.max((usageQuota.value?.connections || []).length - quotaConnections.value.length, 0)
})

function formatBytes(value: number): string {
    if (value < 1024) return `${value} B`
    if (value < 1024 * 1024) return `${(value / 1024).toFixed(1)} KB`
    if (value < 1024 * 1024 * 1024) return `${(value / 1024 / 1024).toFixed(1)} MB`
    return `${(value / 1024 / 1024 / 1024).toFixed(1)} GB`
}

function formatQuotaMetric(metric: any, kind: 'count' | 'bytes' = 'count'): string {
    const used = kind === 'bytes' ? formatBytes(metric?.used || 0) : numberFormatter.format(metric?.used || 0)
    if (metric?.limit === null || metric?.limit === undefined) {
        return `${used} / ${t('prompt.unlimited')}`
    }
    const limit = kind === 'bytes' ? formatBytes(metric.limit) : numberFormatter.format(metric.limit)
    return `${used} / ${limit}`
}

function quotaMetricBarWidth(metric: any): string {
    if (metric?.percent === null || metric?.percent === undefined) return '0%'
    return `${Math.max(0, Math.min(100, Math.round(metric.percent)))}%`
}

function quotaMetricBarClass(metric: any): string {
    const pct = metric?.percent
    if (pct === null || pct === undefined) return 'bg-gray-300'
    if (pct >= 100) return 'bg-red-500'
    if (pct >= 80) return 'bg-amber-500'
    return 'bg-[#C2541E]'
}

const contextIndicatorIcon = computed(() => {
    if (isLoadingContextEstimate.value) return 'i-heroicons-arrow-path'
    if (contextEstimateError.value) return 'i-heroicons-exclamation-triangle'
    return 'i-heroicons-information-circle'
})

// Popover state
const showModeMenu = ref(false)
const showModelMenu = ref(false)

// Mode computed properties
const modeLabel = computed(() => {
    switch (mode.value) {
        case 'chat': return t('prompt.chat')
        case 'deep': return t('prompt.deepAnalytics')
        case 'training': return t('prompt.training')
        case 'cowork': return 'Work'
        default: return t('prompt.chat')
    }
})

const modeIcon = computed(() => {
    switch (mode.value) {
        case 'chat': return 'heroicons-chat-bubble-left-right'
        case 'deep': return 'heroicons-light-bulb'
        case 'training': return 'heroicons-academic-cap'
        case 'cowork': return 'heroicons-hand-raised'
        default: return 'heroicons-chat-bubble-left-right'
    }
})

// Permission check for training mode - requires permission, allow_llm_see_data, and enable_training_mode enabled
const { allowLlmSeeData, isTrainingModeEnabled } = useOrgSettings()
const canUseTrainingMode = computed(() => useCan('train_mode') && isTrainingModeEnabled.value)

// Model selector state - fetch from backend
const models = ref<any[]>([])

// Capability metadata for the model picker — derived in the FE (tier/desc/chips)
// so the picker always shows useful info regardless of what the list API returns.
// Tier by model id / name only — is_small_default is unreliable here (the seed
// marks the flagship as small_default too), so don't use it for the picker tag.
const SMALL_MODEL_RE = /mini|haiku|flash|lite|small|nano|router|gpt-3|gpt-4o-mini|8b|7b|3b/i
const modelMeta = (m: any) => {
    const id = String(m?.model_id || '')
    const nm = String(m?.name || '')
    const small = SMALL_MODEL_RE.test(id) || /\b(lite|mini|fast)\b/i.test(nm)
    if (small) {
        return { tier: 'fast', tierLabel: 'Fast', desc: 'Fast & low-cost · quick lookups and simple queries', chips: ['Fast', 'Lookups'] }
    }
    const chips = ['Complex', 'SQL']
    if (m?.supports_vision !== false) chips.push('Vision')
    return { tier: 'pro', tierLabel: 'Pro', desc: 'Most capable · deep analysis, planning & SQL', chips }
}
const selectedModel = ref<string>('')
// HYBRID_AUTO_MODEL: when enabled, the picker shows an "Auto" option that sends the
// sentinel model_id "auto" → the backend classifier routes to the best model.
const autoModelEnabled = ref<boolean>(false)
async function loadAutoModelFlag() {
    try {
        const { data } = await useMyFetch<any[]>('/api/organization/hybrid-flags')
        const rows = (data.value as any[]) || []
        autoModelEnabled.value = !!rows.find(r => r?.env_name === 'HYBRID_AUTO_MODEL')?.effective
    } catch { autoModelEnabled.value = false }
}
// HYBRID_MOA: when enabled, the picker shows a "Mixture-of-Agents" option that sends
// the sentinel model_id "moa" → the backend runs the peer-consult panel then answers
// with the aggregator model.
const moaEnabled = ref<boolean>(false)
async function loadMoaFlag() {
    try {
        const { data } = await useMyFetch<any[]>('/api/organization/hybrid-flags')
        const rows = (data.value as any[]) || []
        moaEnabled.value = !!rows.find(r => r?.env_name === 'HYBRID_MOA')?.effective
    } catch { moaEnabled.value = false }
}
// HYBRID_WORKFLOWS_V2: "Use a workflow" composer chip → save/replay a reusable analysis.
const workflowsEnabled = ref<boolean>(false)
const showWorkflows = ref<boolean>(false)
async function loadWorkflowsFlag() {
    try {
        const { data } = await useMyFetch<any[]>('/api/organization/hybrid-flags')
        const rows = (data.value as any[]) || []
        workflowsEnabled.value = !!rows.find(r => r?.env_name === 'HYBRID_WORKFLOWS_V2')?.effective
    } catch { workflowsEnabled.value = false }
}
function onWorkflowRan(r: any) {
    showWorkflows.value = false
    if (r?.report_id) navigateTo('/reports/' + r.report_id)
}

// HYBRID INSIGHTS_WORK_UNIFY (frontend-gated relabel + mode-aware picker swap):
// OFF/absent -> composer renders exactly as before (Agents/data-sources picker,
// regardless of mode). ON + mode==='cowork' -> swap the picker for a Projects
// placeholder (Projects backend doesn't exist yet; non-functional stub only).
const insightsWorkUnifyEnabled = ref<boolean>(false)
const showProjectsPicker = ref(false)
// HYBRID_LEAD_DEFAULT (additive, off-by-default): when ON (and INSIGHTS_WORK_UNIFY
// is also ON, since that's what owns the inline toggle), the composer defaults to
// Work mode (the Lead-Agent-led path) instead of Insights. The Insights|Work toggle
// stays visible/switchable either way — this only changes the DEFAULT.
const leadDefaultEnabled = ref<boolean>(false)
// HYBRID_SLASH_DEPT: enables the composer `/` departments + `#` projects triggers.
const slashDeptEnabled = ref<boolean>(false)
async function loadInsightsWorkUnifyFlag() {
    try {
        const { data } = await useMyFetch<any[]>('/api/organization/hybrid-flags')
        const rows = (data.value as any[]) || []
        insightsWorkUnifyEnabled.value = !!rows.find(r => r?.env_name === 'HYBRID_INSIGHTS_WORK_UNIFY')?.effective
        leadDefaultEnabled.value = !!rows.find(r => r?.env_name === 'HYBRID_LEAD_DEFAULT')?.effective
        slashDeptEnabled.value = !!rows.find(r => r?.env_name === 'HYBRID_SLASH_DEPT')?.effective
        // The `#` projects trigger needs the project list — load it once the flag is on
        // even outside Work mode (the composer picker uses it too, fail-soft when empty).
        if (slashDeptEnabled.value && !((wkProjects.value as any[]) || []).length) { loadWkProjects() }
        // Cache the resolved default so the NEXT mount can init `mode` synchronously
        // (no post-mount chat->cowork snap = no layout jump on the landing page).
        try { localStorage.setItem('hybrid_lead_default', (insightsWorkUnifyEnabled.value && leadDefaultEnabled.value) ? '1' : '0') } catch {}
    } catch { insightsWorkUnifyEnabled.value = false; leadDefaultEnabled.value = false }
}
// Synchronous read of the cached Lead-default so the `mode` ref can initialise to
// Work without waiting for the async flag fetch. Fail-soft -> Insights ('chat').
function readLeadDefaultCache(): boolean {
    try { return localStorage.getItem('hybrid_lead_default') === '1' } catch { return false }
}

// ── Composer inline mode toggle (Insights | Work) ─────────────────────────
// Sets the run mode from a single segmented control in the composer (replaces
// the left-rail toggle). Insights -> 'chat', Work -> 'cowork'. When leaving
// Work, restore 'chat' (deep/training stay reachable via the mode popover for
// trainers). Emits update:mode + persists, same seam selectMode already uses.
const isWorkMode = computed(() => mode.value === 'cowork')
function setWorkspaceMode(work: boolean) {
    const target = work ? 'cowork' : 'chat'
    if (mode.value === target) return
    selectMode(target as any)
}

// ── Projects picker (Work mode, HYBRID_PROJECTS) ──────────────────────────
// Projects only (per design). Pick a folder to scope the Work task; persists
// report.config.project_id via PUT /reports/{id} when a report exists.
const wkProjects = ref<any[]>([])
const wkSelectedProject = ref<any>(null)
const wkLoadingProjects = ref(false)
// Active-context strip (lead-default composer): show which project / agent / data
// the task is attached to, as removable chips. Studio name resolved from the shared
// useAgent() studios list (populated by the mounted DataSourceSelector).
const { studios: wkStudios } = useAgentComposable()
const activeStudio = computed<any>(() => ((wkStudios.value as any[]) || []).find((s: any) => String(s.id) === String(selectedStudioId.value)) || null)
// Mirrors DataSourceSelector's Auto (all-data) state so the strip collapses to one chip.
const pluginAutoActive = ref(true)
const wkProjectQuery = ref('')
const wkFilteredProjects = computed<any[]>(() => {
    const q = wkProjectQuery.value.trim().toLowerCase()
    const list = (wkProjects.value as any[]) || []
    return q ? list.filter((p: any) => String(p?.name || '').toLowerCase().includes(q)) : list
})
function removeActiveDataSource(id: any) {
    selectedDataSources.value = selectedDataSources.value.filter((d: any) => String(d?.id) !== String(id))
}
function clearActiveStudio() { selectedStudioId.value = '' }
const wkNewProjectOpen = ref(false)
const wkNewProjectName = ref('')
const wkNewProjectNotes = ref('')
const wkCreatingProject = ref(false)
async function loadWkProjects() {
    wkLoadingProjects.value = true
    try {
        const res: any = await useMyFetch('/projects', { method: 'GET' })
        wkProjects.value = (res?.data?.value as any[]) || []
    } catch { wkProjects.value = [] } finally { wkLoadingProjects.value = false }
}
async function persistProjectId(pid: string | null) {
    try {
        if (!props.report_id) return
        await useMyFetch(`/reports/${props.report_id}`, { method: 'PUT', body: { project_id: pid } })
    } catch { /* fail-soft — grounding still applies at run time */ }
}
function pickWkProject(p: any) {
    wkSelectedProject.value = p
    showProjectsPicker.value = false
    persistProjectId(p?.id || null)
    // Folder pick/change resets plugins to Auto: the folder's grounding takes
    // over, so a stale explicit source pin (e.g. Power BI) must not ride along.
    try { dataSourceSelectorRef.value?.selectAuto?.() } catch { /* fail-soft */ }
}
function clearWkProject() {
    wkSelectedProject.value = null
    showProjectsPicker.value = false
    persistProjectId(null)
}
// Seed the project chip from the OPEN report (config.project_id is exposed as
// ReportSchema.project_id). Without this, a chat launched from a folder page
// showed "No project" even though the report was folder-bound. Never overrides
// a live user pick; fail-soft.
async function seedWkProjectFromReport() {
    try {
        if (!props.report_id || wkSelectedProject.value) return
        const r: any = await useMyFetch(`/reports/${props.report_id}`, { method: 'GET' })
        const pid = r?.data?.value?.project_id
        if (!pid) return
        const p: any = await useMyFetch(`/projects/${pid}`, { method: 'GET' })
        const proj = p?.data?.value
        if (proj?.id && !wkSelectedProject.value) {
            wkSelectedProject.value = { id: String(proj.id), name: proj.name || 'Project' }
        }
    } catch { /* fail-soft — chip stays "No project" */ }
}
onMounted(seedWkProjectFromReport)
watch(() => props.report_id, seedWkProjectFromReport)

function openNewWkProject() {
    wkNewProjectName.value = ''
    wkNewProjectNotes.value = ''
    wkNewProjectOpen.value = true
}
async function createWkProject() {
    if (!wkNewProjectName.value.trim()) return
    wkCreatingProject.value = true
    try {
        const res: any = await useMyFetch('/projects', {
            method: 'POST',
            body: { name: wkNewProjectName.value.trim(), notes: wkNewProjectNotes.value.trim() || null },
        })
        const proj = res?.data?.value
        if (proj?.id) {
            wkProjects.value = [proj, ...wkProjects.value]
            pickWkProject(proj)
        }
        wkNewProjectOpen.value = false
    } catch { /* fail-soft */ } finally { wkCreatingProject.value = false }
}
// HYBRID_CONTINUOUS_TRAINING: an always-on "Learn from this chat" capture pill next to
// the mode controls. Separate from the `training` mode toggle — it's a lightweight
// on/off the parent reads to show/hide the review affordance. OFF flag → pill hidden,
// UI byte-identical. Server-side capture is itself flag-gated, so this does NOT change
// what gets POSTed; it only signals intent. Default ON when the flag is on.
const continuousTrainingEnabled = ref<boolean>(false)
const learnFromChat = ref<boolean>(true)
function toggleLearnFromChat() {
    learnFromChat.value = !learnFromChat.value
    emit('update:learnFromChat', learnFromChat.value)
}
async function loadContinuousTrainingFlag() {
    try {
        const { data } = await useMyFetch<any[]>('/api/organization/hybrid-flags')
        const rows = (data.value as any[]) || []
        continuousTrainingEnabled.value = !!rows.find(r => r?.env_name === 'HYBRID_CONTINUOUS_TRAINING')?.effective
    } catch { continuousTrainingEnabled.value = false }
    // Publish the effective initial state so the parent can gate its review affordance.
    emit('update:learnFromChat', continuousTrainingEnabled.value && learnFromChat.value)
}
const selectedModelLabel = computed(() => {
    // Org default / first model name — the always-real fallback the chip shows
    // instead of the dead "Select Model" label whenever a concrete pick is missing.
    const defaultName = models.value.length
        ? (models.value.find(m => m.is_default) || models.value[0])?.name
        : ''
    if (selectedModel.value === 'auto') {
        // Auto shows what it resolves to: the routed/picked model when known,
        // else the org default model's name → "Auto · Claude Sonnet 4.6".
        const picked = (props.autoPicked as any)?.model || defaultName
        return picked ? `Auto · ${picked}` : 'Auto'
    }
    if (selectedModel.value === 'moa') return 'Mixture-of-Agents'
    const model = models.value.find(m => m.id === selectedModel.value)
    if (model?.name) return model.name
    // Stale saved model id (predates a reseed) OR unset, but real models exist →
    // never show the dead "Select Model" string; fall back to default/first.
    if (defaultName) return defaultName
    // Models genuinely not loaded yet → neutral loading state, never "Select Model".
    return 'Loading model…'
})

// Legacy popper (for current Nuxt UI stable)
// Use a small fixed skid so content hugs the left edge of the chip
// Use FIXED strategy so overflow/transform ancestors (split-screen composer)
// don't clip or hide the panel — fixed-strategy poppers escape clipping.
const popperLegacy = computed(() => ({ strategy: 'fixed' as const, placement: 'bottom-start' as const, offset: [ 0, 8 ] }))


async function loadModels() {
    try {
        const { data } = await useMyFetch('/api/llm/models?is_enabled=true')
        if (data.value && Array.isArray(data.value)) {
            models.value = data.value
            // Set the default model as selected, or fall back to first enabled model
            if (!selectedModel.value && models.value.length > 0) {
                if (props.initialModel && models.value.find(m => m.id === props.initialModel)) {
                    // A report with a saved/explicit model keeps it.
                    selectedModel.value = props.initialModel
                } else if (props.initialModel === 'auto' && autoModelEnabled.value) {
                    // Persisted sentinel "auto" (not in the model list) → keep Auto.
                    selectedModel.value = 'auto'
                } else if (props.initialModel === 'moa' && moaEnabled.value) {
                    // Persisted sentinel "moa" → keep Mixture-of-Agents.
                    selectedModel.value = 'moa'
                } else if (autoModelEnabled.value) {
                    // Nothing persisted + HYBRID_AUTO_MODEL on → default to Auto · SMART.
                    selectedModel.value = 'auto'
                } else {
                // First try to find the model marked as default
                const defaultModel = models.value.find(m => m.is_default)
                if (defaultModel) {
                    selectedModel.value = defaultModel.id
                } else {
                    // Fall back to first enabled model if no default is set
                    selectedModel.value = models.value[0].id
                }
                }
            }
            // Self-heal a stale/missing saved model: if a concrete id is set but
            // no longer exists in the reseeded list (and isn't a sentinel), re-point
            // it to the default (or first) model so paused/old reports recover.
            const cur = selectedModel.value
            if (cur && cur !== 'auto' && cur !== 'moa' && models.value.length
                && !models.value.find(m => m.id === cur)) {
                const heal = models.value.find(m => m.is_default) || models.value[0]
                if (heal) selectedModel.value = heal.id
            }
        }
    } catch (error) {
        console.error('Failed to load models:', error)
        // Fallback to hardcoded models
        models.value = [
            { id: 'default', name: 'Default Model', provider: { name: 'System' } }
        ]
        selectedModel.value = 'default'
    }
}

async function hydrateReportDataSources(reportId?: string, { showSpinner = true } = {}) {
    if (!reportId) {
        selectedDataSources.value = []
        if (showSpinner) isHydratingDataSources.value = false
        return
    }

    if (showSpinner) {
        isHydratingDataSources.value = true
    }
    try {
        const res = await useMyFetch(`/reports/${reportId}`, { method: 'GET' })
        const report = (res as any)?.data?.value as any
        if (report && Array.isArray(report.data_sources)) {
            selectedDataSources.value = report.data_sources
        } else {
            selectedDataSources.value = []
        }
        hasBootstrappedFromInitial.value = selectedDataSources.value.length > 0
    } catch (e) {
        console.error('Failed to hydrate data sources for report:', e)
    } finally {
        if (showSpinner) {
            isHydratingDataSources.value = false
        }
    }
}

async function refreshContextEstimate(force = false) {
    if (!props.showContextIndicator || !props.report_id) return
    if (!force && hasRequestedContextEstimate.value) return
    hasRequestedContextEstimate.value = true
    isLoadingContextEstimate.value = true
    contextEstimateError.value = null
    try {
        const response = await useMyFetch(`/reports/${props.report_id}/completions/estimate`, {
            method: 'POST',
            body: JSON.stringify({
                prompt: {
                    content: ' ',
                    mentions: [],
                    mode: mode.value,
                    model_id: selectedModel.value || undefined
                },
                stream: false
            })
        })
        const errorValue = (response as any)?.error?.value
        if (errorValue) {
            throw errorValue
        }
        const estimate = (response as any)?.data?.value as CompletionContextEstimate | null
        contextEstimate.value = estimate
    } catch (err) {
        console.error('Failed to fetch context estimate:', err)
        contextEstimateError.value = t('prompt.estimateUnavailable')
    } finally {
        isLoadingContextEstimate.value = false
    }
}

function selectModel(modelId: string) {
    selectedModel.value = modelId
}

async function persistMode() {
    // Only persist for reports, not landing page
    if (!props.report_id) return
    try {
        await useMyFetch(`/reports/${props.report_id}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ mode: mode.value })
        })
    } catch (e) {
        console.error('Failed to persist mode:', e)
    }
}

// Phase 3 (HYBRID_INSIGHTS_WORK_UNIFY): Insights autonomy dial. Same 3 values/
// labels/hints as the cowork run-page dial (frontend/pages/cowork/[id]/index.vue)
// — reused, not reinvented. Persists via the SAME PUT /reports/{id} {approval_mode}
// path Work already uses. Default 'skip' so an untouched Insights report never
// gates (backend also treats an unmarked report as skip regardless of this value).
const approvalMode = ref<'manual' | 'auto' | 'skip'>((props.initialApprovalMode as any) || 'skip')
const approvalDialOptions = [
    { value: 'manual' as const, label: 'Manual', hint: 'Manual — approve every action before it runs.' },
    { value: 'auto' as const, label: 'Auto', hint: 'Auto — runs safe steps, pauses only for outward or unsafe actions.' },
    { value: 'skip' as const, label: 'Skip', hint: 'Skip — no checks. Fastest, least safe.' },
]
const approvalDialLabel = computed(() => approvalDialOptions.find(o => o.value === approvalMode.value)?.label || 'Skip')
async function setApprovalMode(v: 'manual' | 'auto' | 'skip') {
    approvalMode.value = v
    if (!props.report_id) return
    try {
        await useMyFetch(`/reports/${props.report_id}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ approval_mode: v })
        })
    } catch (e) {
        console.error('Failed to persist approval_mode:', e)
    }
}
watch(() => props.initialApprovalMode, (v) => {
    if (v === 'manual' || v === 'auto' || v === 'skip') approvalMode.value = v
})

function selectMode(m: 'chat' | 'deep' | 'training' | 'cowork') {
    mode.value = m
    emit('update:mode', m)
    persistMode()
}

// Functions to select and close popovers
function selectModeAndClose(m: 'chat' | 'deep' | 'training' | 'cowork') {
    selectMode(m)
    showModeMenu.value = false
}

function selectModelAndClose(modelId: string) {
    selectModel(modelId)
    showModelMenu.value = false
}

function handleMentionsUpdate(mentions: any[]) {
    inlineMentions.value = mentions
}

// HYBRID_SLASH_DEPT: department pills (`/`) and the single project pill (`#`) emitted
// by MentionInput. Depts feed the completion body; the project reuses the existing
// "Choose project" association path (persistProjectId) so nothing new is introduced.
const inlineDepts = ref<string[]>([])
function onInlineDepts(depts: string[]) {
    inlineDepts.value = Array.isArray(depts) ? depts : []
}
function onInlineProject(proj: { id: string; name: string } | null) {
    const newId = proj?.id ? String(proj.id) : null
    const curId = wkSelectedProject.value?.id ? String(wkSelectedProject.value.id) : null
    if (newId === curId) return  // dedupe re-emits fired on every keystroke
    if (proj?.id) { wkSelectedProject.value = { id: String(proj.id), name: proj.name }; persistProjectId(String(proj.id)) }
    else { wkSelectedProject.value = null; persistProjectId(null) }
}

// Remove pill labels from the user-visible prompt text before sending (the dept name
// is carried in `depts`, the project via association). Whole-word, case-sensitive,
// fail-soft — a miss just leaves the label in the question (harmless).
function stripPillsFromText(raw: string, depts: string[], projectName?: string | null): string {
    let out = raw || ''
    if (projectName) out = out.split('#' + projectName).join(' ')
    for (const d of (depts || [])) {
        const esc = d.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
        out = out.replace(new RegExp('(?:^|\\s)' + esc + '(?=\\s|$)', 'g'), ' ')
    }
    return out.replace(/\s+/g, ' ').trim()
}

function onInput() {
    emit('update:modelValue', text.value)
}

// Only count successfully uploaded files for submit eligibility
const successfullyUploadedFiles = computed(() => {
    return uploadedFiles.value.filter(f => f.status === 'uploaded')
})

const hasFilesUploading = computed(() => {
    return uploadedFiles.value.some(f => f.status === 'processing')
})

const hasDataSourceOrFile = computed(() => {
    // A selected studio is grounding too: its pinned data sources are merged in at
    // report-create time, so the send button must enable on studio selection alone.
    return selectedDataSources.value.length > 0
        || successfullyUploadedFiles.value.length > 0
        || !!selectedStudioId.value
})

// Sync-gate: a specific data source that has no synced data (ready===false /
// table_count===0) must not be queried — the agent would silently fall back to
// another source. Allowed (true) when: a studio is selected, nothing specific is
// picked (Auto), or at least one picked source is ready. False only when every
// picked data source is unready.
function isSourceReady(ds: any): boolean {
    const hasReady = typeof ds?.ready === 'boolean'
    const hasCount = ds?.table_count !== undefined && ds?.table_count !== null
    // Readiness fields not present yet (backend contract undeployed) → fail-open.
    if (!hasReady && !hasCount) return true
    return ds?.ready === true || Number(ds?.table_count ?? 0) > 0
}
const selectedSourceReady = computed(() => {
    if (selectedStudioId.value) return true
    const list = selectedDataSources.value || []
    if (list.length === 0) return true  // Auto / nothing specific → unchanged behaviour
    return list.some(isSourceReady)
})
// The first unready source in the current pick — names the refuse banner.
const unreadySource = computed<any | null>(() =>
    (selectedDataSources.value || []).find(ds => !isSourceReady(ds)) || null
)

const canSubmit = computed(() => {
    return text.value.trim().length > 0
        && !props.latestInProgressCompletion
        && !props.decisionPending  // F10: lock while the decision is forming
        && !isHydratingDataSources.value
        && !hasFilesUploading.value  // Don't allow submit while files are uploading
        && !!selectedModel.value
        && hasDataSourceOrFile.value
        && selectedSourceReady.value  // sync-gate: block unready specific source
})

// Re-open the composer data-source picker (the "Switch source" banner action).
const dataSourceSelectorRef = ref<any | null>(null)
function reopenSourcePicker() {
    const el = dataSourceSelectorRef.value?.$el as HTMLElement | undefined
    el?.querySelector('button')?.click()
}
// "Sync" banner action → send the user to the source's sign-in / sync surface.
// The Data Agents hub (/agents/{id}) owns each source's connect/sync flow.
function syncUnreadySource() {
    const ds = unreadySource.value
    navigateTo(ds?.id ? `/agents/${ds.id}` : '/agents')
}

const submitTooltip = computed(() => {
    if (!selectedModel.value && !hasDataSourceOrFile.value) {
        return t('prompt.connectLLMAndData')
    }
    if (!selectedModel.value) {
        return t('prompt.connectLLM')
    }
    if (!hasDataSourceOrFile.value) {
        return t('prompt.connectDataOrFile')
    }
    if (hasFilesUploading.value) {
        return t('prompt.waitingForFiles')
    }
    if (!text.value.trim()) {
        return t('prompt.enterMessage')
    }
    return ''
})

// --- Phase S4.2: slash-command skill invocation -------------------------------
// Mirror of the backend parse_slash_command: `/skill-name args...`. Returns
// { name, args } or null. Bare '/' or '/ foo' (space right after slash) -> null.
function parseSlash(raw: string): { name: string, args: string } | null {
    if (!raw) return null
    const m = /^\s*\/([A-Za-z0-9_-]+)(?:\s+([\s\S]*))?$/.exec(raw)
    if (!m) return null
    return { name: m[1], args: (m[2] || '').trim() }
}

// Resolve a slash command to the skill's substituted prompt via the backend
// invoke endpoint. Returns the prompt string, or null on any miss/error so the
// caller falls through and sends the raw text unchanged (a mistyped slash just
// becomes a normal message — never blocks the send).
async function resolveSkillInvocation(name: string, args: string): Promise<string | null> {
    try {
        const listRes = await useMyFetch('/skills', { method: 'GET' })
        const skills = (listRes as any)?.data?.value as Array<any> | null
        if (!Array.isArray(skills) || skills.length === 0) return null
        const wanted = name.toLowerCase()
        const skill = skills.find((s: any) => String(s?.name || '').toLowerCase() === wanted)
        if (!skill?.id) return null
        const invRes = await useMyFetch(`/skills/${skill.id}/invoke`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ arguments: args })
        })
        if ((invRes as any)?.error?.value) return null
        const data = (invRes as any)?.data?.value as any
        const prompt = data?.prompt
        return typeof prompt === 'string' ? prompt : null
    } catch (e) {
        console.error('Skill invocation failed:', e)
        return null
    }
}

async function submit() {
    if (!canSubmit.value || isSubmitting.value) return
    // Sync-gate: never send when the picked source has no synced data (the banner
    // above is showing). canSubmit already covers this; guard again for safety.
    if (!selectedSourceReady.value) return
    isSubmitting.value = true

    // Slash-command skill invocation: `/skill-name args` -> replace the composer
    // text with the skill's substituted prompt, then send normally. Misses fall
    // through and send the original text unchanged.
    const slash = parseSlash(text.value || '')
    if (slash) {
        const resolved = await resolveSkillInvocation(slash.name, slash.args)
        if (resolved != null) {
            text.value = resolved
        }
    }

    // Excel selection is delivered via prompt.platform_context on the parent
    // submit path (see onSubmitCompletion). It is intentionally NOT prepended
    // to the user-visible text here.

    // Organize inline mentions by type
    const mentionsByType = {
        data_sources: inlineMentions.value.filter(m => m.type === 'data_source'),
        tables: inlineMentions.value.filter(m => m.type === 'datasource_table'),
        files: inlineMentions.value.filter(m => m.type === 'file'),
        entities: inlineMentions.value.filter(m => m.type === 'entity')
    }
    // Get image files that have been successfully uploaded (for immediate display in chat)
    const imageFiles = successfullyUploadedFiles.value
        .filter(f => isImageFile(f))
        .map(f => ({ id: f.id, filename: f.filename, content_type: f.content_type }))

    // HYBRID_SLASH_DEPT: carry the department pills as `depts` and strip pill labels
    // from the visible text. OFF -> unchanged (depts empty, text verbatim).
    const _depts = slashDeptEnabled.value ? inlineDepts.value.slice() : []
    const _sendText = slashDeptEnabled.value
        ? stripPillsFromText(text.value, _depts, wkSelectedProject.value?.name)
        : text.value

    const payload = {
        text: _sendText,
        mentions: [
            { name: 'DATA SOURCES', items: mentionsByType.data_sources },
            { name: 'TABLES', items: mentionsByType.tables },
            { name: 'FILES', items: mentionsByType.files },
            { name: 'ENTITIES', items: mentionsByType.entities }
        ],
        depts: _depts,                    // HYBRID_SLASH_DEPT explicit department routing
        mode: mode.value,                 // 'chat' | 'deep'
        model_id: selectedModel.value,    // backend model id from selector
        files: imageFiles                 // image files for immediate display in chat
    }
    if (props.report_id) {
        // In-report behavior: emit to parent stream
        emit('submitCompletion', payload)
        text.value = ''
        // Clear images from prompt area - they're now part of the message
        // Backend will delete them after completion
        fileUploadRef.value?.clearImages?.()
    } else {
        // Landing page behavior: create a new report
        createReport()
    }
}

// HYBRID_QUEUE_STEER: while a run is active, park the typed prompt (Queue) or
// inject it into the running completion (Steer). Both emit the trimmed text to
// the parent (which POSTs) and clear the composer, mirroring submit()'s clear.
function emitQueueSteer(kind: 'queue' | 'steer') {
    const t = text.value.trim()
    if (!t) return
    emit(kind, { text: t })
    text.value = ''
    fileUploadRef.value?.clearImages?.()
}

function onFilesUploaded(files: any[]) {
    uploadedFiles.value = files || []
}

// Helper to check if a file is an image
function isImageFile(file: any): boolean {
    const contentType = file.content_type || file.type || ''
    return contentType.startsWith('image/')
}

// Remove a file from the inline display
function removeInlineFile(file: any) {
    fileUploadRef.value?.removeFile?.(file)
}

// Attachment-card helpers: ext label + icon-tile color by file type
function fileExtLabel(file: any): string {
    const n = String(file?.filename || '')
    const i = n.lastIndexOf('.')
    return i > 0 ? n.slice(i + 1).toUpperCase() : 'FILE'
}
function fileTileClass(file: any): string {
    if (file?.status === 'error') return 'bg-red-500'
    const ext = fileExtLabel(file)
    if (['XLSX', 'XLS', 'CSV'].includes(ext)) return 'bg-[#1F9D57]'
    if (ext === 'PDF') return 'bg-[#E4574C]'
    if (['DOCX', 'DOC'].includes(ext)) return 'bg-[#3B7AF0]'
    if (['PPTX', 'PPT'].includes(ext)) return 'bg-[#D9730D]'
    return 'bg-gray-500'
}

// Get local blob URL for image preview while uploading
const localImageUrls = new Map<string, string>()
function getLocalImageUrl(file: any): string {
    if (!file.file) return ''
    const key = file.id || file.filename
    if (localImageUrls.has(key)) {
        return localImageUrls.get(key)!
    }
    const url = URL.createObjectURL(file.file)
    localImageUrls.set(key, url)
    return url
}

// Drag & drop handlers for file upload
function handleDragEnter(e: DragEvent) {
    e.preventDefault()
    dragCounter++
    if (e.dataTransfer?.types.includes('Files')) {
        isDraggingFiles.value = true
    }
}

function handleDragLeave(e: DragEvent) {
    e.preventDefault()
    dragCounter--
    if (dragCounter === 0) {
        isDraggingFiles.value = false
    }
}

function handleDragOver(e: DragEvent) {
    e.preventDefault()
}

function handleDrop(e: DragEvent) {
    e.preventDefault()
    dragCounter = 0
    isDraggingFiles.value = false

    const files = e.dataTransfer?.files
    if (files && files.length > 0) {
        fileUploadRef.value?.uploadFiles?.(files)
    }
}

// Paste handler for images (Cmd+V / Ctrl+V)
function handlePaste(e: ClipboardEvent) {
    const items = e.clipboardData?.items
    if (!items) return

    const imageFiles: File[] = []
    for (const item of items) {
        if (item.type.startsWith('image/')) {
            const file = item.getAsFile()
            if (file) imageFiles.push(file)
        }
    }

    if (imageFiles.length > 0) {
        e.preventDefault()  // Don't paste as text
        fileUploadRef.value?.uploadFiles?.(imageFiles)
    }
    // If no images, let normal text paste happen
}

const fileUploadRef = ref<any | null>(null)
const instructionsListModalRef = ref<any | null>(null)
const imagePreviewModalRef = ref<InstanceType<typeof ImagePreviewModal> | null>(null)

const attrs = useAttrs()

const instance = getCurrentInstance()

function openInstructions() {
    if (instance?.vnode.props?.onOpenInstructions) {
        emit('openInstructions')
    } else {
        const dataSourceIds = selectedDataSources.value.map((ds: any) => ds.id)
        instructionsListModalRef.value?.openModal?.(dataSourceIds)
    }
}

function openImagePreview(file: any) {
    if (file.id) {
        imagePreviewModalRef.value?.open(file)
    }
}

function handleEscKey(e: KeyboardEvent) {
    if (e.key !== 'Escape') return
    if (props.latestInProgressCompletion && !props.isStopping) {
        e.preventDefault()
        emit('stopGeneration')
    }
}

// Handle prompt prefill event from other components (e.g., ArtifactFrame)
function handlePromptPrefill(event: Event) {
    const detail = (event as CustomEvent).detail
    if (detail?.text) {
        text.value = detail.text
        // Auto-submit if requested (after a brief delay to ensure text is set)
        if (detail.autoSubmit) {
            setTimeout(() => {
                if (canSubmit.value) {
                    submit()
                }
            }, 50)
        }
    }
}

onMounted(async () => {
    // Listen for prompt prefill events
    window.addEventListener('prompt:prefill', handlePromptPrefill)
    window.addEventListener('keydown', handleEscKey)

    // Resolve the Auto-model flag FIRST so loadModels() can default to "Auto"
    // when no explicit model is persisted (fail-soft: flag load never throws).
    await loadAutoModelFlag()
    await loadMoaFlag()
    await loadWorkflowsFlag()
    await loadContinuousTrainingFlag()
    await loadInsightsWorkUnifyFlag()
    if (insightsWorkUnifyEnabled.value) { loadWkProjects() }
    // HYBRID_LEAD_DEFAULT: default a fresh composer (no explicit initialMode from
    // the parent, i.e. the user hasn't already picked) to Work mode. Done at the
    // ref initializer (see `mode` init) — NOT here — so the composer never renders
    // an intermediate Insights frame and snaps to Work (that caused a visible
    // layout jump on the landing page). Flag OFF -> ref stays 'chat', byte-identical.
    await loadModels()
    await refreshContextEstimate(false)
    if (props.report_id) {
        const shouldShowSpinner = selectedDataSources.value.length === 0
        await hydrateReportDataSources(props.report_id, { showSpinner: shouldShowSpinner })
        if (!shouldShowSpinner) {
            isHydratingDataSources.value = false
        }
    } else {
        isHydratingDataSources.value = false
    }
    // Compact mode: if container is narrow, hide labels
    const root = document.querySelector('.flex-shrink-0') as HTMLElement
    const ro = new ResizeObserver(() => {
        const w = root?.clientWidth || 0
        isCompactPrompt.value = w > 0 && w < 420
    })
    if (root) ro.observe(root)
})

onBeforeUnmount(() => {
    window.removeEventListener('prompt:prefill', handlePromptPrefill)
    window.removeEventListener('keydown', handleEscKey)
})

watch(() => props.report_id, async (newId, oldId) => {
    if (newId !== oldId) {
        selectedDataSources.value = [...(props.initialSelectedDataSources || [])]
        hasBootstrappedFromInitial.value = selectedDataSources.value.length > 0
        const shouldShowSpinner = selectedDataSources.value.length === 0
        await hydrateReportDataSources(newId, { showSpinner: shouldShowSpinner })
        if (!shouldShowSpinner) {
            isHydratingDataSources.value = false
        }
        if (props.showContextIndicator && newId) {
            hasRequestedContextEstimate.value = false
            await refreshContextEstimate(false)
        }
    }
})

watch(() => props.showContextIndicator, async (newVal, oldVal) => {
    if (!newVal) {
        hasRequestedContextEstimate.value = false
        return
    }
    await refreshContextEstimate(false)
})

watch(() => props.latestInProgressCompletion, (newVal, oldVal) => {
    if (newVal) {
        isSubmitting.value = false
    }
    if (oldVal && !newVal) {
        markQuotaStale()
    }
})

watch(isUsagePopoverOpen, async (isOpen) => {
    if (!isOpen || !quotaEnabled.value) return
    isRefreshingQuota.value = true
    try {
        await refreshQuotaIfStale({ maxAgeMs: 60_000 })
    } finally {
        isRefreshingQuota.value = false
    }
})

watch(selectedModel, async (newModel, oldModel) => {
    if (!props.showContextIndicator) return
    hasRequestedContextEstimate.value = false
    await refreshContextEstimate(true)
})

defineExpose({
    refreshContextEstimate: () => refreshContextEstimate(true),
    // Refresh files list after completion (when backend deletes images)
    refreshFiles: () => fileUploadRef.value?.refresh?.(),
    // Expose current state for external save (e.g. ScheduledPromptModal)
    getText: () => text.value,
    getMode: () => mode.value,
    getModel: () => selectedModel.value,
    getMentions: () => inlineMentions.value,
})

// Keep local text in sync with parent-provided content (landing page)
watch(() => props.textareaContent, (newVal) => {
    if (typeof newVal === 'string' && newVal !== text.value) {
        text.value = newVal
    }
}, { immediate: true })

// Keep mode in sync with initialMode prop (from report data)
watch(() => props.initialMode, (newVal) => {
    if (newVal && newVal !== mode.value) {
        mode.value = newVal
    }
}, { immediate: true })

const router = useRouter()

// In-flight guard: a create action must fire exactly ONE POST /reports. A second
// concurrent createReport() (re-triggered submit, double event) short-circuits.
const isCreatingReport = ref(false)

async function createReport() {
    if (isCreatingReport.value) return
    try {
        if (!text.value.trim()) {
            isSubmitting.value = false
            return
        }
        // Sync-gate: refuse to create a report on an unready specific source.
        if (!selectedSourceReady.value) {
            isSubmitting.value = false
            return
        }
        isCreatingReport.value = true
        // Bind the new report to the CURRENT composer selection with exactly ONE
        // binding field: a picked Studio wins (studio_id), otherwise the selected
        // Data Agent(s) (data_sources). Sending BOTH made the backend create one
        // report per binding-field (a studio-bound AND a data-agent-bound duplicate,
        // identical created_at). Never send both.
        const studioId = selectedStudioId.value || null
        const createBody: any = {
            title: 'untitled report',
            files: successfullyUploadedFiles.value?.map((file: any) => file.id) || [],
            new_message: text.value,
        }
        if (studioId) {
            createBody.studio_id = studioId
        } else {
            createBody.data_sources = selectedDataSources.value?.map((ds: any) => ds.id) || []
        }
        // Work-mode project folder (optional) — scopes files/outputs/memory to it.
        if (wkSelectedProject.value?.id) {
            createBody.project_id = wkSelectedProject.value.id
        }
        const response = await useMyFetch('/reports', {
            method: 'POST',
            body: JSON.stringify(createBody)
        })
        if ((response as any)?.error?.value) {
            throw new Error('Report creation failed')
        }
        const data = (response as any)?.data?.value as any
        if (data?.id) {
            // Build mentions from inlineMentions only (no automatic data sources)
            const mentionsByType = {
                data_sources: inlineMentions.value.filter((m: any) => m.type === 'data_source'),
                tables: inlineMentions.value.filter((m: any) => m.type === 'datasource_table'),
                files: inlineMentions.value.filter((m: any) => m.type === 'file'),
                entities: inlineMentions.value.filter((m: any) => m.type === 'entity')
            }
            const mentions = [
                { name: 'DATA SOURCES', items: mentionsByType.data_sources },
                { name: 'TABLES', items: mentionsByType.tables },
                { name: 'FILES', items: mentionsByType.files },
                { name: 'ENTITIES', items: mentionsByType.entities }
            ]

            router.push({ 
                path: `/reports/${data.id}`, 
                query: { 
                    new_message: text.value,
                    mode: mode.value,
                    model_id: selectedModel.value || '',
                    mentions: encodeURIComponent(JSON.stringify(mentions))
                }
            })
        }
        text.value = ''
    } catch (error) {
        console.error('Failed to create report:', error)
        isSubmitting.value = false
    } finally {
        // Release the in-flight guard so a later create action can proceed (on the
        // success path the page navigates away and unmounts regardless).
        isCreatingReport.value = false
    }
}
</script>

<style scoped>
.placeholder-gray-400::placeholder { color: #9ca3af; }
</style>
