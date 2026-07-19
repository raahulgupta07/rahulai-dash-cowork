<template>

	<!-- Loading until report and completions are fetched -->
	<div v-if="(!report || !completionsLoaded) && !reportNotFound" class="h-full w-full flex items-center justify-center text-gray-500">
		<Spinner class="w-5 h-5 me-2" />
		<span class="text-sm">{{ $t('reportView.loadingReport') }}</span>
	</div>

	<!-- Report not found / no access -->
	<div v-else-if="reportNotFound" class="h-full w-full flex flex-col items-center justify-center text-gray-400">
		<span class="text-5xl font-light">404</span>
		<span class="mt-2 text-sm">{{ $t('reportView.reportNotFound') }}</span>
		<NuxtLink to="/reports" class="mt-4 text-sm text-[#C2541E] hover:text-[#A8330F] hover:underline">{{ $t('reportView.backToReports') }}</NuxtLink>
	</div>

	<SplitScreenLayout v-else
		ref="splitRef"
		:isSplitScreen="isSplitScreen && !isMobile"
		:leftPanelWidth="leftPanelWidth"
		:isResizing="isResizing"
		:dashboardFirst="dashboardFirst && !isMobile"
		:dockWidth="dockWidth"
		@startResize="startResize"
		@update:dockWidth="setDockWidth"
	>
		<template #left>
	<div class="chat-pane flex flex-col h-full overflow-y-hidden bg-[#FBFBFC] relative"
		:class="{ 'dash-dock': dashboardFirst && !isMobile }"
		:style="(dashboardFirst && !isMobile) ? { minWidth: 0, overflowX: 'hidden' } : undefined">
		<!-- Dashboard-first: collapsed chat dock = thin rail (just an expand chevron). -->
		<div
			v-if="dashboardFirst && !isMobile && dockCollapsed"
			class="absolute inset-0 z-40 bg-[#FBFBFC] border-s border-[#E7EAEE] flex flex-col items-center pt-3"
		>
			<button
				@click="toggleDockCollapsed"
				aria-label="Expand chat dock"
				title="Expand chat"
				class="flex items-center justify-center w-8 h-8 rounded-lg text-[#6b6b6b] hover:bg-[#EEF0F3] transition-colors cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-[#C2541E]"
			>
				<Icon name="heroicons:chat-bubble-left-right" class="w-5 h-5 text-[#C2541E]" />
			</button>
		</div>
		<!-- Dashboard-first: dock header (collapse chevron + "Switch to chat-first"). -->
		<div
			v-if="dashboardFirst && !isMobile && !dockCollapsed"
			class="shrink-0 flex items-center justify-between gap-2 px-3 py-2 border-b border-[#E7EAEE] bg-[#FBFBFC]"
		>
			<button
				@click="exitDashboardFirst"
				class="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-lg border border-[#E7EAEE] text-[#1c1e22] bg-white hover:bg-[#EEF0F3] transition-colors cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-[#C2541E]"
			>
				<Icon name="heroicons:chat-bubble-left-right" class="w-4 h-4" />
				Switch to chat-first
			</button>
			<button
				@click="toggleDockCollapsed"
				aria-label="Collapse chat dock"
				title="Collapse chat"
				class="flex-none flex items-center justify-center w-7 h-7 rounded-lg text-[#9aa0aa] hover:text-[#1c1e22] hover:bg-[#EEF0F3] transition-colors cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-[#C2541E]"
			>
				<Icon name="heroicons:chevron-double-right" class="w-4 h-4" />
			</button>
		</div>
		<!-- Slide-workspace dock header: replaces the conversation title + Share with a
		     clean "Edit & analyze slides" label so the dock reads as a slide assistant,
		     not the raw historical thread. Same chat/composer below is untouched. -->
		<header
			v-if="report && slidesFocus && !isMobile"
			class="sticky top-0 bg-white z-10 flex flex-row pt-1 h-[40px] pb-1 pe-2 ps-2 items-center border-gray-200"
		>
			<svg width="18" height="18" viewBox="0 0 48 48" class="flex-none me-2"><circle cx="27" cy="21" r="15" fill="url(#ppO)"/><rect x="6" y="17" width="22" height="22" rx="5" fill="url(#ppP)"/><path d="M12 22h6.5a4 4 0 0 1 0 8H15v4h-3V22zm3 3v2.5h3.2a1.25 1.25 0 0 0 0-2.5H15z" fill="#fff"/></svg>
			<h1 class="text-sm font-semibold text-[#1c1e22] truncate">Edit &amp; analyze slides</h1>
			<button
				@click="exitDashboardFirst"
				title="Switch to chat-first layout"
				class="ms-auto flex-none inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium rounded-lg border border-[#E7EAEE] text-[#1c1e22] bg-white hover:bg-[#EEF0F3] transition-colors cursor-pointer focus:outline-none focus-visible:ring-1 focus-visible:ring-[#C2541E]"
			>
				<Icon name="heroicons:chat-bubble-left-right" class="w-3.5 h-3.5" />
				Chat-first
			</button>
		</header>
		<ReportHeader
			v-else
			:report="report"
			:isSplitScreen="isSplitScreen"
			:isStreaming="isStreaming"
			:isMobile="isMobile"
			:mobileView="mobileView"
			@toggleSplitScreen="toggleSplitScreen"
			@stop="abortStream"
			@update:mobileView="(v: any) => mobileView = v"
		/>

		<!-- Grounding strip (bounded-context visibility): what Knowledge grounds
		     this report's answers. Only shows when the data sources have approved
		     semantic tables. -->
		<div
			v-if="false"
			class="shrink-0 px-4 py-1.5 border-b border-gray-100 flex items-center justify-center"
		>
			<div class="flex items-center gap-2 text-[11px] text-gray-400">
				<UIcon name="i-heroicons-circle-stack" class="w-3 h-3" />
				<span>Grounded on
					<template v-if="groundingScope.tables_injected === groundingScope.tables_total"><span class="text-gray-600 font-medium">all {{ groundingScope.tables_total }}</span> tables</template>
					<template v-else><span class="text-gray-600 font-medium">{{ groundingScope.tables_injected }}</span> of {{ groundingScope.tables_total }} tables</template>
				</span>
				<template v-if="groundingScope.metrics_total">
					<span class="text-gray-300">·</span>
					<span>
						<template v-if="groundingScope.metrics_injected === groundingScope.metrics_total"><span class="text-gray-600 font-medium">all {{ groundingScope.metrics_total }}</span> metrics</template>
						<template v-else><span class="text-gray-600 font-medium">{{ groundingScope.metrics_injected }}</span> of {{ groundingScope.metrics_total }} metrics</template>
					</span>
				</template>
			</div>
		</div>

		<!-- Mobile right panel content (full screen) -->
		<div v-if="isMobile && mobileView !== 'chat'" class="flex-1 min-h-0 overflow-hidden flex flex-col">
			<div class="flex-1 min-h-0 p-2">
				<div class="h-full w-full bg-[#f8f8f7] rounded-xl border border-black/[0.08] overflow-hidden">
					<!-- Summary View -->
					<div v-if="mobileView === 'summary'" class="h-full overflow-y-auto">
						<ChatSummary
							:reportId="report_id"
							:latestAnswer="latestAnswer"
							:messages="messages"
							:scheduledPrompts="scheduledPrompts"
							:artifactList="reportArtifacts"
							:queryList="queryList"
							:queryExecutions="summaryQueries"
							:trainingInstructions="summaryInstructions"
							:reportInstructions="reportInstructions"
							:pendingBuildId="pendingTrainingBuild?.id || null"
							:pendingTrainingBuild="pendingTrainingBuild"
							:pendingTrainingBuildDiff="pendingTrainingBuildDiff"
							:sessionSummary="sessionSummary"
							:sessionSummaryStale="sessionSummaryStale"
							:sessionSummaryLoading="sessionSummaryLoading"
							:senseMaking="latestSenseMaking"
							:senseMakingPending="decisionForming"
							@refreshSessionSummary="onRefreshSessionSummary"
							@approveTrainingBuild="onApproveTrainingBuild"
							@discardTrainingBuild="onDiscardTrainingBuild"
							@discardTrainingInstruction="onDiscardTrainingInstruction"
							@editScheduledPrompt="editScheduledPrompt"
							@openArtifact="handleOpenArtifact"
							@scrollToMessage="scrollToMessage"
						/>
					</div>
					<!-- Agent View -->
					<div v-else-if="mobileView === 'agent'" class="h-full overflow-y-auto">
						<ReportAgentPanel ref="mobileAgentPanelRef" :agents="currentAgents" @starter-click="handleExampleClick" @connected="handleAgentConnected" />
					</div>
					<!-- Dashboard View -->
					<ArtifactFrame
						v-else-if="mobileView === 'dashboard' && reportLoaded && report?.id"
						:report-id="report.id"
						:report="report"
						@close="mobileView = 'chat'"
						class="h-full"
					/>
				</div>
			</div>
		</div>

		<!-- Chat content (hidden on mobile when viewing other tabs) -->
		<template v-if="!isMobile || mobileView === 'chat'">
		<!-- Fork banner -->
		<ForkBanner
			v-if="report?.forked_from_id"
			:forked-from-id="report.forked_from_id"
			:forked-from-title="report.forked_from_title"
			:forked-from-user-name="report.forked_from_user_name"
		/>

		<!-- Messages -->
		<div class="flex-1 overflow-y-auto mt-4 pb-4" :class="{ 'compact-messages': isExcel }" ref="scrollContainer">
			<div class="px-4 sm:px-6 lg:px-10 pb-[3px] w-full mx-auto" :class="chatWidthTieredEnabled ? 'max-w-[1040px] chat-tiered' : 'max-w-2xl'">

				<!-- Forked queries panel (shown for forked reports) -->
				<ForkedQueriesPanel
					v-if="forkedQueries.length > 0"
					:queries="forkedQueries"
					:artifact-ref="forkedArtifactRef"
				/>

				<!-- Fork summary separator -->
				<div v-if="report?.forked_from_id && nonSeedMessages.length > 0" class="flex items-center gap-3 my-4">
					<div class="flex-1 border-t border-dashed border-gray-200"></div>
					<span class="text-[10px] text-gray-300 uppercase tracking-wider">{{ $t('reportView.yourConversation') }}</span>
					<div class="flex-1 border-t border-dashed border-gray-200"></div>
				</div>

				<!-- W3: durable Work-task view (?task=<id>) — render the transparent
				     trace from the event-sourced task log, NOT the request-scoped
				     completion stream (empty here, consumed server-side). No ?task=
				     → the existing chat transcript below runs, byte-identical. -->
				<div v-if="isWorkTaskView" class="mx-auto w-full pt-2">
					<WorkTrace :events="workEvents" :task-id="workTaskId" :status="workTaskStatus" />
				</div>
				<template v-else>
				<ul v-if="messages.length > 0" class="mx-auto w-full">
					<!-- Top loader for older pages -->
					<li v-if="hasMore && isLoadingMore" class="text-gray-500 mb-2 text-xs text-center">
						<Spinner class="w-4 h-4 inline me-2" /> {{ $t('reportView.loadingOlderMessages') }}
					</li>
					<li v-for="(m, mi) in messages" :key="m.id" :data-message-id="m.id" class="text-gray-700 mb-2 text-sm ca-msg-in">
						<!-- HYBRID_ROLLING_COMPACT: subtle fold divider between the last
						     summarized turn and the first turn still kept raw in context. -->
						<div v-if="shouldShowCompactDividerBefore(mi)" class="ca-compact-divider" aria-hidden="true">
							<span class="ca-compact-line"></span>
							<span class="ca-compact-label">✦ conversation compacted · older turns summarized</span>
							<span class="ca-compact-line"></span>
						</div>
						<!-- Fork summary card (special rendering) -->
						<div v-if="(m as any).is_fork_summary" class="rounded-lg border border-amber-100 bg-amber-50/50 p-3 mb-4">
							<div class="flex items-center gap-1.5 text-xs text-amber-600 mb-2">
								<Icon name="heroicons:arrow-path-rounded-square" class="w-3.5 h-3.5" />
								<span class="font-medium">{{ $t('reportView.summaryOfOriginal') }}</span>
							</div>
							<div class="text-xs text-gray-600 leading-relaxed whitespace-pre-line">{{ (m as any).completion?.content || '' }}</div>
						</div>

						<!-- Scheduled prompt: collapsible header + user bubble when expanded -->
						<div v-else-if="m.scheduled_prompt_id && m.role === 'user'">
							<button
								@click="toggleScheduledExpand(m.id)"
								class="w-full flex items-center gap-1.5 px-3 py-2 text-xs text-gray-400 rounded-lg border border-gray-100 bg-gray-50/50 hover:bg-gray-50 transition-colors mb-2"
							>
								<Icon name="heroicons-clock" class="w-3.5 h-3.5" />
								<span class="font-medium text-gray-500">{{ $t('reportView.scheduledRun') }}</span>
								<span class="text-gray-300">{{ formatScheduledDate(m.created_at) }}</span>
								<span v-if="getScheduledStats(m)" class="text-gray-300">&middot;</span>
								<span v-if="getScheduledStats(m)" class="text-gray-400">{{ getScheduledStats(m) }}</span>
								<Icon :name="isScheduledExpanded(m.id) ? 'heroicons-chevron-up' : 'heroicons-chevron-down'" class="w-3 h-3 ms-auto flex-shrink-0" />
							</button>
							<!-- User bubble shown inside the collapsible area -->
							<div v-if="isScheduledExpanded(m.id)" class="flex rounded-lg p-1 justify-end">
								<div class="flex items-start gap-2 max-w-xl w-full mb-4">
									<div class="flex-1 flex justify-end">
										<div class="inline-block rounded-xl px-3 py-2 bg-gray-50 text-gray-900 text-start" dir="auto">
											<div v-if="m.prompt?.content" class="pt-1">
												<InstructionText
													:text="displayPrompt(m.prompt.content)"
													:references="promptMentionsToRefs(m.prompt.mentions)"
													:prose="true"
												/>
											</div>
										</div>
									</div>
									<div class="flex-shrink-0 hidden md:block md:w-[28px]">
										<div class="h-7 w-7 uppercase flex items-center justify-center text-xs border border-[#E8C9B5] bg-[#F4E5DA] rounded-full inline-block">
											{{ report?.user?.name?.charAt(0) }}
										</div>
									</div>
								</div>
							</div>
						</div>

						<!-- Scheduled system message: hide when user header is collapsed -->
						<template v-else-if="m.scheduled_prompt_id && m.role === 'system' && !isScheduledSystemExpanded(m)">
							<!-- collapsed -->
						</template>

						<!-- Inbound webhook event entry (compact) -->
						<div v-else-if="m.role === 'external'" class="my-2">
							<div class="flex items-center gap-2 px-3 py-2 rounded-lg border border-gray-100 bg-gray-50/50">
								<Icon :name="webhookSourceIcon((m as any).external_platform)" class="w-3.5 h-3.5 text-gray-400 flex-shrink-0" />
								<span class="text-xs text-gray-600 truncate flex-1">{{ m.prompt?.summary || m.prompt?.content }}</span>
								<span v-if="m.status === 'in_progress'" class="flex items-center" :title="'Working…'">
									<Icon name="heroicons-eye" class="w-4 h-4 text-gray-400 animate-pulse" />
								</span>
								<Icon v-else-if="m.status === 'success'" name="heroicons-check-circle" class="w-4 h-4 text-green-500" :title="webhookActed(m) ? 'Responded' : 'No action needed'" />
								<Icon v-else-if="m.status === 'error'" name="heroicons-exclamation-circle" class="w-4 h-4 text-red-400" title="Error" />
								<span v-if="m.created_at" class="text-[10px] text-gray-400 flex-shrink-0">{{ formatMessageDate(m.created_at) }}</span>
							</div>
							<div v-if="webhookDecision(m) && webhookDecision(m).act === false" class="mt-1 ps-3 text-[11px] text-gray-400 italic">
								No action needed<span v-if="webhookDecision(m).reason"> — {{ webhookDecision(m).reason }}</span>
							</div>
						</div>

						<!-- Silent session event (role='event'): render only UI-visible
						     kinds as a minimalistic strip; swallow hidden kinds so they
						     don't fall through to the generic renderer. -->
						<SessionEvent v-else-if="m.role === 'event' && isEventUiVisible(m)" :m="m" />
						<template v-else-if="m.role === 'event'"></template>

						<!-- Regular message rendering -->
						<div
							v-else
							class="flex rounded-lg p-1"
							:class="m.role === 'user' ? 'justify-end' : 'justify-start'"
						>
							<!-- User message (start-edge bubble; flips to opposite edge under RTL via ul dir) -->
							<template v-if="m.role === 'user'">
								<div class="group/usermsg flex flex-col items-end max-w-xl w-full mb-3 ms-auto">
									<div class="flex items-start gap-2 w-full">
										<!-- User message bubble -->
										<div class="flex-1 flex justify-end">
											<div class="inline-block rounded-xl px-3 py-2 bg-gray-50 text-gray-900 text-start" dir="auto">
												<div v-if="m.prompt?.content" class="pt-1">
													<InstructionText
														:text="displayPrompt(m.prompt.content)"
														:references="promptMentionsToRefs(m.prompt.mentions)"
														:prose="true"
													/>
												</div>
												<!-- Attached images thumbnail -->
												<div v-if="getAttachedImages(m).length > 0" class="mt-2 flex flex-wrap gap-1.5">
													<div v-for="file in getAttachedImages(m)" :key="file.id" class="relative group">
														<AuthenticatedImage
															:file-id="file.id"
															:alt="file.filename"
															img-class="h-16 w-16 object-cover rounded-lg border border-gray-200 cursor-pointer hover:opacity-90 transition-opacity"
															@click="openImagePreview(file)" />
													</div>
												</div>
											</div>
										</div>
										<!-- User avatar on the right (hidden on mobile) -->
										<div class="flex-shrink-0 hidden md:block md:w-[28px]">
											<div class="h-7 w-7 uppercase flex items-center justify-center text-xs border border-[#E8C9B5] bg-[#F4E5DA] rounded-full inline-block">
												{{ report?.user?.name?.charAt(0) }}
											</div>
										</div>
									</div>
									<!-- Hover-reveal: copy + timestamp -->
									<div class="flex items-center gap-2 me-[36px] mt-1 opacity-0 group-hover/usermsg:opacity-100 transition-opacity duration-150">
										<UTooltip :text="copiedMessageId === m.id ? 'Copied!' : 'Copy'" :popper="{ placement: 'bottom' }">
											<button
												@click="copyToClipboard(displayPrompt(m.prompt?.content), m.id)"
												class="text-[10px] text-gray-400 hover:text-gray-600 flex items-center gap-0.5"
											>
												<Icon :name="copiedMessageId === m.id ? 'heroicons-check' : 'heroicons-clipboard'" class="w-3 h-3" />
												{{ copiedMessageId === m.id ? 'Copied!' : 'Copy' }}
											</button>
										</UTooltip>
										<span v-if="m.created_at" class="text-[10px] text-gray-400">{{ formatMessageDate(m.created_at) }}</span>
									</div>
								</div>
							</template>

							<!-- System / assistant message (left-aligned, keep existing styling) -->
							<template v-else>
								<!-- AI avatar (hidden on mobile) -->
								<div class="w-[28px] me-2 flex-shrink-0 hidden md:block">
									<div class="h-7 w-7 flex font-bold items-center justify-center text-xs rounded-lg inline-block bg-contain bg-center bg-no-repeat" style="background-image: url('/assets/logo-128.png')">
									</div>
								</div>
								<div class="w-full ms-0 md:ms-4 min-w-0" :class="chatWidthTieredEnabled ? 'max-w-none' : 'max-w-2xl'">
									<!-- System message -->
									<div>
										<!-- Claude-style "thought process" summary header (steps derived from blocks) -->
										<div
											v-if="!chatStreamV2Enabled && !stepInlineOutputEnabled && !claudeFlowEnabled && (m.completion_blocks || []).some(b => b.tool_execution)"
											class="flex items-center gap-2 mb-2 text-[13px] text-[#6b7280] select-none"
										>
											<template v-if="m.status === 'in_progress'">
												<Icon name="heroicons-sparkles" class="w-4 h-4 flex-none animate-spin text-[#C2541E]" style="animation-duration:2.4s" aria-hidden="true" />
												<span class="ui-serif font-medium text-[#262a30] flex-none">Working…</span>
												<span class="ui-serif truncate cc-shimmer text-[#6b7280]">{{ runningStageText(m) }}</span>
												<span class="ml-1 tabular-nums text-[11.5px] text-[#9aa0aa] flex-none">{{ liveElapsed(m) }}</span>
												<!-- Item 4 (HYBRID_CLAUDE_CHAT): heartbeat Stop — reuses abortStream() -->
												<button v-if="claudeChatEnabled" @click.stop="abortStream" class="cai-hb-stop flex-none" title="Stop this run">Stop</button>
											</template>
											<template v-else>
												<Icon name="heroicons:check-circle" class="w-4 h-4 text-[#3F7A4F]" />
												<span class="ui-serif">Thought process · {{ blocksToSteps(m.completion_blocks || []).length }} step{{ blocksToSteps(m.completion_blocks || []).length === 1 ? '' : 's' }} · Done</span>
											</template>
										</div>
										<!-- Chat Stream v2 (HYBRID_CHAT_STREAM_V2): the named skill/tool timeline.
										     Renders skills/tools BY NAME (Loaded skill / Ran skill / Ran SQL query)
										     from blocksToSteps instead of the generic fallback boxes below. Rich tool
										     components (charts/dashboards/artifacts) + widget previews still render in
										     the block loop. OFF = not shown (byte-identical). -->
										<AgentStepTimeline
											v-if="chatStreamV2Enabled && !stepInlineOutputEnabled && !claudeFlowEnabled && (m.completion_blocks || []).length"
											:steps="blocksToSteps(m.completion_blocks || [])"
											:status="m.status"
											class="mb-2"
										/>
										<!-- Inline step outputs (HYBRID_STEP_INLINE_OUTPUT): Claude-Code-style
										     trace — each step row + its OWN output (dataset table / chart /
										     artifact / error card) inline beneath it. Current/last step expanded,
										     older steps collapsible. Reuses the SAME rich tool components as the
										     block loop (getToolComponent); the block loop hides those outputs
										     when this is on so nothing is dumped after the answer. OFF → not
										     rendered (byte-identical). -->
										<div
											v-if="stepInlineOutputEnabled && !claudeFlowEnabled && (m.completion_blocks || []).length"
											class="sio-timeline mb-2"
										>
											<div class="sio-rail">
												<template v-for="(step, si) in inlineSteps(m)" :key="`${m.id}:${step.id}`">
													<div class="sio-item">
														<span class="sio-node" :class="sioNodeClass(step)"></span>
														<button
															type="button"
															class="sio-row"
															@click="toggleInlineStep(m, step, si === inlineSteps(m).length - 1)"
														>
															<Icon
																:name="step.icon"
																class="w-4 h-4 flex-none"
																:class="sioIsErr(step) ? 'text-[#A8330F]' : 'text-[#8B4427]'"
															/>
															<span
																class="sio-title truncate"
																:class="[sioIsErr(step) ? 'text-[#A8330F]' : 'text-[#262a30]', step.status === 'run' ? 'cc-shimmer' : '']"
															>{{ step.kind === 'think' ? (step.title || 'Thinking') : step.title }}</span>
															<span v-if="step.badge" class="sio-badge flex-none">{{ step.badge }}</span>
															<span
																v-if="step.recovered && step.recoveredLabel"
																class="sio-pill flex-none"
															>{{ step.recoveredLabel }}</span>
															<span class="ml-auto flex items-center gap-2 flex-none">
																<Icon
																	v-if="step.status === 'run'"
																	name="heroicons:arrow-path"
																	class="w-3.5 h-3.5 text-[#C2541E] sio-spin"
																/>
																<span
																	v-else-if="step.durationMs != null"
																	class="text-[11px] text-[#9aa0aa] tabular-nums"
																>{{ sioPlus(step.durationMs) }}</span>
																<Icon
																	v-if="isInlineOutputStep(m, step)"
																	name="heroicons:chevron-right"
																	class="w-3 h-3 text-[#9aa0aa] transition-transform"
																	:class="isInlineOpen(m, step, si === inlineSteps(m).length - 1) ? 'rotate-90' : ''"
																/>
															</span>
														</button>
														<!-- narration / reasoning one-liner for this step -->
														<div v-if="step.why" class="sio-why">{{ step.why }}</div>
														<!-- the step's OWN output, inline — reuse the rich tool component -->
														<div
															v-if="isInlineOutputStep(m, step) && isInlineOpen(m, step, si === inlineSteps(m).length - 1)"
															class="sio-output"
														>
															<component
																:is="getToolComponent(stepBlock(m, step).tool_execution.tool_name)"
																:key="`sio:${step.id}`"
																:tool-execution="stepBlock(m, step).tool_execution"
																:superseded="isSupersededArtifact(stepBlock(m, step).tool_execution)"
																:data-sources="report?.data_sources"
																:system-completion-id="m.system_completion_id || m.id"
																@addWidget="handleAddWidgetFromPreview"
																@refreshDashboard="refreshDashboardFast"
																@toggleSplitScreen="toggleSplitScreen"
																@editQuery="handleEditQuery"
																@openArtifact="handleOpenArtifact"
																@openInstruction="openInstructionById"
																@openScheduledTask="openScheduledTaskById"
															/>
														</div>
													</div>
												</template>
											</div>
										</div>
										<!-- Phase 1 — Claude-style live PLANNING / THINKING strip. Same gate
										     as the old shimmer skeleton (the pre-first-content window: run
										     active, nothing visible yet) but shows REAL substance from the
										     existing progress state — the live step + the plan forming as a
										     checklist — instead of content-free gray bars. Swaps to the real
										     block the moment content streams (gate unchanged). -->
										<div v-if="!chatStreamV2Enabled && !claudeFlowEnabled && showChatThinkingSkeleton(m)" class="cai-plan-strip">
											<div class="cai-plan-strip-head">
												<span class="cai-plan-spin" aria-hidden="true"></span>
												<span class="cai-plan-strip-title">{{ looksReasoningQuestion(m) ? 'Thinking' : 'Planning' }}</span>
											</div>
											<div class="cai-plan-strip-now ui-serif cc-shimmer">{{ activityNowLabel }}</div>
											<!-- The numbered plan lives in the right Progress panel — chat stays
											     conversational (Claude-style). No checklist duplicated here. -->
											<div v-if="looksReasoningQuestion(m)" class="cai-plan-strip-hint">reading the results already computed…</div>
										</div>
										<!-- Chat Stream v2 (chatStreamV2Enabled): clean single-line shimmer
										     status on a connector rail — a spinning burst + a shimmering
										     word + the live activity label as muted shimmer. No bordered box;
										     the numbered plan lives in the AgentStepTimeline above. -->
										<div v-else-if="chatStreamV2Enabled && showChatThinkingSkeleton(m)" class="cs2-status">
											<Icon name="heroicons-sparkles" class="cs2-spark" aria-hidden="true" />
											<span class="cs2-word cc-shimmer">{{ looksReasoningQuestion(m) ? 'Thinking…' : 'Planning…' }}</span>
											<span class="cs2-now cc-shimmer">{{ activityNowLabel }}</span>
										</div>
										<!-- HYBRID_STREAM_RESUME: shown while a dropped stream is reconnecting
										     (replaying the missed frames then continuing). -->
										<div v-if="(m as any)._reconnecting" class="sr-reconnecting">
											<span class="sr-reconnecting-dot" aria-hidden="true"></span>
											<span>Reconnecting…</span>
										</div>
										<!-- Render each completion block - unified structure -->
										<!-- TODO ran-N fold (HYBRID_CLAUDE_CHAT): fold a contiguous run (>=3) of
										     same-family successful tool blocks into a collapsible "Ran N queries"
										     summary. SKIPPED for now — the flat v-for feeds each block's rich
										     component the addWidget/openArtifact/refreshDashboard emits; grouping
										     the loop into <details> runs risks breaking those emits/keys. Ship the
										     rest of the Claude-chat polish first; revisit with a wrapper that
										     preserves the child components 1:1. -->
										<div v-for="(block, blockIndex) in (m.completion_blocks || []).filter(b => b.phase !== 'knowledge_harness')" :key="block.id"
												:class="{ 'cc-step': !!block.tool_execution && block.tool_execution.tool_name !== 'clarify', 'cc-step--done': !!block.tool_execution && block.tool_execution.status === 'success', 'cc-step--err': !!block.tool_execution && block.tool_execution.status === 'error' }">
											<!-- 1. Thinking box (reasoning only) -->
											<div v-if="!chatStreamV2Enabled && (block.plan_decision?.reasoning || block.reasoning || block.status === 'stopped')" class="thinking-box">
												<div class="thinking-header" @click="toggleReasoning(block.id)">
													<Icon :name="isReasoningCollapsed(block.id) ? 'heroicons-chevron-right' : 'heroicons-chevron-down'" class="w-4 h-4 text-gray-400 rtl-flip" />
													<span v-if="hasCompletedContent(block) || block.tool_execution" class="ms-1">
														{{ getThoughtProcessLabel(block) }}
													</span>
													<span v-else class="ms-1">
														<div class="dots" />
													</span>
												</div>
												<Transition name="fade">
													<div 
														v-if="!isReasoningCollapsed(block.id)" 
														:ref="el => setReasoningRef(block.id, el)"
														class="thinking-content"
													>
														<!-- Plan JSON in the reasoning → conversational first-person line, not a checklist (the checklist lives in the right Progress panel). -->
														<template v-if="planNarrative(block, m)">
															<div class="plan-think">{{ planNarrative(block, m) }}</div>
														</template>
														<template v-else-if="block.plan_decision?.reasoning || block.reasoning">
															<MarkdownRender
																:content="block.plan_decision?.reasoning || block.reasoning || ''"
																:final="isBlockFinalized(block)"
																:typewriter="!isBlockFinalized(block)"
																:render-code-blocks-as-pre="true"
																class="markdown-content"
															/>
														</template>
														<template v-else-if="block.status === 'stopped'">
															<div class="text-gray-400 italic">{{ $t('reportView.generationStoppedBefore') }}</div>
														</template>
													</div>
												</Transition>
											</div>

							<!-- 2a. Plan JSON leaked into block.content with no reasoning box → a single conversational line, NOT a numbered card (checklist lives in the right Progress panel). -->
							<div v-if="planNarrative(block, m) && !(block.plan_decision?.reasoning || block.reasoning) && block.status !== 'error' && block.tool_execution?.tool_name !== 'clarify' && block.source_type !== 'plan'" class="block-content">
								<div class="plan-think">{{ planNarrative(block, m) }}</div>
							</div>

							<!-- 2. Block content - assistant message (hybrid streaming) -->
							<!-- Prioritize final_answer over assistant - final_answer is the actual response -->
							<!-- Show content section when: content exists OR final_answer exists OR assistant exists -->
							<div v-if="(block.content || block.plan_decision?.final_answer || block.plan_decision?.assistant) && block.status !== 'error' && block.tool_execution?.tool_name !== 'clarify' && block.source_type !== 'plan' && !blockPlanTasks(block, m).length" class="block-content markdown-wrapper" dir="auto">
								<MarkdownRender
									:content="block.content || block.plan_decision?.final_answer || block.plan_decision?.assistant || ''"
									:final="isBlockFinalized(block)"
									:typewriter="!isBlockFinalized(block)"
									:render-code-blocks-as-pre="true"
									class="markdown-content"
								/>
					<span v-if="!isBlockFinalized(block) && m.status === 'in_progress' && !showChatThinkingSkeleton(m) && !claudeFlowEnabled" class="stream-caret"></span>
											</div>

											<!-- 3. Tool execution (ALWAYS visible outside thinking) -->
											<div v-if="block.tool_execution" class="tool-execution-container" :data-step-id="block.tool_execution?.created_step?.id || block.tool_execution?.created_step_id || ''">
												<!-- Claude-flow (HYBRID_CHAT_CLAUDE_FLOW): quiet grey summary line + COLLAPSED
												     click-to-expand detail; reuses the existing collapse-state helpers so no
												     new state. OFF → this v-if is false → byte-identical. -->
												<div v-if="claudeFlowEnabled && block.tool_execution.tool_name !== 'clarify'" class="ccf-tool">
													<button type="button" class="ccf-sum" @click="ccfToggle(block.tool_execution)">
														<Icon :name="ccfIcon(block.tool_execution)" class="ccf-ic" />
														<span class="ccf-title">{{ ccfLabel(block.tool_execution) }}</span>
														<span v-if="block.tool_execution.duration_ms" class="ccf-dur">+{{ (block.tool_execution.duration_ms/1000).toFixed(1) }}s</span>
														<Icon name="heroicons:chevron-right" class="ccf-chev" :class="ccfIsOpen(block.tool_execution) ? 'rotate-90' : ''" />
													</button>
													<div v-if="ccfIsOpen(block.tool_execution) && shouldUseToolComponent(block.tool_execution)" class="ccf-detail">
												<ChatDataInsights v-if="smartOutputEnabled && block.tool_execution.tool_name === 'create_data'" :tool-execution="block.tool_execution" />
														<component
															:is="getToolComponent(block.tool_execution.tool_name)"
															:key="`ccf:${block.id}:${block.tool_execution.id || 'noid'}`"
															:tool-execution="block.tool_execution"
															:superseded="isSupersededArtifact(block.tool_execution)"
															:data-sources="report?.data_sources"
															:stacked-blocks="chatSplitBlocksEnabled"
															:system-completion-id="m.system_completion_id || m.id"
															@addWidget="handleAddWidgetFromPreview"
															@refreshDashboard="refreshDashboardFast"
															@toggleSplitScreen="toggleSplitScreen"
															@editQuery="handleEditQuery"
															@openArtifact="handleOpenArtifact"
															@openInstruction="openInstructionById"
															@openScheduledTask="openScheduledTaskById"
														/>
													</div>
												</div>
												<component
													v-if="shouldUseToolComponent(block.tool_execution) && (!claudeFlowEnabled || block.tool_execution.tool_name === 'clarify') && !(stepInlineOutputEnabled && INLINE_OUTPUT_TOOLS.has(block.tool_execution.tool_name))"
													:is="getToolComponent(block.tool_execution.tool_name)"
													:key="`${block.id}:${(block.tool_execution && block.tool_execution.id) ? block.tool_execution.id : 'noid'}`"
													:tool-execution="block.tool_execution"
													:superseded="isSupersededArtifact(block.tool_execution)"
													:already-answered="block.tool_execution.tool_name === 'clarify' && m.id !== messages[messages.length - 1]?.id"
													:data-sources="report?.data_sources"
													:stacked-blocks="chatSplitBlocksEnabled"
													:system-completion-id="m.system_completion_id || m.id"
													@addWidget="handleAddWidgetFromPreview"
													@refreshDashboard="refreshDashboardFast"
													@toggleSplitScreen="toggleSplitScreen"
													@editQuery="handleEditQuery"
													@openArtifact="handleOpenArtifact"
													@openInstruction="openInstructionById"
													@openScheduledTask="openScheduledTaskById"
												/>
												<!-- Fallback to generic expandable tool display -->
												<div v-else-if="!chatStreamV2Enabled && !claudeFlowEnabled && !(stepInlineOutputEnabled && INLINE_OUTPUT_TOOLS.has(block.tool_execution.tool_name))">
													<div class="text-xs text-gray-500 mb-1">
														<!-- Item 2 (HYBRID_CLAUDE_CHAT): clean verb + mono chip + duration line -->
														<span
															v-if="claudeChatEnabled && block.tool_execution.tool_name !== 'clarify' && block.tool_execution.tool_name !== 'suggest_instructions'"
															class="cai-gen-step cursor-pointer" @click="toggleToolDetails(block.tool_execution.id)"
														>
															<span class="cai-gen-verb">{{ genericStepLine(block.tool_execution).verb }}</span>
															<span v-if="genericStepLine(block.tool_execution).chip" class="cai-mono-chip">{{ genericStepLine(block.tool_execution).chip }}</span>
															<span v-if="genericStepLine(block.tool_execution).dur" class="cai-gen-dur">{{ genericStepLine(block.tool_execution).dur }}</span>
														</span>
														<span v-else-if="block.tool_execution.tool_name !== 'clarify' && block.tool_execution.tool_name !== 'suggest_instructions'" class="cursor-pointer hover:text-gray-700" @click="toggleToolDetails(block.tool_execution.id)">
															{{ toolDisplayLabel(block.tool_execution) }} ({{ block.tool_execution.status }})
														</span>
														<div v-if="isToolDetailsExpanded(block.tool_execution.id)" class="ms-2 mt-1 text-xs text-gray-400 bg-gray-50 p-2 rounded space-y-2">
															<div v-if="toolDetail(block.tool_execution).what" class="text-gray-500">{{ toolDetail(block.tool_execution).what }}</div>
															<div v-if="block.tool_execution.result_summary">{{ block.tool_execution.result_summary }}</div>
															<!-- Claude-Code style code view: SQL + skill/tool source -->
															<div v-for="(seg, si) in toolDetail(block.tool_execution).code" :key="si" class="rounded border border-gray-200 overflow-hidden bg-white">
																<div class="flex items-center justify-between px-2 py-1 bg-gray-100 text-gray-500 font-mono text-[11px]">
																	<span class="truncate">{{ seg.path }}</span>
																	<span class="cursor-pointer hover:text-gray-800 shrink-0 ms-2" @click.stop="copyText(seg.body)">copy</span>
																</div>
																<pre class="m-0 p-2 overflow-auto max-h-72 text-[11px] leading-snug text-gray-700 font-mono whitespace-pre"><code>{{ seg.body }}</code></pre>
															</div>
															<div v-if="block.tool_execution.duration_ms">{{ $t('reportView.duration', { ms: block.tool_execution.duration_ms }) }}</div>
															<div v-if="block.tool_execution.created_widget_id" class="text-green-600">{{ $t('reportView.widgetRef', { id: block.tool_execution.created_widget_id }) }}</div>
															<div v-if="block.tool_execution.created_step_id" class="text-purple-600">{{ $t('reportView.stepRef', { id: block.tool_execution.created_step_id }) }}</div>
														</div>
													</div>
												</div>
											</div>
											
											<!-- Tool widget preview -->
											<div class="mt-1" v-if="shouldShowToolWidgetPreview(block.tool_execution) && block.tool_execution">
												<ToolWidgetPreview :tool-execution="block.tool_execution" @addWidget="handleAddWidgetFromPreview" @toggleSplitScreen="toggleSplitScreen" @editQuery="handleEditQuery" />
											</div>

																	</div>

										<!-- claudeFlow live "working" indicator: animated burst + dynamic word
										     (real activity label, cycling pool fallback) — replaces the caret. -->
										<div v-if="claudeFlowEnabled && m.status === 'in_progress'" class="ccf-working">
											<span class="ccf-burst" aria-hidden="true"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 1.5 L13.6 8.4 L20.5 6.8 L15.4 12 L20.5 17.2 L13.6 15.6 L12 22.5 L10.4 15.6 L3.5 17.2 L8.6 12 L3.5 6.8 L10.4 8.4 Z"/></svg></span>
											<span class="ccf-word cc-shimmer">{{ runningStageText(m) || activityNowLabel || ccfWord }}</span>
										</div>

										<!-- Fallback: cache-served / blockless answers carry content on the
										     completion itself, not in completion_blocks. Render it so the
										     answer isn't blank. -->
										<div
											v-if="m.completion?.content && !(m.completion_blocks || []).some(b => b.content || b.plan_decision?.final_answer || b.plan_decision?.assistant || b.tool_execution)"
											class="block-content markdown-wrapper"
											dir="auto"
										>
											<MarkdownRender
												:content="m.completion.content"
												:final="true"
												:render-code-blocks-as-pre="true"
												class="markdown-content"
											/>
										</div>

										<!-- F10 DECISION card — sense_making lives as a TOP-LEVEL field on the
										     system completion (carried into the message build). Render it once per
										     finished answer turn, right under the answer. Was lost when the chat
										     thread was rewritten off CompletionMessageComponent. -->
										<DecisionCard
											v-if="!chatStreamV2Enabled && m.role === 'system' && m.status !== 'in_progress' && m.sense_making"
											:sense="m.sense_making"
											:compact="false"
											class="mt-3"
										/>

										<!-- Chat Stream v2 (chatStreamV2Enabled): the recommendation is on-demand,
										     not unprompted. A compact pill reveals the already-computed DecisionCard
										     inline for this message. Only shown when sense_making actually exists. -->
										<template v-if="chatStreamV2Enabled && m.role === 'system' && m.status !== 'in_progress' && m.sense_making">
											<button
												v-if="!isDecisionRevealed(m.system_completion_id || m.id)"
												type="button"
												@click="revealDecision(m.system_completion_id || m.id)"
												class="mt-3 inline-flex items-center gap-1.5 rounded-full border border-[#C2541E] bg-[#FBEFE4] px-2.5 py-1 text-[12px] font-medium text-[#8B4427] hover:bg-[#F6E2D2] transition-colors focus:outline-none focus-visible:ring-1 focus-visible:ring-[#C2541E]"
											>
												<Icon name="heroicons-light-bulb" class="w-4 h-4 flex-none" aria-hidden="true" />
												<span>Get a recommendation</span>
											</button>
											<DecisionCard
												v-else
												:sense="m.sense_making"
												:compact="false"
												class="mt-3"
											/>
										</template>

										<!-- Outputs card (HYBRID_TURN_OUTPUTS) — pinned under the LAST finished
										     answer that produced a dashboard / deck / document. Durable anchor:
										     each row opens in the right panel (reuses handleOpenArtifact / the rail
										     viewers). Reads the already-loaded reportArtifacts + docOutputGroups,
										     so it survives reloads and never fetches. Fail-soft: hidden with no
										     outputs, flag off, or mid-run. -->
										<div
											v-if="turnOutputsOn && m.role === 'system' && m.status !== 'in_progress' && m.id === lastSystemMessage?.id && outputsCount > 0"
											class="mt-3 rounded-xl border border-[#E7EAEE] bg-[#FBFBFC] p-3 w-full"
										>
											<div class="flex items-center gap-2 mb-2 px-0.5">
												<svg width="14" height="14" fill="none" stroke="#C2541E" stroke-width="1.9" viewBox="0 0 24 24"><path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/></svg>
												<span class="text-[11px] font-bold uppercase tracking-wide text-[#8A8175]">Outputs from this task</span>
												<span class="text-[10px] font-semibold text-[#6b7280] bg-white border border-[#E7EAEE] rounded-full px-1.5 tabular-nums">{{ outputsCount }}</span>
											</div>
											<div class="space-y-1.5">
												<!-- generated artifacts: dashboard / deck -->
												<div v-for="a in turnArtifacts" :key="'to-' + a.id" class="flex items-center gap-2.5 rounded-lg border border-[#E7EAEE] bg-white px-2.5 py-2 hover:border-[#E8C9B5] transition-colors">
													<span class="flex-none grid place-items-center w-9 h-9 rounded-lg" :class="a.mode === 'slides' ? 'bg-[#FFF4EF]' : 'bg-[#FBF3E6]'">
														<svg v-if="a.mode === 'slides'" width="17" height="17" fill="none" stroke="#D2603A" stroke-width="1.7" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="13" rx="1.5"/><path d="M8 21h8M12 17v4"/></svg>
														<svg v-else width="17" height="17" fill="none" stroke="#C2541E" stroke-width="1.8" viewBox="0 0 24 24"><rect x="3" y="11" width="4" height="9"/><rect x="10" y="6" width="4" height="14"/><rect x="17" y="3" width="4" height="17"/></svg>
													</span>
													<div class="min-w-0 flex-1">
														<div class="truncate text-[13px] font-semibold text-[#1c1e22]">{{ a.title || 'Untitled dashboard' }}</div>
														<div class="text-[10.5px] text-[#9aa0aa]">{{ a.mode === 'slides' ? 'Presentation' : 'Dashboard' }}<span v-if="a.version"> &middot; v{{ a.version }}</span></div>
													</div>
													<template v-if="a.mode === 'slides'">
														<button @click="handleOpenArtifact({ artifactId: a.id })" title="View" class="flex-none grid place-items-center w-8 h-8 rounded-lg border border-[#E7EAEE] bg-white text-[#6b7280] hover:border-[#C2541E] hover:text-[#C2541E] transition-colors">
															<svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.7" viewBox="0 0 24 24"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/></svg>
														</button>
														<button @click="railDownload('/artifacts/' + a.id + '/export/pptx', (a.title || 'slides') + '.pptx')" title="Download PPTX" class="flex-none grid place-items-center w-8 h-8 rounded-lg border border-[#E7EAEE] bg-white text-[#6b7280] hover:border-[#C2541E] hover:text-[#C2541E] transition-colors">
															<svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path d="M12 3v12M7 10l5 5 5-5M5 21h14"/></svg>
														</button>
													</template>
													<button v-else @click="handleOpenArtifact({ artifactId: a.id })" class="flex-none inline-flex items-center gap-1 text-[12px] font-semibold rounded-lg bg-[#C2541E] px-2.5 py-1.5 text-white hover:bg-[#A8330F] transition-colors">
														Open <svg width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M5 12h14M13 5l7 7-7 7"/></svg>
													</button>
												</div>
												<!-- produced document files: deck / workbook / doc -->
												<div v-for="group in turnDocGroups" :key="'to-doc-' + group.key" class="flex items-center gap-2.5 rounded-lg border border-[#E7EAEE] bg-white px-2.5 py-2 hover:border-[#E8C9B5] transition-colors">
													<span class="flex-none grid place-items-center w-9 h-9 rounded-lg" :class="_fileGlyphMode(group.latest) === 'slides' ? 'bg-[#FFF4EF]' : (_fileGlyphMode(group.latest) === 'excel' ? 'bg-[#EEFAF1]' : 'bg-[#F6F4FF]')">
														<svg v-if="_fileGlyphMode(group.latest) === 'slides'" width="16" height="16" fill="none" stroke="#D2603A" stroke-width="1.7" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="13" rx="1.5"/><path d="M8 21h8M12 17v4"/></svg>
														<svg v-else-if="_fileGlyphMode(group.latest) === 'excel'" width="16" height="16" fill="none" stroke="#1E9E57" stroke-width="1.7" viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M8 8l8 8M16 8l-8 8"/></svg>
														<svg v-else width="16" height="16" fill="none" stroke="#6D5AE0" stroke-width="1.7" viewBox="0 0 24 24"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><path d="M14 2v6h6"/></svg>
													</span>
													<div class="min-w-0 flex-1">
														<div class="truncate text-[13px] font-semibold text-[#1c1e22]">{{ group.latest.filename }}</div>
														<div class="text-[10.5px] text-[#9aa0aa]">{{ _fileGlyphMode(group.latest) === 'slides' ? 'Presentation' : (_fileGlyphMode(group.latest) === 'excel' ? 'Workbook' : 'Document') }}</div>
													</div>
													<button @click="openViewer(groupSelectedFile(group))" title="View" class="flex-none grid place-items-center w-8 h-8 rounded-lg border border-[#E7EAEE] bg-white text-[#6b7280] hover:border-[#C2541E] hover:text-[#C2541E] transition-colors">
														<svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.7" viewBox="0 0 24 24"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/></svg>
													</button>
													<button @click="railDownload('/files/' + groupSelectedId(group) + '/content', groupSelectedFile(group).filename)" title="Download" class="flex-none grid place-items-center w-8 h-8 rounded-lg border border-[#E7EAEE] bg-white text-[#6b7280] hover:border-[#C2541E] hover:text-[#C2541E] transition-colors">
														<svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path d="M12 3v12M7 10l5 5 5-5M5 21h14"/></svg>
													</button>
												</div>
											</div>
										</div>

										<!-- Shared Memory chip (HYBRID_SHARED_MEMORY) — shows when this answer
										     reused knowledge learned from how similar tasks were solved before on
										     the same data scope. shared_memory is a TOP-LEVEL field on the system
										     completion; empty/absent when the flag is off. Fail-soft (v-if guarded). -->
										<div
											v-if="m.role === 'system' && m.status !== 'in_progress' && (m as any).shared_memory && (m as any).shared_memory.length"
											class="mt-2 inline-flex items-center gap-1.5 rounded-full bg-[#F5F6F8] px-2.5 py-1 text-[11.5px] text-[#6b7280]"
											:title="sharedMemoryTitle((m as any).shared_memory)"
										>
											<span aria-hidden="true">✨</span>
											<span>used shared memory · {{ sharedMemoryScope((m as any).shared_memory) }} ({{ sharedMemoryCount((m as any).shared_memory) }})</span>
										</div>

										<!-- Chat Stream v2 (chatStreamV2Enabled): "Skills used" chip row — the skills
										     THIS answer actually used, derived from its steps. Fail-soft (v-if guarded). -->
										<div
											v-if="chatStreamV2Enabled && m.role === 'system' && m.status !== 'in_progress' && skillsUsed(m).length"
											class="mt-2 flex flex-wrap items-center gap-1.5 text-[11.5px] text-[#6b7280]"
										>
											<span class="flex-none">Skills used:</span>
											<span
												v-for="sk in skillsUsed(m)"
												:key="sk"
												class="inline-flex items-center gap-1 rounded-full bg-[#F5F6F8] px-2.5 py-1 text-[11.5px] text-[#6b7280]"
											>
												<Icon name="heroicons-puzzle-piece" class="w-3.5 h-3.5 flex-none text-[#6C5CE0]" aria-hidden="true" />
												<span>{{ sk }}</span>
											</span>
										</div>

										<!-- Knowledge group: harness-phase blocks rendered as a single collapsible card -->
										<KnowledgeGroup
											v-if="(m as any)._harness_running || (m.completion_blocks || []).some(b => (b as any).phase === 'knowledge_harness')"
											:blocks="((m.completion_blocks || []).filter(b => (b as any).phase === 'knowledge_harness') as any)"
											:harness-running="!!(m as any)._harness_running"
											:knowledge-harness-build="(m as any).knowledge_harness_build || null"
											@open-instruction="openInstructionById"
											@published="() => loadCompletions({ skipEstimate: true })"
										/>

										<!-- Thinking pill when system is working but no visible progress - moved to end -->
										<div v-if="shouldShowWorkingDots(m) && !showChatThinkingSkeleton(m)" class="mt-2 flex items-center gap-2.5 text-[13px] text-[#6b7280]">
											<Icon name="heroicons-sparkles" class="w-4 h-4 flex-none animate-spin text-[#C2541E]" style="animation-duration:2.4s" aria-hidden="true" />
											<span class="ui-serif font-medium text-[#262a30] flex-none">Working…</span>
											<span class="ui-serif truncate cc-shimmer text-[#6b7280]">{{ runningStageText(m) }}</span>
											<span class="ml-1 tabular-nums text-[11.5px] text-[#9aa0aa] flex-none">{{ liveElapsed(m) }}</span>
											<!-- Item 4 (HYBRID_CLAUDE_CHAT): heartbeat Stop — reuses abortStream() -->
											<button v-if="claudeChatEnabled" @click.stop="abortStream" class="cai-hb-stop flex-none" title="Stop this run">Stop</button>
										</div>
									</div>

									<!-- Show status messages for stopped/error completions -->
									<div class="mt-2" v-if="isRealCompletion(m) && m.status === 'success' && !hasClarifyBlock(m)">
										<div class="flex items-center gap-1">
											<CompletionItemFeedback
												:completion="{ id: (m.system_completion_id || m.id) }"
												:feedbackScore="m.feedback_score || 0"
												:initialUserFeedback="m.user_feedback"
												@suggestionsLoading="() => handleSuggestionsLoading(m)"
												@suggestionsReceived="(suggestions) => handleSuggestionsReceived(m, suggestions)"
											>
												<!-- Continuous training (HYBRID_CONTINUOUS_TRAINING): capture THIS answer
												     as a rule via the existing studio teach route. Studio-scoped → hidden
												     when the report has no studio binding. -->
												<template #actions>
													<template v-if="continuousTrainingEnabled && reportStudioId">
														<button
															v-if="!savedRuleState[m.id]"
															type="button"
															class="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[11px] text-gray-500 hover:text-[#C2541E] hover:bg-[#FBEFE4] transition-colors disabled:opacity-50"
															:disabled="savingRuleState[m.id]"
															@click="saveAnswerAsRule(m)"
														>
															<Spinner v-if="savingRuleState[m.id]" class="w-3 h-3" />
															<Icon v-else name="heroicons-bookmark" class="w-3.5 h-3.5" />
															{{ savingRuleState[m.id] ? 'Saving…' : 'Save as rule' }}
														</button>
														<span v-else class="inline-flex items-center gap-1 px-1.5 py-0.5 text-[11px] text-[#3f9e6a]">
															<Icon name="heroicons-check-circle" class="w-3.5 h-3.5" />
															Saved to Review ✓
														</span>
													</template>
												</template>
											</CompletionItemFeedback>

											<!-- Instructions loaded indicator with popover -->
											<UPopover v-if="visibleInstructions(m).length" :popper="{ placement: 'top-start' }" ref="instructionsPopoverRef">
												<UButton variant="ghost" color="gray" size="xs" class="!px-1.5">
													<Icon name="heroicons-cube" class="w-3.5 h-3.5" />
													<span class="text-xs text-gray-700 font-normal">{{ $t('reportView.instructionsCount', { count: visibleInstructions(m).length }) }}</span>
												</UButton>
												<template #panel="{ close }">
													<div class="p-3 w-[380px] max-h-[300px] overflow-y-auto">
														<div class="text-[11px] uppercase tracking-wide text-gray-400 mb-2">{{ $t('reportView.instructionsLoaded') }}</div>
														<div class="space-y-0.5">
															<div
																v-for="ins in visibleInstructions(m)"
																:key="ins.id"
																class="flex items-center gap-2 px-2 py-1.5 rounded hover:bg-gray-50 cursor-pointer text-xs text-gray-700"
																@click="close(); openInstructionById(ins.id)"
															>
																<DataSourceIcon v-if="ins.data_source_type" :type="ins.data_source_type" class="h-3.5 w-3.5 flex-shrink-0" />
																<Icon v-else name="heroicons-cube" class="w-3.5 h-3.5 text-gray-400 flex-shrink-0" />
																<span class="flex-1 truncate">{{ ins.title || $t('reportView.untitled') }}</span>
																<span class="text-[10px] text-gray-400 flex-shrink-0">{{ ins.category || 'general' }}</span>
																<span class="text-[9px] px-1.5 py-0.5 rounded flex-shrink-0"
																	:class="(ins.load_mode || 'always') === 'always' ? 'bg-green-50 text-green-600' : 'bg-[#F5F6F8] text-[#A8330F]'">
																	{{ ins.load_mode || 'always' }}
																</span>
															</div>
														</div>
													</div>
												</template>
											</UPopover>

											<!-- Debug button -->
											<button
												v-if="canViewConsole"
												@click="openTraceModal(m.system_completion_id || m.id)"
												class="flex items-center justify-center w-6 h-6 hover:bg-gray-50 rounded-md transition-colors group"
												:title="$t('reportView.viewAgentTrace')"
											>
												<Icon name="heroicons-bug-ant" class="w-4 h-4 text-gray-500 group-hover:text-gray-900" />
											</button>

											<!-- AI message timestamp -->
											<span v-if="m.created_at" class="text-[10px] text-gray-400 ms-1">{{ formatMessageDate(m.created_at) }}</span>
										</div>
									</div>

									<!-- Documents produced this turn — Claude-style file card (View + Download).
									     Hidden on the last system message when the "Outputs from this task" card
									     already lists them (avoids the duplicate chip). -->
									<div v-if="getAttachedDownloads(m).length && !(turnOutputsOn && m.id === lastSystemMessage?.id && outputsCount > 0)" class="mt-3 flex flex-col gap-2">
										<div
											v-for="f in getAttachedDownloads(m)"
											:key="f.id"
											class="group flex items-center gap-3 rounded-xl border border-gray-200 bg-[#FBFBFC] px-3 py-2.5 hover:border-[#C2541E] transition-colors max-w-[440px]"
										>
											<span class="flex-none grid place-items-center w-11 h-11 rounded-lg"
												:class="_fileGlyphMode(f) === 'slides' ? 'bg-[#FFF4EF]' : (_fileGlyphMode(f) === 'excel' ? 'bg-[#EEFAF1]' : 'bg-[#F6F4FF]')">
												<svg v-if="_fileGlyphMode(f) === 'slides'" width="20" height="20" fill="none" stroke="#D2603A" stroke-width="1.7" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="13" rx="1.5"/><path d="M8 21h8M12 17v4"/></svg>
												<svg v-else-if="_fileGlyphMode(f) === 'excel'" width="20" height="20" fill="none" stroke="#1E9E57" stroke-width="1.7" viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M8 8l8 8M16 8l-8 8"/></svg>
												<svg v-else width="20" height="20" fill="none" stroke="#6D5AE0" stroke-width="1.7" viewBox="0 0 24 24"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><path d="M14 2v6h6"/></svg>
											</span>
											<div class="min-w-0 flex-1">
												<div class="truncate text-[13.5px] font-semibold text-[#1c1e22]">{{ f.filename }}</div>
												<div class="text-[11px] text-gray-400">{{ _fileGlyphMode(f) === 'slides' ? 'Presentation' : (_fileGlyphMode(f) === 'excel' ? 'Workbook' : 'Document') }} &middot; {{ (f.filename || '').split('.').pop().toUpperCase() }}</div>
											</div>
											<button @click="openViewer(f)" title="View" class="flex-none grid place-items-center w-8 h-8 rounded-lg border border-[#E7EAEE] bg-white text-[#6b7280] hover:border-[#C2541E] hover:text-[#C2541E] transition-colors">
												<svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.7" viewBox="0 0 24 24"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/></svg>
											</button>
											<button @click="railDownload('/files/' + f.id + '/content', f.filename)" :title="'Download ' + f.filename" class="flex-none grid place-items-center w-8 h-8 rounded-lg border border-[#E7EAEE] bg-white text-[#6b7280] hover:border-[#C2541E] hover:text-[#C2541E] transition-colors">
												<svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path d="M12 3v12M7 10l5 5 5-5M5 21h14"/></svg>
											</button>
										</div>
									</div>

									<!-- Instruction Suggestions (below thumbs) - show when loading or has suggestions -->
									<div v-if="report?.mode !== 'training' && !((m.completion_blocks || []).some(b => (b as any).phase === 'knowledge_harness')) && ((m.instruction_suggestions && m.instruction_suggestions.length > 0) || m.instruction_suggestions_loading)" class="mt-3">
										<InstructionSuggestions
											:tool-execution="{
												id: `suggestions-${m.id}`,
												tool_name: 'suggest_instructions',
												status: m.instruction_suggestions_loading ? 'running' : 'success',
												result_json: { drafts: m.instruction_suggestions || [] }
											}"
										/>
									</div>
									<div v-if="m.status === 'stopped'" class="text-xs text-gray-500 mt-2 italic">
										<Icon name="heroicons-stop-circle" class="w-4 h-4 inline me-1" />
										Stopped by you
									</div>
									<div v-else-if="m.status === 'error'" class="text-xs text-red-500 mt-2">
										{{ getMessageError(m) || 'An error occurred' }}
									</div>

									<!-- Suggested follow-up questions (under the last system message only) -->
									<div v-if="m.id === lastSystemMessage?.id && report?.mode !== 'training'" class="mt-3">
										<div v-if="(m as any).followups_loading && !awaitingClarify" class="flex flex-col gap-2">
											<div class="flex items-center gap-1.5">
												<Icon name="heroicons-sparkles" class="w-3.5 h-3.5 text-[#C2541E]" />
												<span class="text-[11px] text-gray-500">{{ localizedFollowupsEnabled ? $t('reportView.thinkingFollowUps') : 'Suggesting follow-ups' }}</span>
												<span class="text-[9px] px-1.5 py-0.5 rounded-full bg-[#FBEFE4] text-[#A8330F] font-medium uppercase tracking-wide">fast</span>
											</div>
											<div class="flex flex-wrap gap-2">
												<span class="cai-sk-chip" style="width:120px;height:29px"></span>
												<span class="cai-sk-chip" style="width:96px;height:29px"></span>
												<span class="cai-sk-chip" style="width:140px;height:29px"></span>
											</div>
										</div>
										<div v-else-if="(m as any).followups?.length">
											<div class="text-[11px] text-gray-400 mb-1.5">{{ localizedFollowupsEnabled ? $t('reportView.followUpHeading') : 'Ask a follow-up' }}</div>
											<div class="flex flex-wrap gap-2 dock-followups">
												<button
													v-for="(q, qi) in (m as any).followups"
													:key="qi"
													:title="q"
													:dir="localizedFollowupsEnabled ? 'auto' : undefined"
													class="cursor-pointer px-3 py-1.5 text-xs rounded-full border border-gray-200 bg-gray-50 text-gray-700 hover:bg-[#FBEFE4] hover:border-[#C2541E] transition-colors"
													@click="handleExampleClick(q)"
												>
													{{ q }}
												</button>
											</div>
										</div>
									</div>
								</div>
							</template>
						</div>
					</li>
			</ul>
			<div v-else class="mt-32 fade-in">
				<!-- Training mode empty state -->
				<template v-if="currentPromptMode === 'training'">
					<h1 class="text-4xl mb-4">🎓</h1>
					<h1 class="text-lg font-semibold">{{ $t('reports.trainingEmptyTitle') }}</h1>
					<hr class="my-4">
					<p class="text-gray-500 text-sm"><span class="font-semibold">{{ $t('reports.trainingEmptyTipLabel') }}</span> <br />
						{{ $t('reports.trainingEmptyBody') }}
					</p>
					<div class="mt-4 flex flex-wrap gap-2">
						<button
							v-for="s in ($tm('reports.trainingStarters') as any[])"
							:key="s.title"
							class="px-3 py-1.5 text-xs rounded-full border border-sky-200 bg-sky-50 text-sky-700 hover:bg-sky-100 transition-colors"
							@click="handleExampleClick(s.title === s.prompt ? s.prompt : `${s.title}\n\n${s.prompt}`)"
						>
							{{ s.title }}
						</button>
					</div>
				</template>
				<!-- Chat / deep mode empty state -->
				<template v-else>
					<div class="flex flex-col items-center text-center min-h-[34vh] justify-start pt-6">
						<!-- Home-parity hero: greeting eyebrow + Spectral serif question + subtitle
						     + idle brand wave + readiness caption. Shows ONLY in the no-messages
						     empty state (the same v-else gate as the whole block). -->
						<div class="rhero">
							<p class="rhero-eyebrow">{{ reportGreeting }}{{ reportUserFirstName ? ', ' + reportUserFirstName : '' }}</p>
							<h1 class="rhero-h1">What should we <span class="rhero-h1-em">{{ cleanHomeOn ? 'work on' : 'explore' }}</span> today?</h1>
						</div>
						<!-- Quick-start cards: press -> questions grounded on selected folders/plugins -->
						<div class="mt-6 w-full max-w-3xl">
							<QuickStartCards :dataSourceIds="reportSourceIds" @pick="(t) => (prefillText = t)" />
						</div>
					</div>
				</template>
			</div>
			</template>
			</div>
		</div>

		<!-- Run paused waiting for the user's clarify answer: calm chip, NOT a spinner. -->
		<div v-if="awaitingClarify" class="mx-auto px-4 mt-2 mb-2 max-w-2xl w-full">
			<div class="inline-flex items-center gap-2 text-xs text-gray-500 bg-[#FBFBFC] border border-[#E7EAEE] rounded-full px-3 py-1.5">
				<Icon name="heroicons-clock" class="w-3.5 h-3.5 text-gray-400" />
				<span>Waiting for your answer — run paused</span>
			</div>
		</div>
		<!-- Minimal reconnect banner while polling after refresh (bottom, above prompt) -->
		<div v-else-if="isPolling" class="mx-auto px-4 mt-2 mb-2 max-w-2xl w-full">
			<div class="text-xs text-gray-500 flex items-center">
				<Spinner class="w-3 h-3 me-2 text-gray-400" />
				<span class="poll-shimmer">Loading… showing recent progress</span>
			</div>
		</div>
		<div v-if="report.report_type === 'test'" class="mx-auto px-4 mt-2 mb-2 max-w-2xl w-full">
			<div class="text-xs text-gray-500 flex items-center">
				<span class="text-xs">
					<span class="font-medium bg-yellow-100 text-yellow-800 px-2 py-1 rounded-md">Note
						This report is a report generated from a test run
					</span>
					</span>
				</div>
			</div>
		<div v-if="report.external_platform?.platform_type === 'mcp'" class="mx-auto px-4 mt-2 mb-2 max-w-2xl w-full">
			<div class="text-xs flex items-center">
				<span class="font-medium bg-[#F5F6F8] text-[#A8330F] px-3 py-2 rounded-md flex items-center gap-2">
					<img src="/icons/mcp.png" class="h-4 w-4" />
					<span>This session was created via MCP. The conversation reflects tool calls made by an external AI assistant. You can view the generated data and visualizations above.</span>
				</span>
			</div>
		</div>
		<div v-if="report.external_platform?.platform_type === 'slack'" class="mx-auto px-4 mt-2 mb-2 max-w-2xl w-full">
			<div class="text-xs flex items-center">
				<span class="font-medium bg-[#F5F6F8] text-[#A8330F] px-3 py-2 rounded-md flex items-center gap-2">
					<img src="/icons/slack.png" class="h-4 w-4" />
					<span>This session was created via Slack.</span>
				</span>
			</div>
		</div>
		<div v-if="report.external_platform?.platform_type === 'teams'" class="mx-auto px-4 mt-2 mb-2 max-w-2xl w-full">
			<div class="text-xs flex items-center">
				<span class="font-medium bg-[#F5F6F8] text-[#A8330F] px-3 py-2 rounded-md flex items-center gap-2">
					<img src="/icons/teams.png" class="h-4 w-4" />
					<span>This session was created via Microsoft Teams.</span>
				</span>
			</div>
		</div>
		<div v-if="report.external_platform?.platform_type === 'excel' && !isExcel" class="mx-auto px-4 mt-2 mb-2 max-w-2xl w-full">
			<div class="text-xs flex items-center">
				<span class="font-medium bg-green-50 text-green-700 px-3 py-2 rounded-md flex items-center gap-2">
					<img src="/data_sources_icons/excel.png" class="h-4 w-4" />
					<span>This session was created via Excel.</span>
				</span>
			</div>
		</div>
		<!-- Prompt box (in normal flow at the bottom of the left column) -->
		<div class="shrink-0 bg-[#FBFBFC] pt-1 pb-1">
			<!-- Persistent run-status strip: pulsing dot + shimmer label + live m:ss
			     elapsed, docked just above the composer so progress stays in view even
			     when the message thread is scrolled up (upstream #684). Shows for the
			     whole in-progress run and the post-run build/decision phases; the elapsed
			     counter resumes after a mid-run refresh (derives start from the
			     in-progress completion's created_at). Fades out when the run ends. -->
			<Transition name="fade">
			<div v-if="runActive || autoBuilding || decisionForming" class="dock-thinking mx-auto w-full px-4 max-w-2xl mb-2">
				<div class="flex items-center gap-2.5 px-3.5 py-2 rounded-xl border border-[#EFE3D5] bg-gradient-to-b from-[#FCF4EC] to-[#FBFBFC] text-[13px] text-[#6b7280]">
					<span class="dock-dot" aria-hidden="true"></span>
					<span class="cai-wave" aria-hidden="true"><svg viewBox="0 0 40 18" preserveAspectRatio="none"><path class="wv wv1" d="M0 9 Q5 3 10 9 T20 9 T30 9 T40 9" stroke="#D67037"/><path class="wv wv2" d="M0 9 Q5 15 10 9 T20 9 T30 9 T40 9" stroke="#C2541E" style="opacity:.55"/></svg></span>
					<span class="ui-serif font-medium text-[#262a30] truncate cc-shimmer">{{ autoBuilding ? 'Building a dashboard from your data…' : (decisionForming ? 'Forming the decision…' : 'Thinking…') }}</span>
					<span class="ml-auto flex-none tabular-nums text-[11.5px] text-[#9aa0aa]">{{ runElapsedLabel }}</span>
				</div>
			</div>
			</Transition>
			<!-- HYBRID_QUEUE_STEER: transient "⚡ Steered" acks + parked-prompt chips,
			     docked just under the thinking indicator and above the composer. -->
			<div v-if="queueSteerEnabled && (steerAcks.length || queuedPrompts.length)" class="dock-thinking mx-auto w-full px-4 max-w-2xl mb-2 flex flex-col gap-1.5">
				<div v-if="steerAcks.length" class="flex flex-wrap items-center gap-1.5">
					<span
						v-for="(a, i) in steerAcks"
						:key="'ack-' + i"
						class="inline-flex items-center gap-1 max-w-full px-2 py-1 rounded-full text-[11.5px] text-[#A8330F] bg-[#FBEBDD] border border-[#EFD8C4]"
					>
						<span class="flex-none">⚡ Steered:</span>
						<span class="truncate">{{ a }}</span>
					</span>
				</div>
				<div v-if="queuedPrompts.length" class="flex flex-wrap items-center gap-1.5">
					<span class="text-[10px] font-bold uppercase tracking-wide text-[#9aa0aa] flex-none">Next</span>
					<span
						v-for="q in queuedPrompts"
						:key="q.id"
						class="inline-flex items-center gap-1 max-w-[16rem] px-2 py-1 rounded-full text-[11.5px] text-[#6b7280] bg-[#F5F6F8] border border-[#E7EAEE]"
					>
						<span class="truncate">{{ q.content }}</span>
						<button
							type="button"
							class="flex-none text-gray-400 hover:text-gray-700 leading-none"
							title="Remove from queue"
							@click="removeQueuedPrompt(q.id)"
						>×</button>
					</span>
				</div>
			</div>
			<div :class="['mx-auto w-full', isExcel ? 'px-0' : (chatWidthTieredEnabled ? 'px-0 max-w-none sm:px-6 lg:px-10 sm:max-w-[1040px]' : 'px-0 max-w-none sm:px-6 lg:px-10 sm:max-w-2xl')]">
				<!-- Slide-workspace composer framing: PromptBoxV2 owns its own placeholder
				     (i18n, internal), so we surface the slide-scoped intent as a hint chip
				     above the same composer — the agent can already edit/analyze the deck. -->
				<div v-if="slidesFocus" class="flex items-center gap-1.5 mb-1.5 text-[12px] text-[#6b7280]">
					<Icon name="heroicons:presentation-chart-bar" class="w-3.5 h-3.5 text-[#C2541E] flex-none" />
					<span>Ask to edit a slide or analyze the deck&hellip;</span>
				</div>
				<!-- Cowork approval gate: floating card stack asking the user to Allow/Deny
				     a gated tool the agent paused on (backend blocks until answered). -->
				<div v-if="pendingApprovals.length" class="flex flex-col gap-2 mb-2">
					<div
						v-for="card in pendingApprovals"
						:key="card.id"
						class="rounded-xl border border-[#E7EAEE] bg-[#FBF1E2] px-3.5 py-2.5"
					>
						<div class="flex items-center gap-2 mb-1">
							<span class="text-[12px] font-semibold text-[#A8330F]">Approval needed</span>
							<span
								v-if="card.outward"
								class="text-[10px] font-medium px-1.5 py-0.5 rounded-full bg-[#FBEBDD] text-[#B4772E] border border-[#E7EAEE]"
							>outward</span>
							<span
								v-else
								class="text-[10px] font-medium px-1.5 py-0.5 rounded-full bg-[#FBEBDD] text-[#8A7A66] border border-[#E7EAEE]"
							>action</span>
						</div>
						<p class="text-[13px] text-[#262a30] leading-snug">{{ card.summary }}</p>
						<p class="text-[11px] text-[#9aa0aa] mt-0.5">Tool: {{ card.tool }}</p>
						<div class="flex items-center gap-2 mt-2 flex-wrap">
							<button
								type="button"
								:disabled="card.resolving"
								class="px-3 py-1 rounded-lg text-[12px] font-medium text-white bg-[#C2541E] hover:bg-[#A8330F] disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
								@click="respondApproval(card.id, true, card.always)"
							>Allow</button>
							<button
								type="button"
								:disabled="card.resolving"
								class="px-3 py-1 rounded-lg text-[12px] font-medium text-[#A8330F] bg-white border border-[#E7EAEE] hover:bg-[#FBEBDD] disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
								@click="respondApproval(card.id, false)"
							>Deny</button>
							<label class="ml-auto flex items-center gap-1.5 text-[11px] text-[#9aa0aa] cursor-pointer">
								<input type="checkbox" v-model="card.always" class="accent-[#C2541E]" /> Always allow this tool for this run
							</label>
						</div>
					</div>
				</div>
				<PromptBoxV2
					ref="promptBoxRef"
					:report_id="report_id"
					:initialSelectedDataSources="report?.data_sources || []"
					:reportDataSources="report?.data_sources || []"
					:initialMode="report?.mode || 'chat'"
					:textareaContent="prefillText"
					:latestInProgressCompletion="runActive ? {} : undefined"
					:isStopping="false"
					:queryList="queryList"
					:scheduledPrompts="scheduledPrompts"
					:trainingInstructions="summaryInstructions"
						:pendingTrainingBuild="pendingTrainingBuild"
						:pendingTrainingBuildDiff="pendingTrainingBuildDiff"
						:isPublishingBuild="isPublishingBuild"
						@approveTrainingBuild="onApproveTrainingBuild"
						@discardTrainingBuild="onDiscardTrainingBuild"
						@discardTrainingInstruction="onDiscardTrainingInstruction"
					:hasArtifacts="hasArtifacts"
					:compact="isExcel"
					:queueSteerActive="queueSteerEnabled && runActive"
					@submitCompletion="onSubmitCompletion"
					@queue="onQueue"
					@steer="onSteer"
					@stopGeneration="abortStream"
					@viewDashboard="() => { if (isMobile) { mobileView = 'dashboard'; } else { if (!isSplitScreen) toggleSplitScreen(); setPanelView('artifact', true); } }"
					@scrollToMessage="scrollToMessage"
					@editScheduledPrompt="editScheduledPrompt"
					@editTrainingInstruction="editTrainingInstruction"
					@openInstructions="() => { if (isMobile) { mobileView = 'agent'; } else { if (!isSplitScreen) toggleSplitScreen(); setPanelView('agent', true); } }"
					@update:selectedDataSources="onAgentPickerChange"
					@binding-updated="onBindingUpdated"
					@update:mode="(m: any) => currentPromptMode = m"
					@update:learnFromChat="onLearnFromChatChange"
					@deleteScheduledPrompt="deleteScheduledPrompt"
					@toggleScheduledPrompt="toggleScheduledPromptActive"
					@scheduledPromptSaved="loadScheduledPrompts"
					:showContextIndicator="showContextIndicator"
				/>
			</div>
		</div>
		</template>
		<!-- Training instruction edit modal -->
		<InstructionModalComponent
			v-model="showTrainingInstructionModal"
			:instruction="editingTrainingInstruction"
			:initial-type="'global'"
			@instruction-saved="showTrainingInstructionModal = false"
		/>
		<!-- Edit scheduled prompt modal -->
		<ScheduledPromptModal
			v-model="showEditScheduledPromptModal"
			:reportId="report_id"
			:scheduledPrompt="editingScheduledPrompt"
			:initialDataSources="report?.data_sources || []"
			@saved="loadScheduledPrompts"
		/>
	</div>
		</template>
		<template #right-header>
			<!-- FIX 1 (Option A): compact icon+label tabs (shortened labels),
			     icon-only Auto toggle, ✕ pinned far right. Tab group can scroll
			     horizontally (hidden scrollbar) so it never wraps; Auto + ✕ stay
			     fixed. -->
			<!-- Real product-icon tabs (icon-only, hover/native title = label).
			     Gradient defs declared once below, referenced by url(#id). -->
			<svg width="0" height="0" class="absolute" aria-hidden="true"><defs>
				<radialGradient id="ppO" cx="35%" cy="30%" r="80%"><stop offset="0%" stop-color="#FFA25B"/><stop offset="55%" stop-color="#F36C3D"/><stop offset="100%" stop-color="#D24726"/></radialGradient>
				<linearGradient id="ppP" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#CA4C2C"/><stop offset="100%" stop-color="#B7472A"/></linearGradient>
				<linearGradient id="xlG" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#21A366"/><stop offset="100%" stop-color="#185C37"/></linearGradient>
				<linearGradient id="pbiY" x1="0" y1="1" x2="0" y2="0"><stop offset="0%" stop-color="#E6AE48"/><stop offset="100%" stop-color="#F2C811"/></linearGradient>
				<linearGradient id="tblB" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#3B82F6"/><stop offset="100%" stop-color="#1E40AF"/></linearGradient>
				<linearGradient id="agV" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#8B5CF6"/><stop offset="50%" stop-color="#6366F1"/><stop offset="100%" stop-color="#22D3EE"/></linearGradient>
				<linearGradient id="acR" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#F59E0B"/><stop offset="100%" stop-color="#EF4444"/></linearGradient>
			</defs></svg>
			<!-- Slide-workspace header: in slidesFocus mode the deck owns the panel,
			     so we hide the confusing tab strip and show a clean "Edit & analyze
			     slides" label instead. Close ✕ + expand control (further right) stay. -->
			<div v-if="slidesFocus" class="flex items-center gap-1.5 min-w-0 ps-1">
				<svg width="18" height="18" viewBox="0 0 48 48" class="flex-none"><circle cx="27" cy="21" r="15" fill="url(#ppO)"/><rect x="6" y="17" width="22" height="22" rx="5" fill="url(#ppP)"/><path d="M12 22h6.5a4 4 0 0 1 0 8H15v4h-3V22zm3 3v2.5h3.2a1.25 1.25 0 0 0 0-2.5H15z" fill="#fff"/></svg>
				<span class="text-sm font-semibold text-[#1c1e22] truncate">Edit &amp; analyze slides</span>
			</div>
			<div v-else class="flex items-center gap-0.5 min-w-0">
				<button
					@click="setPanelView('studio', true)"
					class="tabico relative flex items-center justify-center w-9 h-8 rounded-lg transition-colors cursor-pointer focus:outline-none focus-visible:ring-1 focus-visible:ring-[#C2541E] hover:bg-gray-100"
					:class="rightPanelView === 'studio' ? 'bg-[#F5F6F8]' : ''"
				>
					<svg width="19" height="19" viewBox="0 0 48 48" class="flex-none"><path d="M24 6l4 12 12 4-12 4-4 12-4-12-12-4 12-4z" fill="#C2541E"/></svg>
					<span class="ttip">Studio</span>
				</button>
				<button
					@click="setPanelView('summary', true)"
					class="tabico relative flex items-center justify-center w-9 h-8 rounded-lg transition-colors cursor-pointer focus:outline-none focus-visible:ring-1 focus-visible:ring-[#C2541E] hover:bg-gray-100"
					:class="rightPanelView === 'summary' ? 'bg-gray-100' : ''"
				>
					<svg width="19" height="19" viewBox="0 0 48 48" class="flex-none"><rect x="6" y="8" width="36" height="32" rx="5" fill="url(#tblB)"/><rect x="6" y="8" width="36" height="9" rx="5" fill="#1E3A8A"/><g stroke="#fff" stroke-width="1.6" opacity=".9"><path d="M6 24h36M6 32h36M18 17v23M30 17v23"/></g></svg>
					<span class="ttip">{{ $t('reportView.tabSummary') }}</span>
				</button>
				<button
					@click="setPanelView('artifact', true)"
					class="tabico relative flex items-center justify-center w-9 h-8 rounded-lg transition-colors cursor-pointer focus:outline-none focus-visible:ring-1 focus-visible:ring-[#C2541E] hover:bg-gray-100"
					:class="rightPanelView === 'artifact' || rightPanelView === 'grid' ? 'bg-gray-100' : ''"
				>
					<svg width="19" height="19" viewBox="0 0 48 48" class="flex-none"><rect x="9" y="20" width="7" height="20" rx="2.5" fill="url(#pbiY)"/><rect x="20" y="10" width="7" height="30" rx="2.5" fill="url(#pbiY)"/><rect x="31" y="26" width="7" height="14" rx="2.5" fill="url(#pbiY)"/></svg>
					<span class="ttip">Dashboard</span>
				</button>
				<button
					@click="setPanelView('agent', true)"
					class="tabico relative flex items-center justify-center w-9 h-8 rounded-lg transition-colors cursor-pointer focus:outline-none focus-visible:ring-1 focus-visible:ring-[#C2541E] hover:bg-gray-100"
					:class="rightPanelView === 'agent' ? 'bg-gray-100' : ''"
				>
					<svg width="19" height="19" viewBox="0 0 48 48" class="flex-none"><path d="M24 7c4 0 6 3 7 7s4 6 8 7c-4 1-6 3-7 7s-3 7-8 8c1-4-1-7-4-9s-7-2-9 1c0-5 2-7 6-9s7-5 7-12z" fill="url(#agV)"/></svg>
					<span class="ttip">{{ currentAgents.length > 1 ? $t('reportView.tabAgents') : (currentAgents[0]?.name || $t('reportView.tabAgent')) }}</span>
				</button>
				<!-- Legacy Slides + Excel tab icons removed: decks/xlsx/docx now render as
				     files in the "Past outputs from this agent" folder (single-artifact flow). -->
				<!-- Review inbox: "what this chat learned" — a first-class tab in the
				     switcher (was a floating pill jammed over the toolbar). Opens the drawer. -->
				<button
					v-if="continuousTrainingEnabled && trainingInboxEnabled"
					@click="showTrainingInbox = true"
					class="tabico relative flex items-center justify-center w-9 h-8 rounded-lg transition-colors cursor-pointer focus:outline-none focus-visible:ring-1 focus-visible:ring-[#C2541E] hover:bg-gray-100"
				>
					<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="#C2541E" stroke-width="1.7"><path d="M4 13h4l1.5 2.5h5L16 13h4M6 5h12l2 8v5a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-5z"/></svg>
					<span
						v-if="trainingInboxTotal"
						class="absolute -top-0.5 -end-0.5 min-w-[15px] h-[15px] px-1 grid place-items-center text-[9px] font-bold rounded-full bg-[#C2541E] text-white leading-none"
					>{{ trainingInboxTotal }}</span>
					<span class="ttip">Review</span>
				</button>
			</div>
			<!-- Dashboard ⇄ Explore toggle: OPT-IN switch, shown ONLY on the
			     dashboard panel when an Explore artifact exists. Classic React
			     dashboard is the default (exploreView=false); flip to Explore. -->
			<div
				v-if="!slidesFocus && rightPanelView === 'artifact' && exploreUiEnabled && pageMetricsView"
				class="ms-2 flex-none inline-flex items-center rounded-lg border border-[#E7EAEE] bg-white p-0.5"
			>
				<button
					@click="exploreView = false"
					title="Classic dashboard"
					class="px-2 py-0.5 text-xs font-medium rounded-md transition-colors cursor-pointer focus:outline-none"
					:class="!exploreView ? 'bg-[#F5F6F8] text-[#8B4427]' : 'text-gray-500 hover:text-gray-700'"
				>▦ Dashboard</button>
				<button
					@click="exploreView = true"
					title="Explore workbench"
					class="px-2 py-0.5 text-xs font-medium rounded-md transition-colors cursor-pointer focus:outline-none"
					:class="exploreView ? 'bg-[#F5F6F8] text-[#8B4427]' : 'text-gray-500 hover:text-gray-700'"
				>⌂ Explore</button>
			</div>
			<!-- Canvas refine chips (Reformat / Add drilldown / Explain movers) removed —
			     redundant with the chat composer; refine by asking in chat. -->

			<!-- Version history / rewind (HYBRID_ARTIFACT_REWIND) — popover of past
			     dashboard versions with restore. Fail-soft. -->
			<div v-if="artifactRewindEnabled && rightPanelView === 'artifact'" class="relative ms-1 flex-none">
				<button
					@click="toggleArtifactHistory"
					title="Version history"
					class="inline-flex items-center gap-1 px-2 py-0.5 text-[11px] font-medium rounded-md border border-[#E7EAEE] text-[#565b64] bg-white hover:bg-[#EEF0F3] transition-colors cursor-pointer focus:outline-none"
				>
					<Icon name="heroicons:clock" class="w-3.5 h-3.5" />
					History
				</button>
				<div
					v-if="showArtifactHistory"
					class="absolute right-0 top-full mt-1 z-30 w-64 max-h-72 overflow-y-auto rounded-lg border border-[#E7EAEE] bg-white shadow-lg p-1.5 text-left"
				>
					<div v-if="artifactHistoryError" class="px-2 py-1.5 text-[11px] text-gray-400">couldn't load history</div>
					<div v-else-if="artifactHistoryLoading" class="px-2 py-1.5 text-[11px] text-gray-400">Loading…</div>
					<div v-else-if="!artifactVersions.length" class="px-2 py-1.5 text-[11px] text-gray-400">No previous versions.</div>
					<ul v-else class="space-y-0.5">
						<li
							v-for="v in artifactVersions"
							:key="v.id || v.version_id || v.version"
							class="flex items-center justify-between gap-2 px-2 py-1 rounded-md hover:bg-[#F5F6F8]"
						>
							<span class="flex items-center gap-1.5 min-w-0">
								<span class="text-[11px] font-medium text-[#1c1e22]">v{{ v.version ?? v.version_number ?? '?' }}</span>
								<span class="text-[10px] text-gray-400 truncate">{{ artifactVersionTime(v) }}</span>
							</span>
							<span v-if="v.is_current || v.current" class="flex-none text-[9px] font-bold uppercase px-1 py-0.5 rounded bg-[#F5F6F8] text-[#8B4427]">current</span>
							<button
								v-else
								@click="restoreArtifactVersion(v)"
								class="flex-none text-[10px] font-medium px-1.5 py-0.5 rounded border border-[#E7EAEE] text-[#8B4427] hover:bg-[#EEF0F3] transition-colors cursor-pointer focus:outline-none"
							>Restore</button>
						</li>
					</ul>
				</div>
			</div>
			<!-- Dashboard-first: quick switch back to chat-first from the panel header. -->
			<button
				v-if="dashboardFirst && !isMobile"
				@click="exitDashboardFirst"
				title="Switch to chat-first layout"
				class="ms-auto flex-none inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium rounded-lg border border-[#E7EAEE] text-[#1c1e22] bg-white hover:bg-[#EEF0F3] transition-colors cursor-pointer focus:outline-none focus-visible:ring-1 focus-visible:ring-[#C2541E]"
			>
				<Icon name="heroicons:chat-bubble-left-right" class="w-3.5 h-3.5" />
				Chat-first
			</button>
			<!-- Auto-pilot toggle: icon-only bolt (filled when on, slashed/outline
			     when off), pinned after the tab group. -->
			<button
				@click="toggleAutoPilot"
				:title="autoPilotPanel ? 'Auto-pilot on: panel follows the run. Click to turn off.' : 'Auto-pilot off: manual panel. Click to turn on.'"
				aria-label="Auto-pilot"
				class="ms-auto flex-none flex items-center justify-center w-7 h-7 rounded-lg transition-colors cursor-pointer focus:outline-none focus-visible:ring-1 focus-visible:ring-[#C2541E]"
				:class="autoPilotPanel ? 'text-[#8B4427] bg-[#F5F6F8]' : 'text-gray-400 hover:text-gray-600 hover:bg-gray-100'"
			>
				<Icon :name="autoPilotPanel ? 'heroicons:bolt' : 'heroicons:bolt-slash'" class="w-3.5 h-3.5" />
			</button>
			<!-- ✕ close pinned to the far right, visually separated from the tabs. -->
			<button
				@click="userClosedPanel = true; toggleSplitScreen()"
				aria-label="Close panel"
				class="flex-none ms-1 p-1 rounded hover:bg-gray-100 text-gray-400 hover:text-gray-600 transition-colors cursor-pointer focus:outline-none focus-visible:ring-1 focus-visible:ring-[#C2541E]"
			>
				<Icon name="heroicons:x-mark" class="w-4 h-4" />
			</button>
		</template>
		<template #right>
			<!-- Studio launcher (compact: output cards on top + slim live panel below) -->
			<div v-if="rightPanelView === 'studio'" class="h-full overflow-y-auto">

				<!-- ============================================================
				     COWORK PANEL (HYBRID_COWORK_PANEL ON) — Claude-Cowork look.
				     Create/Activity toggle · NOW · numbered PROGRESS plan with
				     live auto-scrolling sub-steps · Working-folders tree · Context.
				     ============================================================ -->
				<template v-if="coworkEnabled">
					<div class="p-3">
						<!-- ============ MERGED PANEL (Option A): Create grid on top, Activity below — no tabs ============ -->
						<div>
							<div class="flex items-center gap-2 mb-1.5">
								<span class="text-[10px] font-bold uppercase tracking-wide text-gray-400">Make an output</span>
								<span class="h-px flex-1 bg-gray-100"></span>
								<span class="text-[9px] text-gray-400">tap &rarr; generate</span>
							</div>
							<div class="grid grid-cols-3 gap-1.5 max-w-[348px]">
								<button @click="openOutputModal('dashboard', () => handleExampleClick('Build a dashboard for: ' + (lastUserQuestion || report?.title || 'this data')))" class="relative text-left rounded-lg border border-gray-200 p-2 bg-[#F4F7FF] transition cursor-pointer hover:-translate-y-px hover:shadow-md hover:border-[#d9c4b6]">
									<span class="absolute top-1.5 right-1.5 text-[8px] font-bold leading-none px-1 py-0.5 rounded bg-blue-100 text-blue-700">AI</span>
									<svg width="15" height="15" fill="none" stroke="#3B6FE0" stroke-width="1.9" viewBox="0 0 24 24"><rect x="3" y="11" width="4" height="9"/><rect x="10" y="6" width="4" height="14"/><rect x="17" y="3" width="4" height="17"/></svg>
									<div class="mt-1.5 text-[10.5px] font-semibold text-[#2C53A8] leading-tight">Dashboard</div>
								</button>
								<button @click="openOutputModal('report', () => handleExampleClick('Write a narrative report with key findings for: ' + (lastUserQuestion || report?.title || 'this data')))" class="relative text-left rounded-lg border border-gray-200 p-2 bg-[#F6F4FF] transition cursor-pointer hover:-translate-y-px hover:shadow-md hover:border-[#d9c4b6]">
									<span class="absolute top-1.5 right-1.5 text-[8px] font-bold leading-none px-1 py-0.5 rounded bg-violet-100 text-violet-700">AI</span>
									<svg width="15" height="15" fill="none" stroke="#7A5CD0" stroke-width="1.8" viewBox="0 0 24 24"><path d="M6 3h9l5 5v13H6z"/><path d="M15 3v5h5"/></svg>
									<div class="mt-1.5 text-[10.5px] font-semibold text-[#5A41A8] leading-tight">Report</div>
								</button>
								<button @click="openOutputModal('slides', () => setPanelView('slides', true))" class="relative text-left rounded-lg border border-gray-200 p-2 bg-[#FFF4EF] transition cursor-pointer hover:-translate-y-px hover:shadow-md hover:border-[#d9c4b6]">
									<span class="absolute top-1.5 right-1.5 text-[8px] font-bold leading-none px-1 py-0.5 rounded bg-[#FEE9DF] text-[#C2541E]">PPT</span>
									<svg width="15" height="15" fill="none" stroke="#D2603A" stroke-width="1.8" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="13" rx="1.5"/><path d="M8 21h8M12 17v4"/></svg>
									<div class="mt-1.5 text-[10.5px] font-semibold text-[#C2541E] leading-tight">Slides</div>
								</button>
								<button v-if="deepAnalysisEnabled" @click="runDeepAnalysis()" class="relative text-left rounded-lg border border-gray-200 p-2 bg-[#FFF6EC] transition cursor-pointer hover:-translate-y-px hover:shadow-md hover:border-[#d9c4b6]">
									<span class="absolute top-1.5 right-1.5 text-[8px] font-bold leading-none px-1 py-0.5 rounded bg-[#FBEFE4] text-[#C2541E]">DEEP</span>
									<svg width="15" height="15" fill="none" stroke="#C2541E" stroke-width="1.8" viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/><path d="M11 8v6M8 11h6"/></svg>
									<div class="mt-1.5 text-[10.5px] font-semibold text-[#C2541E] leading-tight">Deep Analysis</div>
								</button>
								<button @click="openOutputModal('excel', () => setPanelView('excel', true))" class="relative text-left rounded-lg border border-gray-200 p-2 bg-[#EEFAF1] transition cursor-pointer hover:-translate-y-px hover:shadow-md hover:border-[#d9c4b6]">
									<span class="absolute top-1.5 right-1.5 text-[8px] font-bold leading-none px-1 py-0.5 rounded bg-[#D8F3E1] text-[#157A43]">XLS</span>
									<svg width="15" height="15" fill="none" stroke="#1E9E57" stroke-width="1.8" viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M8 8l8 8M16 8l-8 8"/></svg>
									<div class="mt-1.5 text-[10.5px] font-semibold text-[#157A43] leading-tight">Excel</div>
								</button>
							</div>
						</div>

						<!-- ================= QUIET RAIL v2 (HYBRID_QUIET_RAIL) =================
						     Flat, card-less list. Hairline-separated <details> rows, no boxes.
						     Sits after the untouched Make-an-output grid. -->
						<template v-if="quietRailEnabled">
						<div class="mt-2">

							<!-- 1 · PROGRESS -->
							<details class="border-t border-[#E7EAEE]" open>
								<summary class="flex items-center gap-2 py-2.5 cursor-pointer select-none">
									<svg class="chev flex-none" width="11" height="11" fill="none" stroke="#9aa1ac" stroke-width="2.4" viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg>
									<span class="text-[13.5px] font-medium text-[#1c1e22]">Progress</span>
									<span class="ms-auto flex items-center gap-1.5 min-w-0">
										<span class="w-1.5 h-1.5 rounded-full flex-none" :class="(activityNow || runActive) ? 'bg-[#C2541E] animate-pulse' : 'bg-gray-300'"></span>
										<span class="text-[11.5px] text-gray-500 truncate max-w-[130px]">{{ activityNowLabel }}</span>
									</span>
								</summary>
								<div class="pb-3 pl-[19px] pr-1">
									<!-- plan steps -->
									<ul v-if="activityPlan.length" class="list-none m-0 p-0 space-y-1">
										<li v-for="(task, idx) in activityPlan" :key="'qr-plan-' + idx" class="flex items-start gap-2 text-[12px]">
											<span class="flex-none mt-0.5 w-3.5 grid place-items-center">
												<svg v-if="coworkTaskState(task, idx) === 'done'" width="12" height="12" fill="none" stroke="#15803d" stroke-width="2.6" viewBox="0 0 24 24"><path d="M20 6L9 17l-5-5"/></svg>
												<span v-else-if="coworkTaskState(task, idx) === 'run'" class="w-2.5 h-2.5 rounded-full border-2 border-[#C2541E] border-t-transparent animate-spin"></span>
												<span v-else class="w-2 h-2 rounded-full border border-gray-300"></span>
											</span>
											<span class="flex-1" :class="coworkTaskState(task, idx) === 'done' ? 'text-gray-400 line-through' : (coworkTaskState(task, idx) === 'run' ? 'font-semibold text-[#2b313a]' : 'text-[#2b313a]')">{{ task.title }}</span>
										</li>
									</ul>
									<div v-else-if="activeSteps.length" class="space-y-1 text-[12px]">
										<div v-for="s in activeSteps" :key="'qr-step-' + s.id" class="flex items-center gap-2">
											<span class="w-1.5 h-1.5 rounded-full flex-none" :class="coworkSubDotClass(s)"></span>
											<span class="truncate" :class="s.status === 'done' ? 'text-gray-400' : 'text-[#2b313a]'">{{ s.title }}</span>
										</div>
									</div>
									<div v-else class="text-[12px] text-gray-400">{{ runActive ? 'Warming up…' : 'No steps yet for this run.' }}</div>

									<!-- progress bar -->
									<div v-if="activityPlan.length" class="mt-2 h-1 bg-[#F5F6F8] rounded-full overflow-hidden">
										<div class="h-full bg-[#C2541E] transition-all" :style="{ width: coworkProgressPct + '%' }"></div>
									</div>

									<!-- workers -->
									<template v-if="teamAgents.length">
										<div class="my-2 border-t border-dashed border-[#E7EAEE]"></div>
										<div v-for="a in teamAgents" :key="'qr-w-' + a.key" class="py-0.5">
											<div class="flex items-center gap-2 text-[12px]">
												<span class="flex-none grid place-items-center w-5 h-5 rounded bg-[#FBEFE4] text-[10px]">&#9638;</span>
												<span class="flex-1 min-w-0 truncate text-[#3b4250]">{{ a.name }}<span v-if="a.department" class="ml-1 text-[10px] text-gray-400">&middot; {{ a.department }}</span></span>
												<span v-if="a.status === 'running'" class="flex items-center gap-1 text-[10px] font-bold text-[#b45309] flex-none"><span class="w-1.5 h-1.5 rounded-full bg-[#C2541E] animate-pulse"></span>running</span>
												<span v-else-if="a.status === 'spawning'" class="text-[10px] font-bold text-[#6C5CE0] flex-none">spawning</span>
												<span v-else-if="a.status === 'done'" class="text-[10px] font-bold text-[#15803d] flex-none">done</span>
											</div>
											<div v-if="(a.skills || []).length" class="flex flex-wrap gap-1 mt-1 pl-7">
												<span v-for="sk in a.skills" :key="'qr-sk-' + sk" class="inline-flex items-center gap-1 text-[9px] font-semibold px-1.5 py-0.5 rounded bg-white border border-[#EAD8CD] text-[#A8481A]"><span class="w-1 h-1 rounded-full bg-[#C2541E]"></span>{{ sk }}</span>
											</div>
										</div>
									</template>
								</div>
							</details>

							<!-- 2 · WORKING FOLDER -->
							<details class="border-t border-[#E7EAEE]">
								<summary class="flex items-center gap-2 py-2.5 cursor-pointer select-none">
									<svg class="chev flex-none" width="11" height="11" fill="none" stroke="#9aa1ac" stroke-width="2.4" viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg>
									<span class="text-[13.5px] font-medium text-[#1c1e22]">Working folder</span>
									<span v-if="quietRailFileCount" class="ms-auto text-[11.5px] text-gray-400 tabular-nums">{{ quietRailFileCount }}</span>
								</summary>
								<div class="pb-3 pl-[19px] pr-1">
									<!-- PROJECT FOLDER (folder-launched chat: the real context) -->
									<template v-if="reportProject">
										<div class="text-[10px] font-bold uppercase tracking-wide text-gray-400 mb-1">Folder</div>
										<div @click="navigateTo('/projects/' + reportProject.id)" class="flex items-center gap-2 rounded-lg px-1.5 py-1.5 hover:bg-white cursor-pointer">
											<span class="flex-none grid place-items-center w-7 h-7 rounded-md bg-[#FFF7ED]">
												<svg width="15" height="15" fill="none" stroke="#C2541E" stroke-width="1.8" viewBox="0 0 24 24"><path d="M3 7a2 2 0 012-2h4l2 2h8a2 2 0 012 2v8a2 2 0 01-2 2H5a2 2 0 01-2-2V7z"/></svg>
											</span>
											<div class="min-w-0 flex-1">
												<div class="truncate text-[12px] font-semibold text-[#3b4250]">{{ reportProject.name || 'Project' }}</div>
												<div class="text-[10px] text-gray-400">project folder<span v-if="reportProject.file_count"> &middot; {{ reportProject.file_count }} files</span></div>
											</div>
										</div>
									</template>
									<!-- OUTPUTS (deliverables the agent produced — what users came for) -->
									<div v-if="reportArtifacts.length || docOutputGroups.length" class="text-[10px] font-bold uppercase tracking-wide text-gray-400 mb-1">Outputs</div>
									<!-- generated artifacts -->
									<div v-for="a in reportArtifacts" :key="'qr-art-' + a.id" class="group flex items-center gap-2 rounded-lg px-1.5 py-1.5 hover:bg-white">
										<span class="flex-none grid place-items-center w-7 h-7 rounded-md" :class="a.mode === 'slides' ? 'bg-[#FFF4EF]' : 'bg-[#F4F7FF]'">
											<svg v-if="a.mode === 'slides'" width="15" height="15" fill="none" stroke="#D2603A" stroke-width="1.8" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="13" rx="1.5"/><path d="M8 21h8M12 17v4"/></svg>
											<svg v-else width="15" height="15" fill="none" stroke="#3B6FE0" stroke-width="1.9" viewBox="0 0 24 24"><rect x="3" y="11" width="4" height="9"/><rect x="10" y="6" width="4" height="14"/><rect x="17" y="3" width="4" height="17"/></svg>
										</span>
										<div class="min-w-0 flex-1">
											<div class="truncate text-[12px] font-semibold text-[#3b4250]">{{ a.title || 'Untitled' }}</div>
											<div class="text-[10px] text-gray-400">{{ a.mode === 'slides' ? 'Presentation' : 'Dashboard' }} &middot; output</div>
										</div>
										<div class="flex-none flex items-center gap-1 opacity-0 group-hover:opacity-100 transition">
											<button @click="handleOpenArtifact({ artifactId: a.id })" title="View" class="grid place-items-center w-6 h-6 rounded-md border border-gray-200 bg-white text-gray-500 hover:border-[#C2541E] hover:text-[#C2541E]"><svg width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.7" viewBox="0 0 24 24"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/></svg></button>
											<button v-if="a.mode === 'slides'" @click="railDownload('/artifacts/' + a.id + '/export/pptx', (a.title || 'slides') + '.pptx')" title="Download PPTX" class="grid place-items-center w-6 h-6 rounded-md border border-gray-200 bg-white text-gray-500 hover:border-[#C2541E] hover:text-[#C2541E]"><svg width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path d="M12 3v12M7 10l5 5 5-5M5 21h14"/></svg></button>
										</div>
									</div>
									<!-- produced documents (grouped by version) -->
									<div v-for="group in docOutputGroups" :key="'qr-doc-' + group.key" class="group flex items-center gap-2 rounded-lg px-1.5 py-1.5 hover:bg-white">
										<span class="flex-none grid place-items-center w-7 h-7 rounded-md" :class="_fileGlyphMode(group.latest) === 'slides' ? 'bg-[#FFF4EF]' : (_fileGlyphMode(group.latest) === 'excel' ? 'bg-[#EEFAF1]' : 'bg-[#F6F4FF]')">
											<svg v-if="_fileGlyphMode(group.latest) === 'slides'" width="15" height="15" fill="none" stroke="#D2603A" stroke-width="1.8" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="13" rx="1.5"/><path d="M8 21h8M12 17v4"/></svg>
											<svg v-else-if="_fileGlyphMode(group.latest) === 'excel'" width="15" height="15" fill="none" stroke="#1E9E57" stroke-width="1.8" viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M8 8l8 8M16 8l-8 8"/></svg>
											<svg v-else width="15" height="15" fill="none" stroke="#6D5AE0" stroke-width="1.8" viewBox="0 0 24 24"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><path d="M14 2v6h6"/></svg>
										</span>
										<div class="min-w-0 flex-1">
											<div class="truncate text-[12px] font-semibold text-[#3b4250]">{{ group.latest.filename }}</div>
											<div class="text-[10px] text-gray-400">{{ _fileGlyphMode(group.latest) === 'slides' ? 'Presentation' : (_fileGlyphMode(group.latest) === 'excel' ? 'Workbook' : 'Document') }} &middot; output</div>
										</div>
										<div class="flex-none flex items-center gap-1">
											<select v-if="group.versions.length > 1" :value="groupSelectedId(group)" @click.stop @change="setGroupSel(group, ($event.target as HTMLSelectElement).value)" title="Version" class="text-[10px] font-semibold rounded-md border border-gray-200 bg-white text-gray-600 px-1 py-1 hover:border-[#C2541E]"><option v-for="v in group.versions" :key="v.id" :value="v.id">{{ v.label }}</option></select>
											<div class="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition">
												<button @click="openViewer(groupSelectedFile(group))" title="View" class="grid place-items-center w-6 h-6 rounded-md border border-gray-200 bg-white text-gray-500 hover:border-[#C2541E] hover:text-[#C2541E]"><svg width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.7" viewBox="0 0 24 24"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/></svg></button>
												<button @click="railDownload('/files/' + groupSelectedId(group) + '/content', groupSelectedFile(group).filename)" title="Download" class="grid place-items-center w-6 h-6 rounded-md border border-gray-200 bg-white text-gray-500 hover:border-[#C2541E] hover:text-[#C2541E]"><svg width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path d="M12 3v12M7 10l5 5 5-5M5 21h14"/></svg></button>
											</div>
										</div>
									</div>
									<!-- INPUTS (files you uploaded / connected-data files) -->
									<div v-if="sourceFiles.length" class="text-[10px] font-bold uppercase tracking-wide text-gray-400 mb-1 mt-2">Inputs</div>
									<div v-for="f in sourceFiles" :key="'qr-in-' + f.id" class="group flex items-center gap-2 rounded-lg px-1.5 py-1.5 hover:bg-white">
										<span class="flex-none grid place-items-center w-7 h-7 rounded-md" :class="_fileGlyphMode(f) === 'slides' ? 'bg-[#FFF4EF]' : (_fileGlyphMode(f) === 'excel' ? 'bg-[#EEFAF1]' : 'bg-[#F6F4FF]')">
											<svg v-if="_fileGlyphMode(f) === 'slides'" width="15" height="15" fill="none" stroke="#D2603A" stroke-width="1.8" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="13" rx="1.5"/><path d="M8 21h8M12 17v4"/></svg>
											<svg v-else-if="_fileGlyphMode(f) === 'excel'" width="15" height="15" fill="none" stroke="#1E9E57" stroke-width="1.8" viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M8 8l8 8M16 8l-8 8"/></svg>
											<svg v-else width="15" height="15" fill="none" stroke="#6D5AE0" stroke-width="1.8" viewBox="0 0 24 24"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><path d="M14 2v6h6"/></svg>
										</span>
										<div class="min-w-0 flex-1">
											<div class="truncate text-[12px] font-semibold text-[#3b4250]">{{ f.filename || 'file' }}</div>
											<div class="text-[10px] text-gray-400">{{ f.from_data_source ? 'data' : 'upload' }} &middot; input</div>
										</div>
										<div class="flex-none flex items-center gap-1 opacity-0 group-hover:opacity-100 transition">
											<button @click="openViewer(f)" title="View" class="grid place-items-center w-6 h-6 rounded-md border border-gray-200 bg-white text-gray-500 hover:border-[#C2541E] hover:text-[#C2541E]"><svg width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.7" viewBox="0 0 24 24"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/></svg></button>
											<button @click="railDownload('/files/' + f.id + '/content', f.filename || 'file')" title="Download" class="grid place-items-center w-6 h-6 rounded-md border border-gray-200 bg-white text-gray-500 hover:border-[#C2541E] hover:text-[#C2541E]"><svg width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path d="M12 3v12M7 10l5 5 5-5M5 21h14"/></svg></button>
										</div>
									</div>
									<!-- SOURCES (live connectors — toggle to include / pause for this chat) -->
									<template v-if="(report?.data_sources || []).length">
										<div class="text-[10px] font-bold uppercase tracking-wide text-gray-400 mb-1 mt-2">Sources</div>
										<div v-for="ds in (report?.data_sources || [])" :key="'qr-ds-' + ds?.id" class="group flex items-center gap-2 rounded-lg px-1.5 py-1.5 hover:bg-white" :class="{ 'opacity-45': !isSourceOn(ds) }">
											<span @click="openSourcePanel()" class="flex-none grid place-items-center w-7 h-7 rounded-md bg-[#F5F6F8] text-[13px] cursor-pointer">{{ coworkDsIcon(ds) }}</span>
											<div @click="openSourcePanel()" class="min-w-0 flex-1 cursor-pointer">
												<div class="truncate text-[12px] font-semibold text-[#3b4250]">{{ ds?.name || ds?.alias || 'source' }}</div>
												<div class="text-[10px] text-gray-400">{{ isSourceOn(ds) ? 'connected' : 'paused' }}<span v-if="coworkDsTables(ds).length"> &middot; {{ coworkDsTables(ds).length }} tables</span></div>
											</div>
											<button @click.stop="toggleSource(ds)" :title="isSourceOn(ds) ? 'Pause for this chat' : 'Enable for this chat'" class="relative flex-none w-[34px] h-[19px] rounded-full transition-colors" :class="isSourceOn(ds) ? 'bg-[#15803d]' : 'bg-gray-300'">
												<span class="absolute top-[2px] w-[15px] h-[15px] rounded-full bg-white shadow transition-all" :class="isSourceOn(ds) ? 'left-[17px]' : 'left-[2px]'"></span>
											</button>
										</div>
									</template>
									<div v-if="!quietRailFileCount && !(report?.data_sources || []).length" class="text-[11.5px] text-gray-400 py-1">No sources or files yet.</div>
									<!-- "＋ Add a file…" row OMITTED — this page has no cleanly reusable per-report upload path (composer upload scopes to the draft, not a rail action). -->
								</div>
							</details>

							<!-- 3 · CONTEXT -->
							<details class="border-t border-[#E7EAEE]">
								<summary class="flex items-center gap-2 py-2.5 cursor-pointer select-none">
									<svg class="chev flex-none" width="11" height="11" fill="none" stroke="#9aa1ac" stroke-width="2.4" viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg>
									<span class="text-[13.5px] font-medium text-[#1c1e22]">Context</span>
									<span v-if="summaryInstructions.length" class="ms-auto text-[9px] font-extrabold rounded-full px-2 py-0.5 bg-[#FBEFE4] text-[#B4772E]">{{ summaryInstructions.length }} pending</span>
								</summary>
								<div class="pb-3 pl-[19px] pr-1">
									<!-- SKILLS USED -->
									<template v-if="quietRailSkills.length">
										<div class="text-[10px] font-bold uppercase tracking-wide text-gray-400 mb-1">Skills used</div>
										<div class="flex flex-wrap gap-1 mb-2.5">
											<span v-for="sk in quietRailSkills" :key="'qr-cs-' + sk" class="inline-flex items-center gap-1 text-[9px] font-semibold px-1.5 py-0.5 rounded bg-white border border-[#EAD8CD] text-[#A8481A]"><span class="w-1 h-1 rounded-full bg-[#C2541E]"></span>{{ sk }}</span>
										</div>
									</template>
									<!-- INSTRUCTIONS -->
									<div class="text-[10px] font-bold uppercase tracking-wide text-gray-400 mb-1">Instructions</div>
									<div v-if="reportInstructions.length" class="space-y-1.5 mb-2.5">
										<div v-for="(inst, ii) in reportInstructions" :key="'qr-inst-' + ii" @click="openInstrDrawer(inst)" class="border border-[#E7EAEE] rounded-[10px] bg-white p-2 cursor-pointer hover:border-[#C2541E] transition">
											<div class="flex items-center gap-2">
												<span class="flex-1 min-w-0 truncate text-[12px] font-semibold text-[#1c1e22]">{{ quietInstTitle(inst) }}</span>
												<span v-if="quietInstPending(inst)" class="flex-none text-[9px] font-extrabold rounded-full px-2 py-0.5 bg-[#FBEFE4] text-[#B4772E]">PENDING</span>
												<span v-else class="flex-none text-[9px] font-extrabold rounded-full px-2 py-0.5 bg-[#ecfdf3] text-[#15803d]">ACTIVE</span>
											</div>
											<div class="text-[10.5px] text-gray-400 truncate mt-0.5">{{ inst.text || inst.content || inst.instruction || '' }}</div>
										</div>
									</div>
									<div v-else class="text-[11.5px] text-gray-400 mb-2.5">No standing instructions yet.</div>
									<!-- SCHEDULED -->
									<div class="text-[10px] font-bold uppercase tracking-wide text-gray-400 mb-1">Scheduled</div>
									<div v-if="scheduledPrompts.length" class="space-y-1">
										<div v-for="sp in scheduledPrompts" :key="'qr-sp-' + sp.id" @click="editScheduledPrompt(sp)" class="flex items-center gap-2 rounded-lg px-1.5 py-1.5 hover:bg-white cursor-pointer">
											<span class="flex-none w-1.5 h-1.5 rounded-full" :class="(sp.is_active ?? sp.active ?? true) ? 'bg-[#15803d]' : 'bg-gray-300'"></span>
											<span class="flex-1 min-w-0 truncate text-[12px] text-[#3b4250]">{{ sp.title || sp.name || sp.prompt || 'Scheduled run' }}</span>
										</div>
									</div>
									<div v-else class="text-[11.5px] text-gray-400">No scheduled runs — set one up.</div>
								</div>
							</details>

							<!-- 4 · REVIEW (plain row, opens the training inbox) -->
							<button v-if="continuousTrainingEnabled && trainingInboxEnabled" type="button" @click="showTrainingInbox = true" class="w-full flex items-center gap-2 py-2.5 border-t border-[#E7EAEE] text-left">
								<svg class="flex-none" width="11" height="11" fill="none" stroke="#9aa1ac" stroke-width="2.4" viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg>
								<span class="text-[13.5px] font-medium text-[#1c1e22]">Review</span>
								<span v-if="trainingInboxTotal" class="ms-auto text-[9px] font-extrabold rounded-full px-2 py-0.5 bg-[#FBEFE4] text-[#B4772E]">{{ trainingInboxTotal }}</span>
							</button>

						</div>
						</template>
						<template v-else>

						<!-- ============ TEAM (merged Agent Pool + Sub-agents — Claude-Code roster) ============ -->
						<div class="mt-3 pt-3 border-t border-gray-100">
							<div class="rounded-xl border border-gray-200 bg-white p-3">
								<div class="flex items-center justify-between mb-2">
									<span class="text-[10px] font-bold uppercase tracking-wide text-gray-400">Workforce</span>
									<div class="flex items-center gap-2">
										<!-- Roster | Console toggle (only once workers exist) -->
										<div v-if="teamAgents.length" class="flex items-center rounded-md border border-gray-200 overflow-hidden">
											<button type="button" @click="workforceView = 'roster'" :class="workforceView === 'roster' ? 'bg-[#FBEFE4] text-[#C2541E]' : 'text-gray-400 hover:text-gray-600'" class="text-[9px] font-bold px-1.5 py-0.5">Roster</button>
											<button type="button" @click="workforceView = 'console'" :class="workforceView === 'console' ? 'bg-[#14100c] text-[#E9D9C9]' : 'text-gray-400 hover:text-gray-600'" class="text-[9px] font-bold px-1.5 py-0.5">Console</button>
										</div>
										<span v-if="teamAgents.length" class="text-[9px] font-bold px-1.5 py-0.5 rounded bg-[#FBEFE4] text-[#C2541E]">{{ teamCountLabel }}</span>
										<button @click="navigateTo('/skills')" class="text-[10px] font-semibold text-[#C2541E] hover:underline flex items-center gap-0.5" title="Browse the skill library">
											<svg width="11" height="11" fill="none" stroke="currentColor" stroke-width="2.2" viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg>skills
										</button>
									</div>
								</div>
								<!-- Empty state -->
								<div v-if="!teamAgents.length && !leadDefaultEnabled" class="text-[11px] text-gray-400 px-1 py-0.5 leading-relaxed">
									No workers yet — ask a task and CityAgent picks up the skills (and teammates) it needs.
								</div>
								<!-- Lead Agent default card (HYBRID_LEAD_DEFAULT ON, no workers yet) -->
								<div v-else-if="!teamAgents.length && leadDefaultEnabled" class="rounded-lg border border-[#EAD8CD] bg-[#FBEFE4] px-2.5 py-2">
									<div class="flex items-center gap-2.5">
										<span class="flex-none grid place-items-center w-6 h-6 rounded-md bg-white text-[12px]">◆</span>
										<div class="flex-1 min-w-0">
											<div class="text-[12px] font-semibold text-[#C2541E] truncate">
												Lead Agent<span class="ml-1.5 text-[8px] font-bold px-1 py-0.5 rounded bg-white text-[#C2541E] align-middle">LEAD</span>
											</div>
											<div class="text-[10.5px] text-gray-400 truncate">Designs the team &amp; assigns sub-agents</div>
										</div>
									</div>
									<div class="text-[10.5px] text-gray-400 mt-1.5 pl-[34px] leading-relaxed">
										Waiting for a task — the lead will assign specialists as work starts.
									</div>
								</div>
								<!-- Populated: Orchestrator header (team only) + worker cards.
								     Each worker card is 2 rows — [icon · name·dept · status] then the
								     skill chips on their own wrapped line, so you see exactly which
								     skills that worker used. Solo run (1 CityAgent) skips the
								     Orchestrator wrapper. -->
								<div v-else-if="workforceView === 'roster'">
									<div v-if="teamAgents.length > 1" class="flex items-center gap-2.5 rounded-lg border border-[#EAD8CD] bg-[#FBEFE4] px-2.5 py-1.5 mb-1.5">
										<span class="flex-none grid place-items-center w-6 h-6 rounded-md bg-white text-[12px]">◆</span>
										<span class="text-[12px] font-semibold text-[#C2541E] flex-1 truncate">Orchestrator</span>
										<span class="text-[9px] font-bold text-[#C2541E] flex-none">{{ teamAgents.length }} agents</span>
									</div>
									<div v-else-if="leadDefaultEnabled" class="flex items-center gap-1.5 px-1 pb-1 mb-1">
										<span class="text-[8px] font-bold px-1 py-0.5 rounded bg-[#FBEFE4] text-[#C2541E]">LEAD</span>
										<span class="text-[10px] text-gray-400">Lead-assigned roster</span>
									</div>
									<div :class="teamAgents.length > 1 ? 'ml-3 pl-3 border-l-2 border-[#EAD8CD] space-y-1.5' : 'space-y-1.5'">
										<div v-for="a in teamAgents" :key="a.key" class="rounded-lg border border-gray-100 bg-[#FBFBFC] px-2.5 py-2">
											<div class="flex items-center gap-2.5">
												<span class="flex-none grid place-items-center w-6 h-6 rounded-md bg-[#FBEFE4] text-[12px]">▦</span>
												<div class="flex-1 min-w-0">
													<div class="text-[12px] font-medium text-[#3b4250] truncate">
														{{ a.name }}<span v-if="a.department" class="ml-1.5 text-[9px] font-normal text-gray-400">· {{ a.department }}</span>
													</div>
													<div v-if="a.task" class="text-[10.5px] text-gray-400 truncate">{{ a.task }}</div>
												</div>
												<span v-if="a.status === 'running'" class="flex items-center gap-1 text-[10px] font-bold text-[#b45309] flex-none">
													<span class="w-1.5 h-1.5 rounded-full bg-[#C2541E] animate-pulse"></span>running
												</span>
												<span v-else-if="a.status === 'spawning'" class="text-[10px] font-bold px-1.5 py-0.5 rounded bg-[#efeafe] text-[#6C5CE0] flex-none">spawning</span>
												<span v-else-if="a.status === 'done'" class="text-[10px] font-bold text-[#15803d] flex-none">done</span>
											</div>
											<!-- skill chips under the worker that used them -->
											<div v-if="(a.skills || []).length" class="flex flex-wrap gap-1 mt-1.5 pl-[34px]">
												<span v-for="sk in a.skills" :key="sk" class="inline-flex items-center gap-1 text-[9px] font-semibold px-1.5 py-0.5 rounded bg-white border border-[#EAD8CD] text-[#A8481A]">
													<span class="w-1 h-1 rounded-full bg-[#C2541E]"></span>{{ sk }}
												</span>
											</div>
										</div>
									</div>
								</div>
								<!-- Console view: dark terminal log DERIVED from the same teamAgents status -->
								<div v-else class="rounded-lg overflow-hidden border border-[#2a2018]" style="background:#14100c">
									<div class="flex items-center gap-1.5 px-2.5 py-1.5 border-b border-[#2a2018]">
										<span class="w-1.5 h-1.5 rounded-full" style="background:#C2541E"></span>
										<span class="w-1.5 h-1.5 rounded-full" style="background:#B4772E"></span>
										<span class="w-1.5 h-1.5 rounded-full" style="background:#2E7D5B"></span>
										<span class="ml-1 text-[9px] font-bold uppercase tracking-[0.15em]" style="color:#8A8175">live workforce</span>
									</div>
									<div ref="workforceConsoleEl" class="px-2.5 py-2 max-h-52 overflow-y-auto space-y-0.5" style="font-size:11.8px;line-height:1.55;font-family:'SFMono-Regular',ui-monospace,Menlo,Consolas,monospace">
										<div v-for="(ln, i) in workforceConsoleLines" :key="i" :class="ln.cls">
											<template v-if="ln.kind === 'done'"><span style="color:#2E7D5B">●</span> {{ ln.text }}</template>
											<template v-else><span class="mr-1.5" style="color:#5c544a">›</span>{{ ln.text }}</template>
										</div>
										<div v-if="!workforceConsoleLines.length" style="color:#5c544a">waiting for workers…</div>
									</div>
								</div>
							</div>
						</div>

						<!-- ============ RUN (merged Activity NOW + Progress into one card) ============ -->
						<div class="space-y-2.5 mt-3 pt-3 border-t border-gray-100">

							<!-- RUN card: header = title + live NOW status + count, then plan/steps + bar -->
							<div class="rounded-xl border border-gray-200 bg-white p-3">
								<div class="flex items-center justify-between mb-2 gap-2">
									<span class="text-[10px] font-bold uppercase tracking-wide text-gray-400 flex-none">Progress</span>
									<div class="flex items-center gap-1.5 min-w-0">
										<span class="w-1.5 h-1.5 rounded-full flex-none" :class="(activityNow || runActive) ? 'bg-[#C2541E] animate-pulse' : 'bg-gray-300'"></span>
										<span class="text-[11px] text-gray-500 truncate">{{ activityNowLabel }}</span>
										<span v-if="activityPlan.length" class="text-[11px] font-semibold text-gray-500 flex-none">{{ coworkProgressLabel }}</span>
									</div>
								</div>
								<!-- Item 5 (HYBRID_CLAUDE_CHAT): fold the numbered plan + live sub-steps
								     into a CLOSED-by-default details — the step-by-step now lives in chat.
								     The live line + count + progress bar above/below stay visible. Flag OFF
								     renders the steps expanded exactly as today (plain div wrapper). -->
								<component :is="claudeChatEnabled ? 'details' : 'div'" class="cai-run-detail">
								<summary v-if="claudeChatEnabled" class="cai-run-summary">Step-by-step</summary>
								<div
									ref="coworkStepWrap"
									@scroll="onCoworkScroll"
									class="max-h-[230px] overflow-y-auto no-scrollbar pr-0.5 scroll-smooth"
								>
									<!-- PLAN MODE -->
									<ul v-if="activityPlan.length" class="list-none m-0 p-0">
										<li v-for="(task, idx) in activityPlan" :key="'plan-' + idx">
											<div class="flex items-start gap-2.5 py-1">
												<span
													class="w-5 h-5 rounded-full flex-none grid place-items-center text-[10.5px] font-bold border"
													:class="[coworkTaskNumClass(task, idx), (plansWarming && coworkTaskState(task, idx) === 'pending') ? 'cai-plan-warm' : '']"
												>
													<span v-if="coworkTaskState(task, idx) === 'done'">&#10003;</span>
													<span v-else-if="coworkTaskState(task, idx) === 'run'" class="w-2 h-2 rounded-full border-2 border-[#C2541E] border-t-transparent animate-spin"></span>
													<span v-else>{{ idx + 1 }}</span>
												</span>
												<span
													class="text-[12.5px] flex-1 pt-0.5"
													:class="coworkTaskState(task, idx) === 'done' ? 'text-gray-400 line-through' : (coworkTaskState(task, idx) === 'run' ? 'font-semibold text-[#2b313a]' : 'text-[#2b313a]')"
												>{{ task.title }}</span>
											</div>
											<!-- live sub-steps stream UNDER the current task -->
											<ul
												v-if="idx === coworkActiveTaskIndex && activeSteps.length"
												class="list-none mt-0.5 mb-1 ml-[9px] pl-[21px] border-l border-dashed border-[#e6e3df]"
											>
												<li
													v-for="s in activeSteps"
													:key="'sub-' + s.id"
													class="flex items-center gap-2 py-[2.5px] text-[11.5px]"
													:class="s.status === 'run' ? 'text-[#2b313a] font-semibold' : 'text-gray-500'"
												>
													<span class="w-1.5 h-1.5 rounded-full flex-none" :class="coworkSubDotClass(s)"></span>
													<span class="truncate">{{ (s.recovered || s.status === 'warn') ? (s.recoveredLabel || s.title) : s.title }}</span>
													<span
														v-if="s.recovered || s.status === 'warn'"
														class="ms-auto text-[8.5px] font-bold px-1.5 rounded bg-[#fef3cd] text-[#b45309] flex-none"
													>{{ s.recoveredLabel || 'self-fixed' }}</span>
												</li>
											</ul>
										</li>
									</ul>
									<!-- FALLBACK (no plan): live steps, like the legacy panel -->
									<div v-else-if="activeSteps.length" class="space-y-1.5 text-[12px]">
										<div v-for="step in activeSteps" :key="step.id" class="flex items-center gap-2">
											<span class="w-2 h-2 rounded-full flex-none" :class="coworkSubDotClass(step)"></span>
											<span class="font-medium truncate" :class="step.status === 'done' ? 'text-gray-400' : 'text-[#2b313a]'">{{ (step.recovered || step.status === 'warn') ? (step.recoveredLabel || step.title) : step.title }}</span>
											<span v-if="step.recovered || step.status === 'warn'" class="ms-auto text-[9px] font-bold px-1.5 py-0.5 rounded bg-amber-100 text-amber-700 flex-none">retry</span>
											<span v-else-if="step.status === 'done'" class="ms-auto text-green-500 flex-none">&#10003;</span>
										</div>
									</div>
									<!-- Phase 2.2 — warm-up shimmer: run active but no plan/steps have
									     reported yet. Reads as "warming up" instead of a static empty line. -->
									<div v-else-if="runActive" class="space-y-1.5 py-0.5" aria-hidden="true">
										<div v-for="n in 3" :key="'warm-' + n" class="flex items-center gap-2.5">
											<span class="w-5 h-5 rounded-full flex-none cai-sk-dot"></span>
											<span class="cai-sk-line flex-1" :style="{ width: (72 - n * 8) + '%' }"></span>
										</div>
									</div>
									<div v-else class="text-[12px] text-gray-400 py-1">{{ (lastSystemMessage && lastSystemMessage.status === 'stopped') ? 'Run stopped — no steps ran.' : 'No steps yet for this run.' }}</div>
								</div>
								</component>
								<template v-if="activityPlan.length">
									<div class="h-1.5 bg-[#F5F6F8] rounded-full overflow-hidden mt-2.5">
										<div class="h-full bg-[#C2541E] transition-all" :style="{ width: coworkProgressPct + '%' }"></div>
									</div>
									<div class="text-[10.5px] text-gray-400 mt-1.5">{{ coworkProgressMeta }}</div>
								</template>
								<template v-else-if="runActive">
									<div class="cai-sk-line mt-2.5" style="height:6px;width:100%;border-radius:9999px" aria-hidden="true"></div>
									<div class="text-[10.5px] text-gray-400 mt-1.5 cc-shimmer">Planning&hellip;</div>
								</template>
							</div>

							<!-- AUTO-PLAN (plan P5) = how a folder task set itself up. Shown only when
							     we arrived from a folder task (?task=) that emitted runtime.autoplan. -->
							<details v-if="autoPlan" open class="rounded-xl border border-gray-200 bg-white">
								<summary class="flex items-center gap-2 px-3 py-2 cursor-pointer select-none">
									<svg class="chev flex-none" width="11" height="11" fill="none" stroke="#9aa1ac" stroke-width="2.4" viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg>
									<span class="text-[10px] font-bold uppercase tracking-wide text-gray-400">Auto-plan</span>
									<span class="ms-auto text-[9px] font-bold px-1.5 py-0.5 rounded-full bg-[#FBEFE4] text-[#C2541E] flex-none">auto-configured</span>
								</summary>
								<div class="px-3 pb-2.5 pt-0.5 space-y-1.5 text-[12px]">
									<div class="flex items-center gap-2"><span class="text-gray-400 w-14 flex-none">Lane</span><span class="text-[#2b313a] capitalize">{{ autoPlan.lane || 'native' }}</span></div>
									<div class="flex items-center gap-2"><span class="text-gray-400 w-14 flex-none">Approval</span><span class="text-[#2b313a] capitalize">{{ autoPlan.autonomy || 'manual' }}</span><span v-if="autoPlan.auto_configured?.autonomy" class="text-[9px] font-bold px-1.5 rounded bg-gray-100 text-gray-500 flex-none">auto-set</span></div>
									<div v-if="autoPlanDsNames.length" class="flex items-start gap-2"><span class="text-gray-400 w-14 flex-none pt-0.5">Data</span><span class="text-[#2b313a] flex-1">{{ autoPlanDsNames.join(', ') }}</span><span v-if="autoPlan.auto_configured?.sources" class="text-[9px] font-bold px-1.5 rounded bg-gray-100 text-gray-500 flex-none mt-0.5">auto-picked</span></div>
									<div v-if="(autoPlan.scoped_tables || []).length" class="flex items-start gap-2"><span class="text-gray-400 w-14 flex-none pt-0.5">Focus</span><span class="text-[#2b313a] flex-1">{{ autoPlan.scoped_tables.join(', ') }}</span><span v-if="autoPlan.auto_configured?.scope" class="text-[9px] font-bold px-1.5 rounded bg-gray-100 text-gray-500 flex-none mt-0.5">auto-scoped</span></div>
								</div>
							</details>

							<!-- CONNECTED DATA = data sources (file + database) tree -->
							<details class="rounded-xl border border-gray-200 bg-white">
								<summary class="flex items-center gap-2 px-3 py-2 cursor-pointer select-none">
									<svg class="chev flex-none" width="11" height="11" fill="none" stroke="#9aa1ac" stroke-width="2.4" viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg>
									<span class="text-[10px] font-bold uppercase tracking-wide text-gray-400">Connected data</span>
									<span class="ms-auto text-[9px] font-bold px-1.5 py-0.5 rounded bg-gray-100 text-gray-500">{{ (report?.data_sources || []).length }}</span>
								</summary>
								<div class="px-3 pb-2 text-[12.5px] max-h-[200px] overflow-y-auto">
									<div v-for="ds in (report?.data_sources || [])" :key="ds?.id">
										<div class="flex items-center gap-2 py-1">
											<span class="flex-none w-4 grid place-items-center">{{ coworkDsIcon(ds) }}</span>
											<span class="truncate">{{ ds?.name || ds?.alias || 'source' }}</span>
											<span v-if="coworkDsType(ds)" class="ms-auto text-[9px] text-gray-400 border border-gray-200 rounded px-1.5 flex-none">{{ coworkDsType(ds) }}</span>
											<span
												class="text-[9px] font-bold px-1.5 py-0.5 rounded-full flex-none ms-1.5"
												:class="ds?.active === false ? 'bg-gray-100 text-gray-500' : 'bg-[#ecfdf3] text-[#15803d]'"
											>{{ ds?.active === false ? 'ref' : 'active' }}</span>
											<!-- Phase 4 — sources contributing 0 tables (e.g. a connector with no
											     synced warehouse) get a muted "no tables" badge; kept visible. -->
											<span
												v-if="coworkDsEmpty(ds)"
												class="text-[9px] font-bold px-1.5 py-0.5 rounded-full flex-none ms-1 bg-gray-100 text-gray-500"
												title="This source has no synced tables yet"
											>no tables</span>
										</div>
										<div
											v-for="(tbl, ti) in coworkDsTables(ds)"
											:key="'tbl-' + ti"
											class="flex items-center gap-2 py-0.5 pl-7 text-gray-500"
										>
											<span class="flex-none">&#9638;</span>
											<span class="truncate">{{ tbl }}</span>
										</div>
									</div>
									<div v-if="!(report?.data_sources || []).length" class="text-gray-400 py-1">none</div>
								</div>
							</details>

							<!-- OUTPUT FILES = things the agent generated (dashboards / decks / docs) -->
							<details open class="rounded-xl border border-gray-200 bg-white">
								<summary class="flex items-center gap-2 px-3 py-2 cursor-pointer select-none">
									<svg class="chev flex-none" width="11" height="11" fill="none" stroke="#9aa1ac" stroke-width="2.4" viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg>
									<svg class="flex-none" width="12" height="12" fill="none" stroke="#A8330F" stroke-width="2" viewBox="0 0 24 24"><path d="M12 3v12M8 11l4 4 4-4"/><path d="M4 17v3h16v-3"/></svg>
									<span class="text-[10px] font-bold uppercase tracking-wide text-gray-400">Output files</span>
									<span class="ms-auto text-[9px] font-bold px-1.5 py-0.5 rounded bg-[#FBEFE4] text-[#A8330F]">{{ outputsCount }}</span>
								</summary>
								<div class="px-3 pb-2.5">
									<!-- generated artifacts (dashboard / deck) + produced documents -->
									<div class="space-y-1.5 max-h-[300px] overflow-y-auto">
										<div v-for="a in reportArtifacts" :key="a.id" class="flex items-center gap-2 rounded-lg border border-gray-200 bg-[#FBFBFC] px-2 py-1.5">
											<span class="flex-none grid place-items-center w-7 h-7 rounded-md" :class="a.mode === 'slides' ? 'bg-[#FFF4EF]' : 'bg-[#F4F7FF]'">
												<svg v-if="a.mode === 'slides'" width="15" height="15" fill="none" stroke="#D2603A" stroke-width="1.8" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="13" rx="1.5"/><path d="M8 21h8M12 17v4"/></svg>
												<svg v-else width="15" height="15" fill="none" stroke="#3B6FE0" stroke-width="1.9" viewBox="0 0 24 24"><rect x="3" y="11" width="4" height="9"/><rect x="10" y="6" width="4" height="14"/><rect x="17" y="3" width="4" height="17"/></svg>
											</span>
											<div class="min-w-0 flex-1">
												<div class="truncate text-[12px] font-semibold text-[#3b4250]">{{ a.title || 'Untitled' }}</div>
												<div class="text-[9.5px] text-gray-400">{{ a.mode === 'slides' ? 'Presentation' : 'Dashboard' }}<span v-if="a.version"> &middot; v{{ a.version }}</span></div>
											</div>
											<button @click="handleOpenArtifact({ artifactId: a.id })" title="View" class="flex-none grid place-items-center w-7 h-7 rounded-md border border-gray-200 bg-white text-gray-500 hover:border-[#C2541E] hover:text-[#C2541E]">
												<svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.7" viewBox="0 0 24 24"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/></svg>
											</button>
											<button v-if="a.mode === 'slides'" @click="railDownload('/artifacts/' + a.id + '/export/pptx', (a.title || 'slides') + '.pptx')" title="Download PPTX" class="flex-none grid place-items-center w-7 h-7 rounded-md border border-gray-200 bg-white text-gray-500 hover:border-[#C2541E] hover:text-[#C2541E]">
												<svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path d="M12 3v12M7 10l5 5 5-5M5 21h14"/></svg>
											</button>
										</div>
										<div v-if="!outputsCount" class="text-[11.5px] text-gray-400 py-1">No outputs yet &mdash; generate a dashboard or deck above.</div>
											<template v-if="docOutputGroups.length">
											<div v-for="group in docOutputGroups" :key="'doc-' + group.key" class="flex items-center gap-2 rounded-lg border border-gray-200 bg-[#FBFBFC] px-2 py-1.5">
												<span class="flex-none grid place-items-center w-7 h-7 rounded-md" :class="_fileGlyphMode(group.latest) === 'slides' ? 'bg-[#FFF4EF]' : (_fileGlyphMode(group.latest) === 'excel' ? 'bg-[#EEFAF1]' : 'bg-[#F6F4FF]')">
													<svg v-if="_fileGlyphMode(group.latest) === 'slides'" width="15" height="15" fill="none" stroke="#D2603A" stroke-width="1.8" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="13" rx="1.5"/><path d="M8 21h8M12 17v4"/></svg>
													<svg v-else-if="_fileGlyphMode(group.latest) === 'excel'" width="15" height="15" fill="none" stroke="#1E9E57" stroke-width="1.8" viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M8 8l8 8M16 8l-8 8"/></svg>
													<svg v-else width="15" height="15" fill="none" stroke="#6D5AE0" stroke-width="1.8" viewBox="0 0 24 24"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><path d="M14 2v6h6"/></svg>
												</span>
												<div class="min-w-0 flex-1">
													<div class="truncate text-[12px] font-semibold text-[#3b4250]">{{ group.latest.filename }}</div>
													<div class="text-[9.5px] text-gray-400">{{ _fileGlyphMode(group.latest) === 'slides' ? 'Presentation' : (_fileGlyphMode(group.latest) === 'excel' ? 'Workbook' : 'Document') }}</div>
												</div>
												<select v-if="group.versions.length > 1" :value="groupSelectedId(group)" @click.stop @change="setGroupSel(group, ($event.target as HTMLSelectElement).value)" title="Version" class="flex-none text-[10px] font-semibold rounded-md border border-gray-200 bg-white text-gray-600 px-1 py-1 hover:border-[#C2541E]"><option v-for="v in group.versions" :key="v.id" :value="v.id">{{ v.label }}</option></select><button @click="openViewer(groupSelectedFile(group))" title="View" class="flex-none grid place-items-center w-7 h-7 rounded-md border border-gray-200 bg-white text-gray-500 hover:border-[#C2541E] hover:text-[#C2541E]"><svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.7" viewBox="0 0 24 24"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/></svg></button><button @click="railDownload('/files/' + groupSelectedId(group) + '/content', groupSelectedFile(group).filename)" title="Download" class="flex-none grid place-items-center w-7 h-7 rounded-md border border-gray-200 bg-white text-gray-500 hover:border-[#C2541E] hover:text-[#C2541E]">
													<svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path d="M12 3v12M7 10l5 5 5-5M5 21h14"/></svg>
												</button>
											</div>
											</template>
									</div>
								</div>
							</details>

							<!-- INPUT FILES = uploads + connected-data files the agent read from -->
							<details class="rounded-xl border border-gray-200 bg-white">
								<summary class="flex items-center gap-2 px-3 py-2 cursor-pointer select-none">
									<svg class="chev flex-none" width="11" height="11" fill="none" stroke="#9aa1ac" stroke-width="2.4" viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg>
									<svg class="flex-none" width="12" height="12" fill="none" stroke="#2C53A8" stroke-width="2" viewBox="0 0 24 24"><path d="M12 3v12M8 7l4-4 4 4"/><path d="M4 17v3h16v-3"/></svg>
									<span class="text-[10px] font-bold uppercase tracking-wide text-gray-400">Input files</span>
									<span class="ms-auto text-[9px] font-bold px-1.5 py-0.5 rounded bg-[#eef2fe] text-[#2C53A8]">{{ sourceFiles.length }}</span>
								</summary>
								<div class="px-3 pb-2.5">
									<div class="space-y-1 max-h-[280px] overflow-y-auto">
										<div v-for="f in sourceFiles" :key="f.id" class="flex items-center gap-2 rounded-lg px-2 py-1.5 hover:bg-gray-50">
											<span class="flex-none w-5 grid place-items-center text-gray-400">
												<svg width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.6" viewBox="0 0 24 24"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><path d="M14 2v6h6"/></svg>
											</span>
											<div class="min-w-0 flex-1">
												<div class="truncate text-[12px] text-[#3b4250]">{{ f.filename || 'file' }}</div>
												<div class="text-[9.5px] text-gray-400 font-mono truncate">{{ f.content_type || '' }}</div>
											</div>
											<span class="flex-none text-[8px] font-bold uppercase px-1.5 py-0.5 rounded" :class="f.from_data_source ? 'bg-[#ecfdf3] text-[#15803d]' : 'bg-[#eef2fe] text-[#2C53A8]'">{{ f.from_data_source ? 'data' : 'upload' }}</span>
											<button @click="railDownload('/files/' + f.id + '/content', f.filename || 'file')" title="Download" class="flex-none grid place-items-center w-7 h-7 rounded-md border border-gray-200 bg-white text-gray-500 hover:border-[#C2541E] hover:text-[#C2541E]">
												<svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path d="M12 3v12M7 10l5 5 5-5M5 21h14"/></svg>
											</button>
										</div>
										<div v-if="!sourceFiles.length" class="text-[11.5px] text-gray-400 py-1">No input files — uploads &amp; connected-data files show here.</div>
									</div>
								</div>
							</details>

							<!-- INSTRUCTIONS = standing guidance this report follows -->
							<details class="rounded-xl border border-gray-200 bg-white">
								<summary class="flex items-center gap-2 px-3 py-2 cursor-pointer select-none">
									<svg class="chev flex-none" width="11" height="11" fill="none" stroke="#9aa1ac" stroke-width="2.4" viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg>
									<svg class="flex-none" width="12" height="12" fill="none" stroke="#9aa1ac" stroke-width="2" viewBox="0 0 24 24"><path d="M4 6h16M4 12h16M4 18h10"/></svg>
									<span class="text-[10px] font-bold uppercase tracking-wide text-gray-400">Instructions</span>
									<span v-if="summaryInstructions.length" class="ms-1 text-[8px] font-bold px-1.5 py-0.5 rounded-full bg-[#FBEFE4] text-[#C2541E]">{{ summaryInstructions.length }} pending</span>
									<span class="ms-auto text-[9px] font-bold px-1.5 py-0.5 rounded bg-gray-100 text-gray-500">{{ reportInstructions.length }}</span>
								</summary>
								<div class="px-3 pb-2.5 space-y-1">
									<div v-for="(inst, ii) in reportInstructions" :key="'inst-' + ii" class="flex items-start gap-2 text-[12px] text-[#3b4250] py-0.5">
										<span class="flex-none mt-1 w-1.5 h-1.5 rounded-full bg-[#C2541E]"></span>
										<span class="flex-1">{{ inst.text || inst.title || inst.instruction || inst.content || 'Instruction' }}</span>
									</div>
									<div v-if="!reportInstructions.length" class="text-[11.5px] text-gray-400 py-1">No standing instructions yet — teach the agent from a chat reply and they land here.</div>
								</div>
							</details>

							<!-- SCHEDULED = recurring runs for this report -->
							<details class="rounded-xl border border-gray-200 bg-white">
								<summary class="flex items-center gap-2 px-3 py-2 cursor-pointer select-none">
									<svg class="chev flex-none" width="11" height="11" fill="none" stroke="#9aa1ac" stroke-width="2.4" viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg>
									<svg class="flex-none" width="12" height="12" fill="none" stroke="#9aa1ac" stroke-width="2" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 8v4l3 2"/></svg>
									<span class="text-[10px] font-bold uppercase tracking-wide text-gray-400">Scheduled</span>
									<span class="ms-auto text-[9px] font-bold px-1.5 py-0.5 rounded bg-gray-100 text-gray-500">{{ scheduledPrompts.length }}</span>
								</summary>
								<div class="px-3 pb-2.5 space-y-1">
									<div v-for="sp in scheduledPrompts" :key="sp.id" @click="editScheduledPrompt(sp)" class="flex items-center gap-2 rounded-lg px-2 py-1.5 hover:bg-gray-50 cursor-pointer">
										<span class="flex-none w-1.5 h-1.5 rounded-full" :class="(sp.is_active ?? sp.active ?? true) ? 'bg-[#15803d]' : 'bg-gray-300'"></span>
										<span class="flex-1 min-w-0 truncate text-[12px] text-[#3b4250]">{{ sp.title || sp.name || sp.prompt || 'Scheduled run' }}</span>
										<span class="flex-none text-[8px] font-bold uppercase px-1.5 py-0.5 rounded" :class="(sp.is_active ?? sp.active ?? true) ? 'bg-[#ecfdf3] text-[#15803d]' : 'bg-gray-100 text-gray-500'">{{ (sp.is_active ?? sp.active ?? true) ? 'on' : 'off' }}</span>
									</div>
									<div v-if="!scheduledPrompts.length" class="text-[11.5px] text-gray-400 py-1">No scheduled runs — set one to auto-refresh this report.</div>
								</div>
							</details>

							<!-- MEMORY accordion removed v1.335: no report-level memory endpoint exists — it was a hard-coded empty shell. -->

							<!-- REVIEW = open the continuous-training inbox drawer -->
							<button v-if="continuousTrainingEnabled && trainingInboxEnabled" type="button" @click="showTrainingInbox = true" class="w-full flex items-center gap-2 px-3 py-2 rounded-xl border border-gray-200 bg-white hover:border-[#C2541E] transition text-left">
								<svg class="flex-none" width="14" height="14" fill="none" stroke="#9aa1ac" stroke-width="2" viewBox="0 0 24 24"><path d="M4 13h4l1.5 2.5h5L16 13h4M6 5h12l2 8v5a2 2 0 01-2 2H6a2 2 0 01-2-2v-5z"/></svg>
								<span class="text-[10px] font-bold uppercase tracking-wide text-gray-400">Review</span>
								<span v-if="trainingInboxTotal" class="ms-auto text-[9px] font-bold px-1.5 py-0.5 rounded-full bg-[#FBEFE4] text-[#C2541E]">{{ trainingInboxTotal }}</span>
								<svg v-else class="ms-auto flex-none" width="11" height="11" fill="none" stroke="#9aa1ac" stroke-width="2.4" viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg>
							</button>

							<!-- Skills now live under the worker that used them (Team card above).
							     The standalone "Execution Context · Skills: none this run" box was
							     removed — it duplicated the per-worker chips and showed a dead
							     "none" row on every solo/direct answer. -->

						</div>
						</template>
					</div>
				</template>

				<!-- ============ LEGACY PANEL (HYBRID_COWORK_PANEL OFF) ============ -->
				<template v-else>

				<!-- ============ TOP: COMPACT OUTPUT CARDS ============ -->
				<div class="p-3">
					<div class="flex items-center gap-2 mb-1.5">
						<span class="text-[10px] font-bold uppercase tracking-wide text-gray-400">Outputs</span>
						<span class="h-px flex-1 bg-gray-100"></span>
						<span class="text-[9px] text-gray-400">tap &rarr; generate</span>
					</div>

					<!-- 3-col compact tiles: icon + absolute badge + label. -->

					<div class="grid grid-cols-3 gap-1.5">
						<button @click="openOutputModal('dashboard', () => handleExampleClick('Build a dashboard for: ' + (lastUserQuestion || report?.title || 'this data')))" class="relative text-left rounded-lg border border-gray-200 p-2 bg-[#F4F7FF] transition cursor-pointer hover:-translate-y-px hover:shadow-md hover:border-[#d9c4b6]">
							<span class="absolute top-1.5 right-1.5 text-[8px] font-bold leading-none px-1 py-0.5 rounded bg-blue-100 text-blue-700">AI</span>
							<svg width="15" height="15" fill="none" stroke="#3B6FE0" stroke-width="1.9" viewBox="0 0 24 24"><rect x="3" y="11" width="4" height="9"/><rect x="10" y="6" width="4" height="14"/><rect x="17" y="3" width="4" height="17"/></svg>
							<div class="mt-1.5 text-[10.5px] font-semibold text-[#2C53A8] leading-tight">Dashboard</div>
						</button>
						<button @click="openOutputModal('slides', onSlidesCta)" class="relative text-left rounded-lg border border-gray-200 p-2 bg-[#FFF4EF] transition cursor-pointer hover:-translate-y-px hover:shadow-md hover:border-[#d9c4b6]">
							<span class="absolute top-1.5 right-1.5 text-[8px] font-bold leading-none px-1 py-0.5 rounded bg-[#FEE9DF] text-[#C2541E]">PPT</span>
							<svg width="15" height="15" fill="none" stroke="#D2603A" stroke-width="1.8" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="13" rx="1.5"/><path d="M8 21h8M12 17v4"/></svg>
							<div class="mt-1.5 text-[10.5px] font-semibold text-[#C2541E] leading-tight">Slides</div>
						</button>
						<button @click="openOutputModal('excel', onExcelCta)" class="relative text-left rounded-lg border border-gray-200 p-2 bg-[#EEFAF1] transition cursor-pointer hover:-translate-y-px hover:shadow-md hover:border-[#d9c4b6]">
							<span class="absolute top-1.5 right-1.5 text-[8px] font-bold leading-none px-1 py-0.5 rounded bg-[#D8F3E1] text-[#157A43]">XLS</span>
							<svg width="15" height="15" fill="none" stroke="#1E9E57" stroke-width="1.8" viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M8 8l8 8M16 8l-8 8"/></svg>
							<div class="mt-1.5 text-[10.5px] font-semibold text-[#157A43] leading-tight">Excel</div>
						</button>
					</div>
				</div>

				<!-- ============ BOTTOM: MERGED ACTIVITY (NOW + Progress + collapsibles + Outputs) ============ -->
				<div class="px-3 pb-4 space-y-2.5">

					<!-- NOW banner (always visible) -->
					<div class="rounded-xl border border-[#EAD8CD] bg-[#FFF9F6] px-3 py-2 flex items-center gap-2">
						<span class="w-1.5 h-1.5 rounded-full flex-none" :class="(activityNow || runActive) ? 'bg-[#C2541E] animate-pulse' : 'bg-gray-300'"></span>
						<span class="text-[10px] font-bold tracking-wide text-[#C2541E] flex-none">NOW</span>
						<span class="text-[12px] text-gray-700 truncate">{{ activityNowLabel }}</span>
					</div>

					<!-- PROGRESS card (always visible) -->
					<div class="rounded-xl border border-gray-200 p-3">
						<div class="flex items-center justify-between mb-2">
							<span class="text-[10px] font-bold uppercase tracking-wide text-gray-400">Progress</span>
							<span class="text-[11px] font-semibold text-gray-500">{{ activityDoneCount }} / {{ activityTotal }}</span>
						</div>
						<div v-if="activeSteps.length" class="space-y-1.5 text-[12px] max-h-[220px] overflow-y-auto no-scrollbar">
							<div v-for="step in activeSteps" :key="step.id" class="flex items-center gap-2">
								<span
									class="w-2 h-2 rounded-full flex-none"
									:class="step.status === 'done' ? 'bg-green-500'
										: (step.recovered || step.status === 'warn') ? 'bg-amber-400'
										: step.status === 'err' ? 'bg-red-500'
										: step.status === 'run' ? 'bg-[#C2541E] animate-pulse'
										: 'bg-gray-300'"
								></span>
								<span class="font-medium truncate">{{ (step.recovered || step.status === 'warn') ? (step.recoveredLabel || 'self-fixed') : step.title }}</span>
								<span
									v-if="step.recovered || step.status === 'warn'"
									class="ms-auto text-[9px] font-bold px-1.5 py-0.5 rounded bg-amber-100 text-amber-700 flex-none"
								>retry</span>
								<span v-else-if="step.status === 'done'" class="ms-auto text-green-500 flex-none">&#10003;</span>
								<span v-else-if="step.status === 'err'" class="ms-auto text-red-500 flex-none">&#9888;</span>
							</div>
						</div>
						<div v-else class="text-[12px] text-gray-400 py-1">{{ (lastSystemMessage && lastSystemMessage.status === 'stopped') ? 'Run stopped — no steps ran.' : 'No steps yet for this run.' }}</div>
						<div class="h-1.5 bg-gray-100 rounded-full overflow-hidden mt-2.5">
							<div class="h-full bg-[#C2541E] transition-all" :style="{ width: activityProgressPct + '%' }"></div>
						</div>
						<div class="text-[10px] text-gray-400 mt-1.5">{{ activityDoneCount }} of {{ activityTotal }} steps · context budget &mdash; / &mdash; tokens</div>
					</div>

					<!-- DATA SOURCES (collapsible, open by default) -->
					<details open class="rounded-xl border border-gray-200">
						<summary class="flex items-center gap-2 px-3 py-2 cursor-pointer select-none">
							<svg class="chev flex-none" width="11" height="11" fill="none" stroke="#9aa1ac" stroke-width="2.4" viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg>
							<span class="text-[10px] font-bold uppercase tracking-wide text-gray-400">Data sources</span>
							<span class="ms-auto text-[9px] font-bold px-1.5 py-0.5 rounded bg-gray-100 text-gray-500">{{ (report?.data_sources || []).length }}</span>
						</summary>
						<div class="px-3 pb-2 space-y-1 text-[12px] max-h-[150px] overflow-y-auto">
							<div
								v-for="ds in (report?.data_sources || [])"
								:key="ds?.id"
								class="flex items-center gap-2"
							>
								<svg width="13" height="13" fill="none" stroke="#9aa1ac" stroke-width="1.8" viewBox="0 0 24 24" class="flex-none"><ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.6 3.6 3 8 3s8-1.4 8-3V5"/></svg>
								<span class="truncate">{{ ds?.name || ds?.alias || 'source' }}</span>
								<span
									class="ms-auto text-[9px] font-bold px-1.5 py-0.5 rounded flex-none"
									:class="ds?.active === false ? 'bg-gray-100 text-gray-500' : 'bg-green-100 text-green-700'"
								>{{ ds?.active === false ? 'ref' : 'active' }}</span>
							</div>
							<div v-if="!(report?.data_sources || []).length" class="text-[12px] text-gray-400 py-1">none</div>
						</div>
					</details>

					<!-- SKILLS USED (collapsible, closed) -->
					<details class="rounded-xl border border-gray-200">
						<summary class="flex items-center gap-2 px-3 py-2 cursor-pointer select-none">
							<svg class="chev flex-none" width="11" height="11" fill="none" stroke="#9aa1ac" stroke-width="2.4" viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg>
							<span class="text-[10px] font-bold uppercase tracking-wide text-gray-400">Skills used</span>
							<span class="ms-auto text-[9px] font-bold px-1.5 py-0.5 rounded bg-gray-100 text-gray-500">{{ activitySkills.length }}</span>
						</summary>
						<div class="px-3 pb-2 space-y-1 text-[12px]">
							<div
								v-for="skill in activitySkills"
								:key="skill.id"
								class="flex items-center gap-2"
							>
								<svg width="13" height="13" fill="none" stroke="#C2541E" stroke-width="1.9" viewBox="0 0 24 24" class="flex-none"><path d="M12 3l2.2 5.6L20 9.8l-4.4 3.6L17 19l-5-3-5 3 1.4-5.6L4 9.8l5.8-1.2z"/></svg>
								<span class="font-medium truncate">{{ skill.title }}</span>
								<span class="ms-auto text-[9px] font-bold px-1.5 py-0.5 rounded bg-[#FBEFE4] text-[#C2541E] flex-none">{{ skill.badge === 'run_skill_file' ? 'ran' : 'used' }}</span>
							</div>
							<div v-if="!activitySkills.length" class="text-[12px] text-gray-400 py-1">none this run</div>
						</div>
					</details>

					<!-- SUB-AGENTS (collapsible, closed) -->
					<details class="rounded-xl border border-gray-200">
						<summary class="flex items-center gap-2 px-3 py-2 cursor-pointer select-none">
							<svg class="chev flex-none" width="11" height="11" fill="none" stroke="#9aa1ac" stroke-width="2.4" viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg>
							<span class="text-[10px] font-bold uppercase tracking-wide text-gray-400">Sub-agents</span>
							<span class="ms-auto text-[9px] font-bold px-1.5 py-0.5 rounded bg-gray-100 text-gray-500">{{ activitySubagents.length }}</span>
						</summary>
						<div class="px-3 pb-2 space-y-1 text-[12px]">
							<div
								v-for="step in activitySubagents"
								:key="step.id"
								class="flex items-center gap-2"
							>
								<svg width="13" height="13" fill="none" stroke="#9aa1ac" stroke-width="1.8" viewBox="0 0 24 24" class="flex-none"><circle cx="9" cy="7" r="3"/><path d="M3 20c0-3 3-5 6-5s6 2 6 5"/><circle cx="17" cy="9" r="2.2"/><path d="M15 20c0-2.4 1.6-4 4-4"/></svg>
								<span class="font-medium truncate">{{ step.title }}</span>
								<span
									class="ms-auto text-[9px] font-bold px-1.5 py-0.5 rounded flex-none"
									:class="step.status === 'done' ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-500'"
								>{{ step.status === 'done' ? 'done' : 'running' }}</span>
							</div>
							<div v-if="!activitySubagents.length" class="text-[12px] text-gray-400 py-1">none</div>
						</div>
					</details>

					<!-- OUTPUTS THIS RUN -->
					<div class="rounded-xl border border-gray-200 p-3">
						<div class="flex items-center gap-2 mb-2">
							<span class="text-[10px] font-bold uppercase tracking-wide text-gray-400">Outputs this run</span>
							<span class="ms-auto text-[9px] font-bold px-1.5 py-0.5 rounded bg-[#FBEFE4] text-[#C2541E]">{{ activityOutputs.length }}</span>
						</div>
						<button
							v-for="step in activityOutputs"
							:key="step.id"
							@click="setPanelView('artifact', true)"
							class="w-full flex items-center gap-2 rounded-lg border border-gray-100 hover:border-[#d9c4b6] hover:bg-[#FFF9F6] px-2.5 py-2 text-[12px] text-left transition-colors mb-1"
						>
							<svg width="15" height="15" fill="none" stroke="#3B6FE0" stroke-width="1.9" viewBox="0 0 24 24" class="flex-none"><rect x="3" y="11" width="4" height="9"/><rect x="10" y="6" width="4" height="14"/><rect x="17" y="3" width="4" height="17"/></svg>
							<span class="font-medium leading-tight truncate min-w-0">{{ step.title }}</span>
							<span class="ms-auto text-[10px] text-gray-300 flex-none">open &rsaquo;</span>
						</button>
						<div v-if="!activityOutputs.length" class="text-[12px] text-gray-400 py-1">none</div>
					</div>

				</div>
			</template>
			</div>
			<!-- Summary View -->
			<div v-else-if="rightPanelView === 'summary'" class="h-full flex flex-col">
				<div class="flex-1 overflow-y-auto">
					<ChatSummary
							:reportId="report_id"
						:latestAnswer="latestAnswer"
						:messages="messages"
						:scheduledPrompts="scheduledPrompts"
						:artifactList="reportArtifacts"
						:queryList="queryList"
						:queryExecutions="summaryQueries"
						:trainingInstructions="summaryInstructions"
						:reportInstructions="reportInstructions"
						:pendingBuildId="pendingTrainingBuild?.id || null"
						:pendingTrainingBuild="pendingTrainingBuild"
						:pendingTrainingBuildDiff="pendingTrainingBuildDiff"
						:sessionSummary="sessionSummary"
						:sessionSummaryStale="sessionSummaryStale"
						:sessionSummaryLoading="sessionSummaryLoading"
						:senseMaking="latestSenseMaking"
						:senseMakingPending="decisionForming"
						@refreshSessionSummary="onRefreshSessionSummary"
						@approveTrainingBuild="onApproveTrainingBuild"
						@discardTrainingBuild="onDiscardTrainingBuild"
						@discardTrainingInstruction="onDiscardTrainingInstruction"
						:showClose="true"
						@close="toggleSplitScreen"
						@editScheduledPrompt="editScheduledPrompt"
						@openArtifact="handleOpenArtifact"
						@scrollToMessage="scrollToMessage"
					/>
					<div class="px-3">
						<ReportAnalysisNotebook :report-id="report_id" />
					</div>
				</div>
			</div>

			<!-- Activity View (Claude-style live step tracking) -->
			<div v-else-if="rightPanelView === 'activity'" class="h-full overflow-y-auto p-4">
				<!-- FIX 3: Now / Next banner. "Now" = the model's narration for the
				     current/most-recent step (falls back to its label). "Next" is the
				     upcoming planned step's label when derivable — omitted otherwise
				     (never fabricated). -->
				<div
					v-if="activityNow"
					class="border border-[#E8C9B5] rounded-xl px-3.5 py-3 mb-4"
					style="background: linear-gradient(180deg,#fff,#FBF6F2);"
				>
					<div class="flex items-center gap-1.5 text-[10px] font-semibold tracking-wide uppercase text-[#8B4427]">
						<Icon name="heroicons:play" class="w-3 h-3 flex-none" />
						Now
					</div>
					<div class="mt-1 text-[13px] leading-snug text-[#33373c]">{{ activityNow }}</div>
					<template v-if="activityNext">
						<div class="mt-2 text-[10px] font-semibold tracking-wide uppercase text-[#9aa0aa]">Next</div>
						<div class="mt-0.5 text-[12px] leading-snug text-[#6b7280]">{{ activityNext }}</div>
					</template>
				</div>

				<!-- PROGRESS card -->
				<!-- FIX 2: reserve a fixed min-height (~4 steps) so streaming steps
				     fill reserved space instead of shoving the sections below
				     downward (the "panel jumps" bug). Sections below stay pinned. -->
				<div class="border border-[#E7EAEE] rounded-xl p-3.5 mb-4 min-h-[180px] max-h-[340px] flex flex-col">
					<div class="flex items-center justify-between mb-2.5">
						<span class="text-[11px] tracking-wide uppercase text-[#6b7280] font-medium">Progress</span>
						<span class="text-[11px] text-[#6b7280]">{{ activityDoneCount }} / {{ activityTotal }}</span>
					</div>
					<div v-if="activityTotal > 0" class="flex-1 min-h-0 overflow-y-auto no-scrollbar -mx-1 px-1">
						<div v-for="step in activeSteps" :key="step.id">
							<div class="flex items-center gap-2.5 py-1 text-[13px] text-[#262a30]">
								<span
									class="w-2 h-2 rounded-full flex-none"
									:class="step.status === 'done' ? 'bg-[#3F7A4F]'
										: step.status === 'warn' ? 'bg-[#B5822F]'
										: step.status === 'err' ? 'bg-[#B3402F]'
										: step.status === 'run' ? 'bg-[#C2541E] animate-pulse'
										: 'bg-[#E8C9B5]'"
								></span>
								<span class="truncate">{{ step.title }}</span>
								<!-- recovered: amber "retried / self-fixed" pill -->
								<span
									v-if="step.recovered"
									class="text-[10px] font-semibold text-[#B07D2E] bg-[#F7EFE1] border border-[#E7D8B8] rounded-full px-1.5 py-0.5 flex-none"
								>{{ step.recoveredLabel || 'retried' }}</span>
								<span class="ms-auto text-[11px] text-[#6b7280]">
									<span v-if="step.status === 'done'" class="text-[#3F7A4F]">&#10003;</span>
									<span v-else-if="step.status === 'err'" class="text-[#B3402F]">&#9888;</span>
									<span v-else-if="step.status === 'warn'" class="text-[#B07D2E]">&#8635;</span>
								</span>
							</div>
							<!-- FIX 3: plain-language narration for this step (the model's own
							     reasoning, when present). Degrades to nothing when absent. -->
							<div v-if="step.why" class="ms-[18px] -mt-0.5 mb-1 text-[12px] leading-snug text-[#6b7280]">
								{{ step.why }}
							</div>
							<!-- recovered detail: amber summary + collapsible raw error -->
							<div v-if="step.recovered" class="ms-[18px] mb-1">
								<button
									class="text-[11px] text-[#6b7280] hover:text-[#262a30] underline decoration-dotted"
									@click="toggleStepError(step.id)"
								>{{ isStepErrorOpen(step.id) ? 'hide detail' : 'show detail' }}</button>
								<pre
									v-if="isStepErrorOpen(step.id) && step.errorDetail"
									class="mt-1 whitespace-pre-wrap break-words text-[11px] font-mono text-[#B07D2E] bg-[#F7EFE1] border border-[#E7D8B8] rounded-md px-2 py-1.5 max-h-32 overflow-y-auto m-0"
								>{{ step.errorDetail }}</pre>
							</div>
							<!-- final failure: red, expanded -->
							<div
								v-else-if="step.status === 'err' && step.errorDetail"
								class="ms-[18px] mb-1"
							>
								<pre
									class="mt-0.5 whitespace-pre-wrap break-words text-[11px] font-mono text-[#B3402F] bg-[#F7E9E6] border border-[#E7C7C0] rounded-md px-2 py-1.5 max-h-32 overflow-y-auto m-0"
								>{{ step.errorDetail }}</pre>
							</div>
						</div>
					</div>
					<div v-else class="text-[13px] text-[#6b7280] py-1">{{ (lastSystemMessage && lastSystemMessage.status === 'stopped') ? 'Run stopped — no steps ran.' : 'No steps yet for this run.' }}</div>
					<!-- progress bar (pinned to the bottom of the reserved card) -->
					<div class="h-[5px] bg-[#F4E5DA] rounded mt-auto overflow-hidden">
						<div class="h-full bg-[#C2541E] transition-all" :style="{ width: activityProgressPct + '%' }"></div>
					</div>
					<div class="text-[11px] text-[#6b7280] mt-1.5">
						{{ activityDoneCount }} of {{ activityTotal }} steps
						<span class="mx-1 text-[#E7EAEE]">|</span>
						<span class="text-[#6b7280]">context budget pending</span>
						<span class="text-[#6b7280]"> &mdash; / &mdash; tokens</span>
					</div>
				</div>

				<!-- DATA SOURCES -->
				<div class="text-[11px] tracking-wide uppercase text-[#6b7280] mt-4 mb-1.5">Data sources</div>
				<div
					v-for="ds in (report?.data_sources || [])"
					:key="ds?.id"
					class="flex items-center gap-2.5 px-2 py-1.5 rounded-lg text-[13px] text-[#262a30] hover:bg-[#F5F6F8]"
				>
					<Icon name="heroicons:circle-stack" class="w-3.5 h-3.5 text-[#6b7280] flex-none" />
					<span class="truncate">{{ ds?.name || ds?.alias || 'source' }}</span>
					<span
						class="ms-auto text-[10px] px-1.5 py-0.5 rounded-full"
						:class="ds?.active === false ? 'bg-[#F5F6F8] text-[#6b7280]' : 'bg-[#E7F2EA] text-[#3F7A4F]'"
					>{{ ds?.active === false ? 'ref' : 'active' }}</span>
				</div>
				<div v-if="!(report?.data_sources || []).length" class="text-[13px] text-[#6b7280] px-2 py-1.5">none</div>

				<!-- SKILLS USED -->
				<div class="text-[11px] tracking-wide uppercase text-[#6b7280] mt-4 mb-1.5">Skills used</div>
				<div
					v-for="step in activitySkills"
					:key="step.id"
					class="flex items-center gap-2.5 px-2 py-1.5 rounded-lg text-[13px] text-[#262a30] hover:bg-[#F5F6F8]"
				>
					<Icon name="heroicons:squares-2x2" class="w-3.5 h-3.5 text-[#6b7280] flex-none" />
					<span class="truncate">{{ step.title }}</span>
					<span class="ms-auto text-[10px] px-1.5 py-0.5 rounded-full bg-[#f3eefb] text-[#7c3aed]">used</span>
				</div>
				<div v-if="!activitySkills.length" class="text-[13px] text-[#6b7280] px-2 py-1.5">none this run</div>

				<!-- SUB-AGENTS -->
				<div class="text-[11px] tracking-wide uppercase text-[#6b7280] mt-4 mb-1.5">Sub-agents</div>
				<div
					v-for="step in activitySubagents"
					:key="step.id"
					class="flex items-center gap-2.5 px-2 py-1.5 rounded-lg text-[13px] text-[#262a30] hover:bg-[#F5F6F8]"
				>
					<Icon name="heroicons:user-group" class="w-3.5 h-3.5 text-[#6b7280] flex-none" />
					<span class="truncate">{{ step.title }}</span>
					<span
						class="ms-auto text-[10px] px-1.5 py-0.5 rounded-full"
						:class="step.status === 'done' ? 'bg-[#E7F2EA] text-[#3F7A4F]' : 'bg-[#F5F6F8] text-[#6b7280]'"
					>{{ step.status === 'done' ? 'done' : 'running' }}</span>
				</div>
				<div v-if="!activitySubagents.length" class="text-[13px] text-[#6b7280] px-2 py-1.5">none</div>

				<!-- OUTPUTS -->
				<div class="text-[11px] tracking-wide uppercase text-[#6b7280] mt-4 mb-1.5">Outputs</div>
				<div
					v-for="step in activityOutputs"
					:key="step.id"
					class="flex items-center gap-2.5 px-2 py-1.5 rounded-lg text-[13px] text-[#262a30] hover:bg-[#F5F6F8]"
				>
					<Icon name="heroicons:chart-bar-square" class="w-3.5 h-3.5 text-[#6b7280] flex-none" />
					<span class="truncate">{{ step.title }}</span>
				</div>
				<div v-if="!activityOutputs.length" class="text-[13px] text-[#6b7280] px-2 py-1.5">none</div>
			</div>

			<!-- Slides View -->
			<!-- Real presentation artifact (mode='slides') renders in the proven ArtifactFrame
			     (React artifact code + PPTX export). Falls back to the client-side SlidesPanel
			     deck only when no slides artifact exists ("build one from your charts"). -->
			<!-- File preview (deck / pdf / sheet) rendered inline in the output panel -->
			<div v-else-if="rightPanelView === 'fileview'" class="h-full min-h-0">
				<ReportSlideViewer
					v-if="viewerFileId"
					:file-id="viewerFileId"
					:filename="viewerFileName"
					inline
					@close="closeViewer"
				/>
			</div>

			<div v-else-if="rightPanelView === 'slides'" class="h-full flex flex-col min-h-0">
				<!-- A produced deck FILE (deck-pro pptx) exists → open it directly in the
				     inline slide viewer with a version dropdown (no empty flash). Legacy
				     artifact decks still use ArtifactFrame below. -->
				<ReportSlideViewer
					v-if="hasSlideDeck"
					:file-id="slideDeckViewId"
					:filename="slideDeckViewFile?.filename"
					inline
					:versions="latestSlideDeckGroup?.versions || []"
					@select-version="onSlideDeckSelectVersion"
					@close="toggleSplitScreen"
					class="h-full"
				/>
				<ArtifactFrame
					v-else-if="reportLoaded && report?.id && hasSlidesArtifact"
					:report-id="report.id"
					:report="report"
					mode-filter="slides"
					@close="toggleSplitScreen"
					class="h-full"
				/>
				<!-- Empty deck (no slides artifact AND nothing to build from, e.g. the
				     "Monthly EBITDA" report with 0 slides): a clear CTA instead of blank. -->
				<div
					v-else-if="!hasSlidesArtifact && !(visualizations || []).length"
					class="h-full flex flex-col items-center justify-center text-center gap-3 px-6"
				>
					<div class="w-12 h-12 rounded-xl bg-[#F5F6F8] flex items-center justify-center">
						<Icon name="heroicons:presentation-chart-bar" class="w-6 h-6 text-[#C2541E]" />
					</div>
					<div class="text-sm font-semibold text-[#1c1e22]">No slides yet</div>
					<div class="text-[13px] text-[#6b7280] max-w-xs leading-relaxed">
						Generate a deck from this report — ask the chat to <span class="font-medium text-[#1c1e22]">&ldquo;create a slide deck&rdquo;</span>.
					</div>
				</div>
				<!-- Flag ON: build a REAL slides artifact (python-pptx deck + chart
				     previews + .pptx) from the report's existing charts — no chat. On
				     success the artifacts refetch flips hasSlidesArtifact → the
				     ArtifactFrame branch above renders the real deck. -->
				<div
					v-else-if="oneClickEnabled"
					class="h-full flex flex-col items-center justify-center text-center gap-3 px-6"
				>
					<div class="w-12 h-12 rounded-xl bg-[#F5F6F8] flex items-center justify-center">
						<Icon name="heroicons:presentation-chart-bar" class="w-6 h-6 text-[#C2541E]" />
					</div>
					<div class="text-sm font-semibold text-[#1c1e22]">Build a slide deck</div>
					<div class="text-[13px] text-[#6b7280] max-w-xs leading-relaxed">
						Turn this report's charts into a polished presentation with real charts, ready to export as PowerPoint.
					</div>
					<button
						class="mt-1 px-4 py-2 rounded-lg bg-[#C2541E] hover:bg-[#A8330F] text-white text-[13px] font-medium flex items-center gap-2 transition-colors disabled:opacity-60"
						:disabled="slideGenLoading"
						@click="generateSlideDeck"
					>
						<Icon
							:name="slideGenLoading ? 'heroicons:arrow-path' : 'heroicons:sparkles'"
							:class="['w-4 h-4', slideGenLoading ? 'animate-spin' : '']"
						/>
						{{ slideGenLoading ? 'Generating deck…' : 'Generate slide deck' }}
					</button>
					<p v-if="slideGenLoading" class="text-[11px] text-[#9aa0aa]">
						This takes ~15–30s — building slides and rendering chart previews.
					</p>
					<p v-if="slideGenError" class="text-[12px] text-[#C0362C] max-w-xs">{{ slideGenError }}</p>
				</div>
				<!-- Flag OFF: legacy lightweight client-side deck. -->
				<SlidesPanel v-else :visualizations="visualizations" :reportTitle="report?.title || 'Report'" />
			</div>

			<!-- Excel View (workbook — one sheet per query result) -->
			<div v-else-if="rightPanelView === 'excel'" class="h-full flex flex-col min-h-0">
				<ExcelPanel :sheets="excelSheets" :workbookTitle="report?.title || 'Workbook'" />
			</div>

			<!-- Agent View -->
			<div v-else-if="rightPanelView === 'agent'" class="h-full flex flex-col">
				<div class="flex-1 overflow-y-auto">
					<ReportAgentPanel ref="agentPanelRef" :agents="currentAgents" :showClose="true" @close="toggleSplitScreen" @starter-click="handleExampleClick" @connected="handleAgentConnected" />
				</div>
			</div>

			<!-- Grid View (DashboardComponent - Edit Mode) -->
			<DashboardComponent
				v-else-if="rightPanelView === 'grid' && reportLoaded && (visualizations || []).length >= 0"
				ref="dashboardRef"
				:report="report"
				:edit="true"
				:visualizations="visualizations"
				:textWidgetsIds="textWidgetsIds"
				:isStreaming="isStreaming"
				@toggleSplitScreen="toggleSplitScreen"
				@editVisualization="handleEditQuery"
				@toggleArtifactView="setPanelView('artifact', true)"
				class="h-full"
			/>

			<!-- Legacy Dashboard View (reports with dashboard_layout_versions but no artifacts) -->
			<DashboardComponent
				v-else-if="rightPanelView === 'artifact' && reportLoaded && hasLegacyLayout && !hasArtifacts"
				ref="dashboardRef"
				:report="report"
				:edit="true"
				:visualizations="visualizations"
				:textWidgetsIds="textWidgetsIds"
				:isStreaming="isStreaming"
				:hideArtifactSwitch="true"
				@toggleSplitScreen="toggleSplitScreen"
				@editVisualization="handleEditQuery"
				class="h-full"
			/>

			<!-- One-click Dashboard CTA (flag ON): no page artifact yet but the report
			     HAS charts → offer to build a real dashboard artifact, instead of the
			     ArtifactFrame "No artifacts yet" dead empty state. On success the
			     artifacts refetch flips hasPageArtifact → the ArtifactFrame below renders. -->
			<div
				v-else-if="rightPanelView === 'artifact' && reportLoaded && report?.id && !hasLegacyLayout && exploreUiEnabled && !pageMetricsView && !hasPageArtifact && !pageArtifactSpec && (report?.data_sources || []).length"
				class="h-full flex flex-col items-center justify-center text-center gap-3 px-6"
			>
				<div class="w-12 h-12 rounded-xl bg-[#F5F6F8] flex items-center justify-center">
					<Icon name="heroicons:squares-plus" class="w-6 h-6 text-[#C2541E]" />
				</div>
				<div class="text-sm font-semibold text-[#1c1e22]">Explore dashboard</div>
				<div class="text-[13px] text-[#6b7280] max-w-xs leading-relaxed">
					Build an interactive KPI-rail + dimension-leaderboard workbench straight from this agent's data — no chat needed.
				</div>
				<button
					class="mt-1 px-4 py-2 rounded-lg bg-[#C2541E] hover:bg-[#A8330F] text-white text-[13px] font-medium flex items-center gap-2 transition-colors disabled:opacity-60"
					:disabled="exploreGenLoading"
					@click="buildExploreDashboard"
				>
					<Icon
						:name="exploreGenLoading ? 'heroicons:arrow-path' : 'heroicons:squares-2x2'"
						:class="['w-4 h-4', exploreGenLoading ? 'animate-spin' : '']"
					/>
					{{ exploreGenLoading ? 'Building…' : '⌂ Build Explore dashboard' }}
				</button>
				<p v-if="exploreGenError" class="text-[12px] text-[#C0362C] max-w-xs">{{ exploreGenError }}</p>
			</div>

			<!-- Build-a-dashboard CTA (HYBRID_ONECLICK_ARTIFACTS) -->
			<div
				v-else-if="rightPanelView === 'artifact' && reportLoaded && report?.id && !hasLegacyLayout && !hasPageArtifact && !pageArtifactSpec && oneClickEnabled && (visualizations || []).length"
				class="h-full flex flex-col items-center justify-center text-center gap-3 px-6"
			>
				<div class="w-12 h-12 rounded-xl bg-[#F5F6F8] flex items-center justify-center">
					<Icon name="heroicons:squares-2x2" class="w-6 h-6 text-[#C2541E]" />
				</div>
				<div class="text-sm font-semibold text-[#1c1e22]">Build a dashboard</div>
				<div class="text-[13px] text-[#6b7280] max-w-xs leading-relaxed">
					Turn this report's charts into an interactive dashboard with KPI cards and a responsive grid.
				</div>
				<button
					class="mt-1 px-4 py-2 rounded-lg bg-[#C2541E] hover:bg-[#A8330F] text-white text-[13px] font-medium flex items-center gap-2 transition-colors disabled:opacity-60"
					:disabled="dashGenLoading"
					@click="onDashboardCta"
				>
					<Icon
						:name="dashGenLoading ? 'heroicons:arrow-path' : 'heroicons:sparkles'"
						:class="['w-4 h-4', dashGenLoading ? 'animate-spin' : '']"
					/>
					{{ dashGenLoading ? 'Generating dashboard…' : 'Generate dashboard' }}
				</button>
				<p v-if="dashGenLoading" class="text-[11px] text-[#9aa0aa]">
					This takes ~15–30s — building the dashboard from your charts.
				</p>
				<p v-if="dashGenError" class="text-[12px] text-[#C0362C] max-w-xs">{{ dashGenError }}</p>
			</div>


			<!-- Explore dashboard (HYBRID_EXPLORE_UI): the latest page artifact carries a
			     declarative metrics_view spec + the flag is on → render the native Rill-style
			     workbench (KPI rail + dimension leaderboards + compare + Explain + pivot). -->
			<ExploreDashboard
				v-else-if="rightPanelView === 'artifact' && reportLoaded && report?.id && !hasLegacyLayout && exploreView && exploreUiEnabled && pageMetricsView && pageMetricsViewDsId"
				:data-source-id="pageMetricsViewDsId"
				:spec="pageMetricsView"
				class="h-full"
			/>

			<!-- Dashboard Spec native grid (HYBRID_DASHBOARD_SPEC, P1): the latest page
			     artifact carries a declarative widget spec + the flag is on → render a
			     native progressive-reveal grid instead of the React-blob iframe. -->
			<DashboardSpecGrid
				v-else-if="rightPanelView === 'artifact' && reportLoaded && report?.id && !hasLegacyLayout && dashboardSpecEnabled && pageArtifactSpec"
				:spec="pageArtifactSpec"
				:report-id="report.id"
				:artifact-id="pageArtifactIdForSpec || undefined"
				class="h-full"
			/>

			<!-- Artifact View / Dash tab (handles all states: loading, empty, has artifacts).
			     mode-filter="page" → shows dashboards only; the slides deck lives in the Slides tab. -->
			<ArtifactFrame
				v-else-if="rightPanelView === 'artifact' && reportLoaded && report?.id && !hasLegacyLayout"
				:report-id="report.id"
				:report="report"
				mode-filter="page"
				@close="toggleSplitScreen"
				class="h-full"
			/>

			<!-- Empty state for grid view -->
			<div v-else-if="rightPanelView === 'grid' && reportLoaded && !(visualizations || []).length" class="p-4 text-center text-gray-500 h-full">
				No dashboard items yet.
			</div>
		</template>
	</SplitScreenLayout>

	<!-- Trace Modal -->
	<TraceModal
		v-model="showTraceModal"
		:report-id="report_id"
		:completion-id="selectedCompletionForTrace || ''"
		@openInstruction="openInstructionById"
	/>

	<!-- Query Code Editor Modal -->
	<QueryCodeEditorModal
		:visible="showQueryEditor"
		:query-id="queryEditorProps.queryId"
		:step-id="queryEditorProps.stepId"
		:initial-code="queryEditorProps.initialCode"
		:title="queryEditorProps.title"
		@close="closeQueryEditor"
		@stepCreated="onStepCreated"
	/>

	<!-- Image Preview Modal -->
	<ImagePreviewModal ref="imagePreviewModalRef" />

	<!-- Smart Workbook Build Sheet (HYBRID_SMART_WORKBOOK — flag OFF = never mounts) -->
	<Teleport to="body">
		<DashboardSmartWorkbookSheet
			v-if="smartWorkbookOpen"
			:reportId="report_id"
			:open="smartWorkbookOpen"
			@close="smartWorkbookOpen = false"
			@skip="() => { smartWorkbookOpen = false; setPanelView('excel', true) }"
			@built="() => { smartWorkbookOpen = false; setPanelView('excel', true) }"
		/>
	</Teleport>

	<!-- Smart Slides Sheet (HYBRID_SMART_SLIDES) — flag OFF = never rendered -->
	<Teleport to="body">
		<DashboardSmartSlidesSheet
			v-if="smartSlidesOpen"
			:reportId="report_id"
			:open="smartSlidesOpen"
			:deck-pro="deckProEnabled"
			@deckpro="onDeckProBrief"
			@close="smartSlidesOpen = false"
			@skip="smartSlidesOpen = false; setPanelView('slides', true)"
			@built="smartSlidesOpen = false; checkHasArtifacts()"
		/>
	</Teleport>

	<!-- Smart Dashboard Build Sheet (HYBRID_SMART_DASHBOARD — flag OFF = never mounts) -->
	<Teleport to="body">
		<DashboardSmartBuildSheet
			v-if="report?.id"
			:report-id="String(report.id)"
			:open="smartSheetOpen"
			@close="smartSheetOpen = false"
			@skip="smartSheetOpen = false; generateDashboard()"
			@built="onSmartBuilt"
		/>
		<DashboardOutputCustomizeModal
			:open="outputModalOpen"
			:variant="outputModalVariant"
			:prefill="outputModalPrefill"
			@close="outputModalOpen = false"
			@generate="onOutputGenerate"
		/>
	</Teleport>

	<!-- Continuous training (HYBRID_CONTINUOUS_TRAINING): review-inbox drawer.
	     The trigger now lives as a Review icon in the right-panel switcher (above);
	     the old floating pill was removed (it overlapped the artifact toolbar). -->
	<ReportTrainingInbox
		:open="showTrainingInbox"
		:sections="trainingInboxSections"
		:counts="trainingInboxCounts"
		@close="showTrainingInbox = false"
		@action="onTrainingInboxAction"
	/>

	<!-- Quiet rail: instruction detail drawer (Context section) -->
	<InstructionDrawer
		v-model="instrDrawerOpen"
		:instruction="instrDrawerItem"
		@changed="onInstrDrawerChanged"
	/>

</template>

<script setup lang="ts">
import { ref, reactive, nextTick, onMounted, onUnmounted, onBeforeUnmount, watch, computed, type ComponentPublicInstance } from 'vue'
import PromptBoxV2 from '~/components/prompt/PromptBoxV2.vue'
// W3: explicit import required — Nuxt auto-import does NOT reliably pick up
// components/work/* (tree-shaken from nuxt generate otherwise).
import WorkTrace from '~/components/work/WorkTrace.vue'
import QuickStartCards from '~/components/prompt/QuickStartCards.vue'
import ReportTrainingInbox from '~/components/report/ReportTrainingInbox.vue'
import InstructionDrawer from '~/components/report/InstructionDrawer.vue'
import CreateWidgetTool from '~/components/tools/CreateWidgetTool.vue'
import CreateDataTool from '~/components/tools/CreateDataTool.vue'
import CreateDashboardTool from '~/components/tools/CreateDashboardTool.vue'
import CreateArtifactTool from '~/components/tools/CreateArtifactTool.vue'
import ReadArtifactTool from '~/components/tools/ReadArtifactTool.vue'
import ReadQueryTool from '~/components/tools/ReadQueryTool.vue'
import SearchReportsTool from '~/components/tools/SearchReportsTool.vue'
import ReadReportTool from '~/components/tools/ReadReportTool.vue'
import EditArtifactTool from '~/components/tools/EditArtifactTool.vue'
import DescribeTablesTool from '~/components/tools/DescribeTablesTool.vue'
import DescribeEntityTool from '~/components/tools/DescribeEntityTool.vue'
import ReadResourcesTool from '~/components/tools/ReadResourcesTool.vue'
import InspectDataTool from '~/components/tools/InspectDataTool.vue'
import MCPTool from '~/components/tools/MCPTool.vue'
import WriteCsvTool from '~/components/tools/WriteCsvTool.vue'
import WriteToExcelTool from '~/components/tools/WriteToExcelTool.vue'
import WriteOfficeJsCodeTool from '~/components/tools/WriteOfficeJsCodeTool.vue'
import ReadExcelRangeTool from '~/components/tools/ReadExcelRangeTool.vue'
import ReadExcelAsCsvTool from '~/components/tools/ReadExcelAsCsvTool.vue'
import SearchFilesTool from '~/components/tools/SearchFilesTool.vue'
import ListFilesTool from '~/components/tools/ListFilesTool.vue'
import ReadFileTool from '~/components/tools/ReadFileTool.vue'
import RouteModelTool from '~/components/tools/RouteModelTool.vue'
import SessionEvent from '~/components/SessionEvent.vue'
import InstructionSuggestions from '@/components/InstructionSuggestions.vue'
import CreateInstructionTool from '~/components/tools/CreateInstructionTool.vue'
import EditInstructionTool from '~/components/tools/EditInstructionTool.vue'
import SendEmailTool from '~/components/tools/SendEmailTool.vue'
import CreateScheduledTaskTool from '~/components/tools/CreateScheduledTaskTool.vue'
import CancelScheduledTaskTool from '~/components/tools/CancelScheduledTaskTool.vue'
import ListAgentExecutionsTool from '~/components/tools/ListAgentExecutionsTool.vue'
import WebFetchTool from '~/components/tools/WebFetchTool.vue'
import WebSearchTool from '~/components/tools/WebSearchTool.vue'
import ClarifyTool from '~/components/tools/ClarifyTool.vue'
import WaitTool from '~/components/tools/WaitTool.vue'
import SearchInstructionsTool from '~/components/tools/SearchInstructionsTool.vue'
import SearchEvalsTool from '~/components/tools/SearchEvalsTool.vue'
import CreateEvalTool from '~/components/tools/CreateEvalTool.vue'
import RunEvalTool from '~/components/tools/RunEvalTool.vue'
import InstructionModalComponent from '~/components/InstructionModalComponent.vue'
import DataSourceIcon from '~/components/DataSourceIcon.vue'
import ChatDataInsights from '~/components/chat/ChatDataInsights.vue'
import ExecuteCodeTool from '~/components/tools/ExecuteCodeTool.vue'
import ToolWidgetPreview from '~/components/tools/ToolWidgetPreview.vue'
import SplitScreenLayout from '~/components/report/SplitScreenLayout.vue'
import ReportHeader from '~/components/report/ReportHeader.vue'
import { useRunSound } from '~/composables/useRunSound'
const runSound = useRunSound()
import ReportAgentPanel from '~/components/report/ReportAgentPanel.vue'
import ChatSummary from '~/components/report/ChatSummary.vue'
import ReportSlideViewer from '~/components/report/ReportSlideViewer.vue'
import ReportAnalysisNotebook from '~/components/report/ReportAnalysisNotebook.vue'
import DecisionCard from '~/components/DecisionCard.vue'
import SlidesPanel from '~/components/report/SlidesPanel.vue'
import ExcelPanel from '~/components/report/ExcelPanel.vue'
import ForkBanner from '~/components/ForkBanner.vue'
import ForkedQueriesPanel from '~/components/ForkedQueriesPanel.vue'
import DashboardComponent from '~/components/DashboardComponent.vue'
import ArtifactFrame from '~/components/dashboard/ArtifactFrame.vue'
import DashboardSpecGrid from '~/components/dashboard/DashboardSpecGrid.vue'
import ExploreDashboard from '~/components/explore/ExploreDashboard.vue'
import CompletionItemFeedback from '~/components/CompletionItemFeedback.vue'
import TraceModal from '~/components/console/TraceModal.vue'
import QueryCodeEditorModal from '~/components/tools/QueryCodeEditorModal.vue'
import ImagePreviewModal from '~/components/ImagePreviewModal.vue'
import Spinner from '~/components/Spinner.vue'
import InstructionText from '~/components/instructions/InstructionText.vue'
import { useCan } from '~/composables/usePermissions'
import { MarkdownRender } from 'markstream-vue'
import 'markstream-vue/index.css'

// Types
type ChatRole = 'user' | 'system'
type ChatStatus = 'in_progress' | 'success' | 'error' | 'stopped'

interface ToolCall {
	id: string
	tool_name: string
	tool_action?: string
	status: string
	result_summary?: string
	result_json?: any
	arguments_json?: any
	duration_ms?: number
	created_widget_id?: string
	created_step_id?: string
    created_widget?: any
    created_step?: any
    created_visualizations?: any[]
}

interface CompletionBlock {
	id: string
	seq?: number
	block_index: number
	phase?: string | null
	status: string
	content?: string
	reasoning?: string
	title?: string
	icon?: string
	started_at?: string
	completed_at?: string
	plan_decision?: {
		reasoning?: string
		assistant?: string
		final_answer?: string
		analysis_complete?: boolean
		plan_type?: string
	}
	tool_execution?: ToolCall
}

interface ChatMessage {
	id: string
	role: ChatRole
	status?: ChatStatus
	prompt?: { content: string; mentions?: Array<{ name: string; items: any[] }> }
	completion_blocks?: CompletionBlock[]
	tool_calls?: ToolCall[]
	created_at?: string
	// Backend system completion id used for sigkill
	system_completion_id?: string
	sigkill?: string | null
	feedback_score?: number
	// Transient streaming error message (set from SSE completion.error)
	error_message?: string
	// Optional structured error
	error?: any
	// Files attached to this completion (images, etc.)
	files?: { id: string; filename: string; content_type: string }[]
	// Instruction suggestions generated during this completion
	instruction_suggestions?: Array<{ text: string; category: string }>
	// Loading state for feedback-triggered suggestions
	instruction_suggestions_loading?: boolean
	// Scheduled prompt tag
	scheduled_prompt_id?: string | null
	// Suggested follow-up questions (fetched after the run finishes)
	followups?: string[]
	followups_loading?: boolean
}

const { t, locale: i18nLocale } = useI18n({ useScope: 'global' })
const RTL_LOCALES = new Set(['he', 'ar', 'fa', 'ur'])
const isRtl = computed(() => RTL_LOCALES.has(i18nLocale.value))
const route = useRoute()
const router = useRouter()
const report_id = (route.params.id as string) || ''

// Re-mount this page whenever the report id changes so client-side navigation
// between reports (e.g. clicking items in the ChatHistoryRail) reloads exactly
// like a full refresh — onMounted re-runs loadReport()/loadCompletions(). Without
// this key, Nuxt reuses the component across /reports/:id param changes and the
// content never reloads (blank chat on click, only fixed by a manual refresh).
// pageTransition:false — the global out-in page fade (nuxt.config) + this dynamic
// `key` remount race so the new page's enter never fires on report→report nav
// (old page leaves, new stays hidden → blank pane with NO console error; refresh
// works because a full load has no enter-transition). Opt this route out of the
// fade; the rest of the app keeps it. Keep the key so the page still remounts.
definePageMeta({
  key: (route) => route.params.id as string,
  pageTransition: false,
})

// Excel add-in mode detection (for compact UI)
const { isExcel, excelSelection } = useExcel()

// Permissions
const canViewConsole = computed(() => useCan('view_console'))

const messages = ref<ChatMessage[]>([])
const promptBoxRef = ref<InstanceType<typeof PromptBoxV2> | null>(null)

// List of queries for the summary pills — derived from created_steps in completions
const queryList = computed(() => {
	const list: { id: string; label: string; rowCount?: number; messageId: string; stepId: string }[] = []
	const seen = new Set<string>()
	for (const m of messages.value) {
		if (!m.completion_blocks) continue
		for (const b of m.completion_blocks) {
			const step = b.tool_execution?.created_step as any
			if (step && b.tool_execution?.status === 'success') {
				const stepId = step.id || step.query_id || ''
				if (stepId && seen.has(stepId)) continue
				if (stepId) seen.add(stepId)
				list.push({
					id: stepId,
					label: step.title || 'Query',
					rowCount: step.data?.info?.total_rows ?? undefined,
					messageId: m.id,
					stepId
				})
			}
		}
	}
	return list
})

const showContextIndicator = computed(() => {
	const completedSystem = messages.value.some(
		(m) => m.role === 'system' && ['success', 'error', 'stopped'].includes(m.status || '')
	)
	return completedSystem
})
// Pagination state
const pageLimit = 10
const hasMore = ref<boolean>(true)
const isLoadingMore = ref<boolean>(false)
const cursorBefore = ref<string | null>(null)
const promptText = ref<string>('')
const isStreaming = ref<boolean>(false)
// Tracks whether the main completion (analysis) is still running.
// Flips to false on completion.finished/error, even though isStreaming stays true
// for the knowledge harness tail. Used to unblock the prompt box early.
const isCompletionInProgress = ref<boolean>(false)
const copiedMessageId = ref<string | null>(null)
let currentController: AbortController | null = null

// Phase 3 — live elapsed timer for the in-progress "Working" header. A reactive
// clock that ticks once a second ONLY while streaming (interval cleared when the
// run ends), so the header can show "Working · 0:42" counting up. Cosmetic.
const nowTick = ref<number>(Date.now())
let nowTickHandle: ReturnType<typeof setInterval> | null = null
watch(isStreaming, (on) => {
	if (on) {
		nowTick.value = Date.now()
		if (nowTickHandle == null) nowTickHandle = setInterval(() => { nowTick.value = Date.now() }, 1000)
	} else if (nowTickHandle != null) {
		clearInterval(nowTickHandle); nowTickHandle = null
	}
})
function liveElapsed(m: any): string {
	const startMs = m?.created_at ? new Date(m.created_at).getTime() : nowTick.value
	let s = Math.max(0, Math.round((nowTick.value - startMs) / 1000))
	const mm = Math.floor(s / 60); s = s % 60
	return mm > 0 ? `${mm}:${String(s).padStart(2, '0')}` : `${s}s`
}
// Watchdog: if NO SSE event arrives for this long (or the stream closes without a
// terminal completion.finished/[DONE]/completion.error), force the run into an error
// state so the "Thinking…" spinner can never hang forever. Reset on every received
// event; cleared on any terminal path + on unmount.
const STREAM_WATCHDOG_MS = 240000
let streamWatchdog: ReturnType<typeof setTimeout> | null = null
function clearStreamWatchdog() {
	if (streamWatchdog) { clearTimeout(streamWatchdog); streamWatchdog = null }
}
// Mark a still-in_progress run as failed (stops the spinner via status flip) and
// surface a short inline error. Idempotent: no-op once the run has left in_progress.
function failRunUnexpectedly(sysId: string, message?: string) {
	const idx = messages.value.findIndex(m => m.id === sysId)
	if (idx === -1) return
	const m = messages.value[idx]
	if (m.status && m.status !== 'in_progress') return
	const errMsg = message || 'The run stopped unexpectedly. Please try again.'
	m.status = 'error' as any
	m.error_message = m.error_message || errMsg
	if (!m.completion_blocks?.some((b: any) => b.status === 'error')) {
		m.completion_blocks = m.completion_blocks || []
		m.completion_blocks.push({ id: `error-${Date.now()}`, block_index: 999, status: 'error', content: m.error_message })
	}
	isCompletionInProgress.value = false
}
function armStreamWatchdog(sysId: string) {
	clearStreamWatchdog()
	streamWatchdog = setTimeout(async () => {
		// SSE went silent — but a slow model legitimately runs a long, silent
		// single call while building a dashboard/artifact, and the backend task
		// keeps going after the client stops listening. Before declaring failure,
		// RECOVER: reload completions and see if the run actually finished. Only
		// error if it's genuinely still in_progress.
		isStreaming.value = false
		try { currentController?.abort() } catch {}
		currentController = null
		pendingApprovals.value = []
		try {
			await loadCompletions({ skipEstimate: true })
			const m = messages.value.find(x => x.id === sysId)
			if (!m || (m.status && m.status !== 'in_progress')) {
				// finished (or replaced by the reloaded, finalized row) → no error
				isCompletionInProgress.value = false
				try { await loadReport() } catch {}
				return
			}
		} catch { /* fall through to the error state below */ }
		failRunUnexpectedly(sysId)
	}, STREAM_WATCHDOG_MS)
}
const scrollContainer = ref<HTMLElement | null>(null)
const scrollAnchor = ref<HTMLElement | null>(null)
// No absolute prompt box; no padding ref needed
// Scroll state tracking
const isUserAtBottom = ref<boolean>(true)
const suppressAutoScroll = ref<boolean>(false)
const lastScrollTop = ref<number>(0)
// Hysteresis thresholds
const NEAR_BOTTOM_PX = 96
const RETURN_TO_BOTTOM_PX = 12
// Debounced scroll scheduling during streaming
const pendingScroll = ref<boolean>(false)
let scrollRAF: number | null = null

// Trace modal state
const showTraceModal = ref(false)
const selectedCompletionForTrace = ref<string | null>(null)

// Report and Dashboard state
const reportLoaded = ref(false)
const reportNotFound = ref(false)
const completionsLoaded = ref(false)
const report = ref<any | null>(null)
// Browser tab / shortcut name — otherwise it falls back to the report UUID in
// the URL. Falls back to a friendly default while the report loads.
useHead(() => ({ title: report.value?.title || 'Report' }))
const visualizations = ref<any[]>([])
const dashboardRef = ref<any | null>(null)

// Excel tab: derive workbook sheets from this report's query-result tables.
// Defensive — walks completion_blocks for any tool_execution.result_json that
// carries a tabular result (data_model.columns + rows, in either array-of-arrays
// or array-of-objects shape). Never throws; empty -> Excel shows its empty state.
// Server-sourced workbook (one sheet per query's latest success step). The
// /api/queries list strips step rows, so the Excel tab can't be built from
// loaded charts client-side — this endpoint returns the real grids. Auto-filled
// on report load (flag-gated). Falls back to message-scraped sheets below.
const serverSheets = ref<{ name: string; columns: string[]; rows: any[][] }[]>([])

async function loadWorkbook() {
	if (!oneClickEnabled.value) return
	try {
		const { data } = await useMyFetch<any>(`/reports/${report_id}/workbook`)
		const s = (data.value as any)?.sheets
		serverSheets.value = Array.isArray(s) ? s : []
	} catch {
		serverSheets.value = []  // fail-soft → message-scraped sheets
	}
}

// Sheets scraped from the loaded chat messages (the original source).
const messageSheets = computed(() => {
	const out: { name: string; columns: string[]; rows: any[][] }[] = []
	try {
		for (const m of (messages.value || [])) {
			for (const b of ((m as any)?.completion_blocks || [])) {
				const rj: any = b?.tool_execution?.result_json
				if (!rj) continue
				const dm: any = rj.data_model || rj
				let cols: string[] = []
				if (Array.isArray(dm.columns)) {
					cols = dm.columns.map((c: any) =>
						typeof c === 'string' ? c
						: (c?.generated_column_name || c?.name || c?.title || String(c)))
				}
				let rows: any[] = rj.rows || dm.rows || rj.data || dm.data
				if (!Array.isArray(rows) || rows.length === 0) continue
				// normalize array-of-objects -> array-of-arrays
				if (!Array.isArray(rows[0]) && typeof rows[0] === 'object') {
					if (!cols.length) cols = Object.keys(rows[0])
					rows = rows.map((r: any) => cols.map((c) => r?.[c]))
				}
				if (!cols.length && Array.isArray(rows[0])) {
					cols = rows[0].map((_: any, i: number) => `C${i + 1}`)
				}
				if (!cols.length) continue
				const name = String(
					b?.tool_execution?.result_summary || rj.title || `Sheet ${out.length + 1}`
				).slice(0, 28)
				out.push({ name, columns: cols, rows })
			}
		}
	} catch (e) { /* fail-soft -> empty workbook */ }
	return out
})

// The Excel tab prefers the server workbook (real grids for every chart);
// falls back to message-scraped sheets when the flag is off / fetch fails.
const excelSheets = computed(() =>
	serverSheets.value.length ? serverSheets.value : messageSheets.value
)
const textWidgetsIds = ref<string[]>([])

// Report summary (queries + instructions independent of message pagination)
const summaryQueries = ref<any[]>([])
const summaryInstructions = ref<any[]>([])
// Historical list of instructions created during this report's agent runs.
// Separate from summaryInstructions (which is pending-only) so the Summary
// tab can keep showing accepted instructions after the build is approved.
const reportInstructions = ref<any[]>([])
const pendingTrainingBuild = ref<{ id: string; status: string; total_instructions: number } | null>(null)
const pendingTrainingBuildDiff = ref<{ added_lines: number; removed_lines: number } | null>(null)
const isPublishingBuild = ref(false)

async function loadPendingBuildDiff() {
    const build = pendingTrainingBuild.value
    if (!build) { pendingTrainingBuildDiff.value = null; return }
    try {
        const mainRes = await useMyFetch<any>('/builds/main')
        const mainId = mainRes?.data?.value?.id
        if (!mainId || mainId === build.id) {
            pendingTrainingBuildDiff.value = { added_lines: 0, removed_lines: 0 }
            return
        }
        const { data } = await useMyFetch<any>(`/builds/${build.id}/diff/details?compare_to=${mainId}`)
        const items = (data?.value?.items || []) as any[]
        let added = 0, removed = 0
        for (const it of items) {
            const prev = (it.previous_text || '').split('\n')
            const next = (it.text || '').split('\n')
            const prevSet = new Set(prev)
            const nextSet = new Set(next)
            if (it.change_type === 'added') { for (const l of next) if (!prevSet.has(l)) added++ }
            else if (it.change_type === 'removed') { for (const l of prev) if (!nextSet.has(l)) removed++ }
            else {
                for (const l of next) if (!prevSet.has(l)) added++
                for (const l of prev) if (!nextSet.has(l)) removed++
            }
        }
        pendingTrainingBuildDiff.value = { added_lines: added, removed_lines: removed }
    } catch {
        pendingTrainingBuildDiff.value = null
    }
}

async function onApproveTrainingBuild(payload: { buildId: string; instructionIds: string[] } | string) {
    const buildId = typeof payload === 'string' ? payload : payload?.buildId
    const instructionIds = typeof payload === 'string' ? undefined : payload?.instructionIds
    if (!buildId || isPublishingBuild.value) return
    isPublishingBuild.value = true
    try {
        const body: any = {}
        if (instructionIds && instructionIds.length > 0) body.instruction_ids = instructionIds
        const { error } = await useMyFetch(`/builds/${buildId}/publish`, { method: 'POST', body })
        if (error.value) throw error.value
        pendingTrainingBuild.value = null
        pendingTrainingBuildDiff.value = null
        await loadReportSummary()
        agentPanelRef.value?.refreshInstructions?.()
        mobileAgentPanelRef.value?.refreshInstructions?.()
        // Notify any open tracked-changes views / tool cards for these instructions.
        if (typeof window !== 'undefined') {
            for (const id of (instructionIds || [])) {
                window.dispatchEvent(new CustomEvent('instruction:resolved', {
                    detail: { instructionId: id, buildId, action: 'accept' },
                }))
            }
        }
    } catch (e) {
        console.error('Failed to approve training build', e)
    } finally {
        isPublishingBuild.value = false
    }
}

async function onDiscardTrainingBuild(buildId: string) {
    if (!buildId) return
    if (!confirm('Discard all staged instruction changes from this session?')) return
    try {
        const { error } = await useMyFetch(`/builds/${buildId}/reject`, {
            method: 'POST',
            body: { reason: 'discarded from training session pill' },
        })
        if (error.value) throw error.value
        pendingTrainingBuild.value = null
        await loadReportSummary()
        // No specific instructionId — listeners that filter by id will ignore;
        // generic listeners (report page itself) just refresh.
        if (typeof window !== 'undefined') {
            window.dispatchEvent(new CustomEvent('instruction:resolved', {
                detail: { instructionId: null, buildId, action: 'reject' },
            }))
        }
    } catch (e) {
        console.error('Failed to discard training build', e)
    }
}

async function onDiscardTrainingInstruction(payload: { buildId: string; instructionId: string }) {
    const { buildId, instructionId } = payload || ({} as any)
    if (!buildId || !instructionId) return
    try {
        const { error } = await useMyFetch(
            `/builds/${buildId}/contents/${instructionId}`,
            { method: 'DELETE' },
        )
        if (error.value) throw error.value
        await loadReportSummary()
        if (typeof window !== 'undefined') {
            window.dispatchEvent(new CustomEvent('instruction:resolved', {
                detail: { instructionId, buildId, action: 'reject' },
            }))
        }
    } catch (e) {
        console.error('Failed to remove instruction from training build', e)
    }
}

// Listen for resolutions originating elsewhere (modal tracked-changes panel,
// tool cards) so the pill state stays in sync without prop drilling.
function onInstructionResolved(_e: Event) {
    // Re-fetch both: summary drives the pending pill; reportInstructions
    // drives the historical "Instructions" section in ChatSummary.
    loadReportSummary().catch(() => {})
    loadReportInstructions().catch(() => {})
}
onMounted(() => {
    if (typeof window !== 'undefined') {
        window.addEventListener('instruction:resolved', onInstructionResolved)
    }
})
onBeforeUnmount(() => {
    if (typeof window !== 'undefined') {
        window.removeEventListener('instruction:resolved', onInstructionResolved)
    }
})

// Scheduled prompts state
const scheduledPrompts = ref<any[]>([])
const editingScheduledPrompt = ref<any>(null)
const showEditScheduledPromptModal = ref(false)
const expandedScheduledIds = ref<Set<string>>(new Set())

function toggleScheduledExpand(messageId: string) {
	if (expandedScheduledIds.value.has(messageId)) {
		expandedScheduledIds.value.delete(messageId)
	} else {
		expandedScheduledIds.value.add(messageId)
	}
}

function isScheduledExpanded(messageId: string): boolean {
	return expandedScheduledIds.value.has(messageId)
}

const showTrainingInstructionModal = ref(false)
const editingTrainingInstruction = ref<any>(null)

// Agent panel refs
const agentPanelRef = ref<InstanceType<typeof ReportAgentPanel> | null>(null)
const mobileAgentPanelRef = ref<InstanceType<typeof ReportAgentPanel> | null>(null)

// Live list of agents (data sources) selected in the prompt box — used to drive ReportAgentPanel
const currentAgents = ref<any[]>([])

// --- Knowledge grounding scope (bounded-context visibility, arXiv:2605.22502) ---
// IMPORTANT: declared BEFORE the data_sources watcher below. That watcher is
// { immediate: true }, so its callback runs synchronously during setup and calls
// loadGroundingScope(), which reads/writes groundingScope (even on the early-return,
// no-data-sources path). If this ref were declared after the watcher, the immediate
// run would throw a TDZ ("Cannot access 'groundingScope' before initialization") and
// blank the entire report page. Do not move this below the watch.
const groundingScope = ref({ tables_total: 0, tables_injected: 0, metrics_total: 0, metrics_injected: 0 })

// Guard: the composer's agent picker emits its (global) selection during report
// load, which usually differs from THIS report's persisted data_sources. Without
// this, that spurious init emit is mistaken for a user agent-switch and bounces a
// report-with-history to /reports/new (blank page). Arm the switch handler only
// AFTER the report has settled, so only genuine user picks branch to a new report.
const agentSwitchArmed = ref(false)
let _armTimer: any = null
// Dedupe guard (Phase 1a — the load-bearing fix). The composer picker re-emits its
// selection reactively (our own `report.value.data_sources = val` re-feeds the prop →
// picker re-emits the SAME set → handler fires again → ~73× hydrate loop). We stamp the
// last-processed id-set here; an identical consecutive emit short-circuits before any
// PUT/mutation. This is the primary loop-breaker; the `agentSwitchArmed` timer below is
// only a fallback for telling init-emits from user picks.
const _lastPickerIds = ref<string>('')
watch(() => report.value?.data_sources, (val) => {
    if (val && currentAgents.value.length === 0) currentAgents.value = [...val]
    loadGroundingScope()
    loadDsTableCounts()
    // Phase 3: `_armTimer` is set once and never nulled, so `!_armTimer` prevents any
    // re-created timer even if this watch fires repeatedly. The timer is only a fallback;
    // the real loop-breaker is the `_lastPickerIds` dedupe in onAgentPickerChange.
    if (val && !agentSwitchArmed.value && !_armTimer) {
        _armTimer = setTimeout(() => { agentSwitchArmed.value = true }, 1500)
    }
}, { immediate: true })
async function loadGroundingScope() {
    const ids = (report.value?.data_sources || []).map((d: any) => d?.id).filter(Boolean)
    if (!ids.length) { groundingScope.value = { tables_total: 0, tables_injected: 0, metrics_total: 0, metrics_injected: 0 }; return }
    try {
        const { data } = await useMyFetch(`/knowledge/context-scope?data_source_ids=${encodeURIComponent(ids.join(','))}`, { method: 'GET' })
        if (data.value) groundingScope.value = data.value as any
    } catch { /* non-fatal */ }
}

// Phase 4 — real per-source table counts for the Working Folders "no tables"
// badge. report.data_sources[] (DataSourceReportSchema) carries NO reliable
// count — connections[].table_count is a schema default and stays 0 in the report
// payload — so fetch the true counts from /data_sources/active and cross-reference
// by id. A source is flagged empty ONLY when we hold a confirmed count of 0 for it
// (never inferred from a missing field → no fabricated "no tables").
const dsTableCounts = ref<Record<string, number>>({})
async function loadDsTableCounts() {
    try {
        const { data } = await useMyFetch<any[]>('/data_sources/active?include_unconnected=true', { method: 'GET' })
        const rows = (data.value as any[]) || []
        const map: Record<string, number> = {}
        for (const r of rows) {
            if (r?.id != null) map[String(r.id)] = Number(r.table_count ?? 0)
        }
        dsTableCounts.value = map
    } catch { /* non-fatal: show no badge rather than a wrong one */ }
}
// Plan P5 — render the folder auto-plan on the chat screen. A task run from a
// project folder navigates here carrying ?task=; fetch that task's events and
// surface the single runtime.autoplan (the sources / table scope / approval leash
// the agent set for itself) so a non-technical user sees how the task was set up.
// Read-only, fail-soft; renders nothing unless the event exists.
const autoPlan = ref<any>(null)
const autoPlanDsNames = ref<string[]>([])
async function loadAutoPlan() {
    const taskId = route.query.task ? String(route.query.task) : ''
    if (!taskId) return
    try {
        const { data } = await useMyFetch<any>(`/tasks/${taskId}/events?after=-1`, { method: 'GET' })
        const dv = data.value as any
        const evs = Array.isArray(dv) ? dv : (dv?.events || dv?.items || [])
        const plan = [...evs].reverse().find((e: any) => e?.type === 'runtime.autoplan')
        if (!plan) return
        autoPlan.value = plan.data || {}
        const ids: string[] = autoPlan.value.data_source_ids || []
        if (ids.length) {
            try {
                const { data: dd } = await useMyFetch<any[]>('/data_sources/active?include_unconnected=true', { method: 'GET' })
                const byId: Record<string, string> = {}
                for (const r of ((dd.value as any[]) || [])) if (r?.id != null) byId[String(r.id)] = r.name || r.type || 'source'
                autoPlanDsNames.value = ids.map((i) => byId[String(i)] || 'source')
            } catch { /* names best-effort */ }
        }
    } catch { /* no auto-plan → card hidden */ }
}

// ── W3: durable Work-task transcript ────────────────────────────────────────
// When this report page is opened for a durable Work task the URL carries
// ?task=<taskId>. In that mode the request-scoped completion stream is EMPTY
// (the backend _run_task consumes it server-side), so the live trace must come
// from the durable, event-sourced task log (GET /tasks/{id}/events). We poll
// that log and render it with the shared <WorkTrace/> (same as projects/[id]).
// NO ?task= → normal Chat, byte-identical (none of this runs).
const workTaskId = computed(() => (route.query.task ? String(route.query.task) : ''))
const isWorkTaskView = computed(() => !!workTaskId.value)
const workEvents = ref<any[]>([])
const workTaskStatus = ref('')
let workAfter = -1
let workPollHandle: ReturnType<typeof setInterval> | null = null

function isWorkTerminal(s: string): boolean {
    return s === 'done' || s === 'failed' || s === 'completed'
}
function stopWorkTaskPoll() {
    if (workPollHandle) { clearInterval(workPollHandle); workPollHandle = null }
}
async function pollWorkTask() {
    const id = workTaskId.value
    if (!id) return
    try {
        const { data } = await useMyFetch<any>(`/tasks/${id}/events?after=${workAfter}`, { method: 'GET' })
        const resp = data.value as any
        if (!resp) return
        for (const e of (resp.events || [])) {
            workEvents.value.push(e)
            if (typeof e?.seq === 'number' && e.seq > workAfter) workAfter = e.seq
        }
        if (resp.status) workTaskStatus.value = resp.status
        if (isWorkTerminal(workTaskStatus.value)) stopWorkTaskPoll()
    } catch { /* fail-soft — never throw, keep polling */ }
}
function startWorkTaskPoll() {
    if (!isWorkTaskView.value) return
    stopWorkTaskPoll()
    pollWorkTask()                                  // immediate first pull (replay)
    workPollHandle = setInterval(pollWorkTask, 1800)
}
onBeforeUnmount(stopWorkTaskPoll)

// True only when we hold a confirmed real count for this source AND it is 0.
function coworkDsEmpty(ds: any): boolean {
    const id = ds?.id != null ? String(ds.id) : ''
    return !!id && Object.prototype.hasOwnProperty.call(dsTableCounts.value, id) && dsTableCounts.value[id] === 0
}

// True when this report already holds a real (persisted or in-flight) conversation.
// Mirrors the page's own empty-state logic (see the `messages.length` chat list +
// "New report · no messages yet" banner): a fresh 0-chat report loads with an empty
// `messages` array, so any message present here means real history.
const hasChatHistory = computed(() => messages.value.length > 0)

// Shared agent selection (drives the /reports/new draft flow).
const { selectAgents } = useAgent()

// The composer / agent picker changed the selected Data Agent(s).
// APPROVED BEHAVIOR: switching the agent inside a report that ALREADY has chat
// history must START A NEW REPORT scoped to the new agent — never rewrite an
// existing conversation's grounding. Switching inside a FRESH (0-chat) report may
// re-scope in place so the working folders + grounding strip follow the new agent.
async function onAgentPickerChange(val: any[]) {
    const newIds = (val || []).map((a: any) => a?.id).filter(Boolean)
    // Phase 1a DEDUPE: an identical consecutive emit is a no-op. A reactive re-emit of the
    // SAME id-set (e.g. from our own `report.value.data_sources = val` below re-feeding the
    // picker prop) must NOT touch report state again — that is exactly the infinite loop.
    // Sorted+joined stable key so order can't produce a false miss.
    const key = [...newIds].sort().join(',')
    if (key === _lastPickerIds.value) return
    const curIds = (report.value?.data_sources || []).map((d: any) => d?.id).filter(Boolean)
    const sameSet = newIds.length === curIds.length && newIds.every((id: string) => curIds.includes(id))

    // Not yet armed = this is the picker initializing during report load, NOT a user
    // switch. Just sync the local header selection; never navigate or persist here.
    if (!agentSwitchArmed.value) {
        currentAgents.value = val
        return
    }

    // Report has a conversation AND the pick actually differs -> branch to a NEW
    // report scoped to the new agent (do NOT mutate this report's grounding). Seed
    // the shared selection that /reports/new reads, then use the same entry route.
    if (hasChatHistory.value && !sameSet) {
        selectAgents(newIds)
        await navigateTo('/reports/new')
        return
    }

    // Fresh report (or no real change): re-scope in place. Header follows currentAgents.
    currentAgents.value = val
    if (sameSet) return
    // Genuine change. SINGLE-WRITER INVARIANT: `DataSourceSelector.setReportBinding`
    // is the SOLE authoritative writer of this report's binding (studio_id + data_sources,
    // atomic, server-side). We must NOT PUT here (a second writer that omits studio_id)
    // and must NOT `loadReport()` (a refetch that RACES setReportBinding's commit: it
    // reads while studio_id is still the OLD studio, so the effective-sources resolver
    // returns the stale studio member and reverts the UI to the previous agent — the
    // exact "picked Power BI, Working Folder still MM Conso" bug). Instead just reflect
    // the pick LOCALLY (instant, no round-trip); the server is already updated by
    // setReportBinding, and a real page reload reads the correct effective binding.
    _lastPickerIds.value = key
    if (report.value) report.value.data_sources = val
    await loadGroundingScope()
}

// An agent was connected from ReportAgentPanel's credentials modal — refetch
// the report so updated per-user auth status flows back and the Connect prompt
// clears. (The OAuth redirect path reloads the page on return and refreshes on
// its own.)
async function handleAgentConnected() {
    await loadReport()
    if (report.value?.data_sources) currentAgents.value = [...report.value.data_sources]
}


// Ids of the report's bound folders/plugins → drive the selection-based suggestions.
const reportSourceIds = computed<string[]>(() => (currentAgents.value || []).map((a: any) => a.id).filter(Boolean))

// Home-parity hero (empty/new-report state only). Time-of-day greeting + first name,
// mirroring pages/index.vue. Fail-soft: no name → just the greeting.
const { data: reportCurrentUser } = useAuth()
const reportGreeting = computed(() => {
	const h = new Date().getHours()
	if (h < 5) return 'Working late'
	if (h < 12) return 'Good morning'
	if (h < 17) return 'Good afternoon'
	if (h < 22) return 'Good evening'
	return 'Working late'
})
const reportUserFirstName = computed(() => {
	const n = ((reportCurrentUser.value as any)?.name || '').trim()
	return n ? n.split(/\s+/)[0] : ''
})

async function openInstructionById(instructionId: string, opts?: { initialVersionNumber?: number | null }) {
	// Immediately switch to agent panel with loading state
	const panelRef = isMobile.value ? mobileAgentPanelRef : agentPanelRef
	if (isMobile.value) {
		mobileView.value = 'agent'
	} else {
		if (!isSplitScreen.value) isSplitScreen.value = true
		rightPanelView.value = 'agent'
	}
	await nextTick()
	panelRef.value?.setInstructionLoading(true)

	try {
		const { data, error } = await useMyFetch(`/instructions/${instructionId}`)
		if (!error.value && data.value) {
			panelRef.value?.openInstruction(data.value, { initialVersionNumber: opts?.initialVersionNumber ?? null })
			return
		}
	} catch {}
	panelRef.value?.setInstructionLoading(false)
	// Fallback: open in modal if fetch failed
	editingTrainingInstruction.value = { id: instructionId }
	showTrainingInstructionModal.value = true
}

async function editTrainingInstruction(inst: { instructionId: string }) {
	try {
		const { data, error } = await useMyFetch(`/instructions/${inst.instructionId}`)
		if (!error.value && data.value) {
			editingTrainingInstruction.value = data.value
		} else {
			editingTrainingInstruction.value = { id: inst.instructionId }
		}
	} catch {
		editingTrainingInstruction.value = { id: inst.instructionId }
	}
	showTrainingInstructionModal.value = true
}

function visibleInstructions(m: ChatMessage) {
	// Show every loaded instruction (including system-category ones) so the
	// count and popover match the agent trace modal, which lists all of them.
	return m._loaded_instructions || []
}

function isScheduledSystemExpanded(msg: ChatMessage): boolean {
	// Find the preceding user message with the same scheduled_prompt_id
	const idx = messages.value.indexOf(msg)
	if (idx > 0) {
		const prev = messages.value[idx - 1]
		if (prev.scheduled_prompt_id === msg.scheduled_prompt_id && prev.role === 'user') {
			return expandedScheduledIds.value.has(prev.id)
		}
	}
	return true
}

function formatScheduledDate(date?: string) {
	if (!date) return ''
	return new Date(date).toLocaleString()
}

function formatMessageDate(date?: string) {
	if (!date) return ''
	return new Date(date).toLocaleString(undefined, {
		month: 'short', day: 'numeric',
		hour: 'numeric', minute: '2-digit'
	})
}

// ---- Inbound webhook event-entry helpers ----
function webhookSourceIcon(source?: string): string {
	switch ((source || '').toLowerCase()) {
		case 'github': return 'heroicons-code-bracket-square'
		case 'jira': return 'heroicons-bug-ant'
		default: return 'heroicons-bolt'
	}
}
function webhookDecision(m: any): any {
	return m?.completion?.decision || null
}
function webhookActed(m: any): boolean {
	const d = webhookDecision(m)
	return !!(d && d.act)
}

function copyToClipboard(text?: string, messageId?: string) {
	if (!text) return
	navigator.clipboard.writeText(text)
	if (messageId) {
		copiedMessageId.value = messageId
		setTimeout(() => { copiedMessageId.value = null }, 1500)
	}
}

function getScheduledStats(userMsg: ChatMessage): string | null {
	// Find the paired system message
	const idx = messages.value.indexOf(userMsg)
	if (idx < 0 || idx >= messages.value.length - 1) return null
	const sysMsg = messages.value[idx + 1]
	if (!sysMsg || sysMsg.scheduled_prompt_id !== userMsg.scheduled_prompt_id || sysMsg.role !== 'system') return null
	const blocks = sysMsg.completion_blocks || []
	if (!blocks.length) return null

	let queries = 0
	let artifacts = 0
	for (const b of blocks) {
		const te = b.tool_execution
		if (!te || te.status !== 'success') continue
		if (te.tool_name === 'create_data' && te.created_step_id) queries++
		if (te.tool_name === 'create_artifact' || te.tool_name === 'edit_artifact') artifacts++
	}

	const parts: string[] = []
	parts.push(`${blocks.length} step${blocks.length !== 1 ? 's' : ''}`)
	if (queries) parts.push(`${queries} quer${queries !== 1 ? 'ies' : 'y'}`)
	if (artifacts) parts.push(`${artifacts} artifact${artifacts !== 1 ? 's' : ''}`)
	return parts.join(', ')
}

async function loadScheduledPrompts() {
    try {
        const { data } = await useMyFetch(`/reports/${report_id}/scheduled-prompts`)
        scheduledPrompts.value = (data.value as any[]) || []
    } catch {
        scheduledPrompts.value = []
    }
    // Start/stop the background poll based on whether this report has scheduled prompts
    if (scheduledPrompts.value.length > 0) {
        startScheduledCompletionsPoll()
    } else {
        stopScheduledCompletionsPoll()
    }
}

async function loadReportSummary() {
    try {
        const { data } = await useMyFetch(`/reports/${report_id}/summary`)
        const res = data.value as any
        summaryQueries.value = res?.queries || []
        summaryInstructions.value = (res?.instructions || []).map((i: any) => ({
            instructionId: i.instruction_id,
            title: i.title,
            category: i.category,
            isEdit: i.is_edit,
            lineCount: i.line_count,
            messageId: i.message_id,
            buildId: i.build_id,
        }))
        pendingTrainingBuild.value = res?.pending_training_build || null
        await loadPendingBuildDiff()
    } catch {
        summaryQueries.value = []
        summaryInstructions.value = []
        pendingTrainingBuild.value = null
        pendingTrainingBuildDiff.value = null
    }
}

async function loadReportInstructions() {
    try {
        const { data, error } = await useMyFetch(`/reports/${report_id}/instructions`)
        if (error.value) {
            console.warn('[reportInstructions] fetch error:', error.value)
        }
        const res = data.value as any
        reportInstructions.value = Array.isArray(res) ? res : []
        console.debug('[reportInstructions] loaded', reportInstructions.value.length, 'items')
    } catch (e) {
        console.warn('[reportInstructions] threw:', e)
        reportInstructions.value = []
    }
}

async function deleteScheduledPrompt(sp: any) {
    try {
        await useMyFetch(`/reports/${report_id}/scheduled-prompts/${sp.id}`, { method: 'DELETE' })
        await loadScheduledPrompts()
    } catch {}
}

async function toggleScheduledPromptActive(sp: any) {
    try {
        await useMyFetch(`/reports/${report_id}/scheduled-prompts/${sp.id}`, {
            method: 'PUT',
            body: { is_active: !sp.is_active },
        })
        await loadScheduledPrompts()
    } catch {}
}

function editScheduledPrompt(sp: any) {
    editingScheduledPrompt.value = sp
    showEditScheduledPromptModal.value = true
}

// Open the edit modal for a task created/cancelled from a chat tool result.
// The task may not be in the loaded list yet (just created), so refresh first.
async function openScheduledTaskById(taskId: string) {
    if (!taskId) return
    let sp = scheduledPrompts.value.find((s: any) => s.id === taskId)
    if (!sp) {
        await loadScheduledPrompts()
        sp = scheduledPrompts.value.find((s: any) => s.id === taskId)
    }
    if (sp) editScheduledPrompt(sp)
}

// Fork state — extract forked queries and artifact ref from the fork summary completion
const forkedQueries = ref<any[]>([])

async function enrichForkedQueries() {
    const forkSummary = messages.value.find((m: any) => m.is_fork_summary)
    if (!forkSummary?.fork_asset_refs) {
        forkedQueries.value = []
        return
    }
    const queryRefs = (forkSummary.fork_asset_refs as any[]).filter((r: any) => r.type === 'query')
    const enriched = await Promise.all(queryRefs.map(async (qRef: any) => {
        try {
            const { data } = await useMyFetch(`/api/queries/${qRef.id}/default_step`)
            const step = (data.value as any)?.step || null
            const toolExecution = step ? {
                id: `fork-${qRef.id}`,
                tool_name: 'query',
                status: 'success',
                created_step: step,
            } : null
            return {
                id: qRef.id,
                title: qRef.title || 'Untitled Query',
                description: qRef.description || '',
                toolExecution,
            }
        } catch {
            return {
                id: qRef.id,
                title: qRef.title || 'Untitled Query',
                description: qRef.description || '',
                toolExecution: null,
            }
        }
    }))
    forkedQueries.value = enriched
}

const forkedArtifactRef = computed(() => {
    const forkSummary = messages.value.find((m: any) => m.is_fork_summary)
    if (!forkSummary?.fork_asset_refs) return null
    const artifactRef = (forkSummary.fork_asset_refs as any[]).find((ref: any) => ref.type === 'artifact')
    return artifactRef || null
})

const nonSeedMessages = computed(() => {
    return messages.value.filter((m: any) => !m.is_fork_summary)
})

// Split screen state
const isSplitScreen = ref(false)
const leftPanelWidth = ref(450)
const isResizing = ref(false)

// The split layout no longer spans the full viewport — a chat-history rail now
// sits to its left on report pages. Panel widths must be sized off the layout's
// ACTUAL width, not window.innerWidth, or the right output dock overflows off the
// screen edge (renders as a clipped sliver). splitRef → the SplitScreenLayout root.
const splitRef = ref<any>(null)
let _splitRO: ResizeObserver | null = null
function availWidth(): number {
	const el = splitRef.value?.$el as HTMLElement | undefined
	const w = el?.clientWidth || 0
	return w > 400 ? w : window.innerWidth
}
// Re-size the panels when the container width changes (window resize, rail
// show/hide, and the first measure right after the layout mounts).
function recomputePanelWidth() {
	if (!isSplitScreen.value || isResizing.value || dashboardFirst.value) return
	leftPanelWidth.value = panelLeftWidthFor(rightPanelView.value)
}
watch(splitRef, (inst: any) => {
	if (_splitRO) { _splitRO.disconnect(); _splitRO = null }
	const el = inst?.$el as HTMLElement | undefined
	if (!el || typeof ResizeObserver === 'undefined') return
	_splitRO = new ResizeObserver(() => recomputePanelWidth())
	_splitRO.observe(el)
})
onBeforeUnmount(() => { if (_splitRO) { _splitRO.disconnect(); _splitRO = null } })

// ===== Dashboard-first layout (URL ?focus=dashboard) =====
// When on, the DASHBOARD fills the main area and the CHAT becomes a narrow dock
// on the right (collapsible). Triggered on mount; absent param = exactly today.
// Implementation is pure re-arrange/resize of the EXISTING panes (SplitScreenLayout
// flex-row-reverse + dock width) — no chat/composer/dashboard component is duplicated.
const dashboardFirst = ref(false)
// Slide-workspace mode (URL ?focus=slides). A specialisation of dashboardFirst:
// the deck owns the big main panel and the right dock is re-framed as a slide
// assistant (deck-only tabs hidden, "Edit & analyze slides" header, slide-scoped
// composer hint). Defaults false so the normal report view is byte-for-byte the
// same; only the focus=slides entry flips it on, exitDashboardFirst() resets it.
const slidesFocus = ref(false)
const dockCollapsed = ref(false)
const DOCK_WIDTH_OPEN = 360
const DOCK_WIDTH_COLLAPSED = 46
const DOCK_WIDTH_MIN = 300
const DOCK_WIDTH_MAX = 560
// User-resizable dock width (dashboard-first only). Persisted to localStorage.
const dockWidthPx = ref(DOCK_WIDTH_OPEN)
if (import.meta.client) {
	try {
		const saved = parseInt(localStorage.getItem('dash.dockWidth') || '', 10)
		if (!Number.isNaN(saved)) {
			dockWidthPx.value = Math.min(DOCK_WIDTH_MAX, Math.max(DOCK_WIDTH_MIN, saved))
		}
	} catch (e) { /* ignore */ }
}
function setDockWidth(w: number) {
	const clamped = Math.min(DOCK_WIDTH_MAX, Math.max(DOCK_WIDTH_MIN, Math.round(w)))
	dockWidthPx.value = clamped
	try { localStorage.setItem('dash.dockWidth', String(clamped)) } catch (e) { /* ignore */ }
}
const dockWidth = computed(() => dockCollapsed.value ? DOCK_WIDTH_COLLAPSED : dockWidthPx.value)
const initialMouseX = ref(0)
const initialPanelWidth = ref(0)

// Live prompt mode (mirrors PromptBoxV2 selection; initialised from report once loaded)
const currentPromptMode = ref<'chat' | 'deep' | 'training' | 'cowork'>('chat')
// Published to the shared rail so its Chat|Cowork toggle reflects a cowork run.
const activeReportMode = useState<string>('activeReportMode', () => '')
onBeforeUnmount(() => { activeReportMode.value = '' })
// Cowork approval gate: pending approval cards awaiting the user's Allow/Deny.
// Populated by the SSE 'cowork.approval_request' event; cleared on resolve/submit/finish.
const pendingApprovals = ref<any[]>([])
// HYBRID_ROLLING_COMPACT: completion ids that were the LAST folded turn of a
// rolling compaction (from a live `context.compacted` SSE). A subtle "conversation
// compacted" divider renders just below each boundary message. Session-live only —
// not seeded on reload (report GET doesn't carry report.config), so the divider is
// lost after a refresh; the fold itself persists server-side and still applies.
const compactedBoundaries = ref<string[]>([])
function isCompactBoundaryMsg(m: any): boolean {
	if (!m) return false
	const cid = m.system_completion_id || m.id
	return !!cid && compactedBoundaries.value.includes(cid)
}
function shouldShowCompactDividerBefore(mi: number): boolean {
	if (mi <= 0) return false
	return isCompactBoundaryMsg(messages.value[mi - 1])
}
// Draft text pushed into the prompt box without auto-submitting (e.g. training session).
const prefillText = ref('')
watch(() => report.value?.mode, (m) => { if (m) currentPromptMode.value = m as any }, { immediate: true })

// Right panel view mode — default Studio (the compact launcher home). Studio is
// the landing view on a fresh/empty chat and is NOT clobbered on load; the
// auto-pilot watchers still flip to Activity on run-start and Dashboard when a
// REAL artifact lands.
const rightPanelView = ref<'studio' | 'grid' | 'artifact' | 'agent' | 'summary' | 'activity' | 'slides' | 'excel' | 'fileview'>('studio')

// ===== Auto-pilot panel state =====
// Open the panel + show Activity while a run is in progress, then auto-flip to
// Dashboard when a chart/artifact lands. Manual action pins the view for the run.
const autoPilotPanel = ref(true)
const userPinnedView = ref(false)   // user clicked a tab this run -> stop auto-switching
const userClosedPanel = ref(false)  // user closed the panel this run -> don't auto-reopen
if (import.meta.client) {
	try {
		const saved = localStorage.getItem('dash_autopanel')
		if (saved !== null) autoPilotPanel.value = saved === '1'
	} catch (e) { /* ignore */ }
}
function toggleAutoPilot() {
	autoPilotPanel.value = !autoPilotPanel.value
	try { localStorage.setItem('dash_autopanel', autoPilotPanel.value ? '1' : '0') } catch (e) { /* ignore */ }
}
// Per-view left-panel width overrides — a user's manual drag persists per output
// view (studio keeps its own width, dashboard keeps its own). localStorage-backed.
// On entering a report, keep the right panel at the studio-mini dock and do NOT
// auto-widen into a dashboard/deck view until the user actually sends a task.
const suppressAutoPanel = ref(true)
const PANEL_WIDTH_KEY = 'dash.panelWidths'
const panelWidthOverrides = ref<Record<string, number>>({})
if (import.meta.client) {
	try {
		const saved = JSON.parse(localStorage.getItem(PANEL_WIDTH_KEY) || '{}')
		if (saved && typeof saved === 'object') panelWidthOverrides.value = saved
	} catch (e) { /* ignore */ }
}
function savePanelWidth(view: string, w: number) {
	panelWidthOverrides.value = { ...panelWidthOverrides.value, [view]: Math.round(w) }
	try { localStorage.setItem(PANEL_WIDTH_KEY, JSON.stringify(panelWidthOverrides.value)) } catch (e) { /* ignore */ }
}
// Per-tab panel width (left/chat px). A saved override wins; else per-view default.
// Studio = WIDE right output panel (left/chat ~42%). Clamp so chat never collapses
// below 360px nor the output panel below 280px.
function panelLeftWidthFor(view: string): number {
	const w = availWidth()
	// Studio launcher = ALWAYS a fixed-width dock. Constant right panel on every
	// screen size + on resize; never auto-scales and ignores any saved drag, so the
	// output cards keep the same size everywhere. Chat takes the rest (floored so a
	// small window can't collapse it entirely).
	const STUDIO_RIGHT_PX = 384
	if (view === 'studio') return Math.max(w - STUDIO_RIGHT_PX, 260)
	const override = panelWidthOverrides.value[view]
	if (override) return Math.min(Math.max(override, 360), w - 280)
	if (view === 'activity') return Math.round(w * 0.55)   // match Outputs width
	if (view === 'summary') return Math.round(w * 0.55)
	if (view === 'agent') return Math.round(w * 0.48)
	return Math.round(w * 0.40)                            // artifact/grid = wide right
}
// Single entry point to switch the panel view (auto or manual). manual=true pins it.
function setPanelView(view: 'studio' | 'grid' | 'artifact' | 'agent' | 'summary' | 'activity' | 'slides' | 'excel' | 'fileview', manual = false) {
	rightPanelView.value = view
	if (manual) userPinnedView.value = true
	if (!isMobile.value && isSplitScreen.value) {
		leftPanelWidth.value = panelLeftWidthFor(view)
	}
}

// Enable the dashboard-first layout: dashboard on main/left, chat dock on right.
// Reuses the EXISTING split + dashboard view (just flips arrangement via dashboardFirst).
function enterDashboardFirst() {
	if (isMobile.value) {
		mobileView.value = 'dashboard'
		return
	}
	dashboardFirst.value = true
	dockCollapsed.value = false
	userPinnedView.value = true                 // stop auto-pilot flipping away from the dashboard
	if (!isSplitScreen.value) toggleSplitScreen()
	rightPanelView.value = 'artifact'           // the dashboard (artifact/grid)
}

// Switch back to the normal chat-first layout + clean the ?focus query from the URL.
function exitDashboardFirst() {
	dashboardFirst.value = false
	slidesFocus.value = false
	dockCollapsed.value = false
	userPinnedView.value = false
	// Restore a normal panel width for the current view.
	if (!isMobile.value && isSplitScreen.value) {
		leftPanelWidth.value = panelLeftWidthFor(rightPanelView.value)
	}
	try {
		const q = { ...route.query }
		delete (q as any).focus
		router.replace({ query: q })
	} catch { /* non-fatal */ }
}

function toggleDockCollapsed() {
	dockCollapsed.value = !dockCollapsed.value
}

// ===== Studio launcher (compact) state =====
// Bottom live panel of the Studio pane: which slim feed is shown.
const studioFeed = ref<'activity' | 'agents' | 'skills'>('activity')
// Text of the most recent USER message — used to seed the generate prompts on
// the output cards. Falls back to the report title.
const lastUserQuestion = computed<string>(() => {
	try {
		for (let i = messages.value.length - 1; i >= 0; i--) {
			const m: any = messages.value[i]
			if (m?.role === 'user' && m?.prompt?.content && String(m.prompt.content).trim()) {
				return String(m.prompt.content).trim()
			}
		}
	} catch { /* ignore */ }
	return (report.value as any)?.title || ''
})

// Mobile view mode (full-screen single section on narrow screens)
const mobileView = ref<'chat' | 'summary' | 'dashboard' | 'agent'>('chat')
const isMobile = ref(false)

function checkMobile() {
	isMobile.value = window.innerWidth < 768
}

if (import.meta.client) {
	checkMobile()
	window.addEventListener('resize', checkMobile)
}

// Open the output panel (studio view: MAKE AN OUTPUT tiles + tabs) BY DEFAULT on
// a report, instead of waiting for the first run. Non-mobile only; userClosedPanel
// still wins (if the user closes it, it stays closed for the run).
onMounted(() => {
	if (!isMobile.value && !userClosedPanel.value) {
		isSplitScreen.value = true
		if (rightPanelView.value !== 'studio') rightPanelView.value = 'studio'
		// Open the studio output panel NARROW (~380px dock), chat gets the rest.
		leftPanelWidth.value = panelLeftWidthFor('studio')
	}
	loadAutoPlan()
	startWorkTaskPoll()   // W3: durable trace poll (no-op unless ?task= present)
})

// Completion id currently wired up to forward Office.js results back to the backend.
const currentOfficeJsCompletionId = ref<string | null>(null)

// Legacy report detection: has artifacts vs legacy dashboard_layout_versions
const hasArtifacts = ref(false)
const reportArtifacts = ref<any[]>([])
const hasLegacyLayout = ref(false)

// Studio-rail Files & Outputs tabs (new). Outputs reuse the already-loaded
// reportArtifacts; Files come from the report's file list. Both read-only.
const reportFiles = ref<any[]>([])
// Document files a skill produced (deck/workbook/report/pdf) ARE outputs, so they
// surface in the Outputs tab too — not only under Files. Keyed off content type +
// extension so a pptx/xlsx/docx/pdf from the file-lane shows where users look.
const _DOC_EXT = /\.(pptx|ppt|xlsx|xls|docx|doc|pdf)$/i
function _fileGlyphMode(f: any): 'slides' | 'excel' | 'doc' {
	const n = (f?.filename || '').toLowerCase()
	if (n.endsWith('.pptx') || n.endsWith('.ppt')) return 'slides'
	if (n.endsWith('.xlsx') || n.endsWith('.xls')) return 'excel'
	return 'doc'
}
// A produced OUTPUT document = attached to a system completion (completion_id is
// set by the agent that generated it) AND a viewer-renderable document type.
// Uploaded inputs (completion_id null) and connected-data files stay INPUT even
// when their extension is .pdf/.xlsx/.docx — extension alone mis-labels an
// uploaded pdf as an output.
const _isProducedDoc = (f: any) =>
	!!f?.completion_id && !f?.from_data_source && _DOC_EXT.test(f?.filename || '')
const docOutputs = computed(() =>
	(reportFiles.value || []).filter((f: any) => _isProducedDoc(f))
)
const outputsCount = computed(() =>
	(turnArtifacts.value?.length || 0) + turnDocGroups.value.length
)
// Source data = the report's files that are NOT produced documents (uploads,
// connected-data files). Shown under a quiet divider below the produced outputs.
// A file is attributable to the CURRENTLY-bound agent when it is either that
// agent's data file (from_data_source) OR a file the user uploaded directly to
// the report (belongs to no data source at all → owned_by_source false). A data
// file that belongs to some source but is NOT currently bound is a stale
// snapshot left by a formerly-bound agent (report file list is append-only).
const _isCurrentScopeInput = (f: any) =>
	!!f?.from_data_source || !f?.owned_by_source
const sourceFiles = computed(() => {
	const base = (reportFiles.value || []).filter((f: any) => !_isProducedDoc(f))
	// HYBRID_INPUT_SCOPE ON → drop stale snapshots from formerly-bound agents.
	if (!inputScopeEnabled.value) return base
	return base.filter((f: any) => _isCurrentScopeInput(f))
})
// HYBRID source toggle: pause / resume a bound connector for THIS chat.
// Paused sources stay bound (no disconnect / re-auth) but are excluded from the
// query planner (backend: completion_service._active_report_data_sources).
const disabledSources = ref<Set<string>>(new Set())
watch(() => (report.value as any)?.disabled_data_source_ids, (ids: any) => {
	disabledSources.value = new Set((ids || []).map((x: any) => String(x)))
}, { immediate: true })
const isSourceOn = (ds: any) => !disabledSources.value.has(String(ds?.id))
async function toggleSource(ds: any) {
	const id = String(ds?.id || '')
	if (!id) return
	const next = disabledSources.value.has(id)   // was paused → turning ON
	// optimistic
	const s = new Set(disabledSources.value)
	if (next) s.delete(id); else s.add(id)
	disabledSources.value = s
	try {
		await useMyFetch(`/reports/${report.value?.id}/data-sources/${id}/toggle`, {
			method: 'PATCH', body: { enabled: next },
		})
	} catch (e) {
		// revert on failure
		const r = new Set(disabledSources.value)
		if (next) r.add(id); else r.delete(id)
		disabledSources.value = r
	}
}

// Slide/document viewer state (opened from the file card or Output row).
// Group produced-document outputs by filename base (every rebuild persists a NEW
// file, so the same deck.pptx would otherwise list multiple times). Each group's
// versions are newest-first with a v{N} label; latest = versions[0].
const docOutputGroups = computed(() => {
	const groups = new Map<string, any[]>()
	for (const f of docOutputs.value) {
		const key = (f?.filename || '').toLowerCase()
		if (!groups.has(key)) groups.set(key, [])
		groups.get(key)!.push(f)
	}
	const out: any[] = []
	for (const [key, files] of groups) {
		const sorted = files.slice().sort((a: any, b: any) => {
			const ta = Date.parse(a?.created_at || a?.createdAt || '') || 0
			const tb = Date.parse(b?.created_at || b?.createdAt || '') || 0
			if (ta !== tb) return tb - ta
			const ia = String(a?.id || ''), ib = String(b?.id || '')
			if (ia !== ib) return ia < ib ? 1 : -1
			return 0
		})
		const n = sorted.length
		const versions = sorted.map((f: any, i: number) => ({ ...f, label: 'v' + (n - i) }))
		out.push({ key, filename: versions[0]?.filename || '', latest: versions[0], versions })
	}
	return out
})
// Outputs card: collapse produced files to the LATEST per type (slides / excel / doc)
// so a stale older deck doesn't linger beside the fresh one. "Show latest" dedupe.
const cardDocGroups = computed(() => {
	const byType = new Map<string, any>()
	for (const g of docOutputGroups.value) {
		const t = _fileGlyphMode(g.latest)
		const gt = Date.parse(g.latest?.created_at || g.latest?.createdAt || '') || 0
		const cur = byType.get(t)
		const ct = cur ? (Date.parse(cur.latest?.created_at || cur.latest?.createdAt || '') || 0) : -1
		if (!cur || gt >= ct) byType.set(t, g)
	}
	return Array.from(byType.values())
})
// Turn-scope the "Outputs from this task" card: only show outputs produced by the
// CURRENT turn, not everything accumulated in the report. Artifacts (e.g. a dashboard
// from an earlier turn) often have no completion_id, so we threshold on the last user
// prompt's timestamp — anything created at/after it belongs to this turn. Fail-soft:
// no reliable timestamp → fall back to showing all (previous behaviour).
const currentTurnStart = computed(() => {
	const users = messages.value.filter((m: any) => m.role === 'user')
	const last = users[users.length - 1]
	return Date.parse((last as any)?.created_at || (last as any)?.createdAt || '') || 0
})
const turnArtifacts = computed(() => {
	const t = currentTurnStart.value
	// A failed/pending build must never render an openable output row — the chat
	// already carries the failure block, and a dead "Open" button reads as a bug.
	const usable = (reportArtifacts.value || []).filter((a: any) => !a?.status || a.status === 'completed')
	if (!t) return usable
	return usable.filter((a: any) =>
		(Date.parse(a?.created_at || a?.createdAt || '') || 0) >= t)
})
const turnDocGroups = computed(() => {
	const t = currentTurnStart.value
	if (!t) return cardDocGroups.value
	return cardDocGroups.value.filter((g: any) =>
		(Date.parse(g.latest?.created_at || g.latest?.createdAt || '') || 0) >= t)
})
// Per-group selected version (fileId); defaults to the latest.
const docOutputSel = ref<Record<string, string>>({})
function groupSelectedId(group: any): string {
	return docOutputSel.value[group.key] || group.latest?.id
}
function groupSelectedFile(group: any): any {
	const id = groupSelectedId(group)
	return group.versions.find((v: any) => v.id === id) || group.latest
}
function setGroupSel(group: any, id: string) {
	docOutputSel.value = { ...docOutputSel.value, [group.key]: id }
}
// Slide-deck subset (.pptx/.ppt) of the produced-document groups.
const slideDeckGroups = computed(() =>
	docOutputGroups.value.filter((g: any) => /\.(pptx|ppt)$/i.test(g.filename || ''))
)
const latestSlideDeckGroup = computed(() => {
	let best: any = null, bestT = -1
	for (const g of slideDeckGroups.value) {
		const t = Date.parse(g.latest?.created_at || g.latest?.createdAt || '') || 0
		if (!best || t > bestT) { best = g; bestT = t }
	}
	return best
})
const latestSlideDeck = computed(() => latestSlideDeckGroup.value?.latest || null)
const hasSlideDeck = computed(() => !!latestSlideDeck.value)
// Currently-viewed slide-deck version; resets to newest when a new deck is built.
const selectedSlideDeckId = ref<string | null>(null)
watch(() => latestSlideDeck.value?.id, (id: any) => { selectedSlideDeckId.value = id || null })
const slideDeckViewId = computed(() => selectedSlideDeckId.value || latestSlideDeck.value?.id || null)
const slideDeckViewFile = computed(() => {
	const g = latestSlideDeckGroup.value
	if (!g) return null
	return g.versions.find((v: any) => v.id === slideDeckViewId.value) || g.latest
})
function onSlideDeckSelectVersion(id: string) { selectedSlideDeckId.value = id }
const viewerFileId = ref<string | null>(null)
const viewerFileName = ref<string>('')
function openViewer(f: any) {
	viewerFileId.value = f?.id || null
	viewerFileName.value = f?.filename || ''
	// Show it in the right output panel (where dashboards/decks open), not a
	// full-screen overlay — chat stays visible beside it.
	if (viewerFileId.value) {
		// Open the split first when it's closed (desktop) so a View click always
		// reveals the viewer; mobile keeps its existing single-pane behaviour.
		if (!isMobile.value && !isSplitScreen.value) toggleSplitScreen()
		setPanelView('fileview', true)
	}
}
function closeViewer() {
	viewerFileId.value = null
	// Fall back to the default panel view for this report.
	setPanelView(coworkEnabled.value ? 'studio' : 'artifact', true)
}
// Fired by the composer picker AFTER a report-binding PUT has committed
// (DataSourceSelector.setReportBinding → PromptBoxV2 → here). Refetch the
// report's files so the INPUT FILES panel reflects the newly-bound agent.
// Safe post-commit; keep it minimal — do NOT reload the whole report (that
// risks the pre-commit picker revert race handled in onAgentPickerChange).
function onBindingUpdated() {
	loadReportFiles()
}
async function loadReportFiles() {
	try {
		const { data } = await useMyFetch(`/reports/${report_id}/files`)
		reportFiles.value = Array.isArray(data.value) ? data.value : []
	} catch (e) {
		reportFiles.value = []
	}
}
// Auth is a Bearer header (not a cookie), so a bare <a href> download would 401.
// Fetch the bytes through useMyFetch (adds the header) and save the blob.
async function railDownload(path: string, filename: string) {
	try {
		const { data } = await useMyFetch(path, { responseType: 'blob' } as any)
		const blob = data.value as Blob | null
		if (!blob) return
		const url = URL.createObjectURL(blob)
		const a = document.createElement('a')
		a.href = url
		a.download = filename || 'download'
		document.body.appendChild(a)
		a.click()
		a.remove()
		setTimeout(() => URL.revokeObjectURL(url), 1500)
	} catch (e) { /* ignore */ }
}

// Per-mode artifact presence, derived from the loaded artifacts list (no extra fetch).
// mode==='slides' = presentation deck; mode==='page' (or unset) = dashboard.
const hasSlidesArtifact = computed(() =>
	(reportArtifacts.value || []).some((a: any) => a?.mode === 'slides')
)
const hasPageArtifact = computed(() =>
	// An Explore artifact (mode="explore") is NOT a page/dashboard artifact — exclude
	// it (and slides) so the classic dashboard CTAs/empty-states key off real pages only.
	(reportArtifacts.value || []).some((a: any) => a?.mode !== 'slides' && a?.mode !== 'explore')
)

// Old artifact versions that a newer same-title+mode version has superseded (self-heal render-fix
// bumps version on the same title). Only OLD versions land in the set; the latest per key never does.
const supersededArtifactIds = computed<Set<string>>(() => {
	const list = reportArtifacts.value || []
	const maxByKey: Record<string, number> = {}
	for (const a of list) {
		const key = (a?.title || '') + '|' + (a?.mode || 'page')
		const v = a?.version || 1
		if (maxByKey[key] === undefined || v > maxByKey[key]) maxByKey[key] = v
	}
	const set = new Set<string>()
	for (const a of list) {
		const key = (a?.title || '') + '|' + (a?.mode || 'page')
		if ((a?.version || 1) < maxByKey[key]) set.add(String(a.id))
	}
	return set
})

function isSupersededArtifact(te: any): boolean {
	if (!te || (te.tool_name !== 'create_artifact' && te.tool_name !== 'edit_artifact')) return false
	const id = te?.result_json?.artifact_id
	return id ? supersededArtifactIds.value.has(String(id)) : false
}

// Toggle states
const collapsedReasoning = ref<Set<string>>(new Set())
const expandedToolDetails = ref<Set<string>>(new Set())
// Track blocks where user has manually toggled reasoning (so we don't auto-collapse them)
const manuallyToggledReasoning = ref<Set<string>>(new Set())



// Refs for reasoning content elements (used for dynamic ref binding)
const reasoningRefs = ref<Map<string, HTMLElement | null>>(new Map())

function setReasoningRef(blockId: string, el: HTMLElement | null) {
	if (el) {
		reasoningRefs.value.set(blockId, el)
	} else {
		reasoningRefs.value.delete(blockId)
	}
}

function scrollReasoningToBottom(blockId: string) {
	const el = reasoningRefs.value.get(blockId)
	if (el) {
		el.scrollTop = el.scrollHeight
	}
}


function isRealCompletion(m: ChatMessage): boolean {
    // During streaming we use a temporary client id like "system-<ts>".
    // Only allow feedback UI when we have a real backend id (UUID) either in
    // system_completion_id or in id.
    const cid = (m.system_completion_id || m.id) || ''
    // UUID v4 pattern (loose): 8-4-4-4-12 hex
    const uuidRe = /^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$/
    return uuidRe.test(cid)
}

function getMessageError(m: any): string | null {
  if (typeof m?.error_message === 'string' && m.error_message.trim()) return m.error_message.trim()
  try {
    const content = m?.completion?.content
    if (typeof content === 'string' && content.trim()) return content.trim()
  } catch {}
  const blocks = m?.completion_blocks || []
  for (let i = blocks.length - 1; i >= 0; i--) {
    const b = blocks[i]
    if (b?.status === 'error' && typeof b?.content === 'string' && b.content.trim()) {
      return b.content.trim()
    }
  }
  return null
}


// Helper functions for block types
function isBlockFinalized(block: CompletionBlock): boolean {
	return !!(block.plan_decision?.analysis_complete || block.completed_at || block.status === 'stopped')
}

function hasCompletedContent(block: CompletionBlock): boolean {
	return !!(block.content || block.tool_execution || block.status === 'completed' || block.status === 'stopped' || block.plan_decision?.analysis_complete || block.plan_decision?.final_answer)
}

function hasClarifyBlock(m: ChatMessage): boolean {
	return (m.completion_blocks || []).some(b => b.tool_execution?.tool_name === 'clarify')
}

// A thinking block whose reasoning/content is the agent's up-front plan JSON
// (`{"tasks":[{"title":"…","status":"pending"}]}`) should render as a clean
// checklist card, NOT raw JSON text. Mirrors extractPlanTasks()'s title/status
// mapping but reads a single block's reasoning string with tolerant embedded-JSON
// extraction (the string may be the JSON alone, or JSON followed by prose).
// Status reflects run progress like the Activity panel's activityPlan: run done →
// all 'done'; still running → the first not-yet-done task is 'running', rest pending.
// Fully fail-soft → [] when the block isn't a plan (so the markdown fallback renders).
function blockPlanTasks(block: any, msg?: any): Array<{ title: string; status: string }> {
	try {
		const raw = (block?.plan_decision?.reasoning || block?.reasoning || block?.content || '')
		if (typeof raw !== 'string' || raw.indexOf('"tasks"') === -1) return []
		let obj: any = null
		const norm = raw.trim().replace(/[“”]/g, '"').replace(/[‘’]/g, "'")
		try { obj = JSON.parse(norm) } catch { obj = null }
		if (!obj || !obj.tasks) {
			const start = norm.indexOf('{')
			const end = norm.lastIndexOf('}')
			if (start !== -1 && end > start) {
				try { obj = JSON.parse(norm.slice(start, end + 1)) } catch { obj = null }
			}
		}
		const list = obj && (obj.tasks ?? (Array.isArray(obj) ? obj : null))
		if (!Array.isArray(list)) return []
		const tasks = list
			.map((t: any) => ({
				title: String((t && (t.title ?? t.name)) ?? t ?? '').trim(),
				status: String((t && t.status) ?? 'pending').toLowerCase(),
			}))
			.filter((t: any) => !!t.title)
		if (!tasks.length) return tasks
		const running = msg?.status === 'in_progress'
		if (!running) return tasks.map((t: any) => ({ ...t, status: 'done' }))
		// Still running → advance the first not-yet-done task to 'running'.
		let armed = false
		return tasks.map((t: any) => {
			const s = t.status
			if (s === 'done' || s === 'complete' || s === 'completed') return { ...t, status: 'done' }
			if (!armed && (s === 'running' || s === 'in_progress' || s === 'active')) { armed = true; return { ...t, status: 'running' } }
			if (!armed) { armed = true; return { ...t, status: 'running' } }
			return { ...t, status: 'pending' }
		})
	} catch {
		return []
	}
}

// Claude-style: render the up-front plan as a conversational first-person line
// ("I'll do X, Y, then Z.") instead of a numbered checklist. The numbered
// checklist lives ONLY in the right Progress panel — chat is for voice.
function planNarrative(block: any, msg?: any): string {
	const tasks = blockPlanTasks(block, msg)
	const titles = tasks.map((t: any) => String(t.title || '').trim()).filter(Boolean)
	if (!titles.length) return ''
	const lc = (s: string) => (s ? s.charAt(0).toLowerCase() + s.slice(1) : s)
	if (titles.length === 1) return `I'll ${lc(titles[0])}.`
	const head = titles.slice(0, -1).map(lc).join(', ')
	const tail = lc(titles[titles.length - 1])
	return `I'll ${head}, then ${tail}.`
}

// Silent session events (role='event'): which kinds render a UI strip. Mirrors
// the backend's UI-visible set — most kinds are LLM-only and stay hidden here.
const EVENT_UI_VISIBLE = new Set<string>([
	'run_stopped',
	'llm_changed',
	'file_uploaded',
	'file_removed',
	'agent_scope_changed',
	'report_shared',
	'report_published',
	'report_unpublished',
	'artifact_shared',
	'artifact_unshared',
	'artifact_schedule_set',
	'artifact_schedule_changed',
	'artifact_schedule_removed',
])
function isEventUiVisible(m: any): boolean {
	return EVENT_UI_VISIBLE.has((m?.message_type as string) || '')
}

function getToolComponent(toolName: string) {
	switch (toolName) {
    // 'create_data_model' removed
		case 'create_widget':
			return CreateWidgetTool
    case 'create_data':
      return CreateDataTool
			case 'describe_tables':
				return DescribeTablesTool
		case 'describe_entity':
			return DescribeEntityTool
		case 'create_and_execute_code':
			return ExecuteCodeTool
		case 'create_dashboard':
			return CreateDashboardTool
		case 'create_artifact':
			return CreateArtifactTool
		case 'read_artifact':
			return ReadArtifactTool
		case 'read_query':
			return ReadQueryTool
		case 'search_reports':
			return SearchReportsTool
		case 'read_report':
			return ReadReportTool
		case 'edit_artifact':
			return EditArtifactTool
		case 'read_resources':
			return ReadResourcesTool
		case 'inspect_data':
			return InspectDataTool
		case 'search_mcps':
		case 'execute_mcp':
			return MCPTool
		case 'write_csv':
			return WriteCsvTool
		case 'write_to_excel':
			return WriteToExcelTool
		case 'write_officejs_code':
			return WriteOfficeJsCodeTool
		case 'read_excel_range':
			return ReadExcelRangeTool
		case 'read_excel_as_csv':
			return ReadExcelAsCsvTool
		case 'search_files':
			return SearchFilesTool
		case 'list_files':
			return ListFilesTool
		case 'read_file':
			return ReadFileTool
		// Mail tools reuse the file-row components (upstream maps email → file rows).
		case 'list_emails':
		case 'search_email':
			return ListFilesTool
		case 'read_email':
			return ReadFileTool
		case 'route_model':
			return RouteModelTool
		case 'suggest_instructions':
			return InstructionSuggestions
		case 'create_instruction':
			return CreateInstructionTool
		case 'edit_instruction':
			return EditInstructionTool
		case 'send_email':
			return SendEmailTool
		case 'create_scheduled_task':
			return CreateScheduledTaskTool
		case 'cancel_scheduled_task':
			return CancelScheduledTaskTool
		case 'list_agent_executions':
			return ListAgentExecutionsTool
		case 'search_instructions':
			return SearchInstructionsTool
		case 'search_evals':
			return SearchEvalsTool
		case 'create_eval':
			return CreateEvalTool
		case 'run_eval':
			return RunEvalTool
		case 'execute_code':
		case 'execute_sql':
			return ExecuteCodeTool
		case 'web_fetch':
			return WebFetchTool
		case 'web_search':
			return WebSearchTool
		case 'clarify':
			return ClarifyTool
		case 'wait':
			return WaitTool
		default:
			return null
	}
}

function shouldUseToolComponent(toolExecution: ToolCall): boolean {
	return getToolComponent(toolExecution.tool_name) !== null
}

function shouldShowToolWidgetPreview(toolExecution: ToolCall | undefined): boolean {
	if (!toolExecution) return false
	
  // Only show for generic code-execution tools with success status.
  // Tools with a specialized component (e.g., create_widget, create_data) handle their own preview.
  const showForTools = ['create_and_execute_code', 'execute_code', 'execute_sql']
	return showForTools.includes(toolExecution.tool_name) &&
	       toolExecution.status === 'success' &&
	       (toolExecution.created_widget || toolExecution.created_step)
}

// ── Inline step outputs (HYBRID_STEP_INLINE_OUTPUT) ───────────────────────────
// Claude-Code-style trace: each step row renders its OWN output (dataset table /
// chart / artifact / error) inline directly beneath it, reusing the SAME rich tool
// components as the block loop. Only these output-producing tools move into the
// timeline; interactive / meta tools (clarify, suggest_instructions, read_*, code
// preview) keep rendering in the block loop untouched. OFF → none of this runs.
const INLINE_OUTPUT_TOOLS = new Set<string>([
	'create_data', 'create_widget', 'create_viz', 'create_dashboard',
	'create_artifact', 'edit_artifact', 'inspect_data',
])
// Explicit per-step open/collapse overrides, keyed `${messageId}:${stepId}`.
// Absent → default open-state = the current/last step (see isInlineOpen).
const inlineOutputToggles = reactive<Record<string, boolean>>({})

// Steps for a message (same source the block loop reads). Fail-soft → [].
function inlineSteps(m: any): any[] {
	try { return blocksToSteps(m?.completion_blocks || []) } catch { return [] }
}
// The completion block that produced a given step (association = step.blockId).
function stepBlock(m: any, step: any): any {
	try {
		if (!step?.blockId) return null
		return (m?.completion_blocks || []).find((b: any) => String(b?.id) === step.blockId) || null
	} catch { return null }
}
// True when this step has an output we render inline (a producing tool with a
// mounted rich component).
function isInlineOutputStep(m: any, step: any): boolean {
	const b = stepBlock(m, step)
	const te = b?.tool_execution
	if (!te || !te.tool_name) return false
	if (!INLINE_OUTPUT_TOOLS.has(te.tool_name)) return false
	return shouldUseToolComponent(te)
}
function isInlineOpen(m: any, step: any, isLast: boolean): boolean {
	const key = `${m?.id}:${step?.id}`
	if (key in inlineOutputToggles) return inlineOutputToggles[key]
	return !!isLast  // current / last step expanded by default
}
function toggleInlineStep(m: any, step: any, isLast: boolean) {
	const key = `${m?.id}:${step?.id}`
	const cur = key in inlineOutputToggles ? inlineOutputToggles[key] : !!isLast
	inlineOutputToggles[key] = !cur
}
function sioIsErr(s: any): boolean {
	return s?.status === 'err' || s?.kind === 'warn' || s?.kind === 'retry' || s?.status === 'warn'
}
function sioNodeClass(s: any): string {
	if (s?.status === 'err') return 'sio-node-err'
	if (s?.kind === 'warn' || s?.kind === 'retry' || s?.status === 'warn') return 'sio-node-warn'
	if (s?.status === 'run') return 'sio-node-run'
	return 'sio-node-done'
}
function sioPlus(ms?: number): string {
	if (ms == null) return ''
	return `+${(ms / 1000).toFixed(1)}s`
}

function shouldShowWorkingDots(message: ChatMessage): boolean {
	// Only show for system messages that are in progress
	if (message.role !== 'system' || message.status !== 'in_progress') {
		return false
	}
	
	// Don't show dots if the message was killed (sigkill timestamp exists)
	if (message.sigkill) {
		return false
	}
	
	// CASE 1: No blocks yet - show dots (initial startup phase)
	if (!message.completion_blocks || message.completion_blocks.length === 0) {
		return true
	}
	
	// CASE 2: Blocks exist but no meaningful content yet (early startup)
	const hasAnyMeaningfulContent = message.completion_blocks.some(block => 
		block.plan_decision?.reasoning || 
		block.reasoning || 
		block.content ||
		block.tool_execution
	)
	
	// If no meaningful content yet, show dots
	if (!hasAnyMeaningfulContent) {
		return true
	}
	
	// CASE 3: Check if we're in a "gap" between blocks during streaming
	const lastBlock = message.completion_blocks[message.completion_blocks.length - 1]
	
	// If the last block has final_answer and analysis_complete, we're truly done
	if (lastBlock?.plan_decision?.analysis_complete === true) {
		return false
	}
	
	// Check if the last block has finished its main content but no tools are running
	const lastBlockHasContent = lastBlock && (
		lastBlock.content ||
		lastBlock.plan_decision?.final_answer
	)
	
	// Check if tools are actively running
	const hasActiveTools = message.completion_blocks.some(block => 
		block.tool_execution?.status === 'running' || 
		block.status === 'in_progress'
	)
	
	// Check if any block is actively streaming text (has reasoning but no assistant yet)
	const hasStreamingContent = message.completion_blocks.some(block => 
		(block.plan_decision?.reasoning && !block.content) ||
		(block.reasoning && !block.content)
	)
	
	// Show dots when:
	// 1. System is in progress AND
	// 2. No active tools/streaming AND
	// 3. Last block has content but system continues (preparing next block)
	return !hasActiveTools && !hasStreamingContent && (!!lastBlockHasContent && message.status === 'in_progress')
}

// Phase 1 — instant "thinking" skeleton condition. TRUE only in the pre-content
// window: the run is active AND this turn has NOTHING visible yet — no content,
// no plan tasks (they ride in reasoning JSON), no tool_execution, no reasoning.
// The moment any of those arrive this flips false and the real block renders (no
// flash, no double-render). Paints a shimmer so the chat never looks blank in the
// multi-second first-token / first-tool gap.
function showChatThinkingSkeleton(message: ChatMessage): boolean {
	if (message.role !== 'system' || message.status !== 'in_progress' || message.sigkill) return false
	const blocks = message.completion_blocks || []
	if (!blocks.length) return true
	// Plan blocks (source_type === 'plan') carry content but render ONLY in the
	// right-panel Progress, never in the chat — so an early plan-only turn would
	// wrongly hide the shimmer while the chat is still blank. Ignore them here.
	const visible = blocks.filter(b => b?.source_type !== 'plan')
	if (!visible.length) return true
	return !visible.some(b =>
		b.content ||
		b.plan_decision?.reasoning ||
		b.plan_decision?.final_answer ||
		b.plan_decision?.assistant ||
		b.reasoning ||
		b.tool_execution
	)
}

function getThoughtProcessLabel(block: CompletionBlock): string {
	// Handle stopped blocks
	if (block.status === 'stopped') {
		return t('reportView.thoughtProcess')
	}

	// Prefer planner-provided reasoning duration when available
	const metricsAny: any = (block.plan_decision as any)?.metrics || (block.plan_decision as any)?.metrics_json
	const thinkingMs: number | undefined = metricsAny?.thinking_ms
	if (typeof thinkingMs === 'number' && isFinite(thinkingMs) && thinkingMs >= 0) {
		const secs = Math.max(0, Math.round(thinkingMs / 1000))
		return t('reportView.thoughtForSeconds', { seconds: secs })
	}

	// Calculate duration from started_at to completed_at if available
	if (block.started_at && block.completed_at) {
		const startTime = new Date(block.started_at).getTime()
		const endTime = new Date(block.completed_at).getTime()
		const durationMs = endTime - startTime
		const durationSeconds = Math.round(durationMs / 1000)

		// Sanity check for unreasonable durations (over 30 minutes)
		if (durationSeconds > 1800) {
			return t('reportView.stopped')
		}

		return t('reportView.thoughtForSeconds', { seconds: durationSeconds })
	}

	// Fallback to duration from tool execution if available
	if (block.tool_execution?.duration_ms) {
		const durationSeconds = (block.tool_execution.duration_ms / 1000).toFixed(1)
		return t('reportView.thoughtForSeconds', { seconds: durationSeconds })
	}

	// Default fallback
	return t('reportView.thoughtProcess')
}



// Auto-collapse reasoning when content becomes available (but respect user's manual toggle)
// Only watch the last system message to avoid iterating ALL messages on every token
const lastSystemMessage = computed(() =>
	[...messages.value].reverse().find(m => m.role === 'system')
)

// On initial load (or after a run), fetch suggested follow-ups for the last
// finished system message so reopening a report shows them. fetchFollowups is
// self-guarding (skips if loading/loaded/in-progress/not success).
watch(lastSystemMessage, (m: any) => {
	if (m && m.status === 'success' && m.followups === undefined && !m.followups_loading && !hasClarifyBlock(m)) {
		setTimeout(() => { fetchFollowups(m) }, 0)
	}
}, { immediate: false })

// Latest agent text answer — same text the chat renders as the answer, so the
// Outputs panel's Answer card is identical. Prefer the final answer block,
// fall back to cache-served completion.content. Empty when no text answer.
const latestAnswer = computed<string>(() => {
	try {
		const msg = lastSystemMessage.value as any
		if (!msg) return ''
		const blocks = (msg.completion_blocks || []).filter(
			(b: any) => b && b.phase !== 'knowledge_harness'
		)
		// Walk from the end to pick the final answer text the chat shows.
		for (let i = blocks.length - 1; i >= 0; i--) {
			const b = blocks[i]
			if (String(b?.status || '').toLowerCase() === 'error') continue
			if (b?.tool_execution?.tool_name === 'clarify') continue
			const text = b?.content || b?.plan_decision?.final_answer || b?.plan_decision?.assistant
			if (text && String(text).trim()) return String(text)
		}
		// Cache-served / blockless answers carry content on the completion itself.
		if (msg?.completion?.content && String(msg.completion.content).trim()) {
			return String(msg.completion.content)
		}
		return ''
	} catch {
		return ''
	}
})

// ===== Activity tab (Claude-style step tracking) =====
// Steps of the most-recent system completion = the current/most-recent run.
const activeSteps = computed<any[]>(() => {
	try {
		const msg = lastSystemMessage.value as any
		// Derive from the REAL agent activity: completion_blocks (tool runs,
		// reasoning, answer). Not the parallel `steps` array.
		const steps = blocksToSteps(msg?.completion_blocks || [])
		// Cache/instant serve: no blocks but an answer exists on the completion.
		if (steps.length === 0 && msg?.completion?.content && msg?.status === 'success') {
			const cached = msg?.served_by === 'answer_cache' || msg?.served_by === 'reasoning_cache'
			return [{
				id: 'instant', kind: 'think', icon: 'heroicons:bolt',
				title: cached ? 'Answered instantly (cached)' : 'Answered',
				badge: cached ? 'cache' : 'answer', status: 'done', ts: 0,
			}]
		}
		return steps
	} catch (e) {
		return []
	}
})

// Per-step "show detail" toggle for recovered (amber) error rows.
// Live "what's happening" label for the running wave indicator: the current
// running step's title, else the last step's title, else a friendly verb.
// Read-only heuristic: does the user's paired prompt look like a reasoning /
// explanation follow-up (why/explain/no-code…) asked AFTER an answer already
// exists in this thread? Mirrors the backend regex. Fail-soft → false.
function looksReasoningQuestion(m: any): boolean {
	try {
		const list = messages.value || []
		const idx = list.indexOf(m)
		let q = ''
		for (let i = (idx < 0 ? list.length : idx) - 1; i >= 0; i--) {
			const x: any = list[i]
			if (x?.role === 'user' && x?.prompt?.content && String(x.prompt.content).trim()) {
				q = String(x.prompt.content).toLowerCase()
				break
			}
		}
		if (!q) return false
		const isReason = /\b(why|explain|reason|reasons|interpret|what does (this|that|it) mean|so what|what'?s driving|what is driving|because|no code|don'?t (write|use) code|without (writing )?code|just tell me|in words)\b/.test(q)
		// require an earlier system answer in the thread (numbers already exist)
		const hasPriorAnswer = list.some((x: any) => x?.role === 'system' && x?.status !== 'in_progress' && (x?.content || x?.sense_making))
		return isReason && hasPriorAnswer
	} catch {
		return false
	}
}

function runningStageText(m: any): string {
	try {
		const steps = blocksToSteps(m?.completion_blocks || [])
		if (steps.length) {
			const live = [...steps].reverse().find((s: any) => s.status === 'run') || steps[steps.length - 1]
			if (live?.title) return live.title
		}
	} catch (_) {}
	return 'Working on it…'
}

const expandedStepErrors = ref<Set<string>>(new Set())
function toggleStepError(id: string) {
	const s = new Set(expandedStepErrors.value)
	if (s.has(id)) s.delete(id); else s.add(id)
	expandedStepErrors.value = s
}
function isStepErrorOpen(id: string): boolean {
	return expandedStepErrors.value.has(id)
}

// Chat Stream v2 (chatStreamV2Enabled): the Decision/recommendation card no longer
// auto-renders after every answer — instead a "Get a recommendation" button reveals
// it on demand. Track which messages have had it revealed (keyed the same way the
// rest of this file keys system messages: system_completion_id || id).
const revealedDecisions = ref<Set<string>>(new Set())
function revealDecision(id: string) {
	revealedDecisions.value = new Set([...revealedDecisions.value, id])
}
function isDecisionRevealed(id: string): boolean {
	return revealedDecisions.value.has(id)
}

// Chat Stream v2 (chatStreamV2Enabled): the "Skills used:" chip row under a finished
// answer. Derive the skill names this answer actually used from its steps — skill
// steps carry badge load_skill/run_skill_file with a title like "Loaded skill · data-profile"
// (name after the ·), plus some carry a skills[] array. Fail-soft → [].
function skillsUsed(m: any): string[] {
	try {
		const steps = blocksToSteps(m?.completion_blocks || [])
		const names: string[] = []
		for (const s of (steps as any[])) {
			const badge = s?.badge
			if (badge === 'load_skill' || badge === 'run_skill_file') {
				const t = String(s?.title || '')
				const dot = t.indexOf('·')
				if (dot >= 0) {
					const nm = t.slice(dot + 1).trim()
					if (nm) names.push(nm)
				}
			}
			if (Array.isArray(s?.skills)) {
				for (const x of s.skills) { if (x) names.push(String(x)) }
			}
		}
		const seen = new Set<string>()
		const out: string[] = []
		for (const n of names) {
			const k = n.trim()
			if (k && !seen.has(k)) { seen.add(k); out.push(k) }
		}
		return out.slice(0, 6)
	} catch (_) {
		return []
	}
}

// Done = terminal-OK steps. Recovered (warn) attempts are NOT counted as
// failures; a final 'err' is the only red.
const activityDoneCount = computed(() =>
	(activeSteps.value || []).filter((s: any) => s?.status === 'done').length
)
const activityTotal = computed(() => (activeSteps.value || []).length)
const activityProgressPct = computed(() =>
	activityTotal.value > 0 ? Math.round((activityDoneCount.value / activityTotal.value) * 100) : 0
)

// Steps across EVERY system message in this report. A task that includes a
// clarify is split across multiple system messages (the skill calls land in the
// pre-clarify message, the answer in the post-clarify one). Reading only the
// last message hid skills/sub-agents that genuinely ran. Aggregate them all.
const allReportSteps = computed<any[]>(() => {
	try {
		const out: any[] = []
		for (const m of messages.value as any[]) {
			if (m?.role !== 'system') continue
			const steps = blocksToSteps(m?.completion_blocks || [])
			if (steps && steps.length) out.push(...steps)
		}
		// Live team lanes: while a run_team is mid-flight the persisted block has
		// no roster yet, so also surface the streamed per-role subagent steps
		// (reduceStepEvent -> sysMessage.steps). Deduped downstream by title.
		for (const m of messages.value as any[]) {
			if (m?.role !== 'system') continue
			const live = (m as any).steps
			if (!Array.isArray(live)) continue
			for (const s of live) { if (s?.kind === 'subagent') out.push(s) }
		}
		return out
	} catch (e) {
		return []
	}
})
// Skills used in this report: steps whose badge is a skill load/run, deduped by
// skill (title) so a 37x retry loop collapses to one row per skill+action.
const activitySkills = computed(() => {
	const seen = new Set<string>()
	const rows: any[] = []
	for (const s of allReportSteps.value) {
		if (s?.badge !== 'load_skill' && s?.badge !== 'run_skill_file') continue
		const key = `${s.badge}:${s.title || ''}`
		if (seen.has(key)) continue
		seen.add(key)
		rows.push(s)
	}
	return rows
})
// Sub-agents spawned in this report (deduped by title).
const activitySubagents = computed(() => {
	const seen = new Set<string>()
	const rows: any[] = []
	for (const s of allReportSteps.value) {
		if (s?.kind !== 'subagent') continue
		const key = String(s.title || s.id || '')
		if (seen.has(key)) continue
		seen.add(key)
		rows.push(s)
	}
	return rows
})
// Outputs produced this run: tool steps that built a viz/dataset/artifact.
const activityOutputs = computed(() =>
	(activeSteps.value || []).filter((s: any) =>
		s?.kind === 'tool' &&
		(s?.badge === 'create_viz' || s?.badge === 'create_data' || s?.badge === 'create_artifact')
	)
)

// ===== Agent Pool (P0 Workforce reframe) =====
// Derive the specialist "agents" that worked this report from the SAME run
// signals we already track (steps, artifacts, output files). No new plumbing —
// this is a naming/visibility layer over the existing engine.
//  status: done = it produced an output · running = active + current step maps
//  to it · idle = a capability that hasn't fired yet.
const agentPool = computed<any[]>(() => {
	const steps = allReportSteps.value || []
	const badges = new Set(steps.map((s: any) => s?.badge))
	const hasBrowser = steps.some((s: any) => {
		const t = String(s?.title || '').toLowerCase()
		return s?.badge === 'search_web' || /\b(search the web|web search|browse|fetched|scrape)\b/.test(t)
	})
	// current running step → which agent is "running" right now
	const runningStep = runActive.value
		? ([...steps].reverse().find((s: any) => s?.status === 'run') || null)
		: null
	const runBadge = runningStep?.badge
	const runIsDeckSkill = runBadge === 'run_skill_file' &&
		/deck|slide|ppt|present/i.test(String(runningStep?.title || ''))

	const docCount = (docOutputGroups.value || []).length
	const deckDone = (slideDeckGroups.value || []).length > 0 || hasSlidesArtifact.value
	const nonDeckDocs = (docOutputGroups.value || []).length - (slideDeckGroups.value || []).length

	const st = (done: boolean, running: boolean) =>
		running ? 'running' : (done ? 'done' : 'idle')

	const pool: any[] = [
		{
			key: 'data', name: 'Data Agent', icon: '▦',
			status: st(
				badges.has('create_data') || (visualizations.value || []).length > 0,
				runBadge === 'create_data' || (runBadge === 'run_skill_file' && !runIsDeckSkill),
			),
		},
		{
			key: 'chart', name: 'Chart Agent', icon: '▧',
			status: st(
				(visualizations.value || []).length > 0 || (reportArtifacts.value || []).length > 0,
				runBadge === 'create_viz',
			),
		},
		{
			key: 'deck', name: 'Deck Agent', icon: '▤',
			status: st(deckDone, runIsDeckSkill),
		},
		{
			key: 'doc', name: 'Doc Agent', icon: '◧',
			status: st(
				hasPageArtifact.value || nonDeckDocs > 0,
				runBadge === 'create_artifact',
			),
		},
	]
	if (hasBrowser) {
		pool.push({ key: 'browser', name: 'Browser Agent', icon: '◈',
			status: st(true, runBadge === 'search_web') })
	}
	// If a run is active but nothing mapped, show the first idle agent as running
	// so the pool never looks frozen mid-run.
	if (runActive.value && !pool.some((a) => a.status === 'running')) {
		const first = pool.find((a) => a.status === 'idle')
		if (first) first.status = 'running'
	}
	return pool
})
const agentPoolActiveCount = computed(() =>
	(agentPool.value || []).filter((a: any) => a.status !== 'idle').length
)
// Level A — dynamic pool: only surface an agent once it has actually fired
// (running or done). Empty at the start; agents "spin up" as the chat drives
// them, instead of a static 4-slot list that reads as idle clutter.
const activeAgentPool = computed(() =>
	(agentPool.value || []).filter((a: any) => a.status !== 'idle')
)

// ===== Team (Claude-Code teammate roster) =====
// ONE live roster merging (a) the phase-derived lanes (activeAgentPool — for a
// normal single-agent run) with (b) the REAL spawned sub-agents (activitySubagents,
// populated during a team run). Prefer the real sub-agents when present; de-dupe
// by name. Each item: {key, name, task?, status:'spawning'|'running'|'done'|'idle', skills?}.
const teamAgents = computed<any[]>(() => {
	const rows: any[] = []
	const seen = new Set<string>()
	// Real spawned sub-agents first (a live team run).
	for (const s of (activitySubagents.value || [])) {
		const name = String(s?.title || 'Sub-agent').trim()
		const nk = name.toLowerCase()
		if (seen.has(nk)) continue
		seen.add(nk)
		const raw = String(s?.status || '')
		const status = raw === 'run'
			? 'running'
			: ((raw === 'success' || raw === 'done') ? 'done' : 'spawning')
		rows.push({ key: 'sub-' + (s.id || name), name, task: s?.why || s?.subtitle || '', department: s?.department || '', status, skills: Array.isArray(s?.skills) ? s.skills : [] })
	}
		// No real sub-agents → this was a SOLO run. Show ONE "CityAgent" worker
		// carrying the skills it actually used (chips), NOT a static Data/Chart/Deck
		// roster that reads as idle clutter. An agent is a skill-wielder: solo task →
		// one worker + its skills; team task → the real sub-agents above. A worker only
		// appears once real work has run — nothing idle ever shows.
		if (!rows.length) {
			const usedSkills = (activitySkills.value || [])
				.map((s: any) => String(s?.title || '').replace(/^(Loaded skill|Ran skill)\s*·\s*/i, '').trim())
				.filter(Boolean)
			const ranAnything = (allReportSteps.value || []).length > 0
			if (ranAnything) {
				rows.push({
					key: 'cityagent',
					name: 'CityAgent',
					task: '',
					department: '',
					status: runActive.value ? 'running' : 'done',
					skills: Array.from(new Set(usedSkills)).slice(0, 6),
				})
			}
		}
	return rows
})
const teamRunningCount = computed(() =>
	(teamAgents.value || []).filter((a: any) => a.status === 'running' || a.status === 'spawning').length
)
const teamDoneCount = computed(() =>
	(teamAgents.value || []).filter((a: any) => a.status === 'done').length
)
// ===== Live Workforce console (Roster | Console toggle) =====
// Console view = a chronological terminal log DERIVED from the SAME teamAgents
// state (status per role). No new SSE events — each worker's current status maps
// to its log lines (spawned -> running -> generated-skill -> finished ping),
// newest at the bottom, auto-scrolled. Roster keeps the existing per-agent cards.
const workforceView = ref<'roster' | 'console'>('roster')
const workforceConsoleEl = ref<HTMLElement | null>(null)
const workforceConsoleLines = computed<any[]>(() => {
	const out: any[] = []
	const handle = (name: string) =>
		'@' + String(name || 'agent').trim().toLowerCase().replace(/\s+/g, '-')
	for (const a of (teamAgents.value || [])) {
		const role = handle(a?.name)
		const status = String(a?.status || '')
		// 1) appeared
		out.push({ kind: 'spawn', text: 'spawned ' + role, cls: 'text-[#8A8175]' })
		// 2) generated-skill lines (skill name ending with a sparkle or flagged generated)
		for (const sk of (Array.isArray(a?.skills) ? a.skills : [])) {
			const s = String(sk || '').trim()
			if (!s) continue
			const isGen = s.endsWith('✨') || /\bgenerated\b/i.test(s) || (a?.generated_skills || []).includes(s)
			if (!isGen) continue
			const nm = s.replace(/✨/g, '').trim()
			out.push({ kind: 'skill', text: role + ' generated skill ' + nm + ' ✨', cls: 'text-[#8B7BE8]' })
		}
		// 3) started
		if (status === 'running' || status === 'done') {
			out.push({ kind: 'run', text: role + ' running', cls: 'text-[#D9C9B6]' })
		}
		// 4) finished ping (accented)
		if (status === 'done') {
			out.push({ kind: 'done', text: 'Teammate ' + role + ' finished', cls: 'text-[#C2541E] font-bold' })
		}
	}
	return out
})
async function scrollWorkforceConsole() {
	if (workforceView.value !== 'console') return
	await nextTick()
	const el = workforceConsoleEl.value
	if (el) el.scrollTop = el.scrollHeight
}
watch(() => workforceConsoleLines.value.length, scrollWorkforceConsole)
watch(workforceView, scrollWorkforceConsole)
const teamCountLabel = computed(() => {
	const parts: string[] = []
	if (teamRunningCount.value) parts.push(teamRunningCount.value + ' running')
	if (teamDoneCount.value) parts.push(teamDoneCount.value + ' done')
	return parts.length ? parts.join(' · ') : 'idle'
})

// ===== FIX 3: Now / Next narration banner =====
// "Now" = the narration (or label) of the current/most-recent step: the last
// in-progress step if any, else the most recent step. Falls back to the step
// title when no reasoning was emitted — never fabricated.
const activityNow = computed<string>(() => {
	const steps = activeSteps.value || []
	if (!steps.length) return ''
	const running = [...steps].reverse().find((s: any) => s?.status === 'run')
	const cur = running || steps[steps.length - 1]
	if (!cur) return ''
	return cur.why || cur.title || ''
})
// Phase 2.1 — truthful NOW label. A run can be active before the first progress
// event lands (activeSteps still empty → activityNow ''). Show "Starting…" in
// that warm-up window instead of the misleading "Idle"; keep "Idle" only when no
// run is genuinely active.
const activityNowLabel = computed<string>(() =>
	activityNow.value || (runActive.value ? 'Starting…' : 'Idle')
)
// Phase 2.2 — run active but no plan step has reported progress yet → render the
// plan/steps panel in a subtle warming-up state rather than static.
const plansWarming = computed<boolean>(() => runActive.value && (activityDoneCount.value || 0) === 0)
// "Next" = the planned/upcoming step. The stream only exposes steps that have
// already started, so we can honestly surface a "next" only when there's a
// pending step AFTER the current in-progress one (rare). Otherwise omit.
const activityNext = computed<string>(() => {
	const steps = activeSteps.value || []
	if (!steps.length) return ''
	const runIdx = steps.findIndex((s: any) => s?.status === 'run')
	if (runIdx === -1 || runIdx >= steps.length - 1) return ''
	const nxt = steps[runIdx + 1]
	if (!nxt) return ''
	return nxt.why || nxt.title || ''
})

// ===== Cowork panel (HYBRID_COWORK_PANEL) =====
// Claude-Cowork redesign of the right activity/outputs panel: a Create/Activity
// segmented toggle, NOW banner, numbered PROGRESS plan (the agent's up-front task
// list) with live sub-steps grouped under the current task + auto-scroll, a
// Working-folders tree of data sources, and a Context section (Skills/Sub-agents).
// FLAG-GATED (default OFF → the legacy panel renders unchanged). Mirrors the
// oneClickEnabled flag-read pattern exactly.
const coworkEnabled = ref(false)
const coworkTab = ref<'activity' | 'create'>('activity')
// HYBRID_TURN_OUTPUTS: pin an "Outputs from this task" card under the finished
// answer. Fail-soft OFF — the answer renders exactly as before when off.
const turnOutputsOn = ref(false)

async function loadCoworkFlag() {
	try {
		const { data } = await useMyFetch<any[]>('/organization/hybrid-flags')
		const rows = (data.value as any[]) || []
		const row = rows.find(r => r?.env_name === 'HYBRID_COWORK_PANEL')
		coworkEnabled.value = !!row?.effective
		const to = rows.find(r => r?.env_name === 'HYBRID_TURN_OUTPUTS')
		turnOutputsOn.value = !!to?.effective
	} catch {
		coworkEnabled.value = false  // fail-soft: keep the legacy panel
		turnOutputsOn.value = false
	}
}

// PLAN = the agent's up-front numbered task list (source_type:'plan' block).
// Empty for old/flag-off runs → Progress falls back to activeSteps (below).
const activityPlan = computed<any[]>(() => {
	try {
		const msg = lastSystemMessage.value as any
		const tasks = extractPlanTasks(msg?.completion_blocks || [])
		if (!tasks.length) return tasks
		// The backend emits the plan ONCE with every task 'pending' and never
		// updates it, so derive done-ness from the run's real progress instead.
		const terminal = ['success', 'error', 'stopped', 'failed']
			.includes(String(msg?.status || '').toLowerCase())
		if (terminal) {
			// Run finished -> all planned tasks complete: N/total, spinner stops.
			return tasks.map((t: any) => ({ ...t, status: 'done' }))
		}
		// Still running -> mark tasks done in order up to the number of completed
		// sub-steps so the counter + active-task spinner advance live.
		const done = Math.min(activityDoneCount.value || 0, tasks.length)
		return tasks.map((t: any, i: number) => (i < done ? { ...t, status: 'done' } : t))
	} catch {
		return []
	}
})
// Current plan task = first task not yet 'done' (where live sub-steps nest).
// -1 when the plan is empty OR every task is done (run finished).
const coworkActiveTaskIndex = computed<number>(() => {
	const tasks = activityPlan.value || []
	return tasks.findIndex((t: any) => String(t?.status || '').toLowerCase() !== 'done')
})
const coworkPlanDone = computed<number>(() =>
	(activityPlan.value || []).filter((t: any) => String(t?.status || '').toLowerCase() === 'done').length
)
// Progress meta — plan-aware when a plan exists, else mirrors the step counters.
const coworkProgressPct = computed<number>(() => {
	const total = (activityPlan.value || []).length
	if (total > 0) return Math.round((coworkPlanDone.value / total) * 100)
	return activityProgressPct.value
})
const coworkProgressLabel = computed<string>(() => {
	const total = (activityPlan.value || []).length
	if (total > 0) return `${coworkPlanDone.value} / ${total}`
	return `${activityDoneCount.value} / ${activityTotal.value}`
})
const coworkProgressMeta = computed<string>(() => {
	const total = (activityPlan.value || []).length
	if (total > 0) {
		const cur = coworkActiveTaskIndex.value === -1 ? total : coworkActiveTaskIndex.value + 1
		return `task ${cur} of ${total}`
	}
	return `${activityDoneCount.value} of ${activityTotal.value} steps`
})

// Per-task visual state: done | run (the active task) | pending.
function coworkTaskState(task: any, idx: number): 'done' | 'run' | 'pending' {
	if (String(task?.status || '').toLowerCase() === 'done') return 'done'
	if (idx === coworkActiveTaskIndex.value) return 'run'
	return 'pending'
}
function coworkTaskNumClass(task: any, idx: number): string {
	const st = coworkTaskState(task, idx)
	if (st === 'done') return 'bg-[#C2541E] border-[#C2541E] text-white'
	if (st === 'run') return 'border-[#C2541E] text-[#C2541E]'
	return 'border-gray-200 text-gray-400 bg-white'
}
// Live sub-step dot colour (mirrors the legacy Progress dot palette).
function coworkSubDotClass(s: any): string {
	if (s?.status === 'done') return 'bg-[#15803d]'
	if (s?.recovered || s?.status === 'warn') return 'bg-[#f0c674]'
	if (s?.status === 'err') return 'bg-red-500'
	if (s?.status === 'run') return 'bg-[#C2541E] animate-pulse'
	return 'bg-gray-300'
}

// ---- Working-folders tree helpers (degrade gracefully) ----
// report.data_sources[] reliably carries name/alias/active. type + tables are
// NOT guaranteed on that payload (see report below) — read defensively and fall
// back to a generic db icon / no table rows when absent. No new endpoints here.
function coworkDsType(ds: any): string {
	return String(ds?.type || ds?.connection_type || ds?.subtype || ds?.connection?.type || '').toLowerCase()
}
function coworkDsIcon(ds: any): string {
	const t = coworkDsType(ds)
	if (/spreadsheet|csv|excel|file|upload/.test(t)) return '📄'
	if (/snowflake/.test(t)) return '❄️'
	return '🗄️'
}
function coworkDsTables(ds: any): string[] {
	try {
		const raw = ds?.tables || ds?.active_tables || []
		if (!Array.isArray(raw)) return []
		return raw
			.map((t: any) => String(t?.name || t?.table || t || '').trim())
			.filter((n: string) => !!n)
			.slice(0, 8)
	} catch {
		return []
	}
}

// ---- AUTO-SCROLL: sticky-bottom for the streaming sub-steps ----
// Scroll the Progress container to the newest sub-step as steps stream, but
// ONLY when the user is already near the bottom (so reading older steps isn't
// yanked away). `atBottom` is recomputed on every manual scroll.
const coworkStepWrap = ref<HTMLElement | null>(null)
const coworkAtBottom = ref(true)
function onCoworkScroll() {
	const el = coworkStepWrap.value
	if (!el) return
	coworkAtBottom.value = el.scrollHeight - el.scrollTop - el.clientHeight < 28
}
watch(
	() => [activeSteps.value.length, activityPlan.value.length, coworkActiveTaskIndex.value],
	() => {
		if (!coworkEnabled.value || !coworkAtBottom.value) return
		nextTick(() => {
			const el = coworkStepWrap.value
			if (el) el.scrollTop = el.scrollHeight
		})
	},
)

// ===== Auto-pilot watchers =====
const runStatus = computed(() => (lastSystemMessage.value as any)?.status)

// Single source of truth for "a run is still active". isStreaming alone is not
// enough: isCompletionInProgress is flipped false on completion.finished while the
// knowledge harness keeps streaming (isStreaming stays true), and the system
// message stays in_progress for the whole ~2min run. The composer must show Stop
// for the entire active window and only return to Send when the run is truly done.
const runActive = computed<boolean>(
	() => isStreaming.value || runStatus.value === 'in_progress'
)

// SESSION SUMMARY (Outputs card) — loaded from reports/{id}/session-summary and
// rebuilt on demand via the refresh button forwarded by ChatSummary.
const sessionSummary = ref<Record<string, any> | null>(null)
const sessionSummaryStale = ref(false)
const sessionSummaryLoading = ref(false)
async function loadSessionSummary() {
	try {
		const { data, error } = await useMyFetch(`reports/${report_id}/session-summary`, { method: 'GET' })
		if (error.value) return
		if (data.value) {
			sessionSummary.value = (data.value as any).summary ?? null
			sessionSummaryStale.value = !!(data.value as any).stale
		}
	} catch { /* fail-soft */ }
}
async function onRefreshSessionSummary() {
	sessionSummaryLoading.value = true
	try {
		const { data, error } = await useMyFetch(`reports/${report_id}/session-summary`, { method: 'POST' })
		if (error.value) return
		if (data.value) {
			sessionSummary.value = (data.value as any).summary ?? null
			sessionSummaryStale.value = !!(data.value as any).stale
		}
	} catch { /* fail-soft */ } finally {
		sessionSummaryLoading.value = false
	}
}

// Shared Memory chip helpers (HYBRID_SHARED_MEMORY). `shared_memory` is a compact
// provenance list [{scope_kind, scope_key, count}] on the system completion. All
// fail-soft — an empty/malformed list just yields a blank chip label (v-if guards render).
function sharedMemoryScope(prov: any[]): string {
	const first = (prov || [])[0] || {}
	const key = String(first.scope_key || first.scope_kind || 'shared')
	// scope_key can be a long identifier (model id / schema / file) — show a short tail.
	const short = key.length > 22 ? '…' + key.slice(-20) : key
	return (prov || []).length > 1 ? `${short} +${prov.length - 1}` : short
}
function sharedMemoryCount(prov: any[]): number {
	return (prov || []).reduce((n, p) => n + (Number(p && p.count) || 0), 0)
}
function sharedMemoryTitle(prov: any[]): string {
	return (prov || [])
		.map(p => `${p.scope_kind || 'scope'}: ${p.scope_key || ''} (${p.count || 0})`)
		.join('\n')
}

// DECISION FORMING — the backend emits SSE `sense_making.pending` right before it
// runs sense-making (post-answer), and clears at completion.finished/error. Drives
// the dock strip "forming the decision" state + the Outputs DECISION skeleton.
const decisionForming = ref(false)

// Live elapsed for the docked run indicator (upstream #684). Ticks each second while
// a run is active; derives its start from the in-progress completion's created_at so
// the counter RESUMES after a mid-run page refresh, else from when the run began.
const dockNow = ref<number>(Date.now())
const dockStartMs = ref<number>(0)
let dockTickHandle: ReturnType<typeof setInterval> | null = null
watch(runActive, (on) => {
	if (on) {
		dockNow.value = Date.now()
		// Resume from the in-progress completion's created_at when available.
		let started = 0
		const msgs = messages.value || []
		for (let i = msgs.length - 1; i >= 0; i--) {
			const m: any = msgs[i]
			if (m && m.role === 'system' && (m.status === 'in_progress' || !m.status) && m.created_at) {
				const t = new Date(m.created_at).getTime()
				if (!Number.isNaN(t)) { started = t; break }
			}
		}
		dockStartMs.value = started || Date.now()
		if (dockTickHandle == null) dockTickHandle = setInterval(() => { dockNow.value = Date.now() }, 1000)
	} else if (dockTickHandle != null) {
		clearInterval(dockTickHandle); dockTickHandle = null
	}
})
const runElapsedLabel = computed<string>(() => {
	let s = Math.max(0, Math.round((dockNow.value - (dockStartMs.value || dockNow.value)) / 1000))
	const mm = Math.floor(s / 60); s = s % 60
	return `${mm}:${String(s).padStart(2, '0')}`
})

// The most recent answer's sense_making object (walk messages from the end), so the
// Outputs panel can render the live DECISION card.
const latestSenseMaking = computed<Record<string, any> | null>(() => {
	const msgs = messages.value || []
	for (let i = msgs.length - 1; i >= 0; i--) {
		const m: any = msgs[i]
		if (m && m.role === 'system' && m.sense_making) return m.sense_making
	}
	return null
})

// AUTO-ARTIFACT (HYBRID_AUTO_ARTIFACT): when a chat turn produced a dataset but
// no artifact, the backend auto-builds a dashboard in the background (~2min).
// Poll the artifacts list so it appears without a manual refresh + surface a
// "building" state on the dock strip. Fail-soft — gives up after ~3min, and if
// the flag is off (no build comes) the poll simply times out quietly.
const autoBuilding = ref(false)
// Only show the "Building a dashboard…" strip when the backend auto-artifact
// feature is actually ON. HYBRID_AUTO_ARTIFACT was retired (default OFF); without
// this gate the strip spins for ~3min after every data turn while nothing builds.
const autoArtifactEnabled = ref(false)
let _autoPollTimer: ReturnType<typeof setTimeout> | null = null
function stopAutoPoll() {
	if (_autoPollTimer) { clearTimeout(_autoPollTimer); _autoPollTimer = null }
	autoBuilding.value = false
}
async function pollAutoArtifact(triesLeft: number) {
	if (triesLeft <= 0) { stopAutoPoll(); return }
	try { await checkHasArtifacts() } catch (_) {}
	if (hasPageArtifact.value || hasSlidesArtifact.value) { stopAutoPoll(); return }
	_autoPollTimer = setTimeout(() => pollAutoArtifact(triesLeft - 1), 6000)
}
watch(runActive, (now, prev) => {
	if (prev && !now) {
		nextTick(() => {
			const producedData = (summaryQueries.value || []).length > 0
			if (autoArtifactEnabled.value && producedData && !hasPageArtifact.value && !hasSlidesArtifact.value) {
				autoBuilding.value = true
				pollAutoArtifact(30)
			}
		})
	}
})
onBeforeUnmount(() => stopAutoPoll())

// RUN STARTS -> open panel + show Activity; reset per-run pins.
watch(runStatus, (now, prev) => {
	if (now === 'in_progress' && prev !== 'in_progress') {
		userPinnedView.value = false
		userClosedPanel.value = false
		if (!autoPilotPanel.value || isMobile.value) return
		nextTick(() => {
			if (!isSplitScreen.value && !userClosedPanel.value) {
				isSplitScreen.value = true
				collapseSidebar()
			}
			if (!userPinnedView.value) setPanelView('studio')
		})
	}
})

// REAL ARTIFACT lands -> flip the panel to the tab matching its mode (unless
// user pinned). A mode='slides' artifact opens the Slides tab; a mode='page'
// dashboard opens the Dash ('artifact') tab. Trigger ONLY on hasArtifacts (set
// by the create_artifact tool / Generate Dashboard), NOT on inline charts
// (create_data/create_viz) — an inline chart lives in the chat and does NOT
// populate either tab.
watch(hasArtifacts, async (has, prev) => {
	if (!has || has === prev || !autoPilotPanel.value || isMobile.value) return
	if (userPinnedView.value) return
	if (suppressAutoPanel.value) return   // stay on studio-mini until the user sends a task
	// Refresh the artifacts list so the per-mode computeds reflect the just-landed
	// artifact, then route on its mode. Fail-soft: default to the Dash tab.
	try { await checkHasArtifacts() } catch (e) { /* ignore */ }
	if (userPinnedView.value) return
	if (!isSplitScreen.value && !userClosedPanel.value) { isSplitScreen.value = true; collapseSidebar() }
	// Prefer Slides only when a slides deck exists and no page dashboard does,
	// so a report with both still defaults to the Dash tab.
	if (hasSlidesArtifact.value && !hasPageArtifact.value) {
		setPanelView('slides')
	} else {
		setPanelView('artifact')
	}
})

// RUN ENDS text-only -> Summary if it has content, else stay on Activity.
watch(runStatus, (now, prev) => {
	if (prev === 'in_progress' && now && now !== 'in_progress') {
		if (!autoPilotPanel.value || isMobile.value || userPinnedView.value) return
		// Outputs present (inline chart or real artifact) -> stay where we are
		// (Activity for charts, Dashboard if a real artifact flipped us there).
		// Only a pure-text answer falls through to Summary.
		if (activityOutputs.value.length > 0) return
		const hasSummary = (lastSystemMessage.value as any)?.completion_blocks?.some(
			(b: any) => b?.content || b?.plan_decision?.final_answer
		)
		if (hasSummary) setPanelView('summary')
	}
})

// ===== Global activity store mirror (floating robot) =====
// Reflect the live run into the shared useActivity() store WITHOUT disturbing the
// page's own streaming state. The store drives the always-on floating robot HUD.
// Read-only consumer of the existing run state (runActive/runStatus/activeSteps).
const _act = useActivity()
// De-dupe set: step ids already logged for the current run. Cleared on each new
// run start so a fresh run logs its steps again (ids are per-completion stable).
const _actLoggedSteps = new Set<string>()
let _actRunOpen = false

// RUN STARTS streaming -> open panel, start a session, go to "thinking".
watch(runActive, (now, prev) => {
	if (now && !prev) {
		_actLoggedSteps.clear()
		_actRunOpen = true
		_act.openPanel()
		_act.start('Agent working')
		_act.setState('thinking')
	} else if (!now && prev && _actRunOpen) {
		// RUN ENDS -> success/fail based on the terminal status of the last message.
		_actRunOpen = false
		const st = runStatus.value
		if (st === 'error' || st === 'stopped') {
			_act.fail(st === 'stopped' ? 'Run stopped' : 'Run failed')
		} else {
			_act.done('Done')
		}
	}
})

// STEPS ARRIVE -> log each NEW step once (de-duped by step id). Map a thinking
// step to setState('thinking'); a tool/build step to setState('processing').
watch(activeSteps, (steps) => {
	if (!_actRunOpen || !Array.isArray(steps)) return
	for (const s of steps) {
		const id = String(s?.id ?? '')
		if (!id || _actLoggedSteps.has(id)) continue
		_actLoggedSteps.add(id)
		// 'think' steps = planning/reasoning/answer; everything else = tool/build.
		const thinking = s?.kind === 'think'
		_act.setState(thinking ? 'thinking' : 'processing')
		const label = s?.title || (thinking ? 'Thinking…' : 'Working…')
		// Errored-but-recovered steps surface as warnings; final errors as errors.
		const level = s?.status === 'err' ? 'err' : (s?.status === 'warn' ? 'warn' : 'info')
		_act.log(label, level)
	}
}, { deep: false })

watch(
	// Watch only block IDs and their completion status, not deep content
	() => lastSystemMessage.value?.completion_blocks?.map(b => ({
		id: b.id,
		hasContent: hasCompletedContent(b),
		hasTool: !!b.tool_execution
	})),
	(blocks) => {
		if (!blocks) return
		for (const b of blocks) {
			// Auto-collapse when content exists OR when tool execution exists
			if (shouldAutoCollapseReasoning(!!b.hasContent, !!b.hasTool) && !collapsedReasoning.value.has(b.id) && !manuallyToggledReasoning.value.has(b.id)) {
				collapsedReasoning.value.add(b.id)
			}
		}
	},
	{ deep: true }
)

// Watch for split screen changes and scroll to bottom to maintain position
watch(() => isSplitScreen.value, () => {
    nextTick(() => setTimeout(safeScrollToBottom, 80))
})

// Adjust left panel width based on active right panel tab. Single source of
// truth = panelLeftWidthFor(): studio ALWAYS returns to its fixed 384px dock
// (ignores saved drags), other views use their per-view default / saved drag.
// (This watcher used to hardcode 55/45/37% splits and fired AFTER setPanelView,
// overwriting the studio dock width on every tab round-trip.)
watch(rightPanelView, (view) => {
    if (!isSplitScreen.value || isResizing.value) return
    leftPanelWidth.value = panelLeftWidthFor(view)
    if (view !== 'summary' && view !== 'activity' && view !== 'studio') collapseSidebar()
})

function goBack() {
	if (history.length > 1) history.back()
}

function toggleReasoning(messageId: string) {
	// Mark as manually toggled so auto-collapse won't override user's choice
	manuallyToggledReasoning.value.add(messageId)
	if (collapsedReasoning.value.has(messageId)) {
		collapsedReasoning.value.delete(messageId)
	} else {
		collapsedReasoning.value.add(messageId)
	}
}

function isReasoningCollapsed(messageId: string) {
	return collapsedReasoning.value.has(messageId)
}

// Item 1 (HYBRID_CLAUDE_CHAT): when the flag is ON, the thinking box only
// auto-collapses once the ANSWER/content has started — so pure reasoning (even
// with a tool running underneath) stays open and readable. Flag OFF keeps the
// legacy rule (collapse as soon as content OR a tool exists) → byte-identical.
function shouldAutoCollapseReasoning(hasContent: boolean, hasTool: boolean): boolean {
	return claudeChatEnabled.value ? hasContent : (hasContent || hasTool)
}

function toggleToolDetails(toolId: string) {
	if (expandedToolDetails.value.has(toolId)) {
		expandedToolDetails.value.delete(toolId)
	} else {
		expandedToolDetails.value.add(toolId)
	}
}

function isToolDetailsExpanded(toolId: string) {
	return expandedToolDetails.value.has(toolId)
}

// For skill tools, show the actual skill name + a friendly verb instead of the
// bare generic tool_name (load_skill / run_skill_file / read_skill_file).
function toolDisplayLabel(toolExecution: any): string {
	const name = toolExecution?.tool_name
	const verbs: Record<string, string> = {
		load_skill: 'loaded skill',
		run_skill_file: 'ran script',
		read_skill_file: 'read file',
	}
	if (verbs[name]) {
		const args = toolExecution?.arguments_json || {}
		// load_skill uses `name`; run/read_skill_file use `skill`.
		const skill = args.skill || args.name
		if (skill) return `${skill} · ${verbs[name]}`
	}
	const action = toolExecution?.tool_action ? ` → ${toolExecution.tool_action}` : ''
	return `${name}${action}`
}

// Claude-flow (HYBRID_CHAT_CLAUDE_FLOW): reuse the SAME human phrasing/icon the
// step timeline uses (prettyTool → {icon,title}); self-narrates for unknown tools.
function ccfLabel(te: any): string { return prettyTool(te?.tool_name).title }
function ccfIcon(te: any): string { return prettyTool(te?.tool_name).icon }
// claudeFlow: deliverables (data/chart/dashboard/artifact) show EXPANDED by default;
// intermediate steps (inspect/search/query) stay collapsed. Per-id toggle overrides.
const CCF_SHOW_DEFAULT = new Set(['create_data','create_viz','create_widget','create_dashboard','create_artifact','edit_artifact'])
const ccfOpen = reactive<Record<string, boolean>>({})
function ccfIsOpen(te: any): boolean {
	const id = te?.id
	if (id && id in ccfOpen) return ccfOpen[id]
	return CCF_SHOW_DEFAULT.has(te?.tool_name)
}
function ccfToggle(te: any) { if (te?.id) ccfOpen[te.id] = !ccfIsOpen(te) }

// Item 2 (HYBRID_CLAUDE_CHAT): a clean "verb + mono chip + duration" view for
// the GENERIC tool fallback row (the rich per-tool components are untouched).
// Verb = the plain-language title from prettyTool (self-narrating for unknown
// tools); chip = the object/table/skill it acted on (if any); dur = muted ms.
function genericStepLine(te: any): { verb: string; chip: string; dur: string } {
	try {
		const p = prettyTool(te?.tool_name)
		const args = te?.arguments_json || te?.tool_arguments || {}
		const rawChip = args?.name || args?.skill || args?.table || args?.table_name
			|| args?.metric || te?.created_widget?.title || ''
		const ms = te?.duration_ms
		const dur = (typeof ms === 'number' && ms > 0)
			? (ms >= 1000 ? (ms / 1000).toFixed(1) + 's' : ms + 'ms')
			: ''
		return { verb: p?.title || 'Ran tool', chip: typeof rawChip === 'string' ? rawChip : '', dur }
	} catch {
		return { verb: 'Ran tool', chip: '', dur: '' }
	}
}

// Claude-Code style detail for the expandable tool row: a short "what it did"
// line + one or more code segments (file-path header + body). Pulls SQL from
// the tool arguments and the executed source from the created step (which now
// carries the skill's SQL + script, or create_data's generated code).
function toolDetail(te: any): { what: string; code: Array<{ path: string; body: string }> } {
	const out: { what: string; code: Array<{ path: string; body: string }> } = { what: '', code: [] }
	try {
		const name = te?.tool_name || 'tool'
		const args = te?.arguments_json || {}
		const skill = args.skill || args.name
		// "What it did" line.
		if (name === 'run_skill_file') out.what = `Ran skill script${skill ? ` from “${skill}”` : ''}${args.path ? ` (${args.path})` : ''}.`
		else if (name === 'load_skill') out.what = `Loaded skill${skill ? ` “${skill}”` : ''} — injected its instructions.`
		else if (name === 'read_skill_file') out.what = `Read skill file${args.path ? ` ${args.path}` : ''}.`
		// SQL passed to the tool (skills, create_data).
		const sql = args.sql || args.query
		if (sql && typeof sql === 'string') out.code.push({ path: 'query.sql', body: sql.trim() })
		// Executed source from the created step (SQL + skill script / generated code).
		const stepCode = te?.created_step?.code
		if (stepCode && typeof stepCode === 'string' && stepCode.trim() && stepCode.trim() !== (sql || '').trim()) {
			out.code.push({ path: skill ? `${skill}/${args.path || 'script'}` : (args.path || 'code'), body: stepCode.trim() })
		}
		// Fallback: surface raw args when nothing else (so the row is never empty).
		if (!out.code.length && args && Object.keys(args).length) {
			out.code.push({ path: `${name} · arguments`, body: JSON.stringify(args, null, 2) })
		}
	} catch (e) { /* non-fatal */ }
	return out
}

function copyText(text: string) {
	try { navigator?.clipboard?.writeText(String(text || '')) } catch (e) { /* ignore */ }
}

// Get attached images from a message's files
function getAttachedImages(message: ChatMessage) {
	const files = message.files || []
	return files.filter((f: any) => (f.content_type || '').startsWith('image/'))
}

// Non-image files produced this turn (pptx/xlsx/docx/pdf from file-producing
// skills) → rendered as downloadable chips in the assistant bubble.
function getAttachedDownloads(message: ChatMessage) {
	const files = message.files || []
	return files.filter((f: any) => !(f.content_type || '').startsWith('image/'))
}
function fileGlyph(f: any) {
	const n = (f.filename || '').toLowerCase()
	if (n.endsWith('.pptx') || n.endsWith('.ppt')) return '📊'
	if (n.endsWith('.xlsx') || n.endsWith('.xls') || n.endsWith('.csv')) return '📗'
	if (n.endsWith('.docx') || n.endsWith('.doc')) return '📄'
	if (n.endsWith('.pdf')) return '📕'
	return '📎'
}

const GROUP_TYPE_MAP: Record<string, string> = {
	'DATA SOURCES': 'data_source',
	'TABLES': 'datasource_table',
	'FILES': 'file',
	'ENTITIES': 'entity',
	'CONNECTION TOOLS': 'connection_tool',
}

function promptMentionsToRefs(mentions?: Array<{ name: string; items: any[] }>) {
	if (!mentions?.length) return []
	const refs: Array<{ id: string; type: string; name: string; data_source_type?: string }> = []
	for (const group of mentions) {
		const type = GROUP_TYPE_MAP[(group.name || '').toUpperCase()] || 'entity'
		for (const item of group.items || []) {
			let name = item.name || item.title || item.filename || ''
			// Data-source tables are serialized into the prompt text with their
			// source prefix (e.g. "@Microsoft Fabric / dbo.sales"), so the ref
			// name must include it to match and render as a single mention chip.
			if (type === 'datasource_table') {
				const prefix = item.connection_name || item.data_source_name
				if (prefix) name = `${prefix} / ${name}`
			}
			refs.push({
				id: item.id,
				type,
				name,
				data_source_type: item.connection_type || item.data_source_type || undefined,
			})
		}
	}
	return refs
}

// Image preview modal
const imagePreviewModalRef = ref<InstanceType<typeof ImagePreviewModal> | null>(null)

function openImagePreview(file: any) {
	imagePreviewModalRef.value?.open(file)
}

function scrollToMessage(messageId: string, stepId?: string) {
	const container = scrollContainer.value
	if (!container) return
	// If a stepId is provided, try to scroll to the specific tool execution block first
	if (stepId) {
		const stepEl = container.querySelector(`[data-step-id="${stepId}"]`) as HTMLElement
		if (stepEl) {
			stepEl.scrollIntoView({ behavior: 'smooth', block: 'center' })
			return
		}
	}
	const el = container.querySelector(`[data-message-id="${messageId}"]`) as HTMLElement
	if (el) {
		el.scrollIntoView({ behavior: 'smooth', block: 'center' })
	}
}

function scrollToBottom() {
  // Single-pass scroll: go to max scroll position
  nextTick(() => {
    setTimeout(() => {
      const container = scrollContainer.value
      if (!container) return
      container.offsetHeight // force reflow
      container.scrollTop = container.scrollHeight
    }, 40)
  })
}

// Guarded scroll that respects user upward scrolling during streaming
function safeScrollToBottom() {
  if (isStreaming.value && suppressAutoScroll.value) return
  scrollToBottom()
}

// Only auto-scroll when the user is already near the bottom to avoid jumpiness
function autoScrollIfNearBottom() {
  const container = scrollContainer.value
  if (!container) return
  const threshold = NEAR_BOTTOM_PX
  const distanceFromBottom = container.scrollHeight - (container.scrollTop + container.clientHeight)
  if (suppressAutoScroll.value && isStreaming.value) return
  if (distanceFromBottom <= threshold) {
    scrollToBottom()
  }
}

function scheduleInitialScroll() {
    const delays = [0, 80, 160, 320, 640]
    for (const delay of delays) setTimeout(safeScrollToBottom, delay)
}

// Keep scrolling to bottom across successive layout passes until height stabilizes
function settleScrollToBottom(maxFrames = 24) {
    const container = scrollContainer.value
    if (!container) return
    let frames = 0
    let lastHeight = -1
    const tick = () => {
        if (!scrollContainer.value) return
        const h = scrollContainer.value.scrollHeight
        if (h !== lastHeight) {
            lastHeight = h
            scrollContainer.value.scrollTop = h
            frames = 0
        } else {
            frames++
        }
        if (frames < 3 && maxFrames-- > 0) {
            requestAnimationFrame(tick)
        }
    }
    requestAnimationFrame(tick)
}

// Answer a cowork approval card: POST the decision to the confirmation registry,
// then drop the card. Fail-soft — on error keep the card so the user can retry.
// `always` (Phase 3): "Always allow this tool for this run" — server appends the
// tool name to the report's allow-set so later calls to the same tool this run
// skip the pause entirely.
async function respondApproval(id: string, approved: boolean, always?: boolean) {
	const card = pendingApprovals.value.find((c: any) => c.id === id)
	if (card) card.resolving = true
	try {
		await useMyFetch('/artifacts/confirm/' + id, {
			method: 'POST',
			body: JSON.stringify({ approved, always: !!always }),
		})
		pendingApprovals.value = pendingApprovals.value.filter((c: any) => c.id !== id)
	} catch (e) {
		console.error('Failed to submit cowork approval:', e)
		if (card) card.resolving = false
	}
}

async function handleStreamingEvent(eventType: string | null, payload: any, sysMessageIndex: number) {
	if (!eventType || sysMessageIndex === -1) return
	
	if (!messages.value[sysMessageIndex]) return

	const sysMessage = messages.value[sysMessageIndex]

	// ADDITIVE: feed EVERY event through the step reducer for the Activity tab.
	// reduceStepEvent is auto-imported (utils/stepMap.ts) and try/catch-safe;
	// wrap the assignment too so it can never break the existing painting below.
	try {
		;(sysMessage as any).steps = reduceStepEvent((sysMessage as any).steps || [], eventType, payload)
	} catch (e) {
		// never let step tracking interfere with the live stream
	}

	switch (eventType) {
		// ── Cowork approval gate (mode='cowork') ──────────────────────────────
		// Backend pauses before a gated tool and BLOCKS until the user answers.
		case 'cowork.approval_request': {
			const cid = payload?.confirmation_id
			if (cid && !pendingApprovals.value.some((c: any) => c.id === cid)) {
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
			// Resolved payload carries {tool_name, approved} (no confirmation_id) —
			// respondApproval already removed the card by id; this clears any card
			// left for the same tool as a safety net.
			const rid = payload?.confirmation_id
			if (rid) {
				pendingApprovals.value = pendingApprovals.value.filter((c: any) => c.id !== rid)
			} else if (payload?.tool_name) {
				pendingApprovals.value = pendingApprovals.value.filter((c: any) => c.tool !== payload.tool_name)
			}
			break
		}
		case 'report:updated':
			// Backend generated a real report title inline (self.db still alive on
			// Postgres). Live-update the header title in place (ReportHeader's watch
			// syncs the input off report.title — no reload) and notify the sidebar
			// rail via the existing report:titled listener.
			if (payload && payload.title && report.value) {
				if ((report.value.title || '') !== payload.title) {
					report.value.title = payload.title
				}
				try {
					window.dispatchEvent(new CustomEvent('report:titled', {
						detail: { id: payload.report_id || report.value.id, title: payload.title },
					}))
				} catch {}
			}
			break

		case 'completion.started':
			// Update system message status
			sysMessage.status = 'in_progress'
			// Stash backend system completion id for stop-generation (sigkill)
			if (payload && payload.system_completion_id) {
				sysMessage.system_completion_id = payload.system_completion_id
				currentOfficeJsCompletionId.value = payload.system_completion_id
			}
			break

		case 'instructions.context':
			// Track which instructions were loaded (context build or tool calls)
			if (!sysMessage._loaded_instructions) sysMessage._loaded_instructions = []
			for (const inst of (payload?.instructions || [])) {
				if (inst?.id && !sysMessage._loaded_instructions.some((i: any) => i.id === inst.id)) {
					sysMessage._loaded_instructions.push({ ...inst, source: payload.source || 'context_build' })
				}
			}
			break

		case 'instructions.suggest.started':
			// Flip a flag so <KnowledgeGroup> renders immediately in a loading
			// state, even before the first harness block arrives.
			;(sysMessage as any)._harness_running = true
			break

		case 'instructions.suggest.partial':
			break
		case 'instructions.suggest.finished':
			;(sysMessage as any)._harness_running = false
			break

		case 'block.upsert':
			// Add or update a completion block
			if (payload.block) {
				const block = payload.block
				if (!sysMessage.completion_blocks) {
					sysMessage.completion_blocks = []
				}

				// Find existing block or insert in-order by block_index (avoid resorting array)
				const existingIndex = sysMessage.completion_blocks.findIndex(b => b.id === block.id)
				if (existingIndex >= 0) {
					// Update existing block in place. Preserve any locally-populated
					// tool_execution placeholder (from the kickoff stream's decision.partial
					// handler) when the incoming payload doesn't carry a real one yet —
					// the early sync upsert after decision.final serializes tool_execution
					// as null because the bg INSERT hasn't landed, and a blind
					// Object.assign would wipe the args/name we already painted.
					const existing = sysMessage.completion_blocks[existingIndex]
					const incomingHasTE = block.tool_execution && (block.tool_execution as any).id
					const merged = { ...block }
					if (!incomingHasTE && existing.tool_execution) {
						delete (merged as any).tool_execution
					}
					Object.assign(existing, merged)
				} else {
					let insertPos = sysMessage.completion_blocks.length
					for (let i = 0; i < sysMessage.completion_blocks.length; i++) {
						const bi = sysMessage.completion_blocks[i]
						if ((bi?.block_index ?? Number.MAX_SAFE_INTEGER) > (block?.block_index ?? Number.MAX_SAFE_INTEGER)) {
							insertPos = i
							break
						}
					}
					sysMessage.completion_blocks.splice(insertPos, 0, block)
				}
			}
			break

		case 'block.delta.text':
			// Update text snapshot for a specific block (full overwrite)
			// Mutate in-place to avoid triggering full array reactivity
			if (payload.block_id && payload.field && payload.text) {
				const block = sysMessage.completion_blocks?.find(b => b.id === payload.block_id)
				if (block) {
					if (payload.field === 'content') {
						block.content = payload.text
					} else if (payload.field === 'reasoning') {
						block.reasoning = payload.text
						if (!block.plan_decision) block.plan_decision = {}
						block.plan_decision.reasoning = payload.text
						// Auto-scroll reasoning box
						nextTick(() => scrollReasoningToBottom(payload.block_id))
					}
				}
			}
			break

		case 'block.delta.token':
			// Handle individual token streaming for real-time typing effect
			// Mutate in-place to avoid triggering full array reactivity on every token
			if (payload.block_id && payload.field && payload.token) {
				const block = sysMessage.completion_blocks?.find(b => b.id === payload.block_id)
				if (block) {
					const t = String(payload.token || '')
					if (payload.field === 'content') {
						block.content = (block.content || '') + t
					} else if (payload.field === 'reasoning') {
						block.reasoning = (block.reasoning || '') + t
						if (!block.plan_decision) block.plan_decision = {}
						block.plan_decision.reasoning = (block.plan_decision.reasoning || '') + t
						// Auto-scroll reasoning box
						nextTick(() => scrollReasoningToBottom(payload.block_id))
					}
				}
			}
			break

		case 'block.delta.text.complete':
			// Field finalization marker — no action needed, MarkdownRender handles it via :final
			break

		case 'block.delta.artifact':
			// Handle artifact changes (for progressive updates)
			if (payload.change && payload.change.type === 'step') {
				const block = sysMessage.completion_blocks?.find(b => b.tool_execution?.created_step_id === payload.change.step_id)
				if (block && block.tool_execution) {
					block.status = 'in_progress'
					// Merge streamed data_model fields into tool_execution.result_json for live UI updates
					const fields = payload.change.fields || {}
					if (fields.data_model) {
						block.tool_execution.result_json = block.tool_execution.result_json || {}
						const rj: any = block.tool_execution.result_json
						rj.data_model = { ...(rj.data_model || {}), ...fields.data_model }
						if (Array.isArray(fields.data_model.columns)) {
							const existing = new Map<string, any>((rj.data_model.columns || []).map((c: any) => [c.generated_column_name, c]))
							for (const col of fields.data_model.columns) existing.set(col.generated_column_name, col)
							rj.data_model.columns = Array.from(existing.values())
						}
					}
				}
			}
			break

		case 'tool.started':
			// Update block to show tool execution started
			if (payload.tool_name) {
				// Find the most recent block and update it
				const lastBlock = sysMessage.completion_blocks?.[sysMessage.completion_blocks.length - 1]
				if (lastBlock) {
					if (!lastBlock.tool_execution) {
						lastBlock.tool_execution = {
							id: `temp-${Date.now()}`,
							tool_name: payload.tool_name,
							status: 'running'
						}
					}
					// Reset result_json for fresh run to avoid stale shared references
					lastBlock.tool_execution.result_json = {}
					// For describe_tables, stash the query so the UI can show it
					try {
						if (payload.tool_name === 'describe_tables' && payload.arguments) {
							const q = payload.arguments.query
							const qStr = Array.isArray(q) ? q.join(', ') : (typeof q === 'string' ? q : (q ? JSON.stringify(q) : 'tables'))
							;(lastBlock.tool_execution.result_json as any).search_query = q
							lastBlock.tool_execution.result_summary = `Searching ${qStr}…`
						}
						if (payload.tool_name === 'read_resources' && payload.arguments) {
							const q = payload.arguments.query
							const qStr = Array.isArray(q) ? q.join(', ') : (typeof q === 'string' ? q : (q ? JSON.stringify(q) : 'resources'))
							;(lastBlock.tool_execution.result_json as any).search_query = q
							lastBlock.tool_execution.result_summary = `Searching ${qStr}…`
						}
						if (payload.tool_name === 'describe_entity' && payload.arguments) {
							const nameOrId = payload.arguments.name_or_id || 'entity'
							;(lastBlock.tool_execution as any).arguments_json = payload.arguments
							lastBlock.tool_execution.result_summary = `Loading from catalog: "${nameOrId}"…`
						}
						if (payload.tool_name === 'create_artifact' && payload.arguments) {
							;(lastBlock.tool_execution as any).arguments_json = payload.arguments
							;(lastBlock.tool_execution as any).report_id = report_id
							const modeLabel = payload.arguments.mode === 'slides' ? 'presentation' : 'dashboard'
							lastBlock.tool_execution.result_summary = `Creating ${modeLabel}: "${payload.arguments.title || 'Untitled'}"…`
						}
						if (payload.tool_name === 'edit_artifact' && payload.arguments) {
							;(lastBlock.tool_execution as any).arguments_json = payload.arguments
						}
						if (payload.tool_name === 'inspect_data' && payload.arguments) {
							;(lastBlock.tool_execution as any).arguments_json = payload.arguments
						}
						if ((payload.tool_name === 'execute_mcp' || payload.tool_name === 'search_mcps') && payload.arguments) {
							;(lastBlock.tool_execution as any).arguments_json = payload.arguments
						}
						if ((payload.tool_name === 'create_instruction' || payload.tool_name === 'edit_instruction') && payload.arguments) {
							;(lastBlock.tool_execution as any).arguments_json = payload.arguments
						}
						if (payload.tool_name === 'search_instructions' && payload.arguments) {
							;(lastBlock.tool_execution as any).arguments_json = payload.arguments
							const q = payload.arguments.query
							const qStr = Array.isArray(q) ? q.join(', ') : (typeof q === 'string' ? q : (q ? JSON.stringify(q) : 'instructions'))
							;(lastBlock.tool_execution.result_json as any).search_query = q
							lastBlock.tool_execution.result_summary = `Searching instructions for ${qStr}…`
						}
						if (payload.tool_name === 'clarify' && payload.arguments) {
							;(lastBlock.tool_execution as any).arguments_json = payload.arguments
						}
					} catch {}
					lastBlock.status = 'in_progress'
				}
			}
			break

		case 'tool.progress':
			// Update tool execution progress on the latest block (best-effort) and stream data model deltas
			if (payload.tool_name) {
				const lastBlock = sysMessage.completion_blocks?.[sysMessage.completion_blocks.length - 1]
				if (lastBlock) {
					if (!lastBlock.tool_execution) {
						lastBlock.tool_execution = {
							id: `temp-${Date.now()}`,
							tool_name: payload.tool_name,
							status: 'running'
						}
					} else {
						lastBlock.tool_execution.status = 'running'
					}

					// Best-effort cancel of a running Office.js execution in the taskpane
					// (sigkill or timeout path from the backend tool).
					const cancelAction = payload.payload?.excel_action
					if (cancelAction && cancelAction.type === 'cancelOfficeJs' && isExcel.value) {
						try {
							window.parent.postMessage({
								type: 'cancelOfficeJs',
								data: JSON.stringify(cancelAction)
							}, window.location.origin)
						} catch (e) {
							console.warn('Failed to forward cancelOfficeJs to Excel taskpane:', e)
						}
					}

					// Record progress stage for tool-specific UIs
					if (payload.payload && lastBlock.tool_execution) {
						;(lastBlock.tool_execution as any).progress_stage = payload.payload.stage || null
						// Notebook kernel (HYBRID_NOTEBOOK_KERNEL): mark this create_data step as a
						// live cell so CreateDataTool shows the "cell" chip (Julius-style). Sticky.
						if ((payload.payload as any).cell === true) {
							const te: any = lastBlock.tool_execution
							te.progress_payload = { ...(te.progress_payload || {}), cell: true }
						}
						// Phase B: accumulate emitted insight/KPI/WATCH lines onto progress_payload so
						// the CreateArtifactTool CLI can render them (backend stage 'insights').
						if (Array.isArray((payload.payload as any).insight_lines)) {
							const te: any = lastBlock.tool_execution
							te.progress_payload = { ...(te.progress_payload || {}), insight_lines: (payload.payload as any).insight_lines }
						}
						// Capture icon for read_resources submit_search stage if provided
						if (payload.tool_name === 'read_resources' && payload.payload.stage === 'submit_search' && payload.payload.icon) {
							lastBlock.tool_execution.result_json = lastBlock.tool_execution.result_json || {}
							;(lastBlock.tool_execution.result_json as any).icon = payload.payload.icon
						}
						// Capture connection_name for execute_mcp when resolved
						if (payload.tool_name === 'execute_mcp' && payload.payload.stage === 'connection_resolved' && payload.payload.connection_name) {
							lastBlock.tool_execution.result_json = lastBlock.tool_execution.result_json || {}
							;(lastBlock.tool_execution.result_json as any).connection_name = payload.payload.connection_name
						}

						// Capture code, attempt, and errors for create_data / inspect_data
						if ((payload.tool_name === 'create_data' || payload.tool_name === 'inspect_data') && payload.payload) {
							const p = payload.payload
							const te = lastBlock.tool_execution as any
							// Stream generated code from code_generated stage
							if (p.stage === 'generated_code' && p.code) {
								te.progress_code = p.code
							}
							// Track current attempt number
							if (typeof p.attempt === 'number') {
								te.progress_attempt = p.attempt
							}
							// On retry, capture the error that triggered it
							if (p.stage === 'retry') {
								te.progress_errors = te.progress_errors || []
								// The error was already emitted via stdout before the retry event
							}
						}
					}

          // Progressive data model updates for create_widget tool
          if ((payload.tool_name === 'create_widget') && payload.payload) {
						const p = payload.payload
						// Ensure result_json.data_model structure exists
						lastBlock.tool_execution.result_json = lastBlock.tool_execution.result_json || {}
						const rj = lastBlock.tool_execution.result_json as any
						rj.data_model = rj.data_model || { type: null, columns: [], series: [] }

						if (p.stage === 'data_model_type_determined' && p.data_model_type) {
							rj.data_model.type = p.data_model_type
						}
						if (p.stage === 'column_added' && p.column) {
							const exists = (rj.data_model.columns || []).some((c: any) => c.generated_column_name === p.column.generated_column_name)
							if (!exists) {
								rj.data_model.columns.push(p.column)
							}
						}
						if (p.stage === 'series_configured' && Array.isArray(p.series)) {
							rj.data_model.series = p.series
						}
						if (p.stage === 'widget_creation_needed' && p.data_model) {
							rj.data_model = { ...rj.data_model, ...p.data_model }
						}
					}

					// Progressive visualization updates for create_data tool
					if (payload.tool_name === 'create_data' && payload.payload?.stage === 'visualization_inferred') {
						const p = payload.payload
						;(lastBlock.tool_execution as any).progress_visualization = {
							chart_type: p.chart_type,
							series: p.series || [],
							group_by: p.group_by
						}
					}
					// Visualization error for create_data tool
					if (payload.tool_name === 'create_data' && payload.payload?.stage === 'visualization_error') {
						;(lastBlock.tool_execution as any).progress_visualization_error = payload.payload.error
					}

					// Live progress for run_eval — case-by-case status updates
					if (payload.tool_name === 'run_eval' && payload.payload && typeof payload.payload.kind === 'string' && payload.payload.kind.indexOf('eval.') === 0) {
						const te: any = lastBlock.tool_execution
						te.eval_progress = te.eval_progress || {
							run_id: null,
							total: 0,
							finished: 0,
							passed: 0,
							failed: 0,
							status: '',
							cases: [],
						}
						const ep = te.eval_progress
						const p = payload.payload
						if (p.kind === 'eval.run_started') {
							ep.run_id = p.run_id || null
							ep.total = typeof p.total === 'number' ? p.total : (Array.isArray(p.case_ids) ? p.case_ids.length : 0)
							ep.status = 'in_progress'
							// Seed per-case rows so the list renders before any case finishes.
							const ids: string[] = Array.isArray(p.case_ids) ? p.case_ids : []
							const names: string[] = Array.isArray(p.case_names) ? p.case_names : []
							ep.cases = ids.map((cid: string, i: number) => ({
								case_id: cid,
								case_name: names[i] || '',
								status: 'init',
							}))
						} else if (p.kind === 'eval.case_started') {
							const row = ep.cases.find((c: any) => c.case_id === p.case_id)
							if (row) row.status = 'in_progress'
							else ep.cases.push({ case_id: p.case_id, case_name: p.case_name || '', status: 'in_progress' })
						} else if (p.kind === 'eval.case_finished') {
							const row = ep.cases.find((c: any) => c.case_id === p.case_id)
							if (row) {
								row.status = p.status
								row.failure_reason = p.failure_reason || null
							} else {
								ep.cases.push({ case_id: p.case_id, case_name: p.case_name || '', status: p.status, failure_reason: p.failure_reason || null })
							}
							if (typeof p.passed_so_far === 'number') ep.passed = p.passed_so_far
							if (typeof p.failed_so_far === 'number') ep.failed = p.failed_so_far
							if (typeof p.finished_so_far === 'number') ep.finished = p.finished_so_far
						} else if (p.kind === 'eval.run_finished') {
							ep.status = p.status || 'success'
							if (typeof p.passed === 'number') ep.passed = p.passed
							if (typeof p.failed === 'number') ep.failed = p.failed
							if (typeof p.finished === 'number') ep.finished = p.finished
						}
					}

					// Progressive instruction drafts for suggest_instructions tool
					if (payload.tool_name === 'suggest_instructions' && payload.payload) {
						const p = payload.payload
						if (p.stage === 'instruction_added' && p.instruction) {
							lastBlock.tool_execution.result_json = lastBlock.tool_execution.result_json || {}
							const rj: any = lastBlock.tool_execution.result_json
							rj.drafts = Array.isArray(rj.drafts) ? rj.drafts : []
							const draft = { text: String(p.instruction.text || ''), category: p.instruction.category || null }
							if (draft.text) {
								rj.drafts.push(draft)
								lastBlock.status = 'in_progress'
							}
						}
					}

					// When create_dashboard streams a completed block, broadcast layout change so previews refresh membership
					if (payload.tool_name === 'create_dashboard' && payload.payload && payload.payload.stage === 'block.completed') {
						try {
							window.dispatchEvent(new CustomEvent('dashboard:layout_changed', { detail: { report_id: report_id, action: 'added' } }))
						} catch {}
					}

					// Visualizations resolved for create_artifact / edit_artifact
					if ((payload.tool_name === 'create_artifact' || payload.tool_name === 'edit_artifact') && payload.payload) {
						if (payload.payload.stage === 'visualizations_resolved' && Array.isArray(payload.payload.visualizations)) {
							;(lastBlock.tool_execution as any).progress_visualizations = payload.payload.visualizations
						}
					}

					// Progressive slide tracking for create_artifact tool
					if (payload.tool_name === 'create_artifact' && payload.payload) {
						const p = payload.payload
						// Artifact created with pending status - notify frontend
						if (p.stage === 'artifact_created' && p.artifact_id) {
							;(lastBlock.tool_execution as any).pending_artifact_id = p.artifact_id
							// Dispatch event so ArtifactFrame can show the pending artifact
							hasArtifacts.value = true
							try {
								window.dispatchEvent(new CustomEvent('artifact:created', {
									detail: {
										report_id: report_id,
										artifact_id: p.artifact_id,
										status: 'pending'
									}
								}))
							} catch {}
						}
						// Early progressive render: backend emits the declarative widget SPEC
						// BEFORE it writes the React blob. Render the native per-tile grid NOW —
						// each tile fills from its already-persisted query step — so a later blob
						// failure / stopped run still leaves a PARTIAL dashboard, not an empty.
						if (p.stage === 'dashboard_spec' && dashboardSpecEnabled.value && p.spec && Array.isArray(p.spec.widgets) && p.spec.widgets.length >= 2) {
							pageArtifactSpec.value = p.spec
							if (p.artifact_id) pageArtifactIdForSpec.value = p.artifact_id
							hasArtifacts.value = true
						}
						// Track generating progress
						if (p.stage === 'generating') {
							;(lastBlock.tool_execution as any).progress_stage = 'generating'
							;(lastBlock.tool_execution as any).progress_payload = { chars: p.chars }
						}
						// Track slides as they're generated
						if (p.stage === 'slide_generated') {
							;(lastBlock.tool_execution as any).progress_stage = 'generating_slides'
							const slides = (lastBlock.tool_execution as any).progress_slides || []
							// Mark previous slides as done
							for (let i = 0; i < slides.length; i++) {
								slides[i].status = 'done'
							}
							// Add new slide as generating
							while (slides.length <= p.slide_index) {
								slides.push({ status: slides.length === p.slide_index ? 'generating' : 'done' })
							}
							;(lastBlock.tool_execution as any).progress_slides = slides
						}
						// Store artifact info from arguments
						if (p.title) {
							lastBlock.tool_execution.arguments_json = lastBlock.tool_execution.arguments_json || {}
							;(lastBlock.tool_execution.arguments_json as any).title = p.title
						}
					}

					lastBlock.status = 'in_progress'
				}
			}
			break

		case 'tool.stdout':
			// Capture stdout messages (errors, execution logs) for create_data / inspect_data
			if (payload.tool_name) {
				const lastBlock = sysMessage.completion_blocks?.[sysMessage.completion_blocks.length - 1]
				if (lastBlock?.tool_execution) {
					const te = lastBlock.tool_execution as any
					te.progress_stdout = te.progress_stdout || []
					const msg = typeof payload.payload === 'string' ? payload.payload : (payload.payload?.message || '')
					if (msg) {
						te.progress_stdout.push(msg)
					}
				}
			}
			break

		case 'tool.confirmation':
			// Confirmation request from create_artifact / edit_artifact
			if (payload.tool_name) {
				const lastBlock = sysMessage.completion_blocks?.[sysMessage.completion_blocks.length - 1]
				if (lastBlock?.tool_execution) {
					;(lastBlock.tool_execution as any).confirmation = payload.payload
					;(lastBlock.tool_execution as any).progress_stage = 'awaiting_confirmation'
				}
			}
			break

		case 'tool.partial':
			// Streamed partial output for tools
			if (payload.tool_name) {
				const lastBlock = sysMessage.completion_blocks?.[sysMessage.completion_blocks.length - 1]
				if (lastBlock) {
					if (!lastBlock.tool_execution) {
						lastBlock.tool_execution = {
							id: `temp-${Date.now()}`,
							tool_name: payload.tool_name,
							status: 'running'
						}
					}
					const fullAnswer = (payload.payload && typeof payload.payload.answer === 'string') ? payload.payload.answer : null
					const delta = (payload.payload && typeof payload.payload.delta === 'string') ? payload.payload.delta : null
					lastBlock.tool_execution.result_json = lastBlock.tool_execution.result_json || {}
					const rj: any = lastBlock.tool_execution.result_json
					if (fullAnswer !== null) {
						// Replace with accumulated answer (preferred)
						rj.answer = fullAnswer
						lastBlock.status = 'in_progress'
					} else if (delta) {
						// Backward-compatibility: append streaming delta
						rj.answer = (rj.answer || '') + delta
						lastBlock.status = 'in_progress'
					}
					// Forward Office.js code execution to the Excel taskpane.
					const excelAction = payload.payload?.excel_action
					if (excelAction && excelAction.type === 'runOfficeJs' && isExcel.value) {
						try {
							window.parent.postMessage({
								type: 'runOfficeJs',
								data: JSON.stringify(excelAction)
							}, window.location.origin)
						} catch (e) {
							console.warn('Failed to forward runOfficeJs to Excel taskpane:', e)
						}
						if (lastBlock.tool_execution) {
							lastBlock.tool_execution.arguments_json = lastBlock.tool_execution.arguments_json || {}
							const aj: any = lastBlock.tool_execution.arguments_json
							if (excelAction.code && !aj.code) aj.code = excelAction.code
							if (excelAction.description && !aj.description) aj.description = excelAction.description
						}
					}
				}
			}
			break

		case 'widget.created':
			// No-op for now; this is displayed in the report UI elsewhere
			break

		case 'data_model.completed':
			// No-op; step/widget UIs will reflect final data model. Avoid logging unknown.
			break

		case 'tool.finished':
			// Update tool execution status
			if (payload.tool_name && payload.status) {
				// Prefer precise targeting when identifiers are available
				const blocks = sysMessage.completion_blocks || []
				let blockWithTool = blocks.find(b => (payload.block_id && b.id === payload.block_id)) 
					|| blocks.find(b => (payload.tool_execution_id && b.tool_execution?.id === payload.tool_execution_id))
					// Fallback: choose the most recent running/in-progress block for this tool
					|| [...blocks].reverse().find(b => 
						b.tool_execution?.tool_name === payload.tool_name && 
						(b.tool_execution?.status === 'running' || b.status === 'in_progress')
					)
					// Last fallback: most recent block with matching tool name
					|| [...blocks].reverse().find(b => b.tool_execution?.tool_name === payload.tool_name)

				if (blockWithTool?.tool_execution) {
					// Replace the synthetic kickoff-/temp- id with the real DB UUID once
					// the backend reports it — the form submit endpoint needs the real id.
					const realId = payload.tool_execution_id
					const looksLikeUuid = typeof realId === 'string' && /^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$/.test(realId)
					if (looksLikeUuid && typeof blockWithTool.tool_execution.id === 'string' &&
						(blockWithTool.tool_execution.id.startsWith('kickoff-') || blockWithTool.tool_execution.id.startsWith('temp-'))) {
						blockWithTool.tool_execution.id = realId
					}
					blockWithTool.tool_execution.status = payload.status
					blockWithTool.status = payload.status === 'success' ? 'success' : payload.status === 'stopped' ? 'stopped' : 'error'
					if (payload.result_summary) {
						blockWithTool.tool_execution.result_summary = payload.result_summary
					}
					if (payload.result_json) {
						blockWithTool.tool_execution.result_json = payload.result_json
					}
					if (payload.duration_ms !== undefined) {
						blockWithTool.tool_execution.duration_ms = payload.duration_ms
					}
					if (payload.created_widget_id) {
						blockWithTool.tool_execution.created_widget_id = payload.created_widget_id
					}
					if (payload.created_step_id) {
						blockWithTool.tool_execution.created_step_id = payload.created_step_id
					}
					// Populate created_visualizations from the IDs sent by backend
					if (payload.created_visualization_ids && Array.isArray(payload.created_visualization_ids) && payload.created_visualization_ids.length > 0) {
						blockWithTool.tool_execution.created_visualizations = payload.created_visualization_ids.map((id: string) => ({ id }))
					}
					// If the dashboard was created successfully, refresh widgets and open the dashboard pane
					if (payload.tool_name === 'create_dashboard' && payload.status === 'success') {
						try { await loadVisualizations() } catch (e) { /* noop */ }
						if (!isSplitScreen.value) toggleSplitScreen()
						try {
							window.dispatchEvent(new CustomEvent('dashboard:version_snapshot', { detail: { report_id: report_id, change_summary: 'Built dashboard from chat', source: 'chat' } }))
						} catch {}
					}
					// If the artifact was created successfully, mark all slides as done and dispatch event
					if (payload.tool_name === 'create_artifact' && payload.status === 'success') {
						// Mark all slides as done
						const slides = (blockWithTool.tool_execution as any).progress_slides || []
						for (const slide of slides) {
							slide.status = 'done'
						}
						// Update hasArtifacts state and dispatch event to notify ArtifactFrame
						hasArtifacts.value = true
						try {
							window.dispatchEvent(new CustomEvent('artifact:created', {
								detail: {
									report_id: report_id,
									artifact_id: payload.result_json?.artifact_id
								}
							}))
						} catch {}
						try {
							window.dispatchEvent(new CustomEvent('dashboard:version_snapshot', { detail: { report_id: report_id, change_summary: 'Added chart from chat', source: 'chat' } }))
						} catch {}
					}
					// If artifact was edited successfully, refresh ArtifactFrame with the new version
					if (payload.tool_name === 'edit_artifact' && payload.status === 'success') {
						hasArtifacts.value = true
						try {
							window.dispatchEvent(new CustomEvent('artifact:created', {
								detail: {
									report_id: report_id,
									artifact_id: payload.result_json?.artifact_id
								}
							}))
						} catch {}
						try {
							window.dispatchEvent(new CustomEvent('dashboard:version_snapshot', { detail: { report_id: report_id, change_summary: 'Edited chart from chat', source: 'chat' } }))
						} catch {}
					}
					// If write_to_excel completed, forward data to Excel taskpane via postMessage
					if (payload.tool_name === 'write_to_excel' && payload.status === 'success' && payload.result_json?.excel_action && isExcel.value) {
						try {
							const action = payload.result_json.excel_action
							window.parent.postMessage({
								type: action.type,
								data: JSON.stringify(action.data)
							}, window.location.origin)
						} catch (e) {
							console.warn('Failed to forward write_to_excel data to Excel taskpane:', e)
						}
					}
				}
			}
			break

		case 'sense_making.pending':
			// Backend is about to run post-answer sense-making — show the
			// "forming the decision" strip + Outputs DECISION skeleton.
			decisionForming.value = true
			break

		case 'sense_making.ready':
			// The finished Decision card arrived live — attach it to the
			// streaming system message so DecisionCard renders WITHOUT a reload,
			// and clear the "forming the decision" shimmer. (Before this event
			// existed, the payload was only in the DB and the card showed only
			// after a full page reload.)
			if (sysMessage && payload && payload.sense_making) {
				sysMessage.sense_making = payload.sense_making
			}
			decisionForming.value = false
			break

		case 'context.compacted': {
			// HYBRID_ROLLING_COMPACT: the agent folded older turns into a rolling
			// summary. Record the fold boundary so a subtle divider renders in the
			// transcript, and refresh the context-usage estimate (it just dropped).
			const bid = payload?.boundary_completion_id
			if (bid && !compactedBoundaries.value.includes(bid)) {
				compactedBoundaries.value.push(bid)
			}
			try { promptBoxRef.value?.refreshContextEstimate?.() } catch (e) {}
			break
		}

		case 'steer.ack': {
			// HYBRID_QUEUE_STEER: the running agent picked up a mid-run steer.
			// Show a transient "⚡ Steered: …" chip near the thinking indicator.
			const c = (payload?.content || '').toString().trim()
			if (c) {
				const short = c.length > 80 ? c.slice(0, 80) + '…' : c
				if (!steerAcks.value.includes(short)) steerAcks.value.push(short)
			}
			break
		}

		case 'queue.started': {
			// HYBRID_QUEUE_STEER: a queued prompt was claimed + is now running.
			// Drop its chip optimistically, then reconcile from the server.
			const qid = payload?.qid
			if (qid) queuedPrompts.value = queuedPrompts.value.filter(q => q.id !== qid)
			loadQueuedPrompts()
			break
		}

		case 'decision.partial':
		case 'decision.final':
			// Update plan decision information
			// Note: decision.final events may only contain analysis_complete/final_answer without reasoning/assistant
			if (payload.reasoning || payload.assistant || payload.final_answer !== undefined || payload.analysis_complete !== undefined) {
				const lastBlock = sysMessage.completion_blocks?.[sysMessage.completion_blocks.length - 1]
				if (lastBlock) {
					if (!lastBlock.plan_decision) {
						lastBlock.plan_decision = {}
					}
					if (payload.reasoning) {
						lastBlock.plan_decision.reasoning = payload.reasoning
					}
					if (payload.assistant) {
						lastBlock.plan_decision.assistant = payload.assistant
					}
					if (payload.final_answer) {
						lastBlock.plan_decision.final_answer = payload.final_answer
					}
					if (eventType === 'decision.final') {
						lastBlock.plan_decision.analysis_complete = payload.analysis_complete ?? true
					}
				}
			}
			// Tool kickoff: the planner emits action.name on ToolUseStart (~1s before
			// tool.started fires). Paint a placeholder tool_execution so the widget
			// renders immediately; the second decision.partial after ToolUseComplete
			// brings full args, and tool.started later flips status to running.
			if (payload.action?.name) {
				const lastBlock = sysMessage.completion_blocks?.[sysMessage.completion_blocks.length - 1]
				if (lastBlock) {
					const args = payload.action.arguments || {}
					const hasArgs = args && Object.keys(args).length > 0
					if (!lastBlock.tool_execution) {
						lastBlock.tool_execution = {
							id: `kickoff-${lastBlock.id}`,
							tool_name: payload.action.name,
							status: 'running',
							arguments_json: hasArgs ? args : undefined,
						} as any
					} else if (hasArgs) {
						;(lastBlock.tool_execution as any).arguments_json = args
					}
				}
			}
			break

		case 'completion.finished':
			// completion.finished (and the backend's agent_execution_done / queue_finished)
			// is a real terminal signal. Always leave the run in a terminal status so the
			// "Thinking…" dots (gated on status==='in_progress') clear here even if the
			// payload omits an explicit status — don't wait on [DONE]/watchdog for the spinner.
			// Turn is fully done — clear the "forming the decision" strip.
			decisionForming.value = false
			runSound.playFinish()
			const completionStatus = (payload && typeof payload.status === 'string') ? payload.status : 'success'
			if (completionStatus) {
				if (sysMessage.status !== 'error' && sysMessage.status !== 'stopped') {
					sysMessage.status = completionStatus as any
				} else if (completionStatus === 'error') {
					sysMessage.status = 'error' as any
				}
				if (completionStatus === 'error') {
					const errPayload = payload?.error || {}
					const errMsg: string = (typeof errPayload === 'string' ? errPayload : null)
						|| errPayload.message
						|| (errPayload.summary && errPayload.provider_message ? `${errPayload.summary}: ${errPayload.provider_message}` : (errPayload.summary || errPayload.provider_message))
						|| sysMessage.error_message
						|| ''
					if (errMsg) sysMessage.error_message = errMsg
					if (!sysMessage.completion_blocks?.some((b: any) => b.status === 'error')) {
						sysMessage.completion_blocks = sysMessage.completion_blocks || []
						sysMessage.completion_blocks.push({ id: `error-${Date.now()}`, block_index: 999, status: 'error', content: sysMessage.error_message || '' })
					}
				}
				// NOTE: do NOT flip isStreaming here. The knowledge harness continues
				// streaming SSE events (block.upsert/tool.*) after completion.finished
				// fires. Flipping isStreaming=false early opens a race window where
				// polling/refetch paths can wipe messages.value mid-stream. [DONE] is
				// the single source of truth for end-of-stream. Thumbs-up and
				// stop→submit UI should gate on sysMessage.status, not isStreaming.
			}
			// Unblock the prompt box so the user can submit new prompts while
			// the knowledge harness continues in the background.
			isCompletionInProgress.value = false
			// HYBRID_QUEUE_STEER: a queued prompt (if any) may have just been claimed
			// server-side; refetch the chip list so a popped item disappears.
			if (queueSteerEnabled.value) loadQueuedPrompts()
			// Suggested follow-up questions (fire-and-forget, after blocks settle).
			setTimeout(() => { fetchFollowups(sysMessage) }, 0)
			// Note: loadReport and refreshContextEstimate are called after [DONE] to avoid blocking
			break

		case 'completion.error':
			// Dedicated error event; ensure UI flips to error state and capture the message
			decisionForming.value = false
			sysMessage.status = 'error'
			isCompletionInProgress.value = false
			if (payload?.error) {
				const msg = typeof payload.error === 'string' ? payload.error : (payload.error.message || '')
				if (msg) sysMessage.error_message = String(msg)
				if (!sysMessage.completion_blocks?.some((b: any) => b.status === 'error')) {
					sysMessage.completion_blocks = sysMessage.completion_blocks || []
					sysMessage.completion_blocks.push({ id: `error-${Date.now()}`, block_index: 999, status: 'error', content: sysMessage.error_message })
				}
			}
			break

		case 'llm.error':
			try {
				const err = payload || {}
				const summary = String(err.summary || `${err.provider || 'LLM provider'} call failed`)
				const providerMessage = String(err.provider_message || '')
				if (!sysMessage.error_message) {
					sysMessage.error_message = providerMessage
						? (summary && summary !== providerMessage ? `${summary}: ${providerMessage}` : providerMessage)
						: summary
				}
			} catch (e) {
				console.warn('llm.error handler failed', e)
			}
			break

		default:
			// Handle unknown events gracefully
			break
	}
}

// Live refresh for inbound webhook events: when a webhook-tagged completion is
// inserted/updated server-side (event entry created, 👀 → ✅), refresh the
// timeline. Guarded on `webhook_id` so a user's own messages never trigger it.
const _rtConfig = useRuntimeConfig()
let _webhookWs: WebSocket | null = null
let _webhookReloadTimer: any = null
function connectWebhookSocket() {
	try {
		const wsURL = (_rtConfig.public as any)?.wsURL
		if (!wsURL || !report_id) return
		let _wsTok = ''
		try {
			const _m = document.cookie.match(/(?:^|;\s*)auth_token=([^;]+)/)
			_wsTok = _m ? decodeURIComponent(_m[1]).replace(/^Bearer\s+/i, '') : ''
		} catch {}
		const _wsQ = _wsTok ? `?token=${encodeURIComponent(_wsTok)}` : ''
		_webhookWs = new WebSocket(`${wsURL}/reports/${report_id}${_wsQ}`)
		_webhookWs.onmessage = (event: MessageEvent) => {
			try {
				const data = JSON.parse(event.data)
				if ((data.event === 'insert_completion' || data.event === 'update_completion') && data.webhook_id) {
					if (_webhookReloadTimer) clearTimeout(_webhookReloadTimer)
					_webhookReloadTimer = setTimeout(() => loadCompletions({ skipEstimate: true }), 400)
				}
			} catch {}
		}
	} catch {}
}

// ── Queue & steer (HYBRID_QUEUE_STEER) ────────────────────────────────────
async function loadQueuedPrompts() {
	if (!queueSteerEnabled.value) return
	try {
		const { data } = await useMyFetch<any>(`/reports/${report_id}/queued-prompts`)
		queuedPrompts.value = ((data.value as any)?.queued_prompts) || []
	} catch { /* fail-soft: leave chips as-is */ }
}

async function removeQueuedPrompt(qid: string) {
	// Optimistic drop, then DELETE; reconcile from the response.
	queuedPrompts.value = queuedPrompts.value.filter(q => q.id !== qid)
	try {
		const { data } = await useMyFetch<any>(`/reports/${report_id}/queued-prompts/${qid}`, { method: 'DELETE' })
		if ((data.value as any)?.queued_prompts) queuedPrompts.value = (data.value as any).queued_prompts
	} catch { /* fail-soft */ }
}

// Composer emitted Queue: park the prompt (runs when the current answer ends).
async function onQueue(payload: { text: string }) {
	const content = (payload?.text || '').trim()
	if (!content) return
	try {
		const { data } = await useMyFetch<any>(`/reports/${report_id}/queued-prompts`, {
			method: 'POST', body: { content },
		})
		if ((data.value as any)?.queued_prompts) queuedPrompts.value = (data.value as any).queued_prompts
		else await loadQueuedPrompts()
	} catch { await loadQueuedPrompts() }
}

// Composer emitted Steer: try to inject into the running answer; if the server
// can't (no Redis / no in-progress run) fall back to queueing so nothing is lost.
async function onSteer(payload: { text: string }) {
	const content = (payload?.text || '').trim()
	if (!content) return
	try {
		const { data } = await useMyFetch<any>(`/reports/${report_id}/steer`, {
			method: 'POST', body: { content },
		})
		if ((data.value as any)?.accepted) return   // steer.ack will render when picked up
	} catch { /* fall through to queue */ }
	await onQueue({ text: content })
}

async function loadCompletions({ skipEstimate = false } = {}) {
	try {
		const { data } = await useMyFetch(`/reports/${report_id}/completions?limit=${pageLimit}`)
		const response = data.value as any
		const list = response?.completions || []
		messages.value = list.map((c: any) => {
			// Override status if sigkill timestamp exists - this means it was stopped
			let status = c.status as ChatStatus
			if (c.sigkill && status === 'in_progress') {
				status = 'stopped'
			}
			
			const blocks = c.completion_blocks?.map((b: any) => ({
				id: b.id,
				seq: b.seq,
				block_index: b.block_index,
				loop_index: b.loop_index,
				phase: b.phase,
				title: b.title,
				icon: b.icon,
				status: b.status,
				content: b.content,
				reasoning: b.reasoning,
				plan_decision: b.plan_decision,
				tool_execution: b.tool_execution ? {
					id: b.tool_execution.id,
					tool_name: b.tool_execution.tool_name,
					tool_action: b.tool_execution.tool_action,
					status: (status === 'stopped' && b.tool_execution.status === 'running') ? 'stopped' : b.tool_execution.status,
					result_summary: b.tool_execution.result_summary,
					result_json: b.tool_execution.result_json,
					arguments_json: b.tool_execution.arguments_json,
					duration_ms: b.tool_execution.duration_ms,
					created_widget_id: b.tool_execution.created_widget_id,
					created_step_id: b.tool_execution.created_step_id,
					created_widget: b.tool_execution.created_widget,
					created_step: b.tool_execution.created_step
				} : undefined
			})) || []

			// Auto-collapse reasoning for blocks that have content or tool execution
			for (const b of blocks) {
				if (shouldAutoCollapseReasoning(!!b.content, !!b.tool_execution) && !manuallyToggledReasoning.value.has(b.id)) {
					collapsedReasoning.value.add(b.id)
				}
			}
			
			return {
				id: c.id,
				role: c.role as ChatRole,
				status: status,
				prompt: c.prompt,
				completion: c.completion,
				// sense_making + auto_model are promoted to TOP-LEVEL API fields
				// (completion JSON itself comes back null) — carry them or the
				// DECISION card + auto-model chip can never render.
				sense_making: (c as any).sense_making || null,
				auto_model: (c as any).auto_model || null,
				shared_memory: (c as any).shared_memory || null,
				served_by: c.served_by || null,
				completion_blocks: blocks,
				created_at: c.created_at,
				sigkill: c.sigkill,
				feedback_score: c.feedback_score,
				instruction_suggestions: c.instruction_suggestions,
				knowledge_harness_build: c.knowledge_harness_build || null,
				_loaded_instructions: c.loaded_instructions || undefined,
				files: c.files || [],
				// Fork summary fields
				is_fork_summary: c.is_fork_summary,
				source_report_id: c.source_report_id,
				fork_asset_refs: c.fork_asset_refs,
				// Scheduled prompt tag
				scheduled_prompt_id: c.scheduled_prompt_id || null,
				// Webhook event entry fields
				external_platform: c.external_platform || null,
				webhook_id: c.webhook_id || null,
			}
		})
		// Update cursors
		hasMore.value = !!response?.has_more
		cursorBefore.value = response?.next_before || null
        await nextTick()
        safeScrollToBottom()
		if (!skipEstimate) {
			await promptBoxRef.value?.refreshContextEstimate?.()
		}
		await enrichForkedQueries()
		// Auto-expand the latest scheduled completion
		const lastScheduledUser = [...messages.value].reverse().find(m => m.scheduled_prompt_id && m.role === 'user')
		if (lastScheduledUser) {
			expandedScheduledIds.value.add(lastScheduledUser.id)
		}
	} catch (e) {
		console.error('Error loading completions:', e)
	} finally {
		completionsLoaded.value = true
	}
}

// Load previous page (older completions) and prepend while preserving scroll anchor
async function loadPreviousCompletions() {
    if (isLoadingMore.value || !hasMore.value) return
    const container = scrollContainer.value
    if (!container) return
    isLoadingMore.value = true
    const prevHeight = container.scrollHeight
    try {
        const qs = cursorBefore.value ? `&before=${encodeURIComponent(cursorBefore.value)}` : ''
        const { data } = await useMyFetch(`/reports/${report_id}/completions?limit=${pageLimit}${qs}`)
        const response = data.value as any
        const list: any[] = response?.completions || []
        const newItems: ChatMessage[] = list.map((c: any) => {
            let status = c.status as ChatStatus
            if (c.sigkill && status === 'in_progress') status = 'stopped'
            
            const blocks = c.completion_blocks?.map((b: any) => ({
                id: b.id,
                seq: b.seq,
                block_index: b.block_index,
                loop_index: b.loop_index,
                phase: b.phase,
                title: b.title,
                icon: b.icon,
                status: b.status,
                content: b.content,
                reasoning: b.reasoning,
                plan_decision: b.plan_decision,
                tool_execution: b.tool_execution ? {
                    id: b.tool_execution.id,
                    tool_name: b.tool_execution.tool_name,
                    tool_action: b.tool_execution.tool_action,
                    status: (status === 'stopped' && b.tool_execution.status === 'running') ? 'stopped' : b.tool_execution.status,
                    result_summary: b.tool_execution.result_summary,
                    result_json: b.tool_execution.result_json,
                    arguments_json: b.tool_execution.arguments_json,
                    duration_ms: b.tool_execution.duration_ms,
                    created_widget_id: b.tool_execution.created_widget_id,
                    created_step_id: b.tool_execution.created_step_id,
                    created_widget: b.tool_execution.created_widget,
                    created_step: b.tool_execution.created_step
                } : undefined
            })) || []

            // Auto-collapse reasoning for blocks that have content or tool execution
            for (const b of blocks) {
                if (shouldAutoCollapseReasoning(!!b.content, !!b.tool_execution) && !manuallyToggledReasoning.value.has(b.id)) {
                    collapsedReasoning.value.add(b.id)
                }
            }
            
            return {
                id: c.id,
                role: c.role as ChatRole,
                status,
                prompt: c.prompt,
                completion: c.completion,
                sense_making: (c as any).sense_making || null,
                auto_model: (c as any).auto_model || null,
                shared_memory: (c as any).shared_memory || null,
                served_by: c.served_by || null,
                completion_blocks: blocks,
                created_at: c.created_at,
                sigkill: c.sigkill,
                feedback_score: c.feedback_score,
                instruction_suggestions: c.instruction_suggestions,
                files: c.files || [],
                scheduled_prompt_id: c.scheduled_prompt_id || null,
            }
        })
        // Dedupe by id and prepend
        const existingIds = new Set(messages.value.map(m => m.id))
        const toPrepend = newItems.filter(m => !existingIds.has(m.id))
        if (toPrepend.length > 0) {
            messages.value = [...toPrepend, ...messages.value]
            await nextTick()
            // Keep viewport anchored to previous items
            const newHeight = container.scrollHeight
            container.scrollTop = newHeight - prevHeight
        }
        hasMore.value = !!response?.has_more
        cursorBefore.value = response?.next_before || null
    } catch (e) {
        // keep hasMore as-is on error
    } finally {
        isLoadingMore.value = false
    }
}

function onScroll() {
    const container = scrollContainer.value
    if (!container) return
    // Infinite scroll trigger near top
    if (!isLoadingMore.value && hasMore.value) {
        const thresholdTop = 64
        if (container.scrollTop <= thresholdTop) {
            loadPreviousCompletions()
        }
    }

    // Update bottom proximity and user intent
    const distanceFromBottom = container.scrollHeight - (container.scrollTop + container.clientHeight)
    isUserAtBottom.value = distanceFromBottom <= RETURN_TO_BOTTOM_PX

    const isScrollingUp = container.scrollTop < lastScrollTop.value
    // Suppress auto-scroll on any upward scroll, regardless of proximity
    if (isScrollingUp) {
        suppressAutoScroll.value = true
    }
    // Re-enable only when the user returns to within tight bottom threshold
    if (!isScrollingUp && distanceFromBottom <= RETURN_TO_BOTTOM_PX) {
        suppressAutoScroll.value = false
    }
    lastScrollTop.value = container.scrollTop
}

async function loadReport() {
	const { data, error } = await useMyFetch(`/api/reports/${report_id}`)
	if (error.value || !data.value) {
		reportNotFound.value = true
		reportLoaded.value = true
		return
	}
	report.value = data.value
	reportLoaded.value = true
	// Cowork toggle: publish this report's mode so the shared ChatHistoryRail keeps
	// the Chat|Cowork segment on Cowork while inside a cowork run (path is
	// /reports/:id here, not /cowork). Cleared on unmount below.
	activeReportMode.value = ((data.value as any)?.mode as string) || 'chat'
	// Continuous training: now that report.id is known, (re)load the read-only review
	// inbox. Fail-soft — hides itself on 404/err/disabled.
	if (continuousTrainingEnabled.value) loadTrainingInbox()
}

async function loadVisualizations() {
	try {
		const { data, error } = await useMyFetch(`/api/queries?report_id=${report_id}`, { method: 'GET' })
		if (error.value) throw error.value
		const queries = Array.isArray(data.value) ? data.value : []
		const list: any[] = []
		for (const q of queries) {
			for (const v of (q?.visualizations || [])) {
				if (v && v.id) list.push(v)
			}
		}
		visualizations.value = list
	} catch (e) {
		visualizations.value = []
	}
}

// Fast dashboard refresh triggered by editor save
async function refreshDashboardFast() {
    try {
        const dash = dashboardRef.value
        if (dash && typeof dash.refreshLayout === 'function') {
            await dash.refreshLayout()
        }
    } catch (e) {
        // noop
    }
}

// Ensure dashboard pane opens only when currently closed
const handleOfficeJsResult = async (event: MessageEvent) => {
    // Only accept messages from the hosting taskpane (same-origin parent).
    // The Excel taskpane is served from the same Dash instance as the report,
    // so cross-origin or same-tab-script posts must be rejected.
    if (event.source !== window.parent) return
    if (event.origin !== window.location.origin) return
    const data = event.data
    if (!data || data.type !== 'officeJsResult') return
    let parsed: any = data.data
    try { if (typeof parsed === 'string') parsed = JSON.parse(parsed) } catch { return }
    if (!parsed || !parsed.id) return
    const { id, completion_id: echoedCompletionId, ...body } = parsed
    // Prefer the echoed completion_id (embedded in the runOfficeJs action by
    // the backend). Falling back to the ref covers older tool calls that
    // dispatched before the echo was added. If both are missing we silently
    // drop — which was the silent-drop bug; warn loudly so it's debuggable.
    const completionId = echoedCompletionId || currentOfficeJsCompletionId.value
    if (!completionId) {
        console.warn('[dash-officejs] dropping result — no completion_id (echoed or ref). tool_call_id=', id)
        return
    }
    try {
        await useMyFetch(`/api/completions/${completionId}/tool-results/${id}`, {
            method: 'POST',
            body,
        })
    } catch (e) {
        console.warn('[dash-officejs] POST officeJsResult failed', { tool_call_id: id, completion_id: completionId, error: e })
    }
}

const markdownAutoDir = ref<{ stop: () => void } | null>(null)

onMounted(() => {
    window.addEventListener('dashboard:ensure_open', () => {
        if (!isSplitScreen.value) toggleSplitScreen()
    })
    window.addEventListener('artifact:open', ((ev: CustomEvent) => {
        handleOpenArtifact({ artifactId: ev.detail?.artifact_id })
    }) as EventListener)
    window.addEventListener('message', handleOfficeJsResult)
    markdownAutoDir.value = useMarkdownAutoDir()
    loadOneClickFlag().then(loadWorkbook)
    loadCoworkFlag()
})

// When a tool finishes saving a new step, broadcast the default step change if we have enough info
// Track last dispatched step to avoid duplicate events during streaming
const lastDispatchedStepId = ref<string | null>(null)

watch(
    // Only watch the created step ID, not deep message content
    () => {
        const last = [...messages.value].reverse().find(m => m.role === 'system')
        const lastBlock = last?.completion_blocks?.slice(-1)[0]
        return lastBlock?.tool_execution?.created_step?.id || null
    },
    (stepId) => {
        if (!stepId || stepId === lastDispatchedStepId.value) return
        lastDispatchedStepId.value = stepId
        
        try {
            const last = [...messages.value].reverse().find(m => m.role === 'system')
            const te = last?.completion_blocks?.slice(-1)[0]?.tool_execution as any
            if (te?.created_step?.query_id) {
                window.dispatchEvent(new CustomEvent('query:default_step_changed', {
                    detail: { query_id: te.created_step.query_id, step: te.created_step }
                }))
            }
        } catch {}
    }
)

async function loadActiveLayoutHasBlocks(): Promise<boolean> {
    try {
        const { data } = await useMyFetch(`/api/reports/${report_id}/layouts`)
        const layouts = Array.isArray(data.value) ? (data.value as any[]) : []
        const active = layouts.find((l: any) => l.is_active)
        const result = !!(active && Array.isArray(active.blocks) && active.blocks.length > 0)
        hasLegacyLayout.value = result
        return result
    } catch (e) {
        hasLegacyLayout.value = false
        return false
    }
}

// ── One-click artifacts (HYBRID_ONECLICK_ARTIFACTS) ─────────────────────────
// When the flag is ON, the empty Dashboard / Slides views offer a one-click
// builder that creates a REAL artifact (page dashboard or slides deck) from the
// report's existing charts, instead of a dead empty state / placeholder.
const oneClickEnabled = ref(false)

// HYBRID_STREAM_RESUME: when ON, a dropped SSE stream (page refresh / network
// blip / backgrounded tab) reconnects with Last-Event-ID and replays the missed
// frames instead of the blunt watchdog reload. Read FE-side in loadOneClickFlag,
// fail-soft false → byte-identical old watchdog+reload behavior.
const streamResumeEnabled = ref(false)

// ── Queue & steer prompts (HYBRID_QUEUE_STEER) ────────────────────────────
// When ON: typing while a run is active no longer dead-ends — the composer
// offers Queue (park it, runs at run end, chip under the thinking indicator) and
// Steer (inject into the running answer). OFF → composer unchanged.
const queueSteerEnabled = ref(false)
const queuedPrompts = ref<Array<{ id: string; content: string; created_at?: string }>>([])
const steerAcks = ref<string[]>([])   // transient "⚡ Steered: …" chips for the live message

// ── Dashboard Spec native grid (HYBRID_DASHBOARD_SPEC, P1) ─────────────────
// When ON and the latest page artifact carries content.spec (a declarative
// widget list), render a native progressive-reveal grid instead of the
// React-blob iframe. Flag OFF / no spec = ArtifactFrame renders unchanged.
const dashboardSpecEnabled = ref(false)
const pageArtifactSpec = ref<any>(null)
const pageArtifactIdForSpec = ref<string | null>(null)

// Explore dashboard (HYBRID_EXPLORE_UI): the latest page artifact carries a
// declarative metrics_view spec → render the native Explore workbench (KPI rail
// + dimension leaderboards + compare + Explain). Independent of DASHBOARD_SPEC.
const exploreUiEnabled = ref(false)
const pageMetricsView = ref<any>(null)
const pageMetricsViewDsId = ref<string | null>(null)
// OPT-IN: classic React dashboard is the DEFAULT. Explore renders only when the
// user flips this on (via the Dashboard ⇄ Explore toggle) or builds an Explore
// dashboard from the CTA. Default FALSE = beloved classic ArtifactFrame shows.
const exploreView = ref(false)

// Resolve the latest page-mode artifact's content.spec (if any). The list
// endpoint (`reportArtifacts`) is a lightweight schema with no `content`
// field, so a full-artifact fetch is required to read the spec. Fetch is
// skipped entirely when the flag is off (byte-identical fallback path).
async function loadPageArtifactSpec() {
	if (!dashboardSpecEnabled.value && !exploreUiEnabled.value) {
		pageArtifactSpec.value = null
		pageArtifactIdForSpec.value = null
		pageMetricsView.value = null
		pageMetricsViewDsId.value = null
		return
	}
	// SPLIT: the classic page/dashboard artifact is the latest artifact that is
	// NEITHER a slides deck NOR an Explore artifact — so an Explore artifact
	// (mode="explore") can never shadow or empty the classic dashboard.
	const latestPage = (reportArtifacts.value || []).find(
		(a: any) => a?.mode !== 'slides' && a?.mode !== 'explore'
	)
	// The Explore metrics_view comes ONLY from the latest mode="explore" artifact.
	const latestExplore = (reportArtifacts.value || []).find((a: any) => a?.mode === 'explore')

	// ── DASHBOARD_SPEC grid (classic page artifact) ────────────────────────────
	if (dashboardSpecEnabled.value && latestPage?.id) {
		try {
			const { data } = await useMyFetch(`/api/artifacts/${latestPage.id}`)
			const content = (data.value as any)?.content || {}
			const spec = content?.spec
			// Only use the native spec grid for a GENUINE multi-widget dashboard.
			// A single-widget spec is the degenerate "one master table" case — the
			// rich KPI dashboard lives in the React blob (content.code), so fall back
			// to ArtifactFrame by leaving pageArtifactSpec null.
			if (spec && Array.isArray(spec.widgets) && spec.widgets.length >= 2) {
				pageArtifactSpec.value = spec
				pageArtifactIdForSpec.value = latestPage.id
			} else {
				pageArtifactSpec.value = null
				pageArtifactIdForSpec.value = null
			}
		} catch (e) {
			pageArtifactSpec.value = null
			pageArtifactIdForSpec.value = null
		}
	} else {
		pageArtifactSpec.value = null
		pageArtifactIdForSpec.value = null
	}

	// ── EXPLORE_UI metrics_view (Explore artifact only) ────────────────────────
	if (exploreUiEnabled.value && latestExplore?.id) {
		try {
			const { data } = await useMyFetch(`/api/artifacts/${latestExplore.id}`)
			const content = (data.value as any)?.content || {}
			const mv = content?.metrics_view
			if (mv && Array.isArray(mv.measures) && mv.measures.length > 0) {
				pageMetricsView.value = mv
				pageMetricsViewDsId.value = mv.data_source_id
					|| (report.value?.data_sources?.[0]?.id)
					|| null
			} else {
				pageMetricsView.value = null
				pageMetricsViewDsId.value = null
			}
		} catch (e) {
			pageMetricsView.value = null
			pageMetricsViewDsId.value = null
		}
	} else {
		pageMetricsView.value = null
		pageMetricsViewDsId.value = null
	}
}
const smartSlidesEnabled = ref(false)
const smartSlidesOpen = ref(false)
const deckProEnabled = ref(false)
const deepAnalysisEnabled = ref(false)     // HYBRID_DEEP_ANALYSIS (P3)
// ── Quiet rail v2 (HYBRID_QUIET_RAIL) ──────────────────────────────────────
// Flat, card-less right rail. Default false → OFF renders the existing rail
// byte-identical. Read FE-side in loadOneClickFlag() like every other batch flag.
const quietRailEnabled = ref(false)
const instrDrawerOpen = ref(false)
const instrDrawerItem = ref<any>(null)
// Deduped skills across all workers → Context "Skills used" chips.
const quietRailSkills = computed<string[]>(() => {
	const out: string[] = []
	const seen = new Set<string>()
	for (const a of (teamAgents.value || [])) {
		for (const sk of (a.skills || [])) {
			const k = String(sk).trim()
			if (!k || seen.has(k.toLowerCase())) continue
			seen.add(k.toLowerCase()); out.push(k)
		}
	}
	return out
})
// Total files in the working folder: inputs + doc outputs + generated artifacts.
const quietRailFileCount = computed<number>(() =>
	(sourceFiles.value?.length || 0) + (docOutputGroups.value?.length || 0) + (reportArtifacts.value?.length || 0)
)
// Project folder this report is bound to (ReportSchema.project_id mirrors
// config.project_id). Shown as the first Working-folder row so a folder-launched
// chat surfaces its real context. Fail-soft null.
const reportProject = ref<any>(null)
watch(() => (report.value as any)?.project_id, async (pid: any) => {
	if (!pid) { reportProject.value = null; return }
	try {
		const r: any = await useMyFetch(`/projects/${pid}`, { method: 'GET' })
		reportProject.value = r?.data?.value || null
	} catch { reportProject.value = null }
}, { immediate: true })
// An instruction is "pending" when it's in the report's pending-training set
// (matched by id) OR its own status isn't published yet.
function quietInstPending(inst: any): boolean {
	const id = inst?.id
	if (id && (summaryInstructions.value || []).some((s: any) => s.instructionId === id)) return true
	const st = String(inst?.status || '').toLowerCase()
	return st !== '' && st !== 'published'
}
function quietInstTitle(inst: any): string {
	return inst?.title || String(inst?.text || '').split(/[.\n]/)[0].slice(0, 60) || 'Instruction'
}
function openInstrDrawer(inst: any) {
	instrDrawerItem.value = {
		id: inst?.id,
		title: quietInstTitle(inst),
		text: inst?.text || inst?.content || inst?.instruction || '',
		status: inst?.status,
		category: inst?.category,
		updated_at: inst?.updated_at,
	}
	instrDrawerOpen.value = true
}
function onInstrDrawerChanged() {
	loadReportInstructions().catch(() => {})
	loadReportSummary().catch(() => {})
}
// Open the data/agent panel from a quiet-rail source row (mirrors @openInstructions).
function openSourcePanel() {
	if (isMobile.value) { mobileView.value = 'agent' }
	else { if (!isSplitScreen.value) toggleSplitScreen(); setPanelView('agent', true) }
}
// ── Claude-style chat + right-panel rollup (HYBRID_CLAUDE_CHAT) ──
// Default false → OFF renders byte-identical to today. Read FE-side in
// loadOneClickFlag() the same way as every other batch flag.
const claudeChatEnabled = ref(false)       // HYBRID_CLAUDE_CHAT
// Chat Stream v2 (HYBRID_CHAT_STREAM_V2): named skill/tool timeline replaces the
// generic "Creating Data / Generated Code" fallback boxes + the collapsed Thought
// process. Default false → OFF renders byte-identical to today.
const chatStreamV2Enabled = ref(false)     // HYBRID_CHAT_STREAM_V2
// Inline step outputs (HYBRID_STEP_INLINE_OUTPUT): render each agent step's OWN
// output (dataset table / chart / artifact / error) inline directly under that
// step — Claude-Code style — instead of a step timeline up top + the output
// dumped as a separate block after the answer. Default false → OFF renders
// byte-identical to today. Read FE-side in loadOneClickFlag(), fail-soft false.
const stepInlineOutputEnabled = ref(false)  // HYBRID_STEP_INLINE_OUTPUT
// ── Claude-flow interleaved chat (HYBRID_CHAT_CLAUDE_FLOW): no separate tool-steps
// timeline on top — each tool block renders as a quiet grey summary line with its
// output folded into a COLLAPSED click-to-expand detail, in block order, prose as
// the hero. Default false → OFF renders byte-identical to today.
const claudeFlowEnabled = ref(false)  // HYBRID_CHAT_CLAUDE_FLOW
const smartOutputEnabled = ref(false)  // HYBRID_CHAT_SMART_OUTPUT
const chatWidthTieredEnabled = ref(false)  // HYBRID_CHAT_WIDTH_TIERED
const chatSplitBlocksEnabled = ref(false)  // HYBRID_CHAT_SPLIT_BLOCKS
const cleanHomeOn = ref(false)  // HYBRID_CLEAN_HOME — reword empty-state hero
const inputScopeEnabled = ref(false)  // HYBRID_INPUT_SCOPE — scope INPUT FILES to current agent
// claudeFlow live "working" word — cycles a curated pool as a fallback when no
// real activity label is available. The real (dynamic) label comes from
// runningStageText(m) / activityNowLabel; this pool only fills the gaps.
const CCF_WORDS = ['Sleuthing', 'Sifting', 'Framing', 'Reckoning', 'Synthesizing', 'Pressure-testing', 'Reasoning', 'Digging in', 'Cross-checking']
const ccfWord = ref(CCF_WORDS[0])
let _ccfTimer: ReturnType<typeof setInterval> | null = null
onMounted(() => {
	_ccfTimer = setInterval(() => {
		ccfWord.value = CCF_WORDS[(CCF_WORDS.indexOf(ccfWord.value) + 1) % CCF_WORDS.length]
	}, 1100)
})
onBeforeUnmount(() => { if (_ccfTimer) { clearInterval(_ccfTimer); _ccfTimer = null } })
// ── Canvas bundle: rewind/version-history + refine palette (HYBRID_ARTIFACT_REWIND) ──
// Both gated on the SAME flag (one "canvas" bundle). OFF = byte-identical.
const artifactRewindEnabled = ref(false)   // HYBRID_ARTIFACT_REWIND (history)
const canvasRefineEnabled = ref(false)     // HYBRID_ARTIFACT_REWIND (refine palette)
// ── Dispatch / scheduled page nav (HYBRID_DISPATCH_PAGE) ──
const dispatchPageEnabled = ref(false)
// ── Continuous in-chat training (HYBRID_CONTINUOUS_TRAINING) ──
// OFF → every affordance below is hidden (byte-identical to today). Fail-soft: any
// fetch error hides the affordance, never breaks the page.
const continuousTrainingEnabled = ref(false)
// Mirrors PromptBoxV2's "Learn from this chat" pill (update:learnFromChat).
const learnFromChat = ref(true)
// "Save as rule" per-answer chip state, keyed by message id.
const savingRuleState = reactive<Record<string, boolean>>({})
const savedRuleState = reactive<Record<string, boolean>>({})
// Review inbox drawer (GET /reports/{id}/training-inbox).
const showTrainingInbox = ref(false)
const trainingInboxEnabled = ref(false)      // endpoint reports {enabled}
const trainingInboxSections = ref<any[]>([])
const trainingInboxCounts = ref<Record<string, number>>({})
const trainingInboxTotal = computed(() =>
    Object.values(trainingInboxCounts.value || {}).reduce((a, b) => a + (Number(b) || 0), 0)
)
// The report is bound to exactly one agent binding; teach is studio-scoped.
const reportStudioId = computed<string | null>(() => (report.value as any)?.studio_id || null)
// ── Canvas: artifact version history / rewind state (HYBRID_ARTIFACT_REWIND) ──
const showArtifactHistory = ref(false)
const artifactHistoryLoading = ref(false)
const artifactHistoryError = ref(false)
const artifactVersions = ref<any[]>([])
// Latest page artifact id (NOT slides / explore) — the canvas we rewind.
function currentPageArtifactId(): string | null {
	try {
		const a = (reportArtifacts.value || []).find((x: any) => x?.mode !== 'slides' && x?.mode !== 'explore')
		return a?.id || null
	} catch { return null }
}
function artifactVersionTime(v: any): string {
	try {
		const t = v?.created_at || v?.updated_at || v?.timestamp
		if (!t) return ''
		const d = new Date(t)
		const diff = Date.now() - d.getTime()
		const m = Math.round(diff / 60000)
		if (m < 1) return 'just now'
		if (m < 60) return m + 'm ago'
		const h = Math.round(m / 60)
		if (h < 24) return h + 'h ago'
		return Math.round(h / 24) + 'd ago'
	} catch { return '' }
}
async function toggleArtifactHistory() {
	if (showArtifactHistory.value) { showArtifactHistory.value = false; return }
	showArtifactHistory.value = true
	artifactHistoryError.value = false
	artifactVersions.value = []
	const aid = currentPageArtifactId()
	if (!aid) { artifactHistoryError.value = true; return }
	artifactHistoryLoading.value = true
	try {
		const { data } = await useMyFetch<any>(`/reports/${report_id}/artifacts/${aid}/versions`)
		const raw = (data.value as any)
		const list = Array.isArray(raw) ? raw : (raw?.versions || raw?.items || [])
		artifactVersions.value = Array.isArray(list) ? list : []
	} catch {
		artifactHistoryError.value = true
	} finally {
		artifactHistoryLoading.value = false
	}
}
async function restoreArtifactVersion(v: any) {
	const aid = currentPageArtifactId()
	const vid = v?.version_id || v?.id || v?.version
	if (!aid || vid == null) { artifactHistoryError.value = true; return }
	try {
		await useMyFetch(`/reports/${report_id}/artifacts/${aid}/restore`, { method: 'POST', body: { version_id: vid } })
		showArtifactHistory.value = false
		if (typeof checkHasArtifacts === 'function') await checkHasArtifacts()
	} catch {
		artifactHistoryError.value = true
	}
}
// ── Analytics Workforce trust triad (HYBRID_WORKFORCE_TRUST) ───────────────
// Strip a leading ⟦…⟧ directive prefix from a persisted/reloaded user prompt
// (harmless no-op now that no directive is injected).
function displayPrompt(s: any): string { try { return String(s || '').replace(/^⟦[^⟧]*⟧\s*/, '') } catch { return String(s || '') } }
const smartDashboardEnabled = ref(false)   // HYBRID_SMART_DASHBOARD
const smartSheetOpen = ref(false)
const slideGenLoading = ref(false)
const slideGenError = ref<string | null>(null)
const dashGenLoading = ref(false)
const dashGenError = ref<string | null>(null)

// ── Build Explore dashboard (HYBRID_METRICS_VIEW / HYBRID_EXPLORE_UI) ─────────
// Deterministic, NO LLM: POST /reports/{id}/explore/generate builds a
// metrics_view spec from the report's data source schema + attaches it to a page
// artifact → ExploreDashboard renders. Reliable entry point (no planner dep).
const exploreGenLoading = ref(false)
const exploreGenError = ref<string | null>(null)

async function buildExploreDashboard() {
	if (exploreGenLoading.value || !report.value?.id) return
	exploreGenLoading.value = true
	exploreGenError.value = null
	try {
		// BARE path — useMyFetch prepends /api.
		await useMyFetch(`/reports/${report.value.id}/explore/generate`, { method: 'POST' })
		// Refetch artifacts, re-resolve the metrics_view spec, then show the panel.
		await checkHasArtifacts()
		await loadPageArtifactSpec()
		// User explicitly asked to build Explore → opt them into the Explore view.
		exploreView.value = true
		setPanelView('artifact', true)
	} catch (e: any) {
		exploreGenError.value = e?.data?.detail || e?.message || 'Could not build the Explore dashboard.'
	} finally {
		exploreGenLoading.value = false
	}
}

// ── Smart Excel Build (HYBRID_SMART_WORKBOOK) ─────────────────────────────
// When the flag is ON, the Excel tile opens a smart builder instead of the
// raw workbook dump. Flag OFF = existing setPanelView('excel') behavior.
const smartWorkbookEnabled = ref(false)
const smartWorkbookOpen = ref(false)

// ── Localized follow-ups (HYBRID_LOCALIZED_FOLLOWUPS, #521) ────────────────
// When ON, the follow-up suggestion chips get dir="auto" so RTL/mixed-script
// server-generated text renders correctly, and the static labels go through
// i18n. Flag OFF = byte-identical English literals + no dir attribute.
const localizedFollowupsEnabled = ref(false)

// ── Workforce "Lead Agent" default card (HYBRID_LEAD_DEFAULT) ─────────────
// When ON, the Workforce panel shows a Lead Agent card instead of the bare
// "No workers yet" text, and once teamAgents populate, a lead label sits
// above the roster. Flag OFF = byte-identical to today.
const leadDefaultEnabled = ref(false)

function onExcelCta() {
	if (smartWorkbookEnabled.value) {
		smartWorkbookOpen.value = true
	} else {
		setPanelView('excel', true)
	}
}

async function loadOneClickFlag() {
	try {
		const { data } = await useMyFetch<any[]>('/organization/hybrid-flags')
		const rows = (data.value as any[]) || []
		const row = rows.find(r => r?.env_name === 'HYBRID_ONECLICK_ARTIFACTS')
		oneClickEnabled.value = !!row?.effective
		const swRow = rows.find(r => r?.env_name === 'HYBRID_SMART_WORKBOOK')
		smartWorkbookEnabled.value = !!swRow?.effective
		const aaRow = rows.find(r => r?.env_name === 'HYBRID_AUTO_ARTIFACT')
		autoArtifactEnabled.value = !!aaRow?.effective
		const slidesRow = rows.find(r => r?.env_name === 'HYBRID_SMART_SLIDES')
		smartSlidesEnabled.value = !!slidesRow?.effective
		const sd = rows.find(r => r?.env_name === 'HYBRID_SMART_DASHBOARD')
		smartDashboardEnabled.value = !!sd?.effective
		const lf = rows.find(r => r?.env_name === 'HYBRID_LOCALIZED_FOLLOWUPS')
		localizedFollowupsEnabled.value = !!lf?.effective
		const oc = rows.find(r => r?.env_name === 'HYBRID_OUTPUT_CUSTOMIZE')
		outputCustomizeEnabled.value = !!oc?.effective
		const dsRow = rows.find(r => r?.env_name === 'HYBRID_DASHBOARD_SPEC')
		dashboardSpecEnabled.value = !!dsRow?.effective
		const exRow = rows.find(r => r?.env_name === 'HYBRID_EXPLORE_UI')
		exploreUiEnabled.value = !!exRow?.effective
		const dpRow = rows.find(r => r?.env_name === 'HYBRID_DECK_PRO')
		deckProEnabled.value = !!dpRow?.effective
		const daRow = rows.find(r => r?.env_name === 'HYBRID_DEEP_ANALYSIS'); deepAnalysisEnabled.value = !!daRow?.effective
		const qrRow = rows.find(r => r?.env_name === 'HYBRID_QUIET_RAIL'); quietRailEnabled.value = !!qrRow?.effective
		const arRow = rows.find(r => r?.env_name === 'HYBRID_ARTIFACT_REWIND'); artifactRewindEnabled.value = !!arRow?.effective; canvasRefineEnabled.value = !!arRow?.effective
		const dpgRow = rows.find(r => r?.env_name === 'HYBRID_DISPATCH_PAGE'); dispatchPageEnabled.value = !!dpgRow?.effective
		const ccRow = rows.find(r => r?.env_name === 'HYBRID_CLAUDE_CHAT'); claudeChatEnabled.value = !!ccRow?.effective
		const cs2Row = rows.find(r => r?.env_name === 'HYBRID_CHAT_STREAM_V2'); chatStreamV2Enabled.value = !!cs2Row?.effective
		const sioRow = rows.find(r => r?.env_name === 'HYBRID_STEP_INLINE_OUTPUT' || r?.key === 'STEP_INLINE_OUTPUT'); stepInlineOutputEnabled.value = !!sioRow?.effective
		const cfRow = rows.find(r => r?.env_name === 'HYBRID_CHAT_CLAUDE_FLOW'); claudeFlowEnabled.value = !!cfRow?.effective
		const soRow = rows.find(r => r?.env_name === 'HYBRID_CHAT_SMART_OUTPUT'); smartOutputEnabled.value = !!soRow?.effective
		const cwtRow = rows.find(r => r?.env_name === 'HYBRID_CHAT_WIDTH_TIERED'); chatWidthTieredEnabled.value = !!cwtRow?.effective
		cleanHomeOn.value = !!rows.find(r => r?.env_name === 'HYBRID_CLEAN_HOME')?.effective
		inputScopeEnabled.value = !!rows.find(r => r?.env_name === 'HYBRID_INPUT_SCOPE')?.effective
		const csbRow = rows.find(r => r?.env_name === 'HYBRID_CHAT_SPLIT_BLOCKS'); chatSplitBlocksEnabled.value = !!csbRow?.effective
		const ctRow = rows.find(r => r?.env_name === 'HYBRID_CONTINUOUS_TRAINING'); continuousTrainingEnabled.value = !!ctRow?.effective
		if (continuousTrainingEnabled.value) { loadTrainingInbox() }
			const ldRow = rows.find(r => r?.env_name === 'HYBRID_LEAD_DEFAULT'); leadDefaultEnabled.value = !!ldRow?.effective
			const srRow = rows.find(r => r?.env_name === 'HYBRID_STREAM_RESUME'); streamResumeEnabled.value = !!srRow?.effective
			const qsRow = rows.find(r => r?.env_name === 'HYBRID_QUEUE_STEER'); queueSteerEnabled.value = !!qsRow?.effective
			if (queueSteerEnabled.value) { loadQueuedPrompts() }
		// Flag may resolve after checkHasArtifacts() already ran once — re-resolve
		// the spec now that we know whether the flag is on.
		await loadPageArtifactSpec()
	} catch {
		oneClickEnabled.value = false  // fail-soft: fall back to placeholders
		streamResumeEnabled.value = false
		smartWorkbookEnabled.value = false
		smartSlidesEnabled.value = false
		smartDashboardEnabled.value = false
		localizedFollowupsEnabled.value = false
		outputCustomizeEnabled.value = false
		deepAnalysisEnabled.value = false
		quietRailEnabled.value = false
		artifactRewindEnabled.value = false
		canvasRefineEnabled.value = false
		dispatchPageEnabled.value = false
		leadDefaultEnabled.value = false
		stepInlineOutputEnabled.value = false
		claudeFlowEnabled.value = false
		smartOutputEnabled.value = false
		chatWidthTieredEnabled.value = false
		chatSplitBlocksEnabled.value = false
		inputScopeEnabled.value = false
	}
}

// ---- Output Customize dialogs (NotebookLM-style) ----
const outputCustomizeEnabled = ref(false)
const outputModalOpen = ref(false)
const outputModalVariant = ref<'dashboard' | 'report' | 'slides' | 'excel'>('dashboard')
const outputModalPrefill = computed(() => (lastUserQuestion.value || (report.value as any)?.title || ''))

// Tap a tile: open the customize modal when the flag is on, else run the legacy
// handler passed in (chat prompt / panel open / instant generate).
function openOutputModal(variant: 'dashboard' | 'report' | 'slides' | 'excel', legacy?: () => void) {
	if (!outputCustomizeEnabled.value) { legacy?.(); return }
	outputModalVariant.value = variant
	outputModalOpen.value = true
}

async function onOutputGenerate(opts: any) {
	outputModalOpen.value = false
	const v = opts?.variant
	// Slides → deterministic deck-pro engine (auto-fit, safe grid, native charts,
	// QA) when enabled, driven by THIS modal's Format/Length/Depth/Focus/Language.
	if (v === 'slides' && deckProEnabled.value) {
		onDeckProBrief({
			focus: opts.describe,
			length: opts.length === 'compact' ? 'compact' : (opts.length === 'full' ? 'full' : 'standard'),
			format: String(opts.format || '').includes('detailed') ? 'detailed' : 'executive',
			depth: opts.depth === 'analyst' ? 'analyst' : (opts.depth === 'exec' ? 'executive' : ''),
			language: opts.language,
		})
		return
	}
	if (v === 'dashboard' || v === 'slides') {
		// Route the build through the CHAT agent (streams progress + names the
		// artifact meaningfully) instead of the silent offline generate endpoint.
		const fallback = lastUserQuestion.value || (report.value as any)?.title || 'this data'
		const mods = [
			opts.format && opts.format !== 'auto' && `(${opts.format})`,
			opts.length && opts.length,
			opts.depth && `${opts.depth} depth`,
		].filter(Boolean).join(', ')
		const lead = v === 'dashboard' ? 'Build an interactive dashboard' : 'Create a slide deck'
		let prompt = mods ? `${lead}, ${mods}` : lead
		prompt += opts.describe ? ` — focus: ${opts.describe}` : ` for ${fallback}`
		if (opts.language && opts.language !== 'English') prompt += `. Respond in ${opts.language}.`
		handleExampleClick(prompt.replace(/\s+/g, ' ').trim())
	} else if (v === 'excel') {
		setPanelView('excel', true)
	} else if (v === 'report') {
		// Report has no artifact endpoint — drive it through chat with the options.
		const bits = [opts.format && `as a ${opts.format}`, opts.length && `(${opts.length})`,
			opts.language && opts.language !== 'English' && `in ${opts.language}`].filter(Boolean).join(' ')
		const focus = opts.describe || (lastUserQuestion.value || (report.value as any)?.title || 'this data')
		handleExampleClick(`Write a narrative report ${bits} with key findings for: ${focus}`.replace(/\s+/g, ' ').trim())
	}
}

// When flag ON → open the smart builder sheet; when OFF → legacy one-click panel
function onSlidesCta() {
	// Deck Pro ON → ask the agent to build with the deterministic deck-pro
	// file-lane skill (auto-fit, safe grid, native charts) — professional deck
	// with a real download, instead of the improvised slides artifact.
	if (deckProEnabled.value) {
		const focus = lastUserQuestion.value || report.value?.title || 'this data'
		handleExampleClick(
			`Use the deck-pro skill to build a professional slide deck for: ${focus}. ` +
			`First pull the real figures with create_data, then call run_skill_file ` +
			`(skill="deck-pro", path="scripts/build_deck.py", produces="files") passing ` +
			`params with exact KPIs and charts. Return the downloadable .pptx.`
		)
		return
	}
	if (smartSlidesEnabled.value) {
		smartSlidesOpen.value = true
	} else {
		setPanelView('slides', true)
	}
}

// Deck Pro modal → compose a natural-language deck-pro instruction from the
// user's chosen settings and kick off the build via chat (same pattern +
// phrasing as onSlidesCta's deck-pro branch), then close the modal.
function onDeckProBrief(brief) {
	const subject = (brief?.focus || brief?.prompt || '').trim() ||
		lastUserQuestion.value || report.value?.title || 'this data'
	const lengthPhrase = brief?.length === 'compact' ? 'a tight 3-slide'
		: brief?.length === 'standard' ? 'a 4–5 slide'
		: brief?.length === 'full' ? 'a full 6–8 slide'
		: 'a'
	const formatWord = brief?.format === 'detailed' ? 'detailed' : 'executive'
	const depthPhrase = brief?.depth === 'analyst' ? ' Include full breakdowns and drill-downs.'
		: brief?.depth === 'executive' ? ' Keep it to headline KPIs plus one chart.'
		: ''
	const lang = (brief?.language || '').trim()
	const languagePhrase = (lang && lang.toLowerCase() !== 'english' && lang.toLowerCase() !== 'en')
		? ` Write it in ${lang}.` : ''
	handleExampleClick(
		`Use the deck-pro skill to build ${lengthPhrase} ${formatWord} professional slide deck for: ${subject}.` +
		` First pull the real figures with create_data, then call run_skill_file ` +
		`(skill="deck-pro", path="scripts/build_deck.py", produces="files") passing params with exact KPIs and native charts.` +
		depthPhrase + languagePhrase + ` Return the downloadable .pptx.`
	)
	smartSlidesOpen.value = false
}

// Smart Dashboard ON → open the build sheet (auto-context + steer + clarify).
// OFF → the existing one-click builder runs unchanged.
function onDashboardCta() {
	if (smartDashboardEnabled.value) { smartSheetOpen.value = true; return }
	generateDashboard()
}
async function onSmartBuilt() {
	smartSheetOpen.value = false
	try { await checkHasArtifacts() } catch {}
}

// Kick an async artifact build then poll its status (Phase 0b). The POST returns
// immediately ({status:'started'}) so the reverse proxy never times out on the
// long LLM build; we poll `.../generate-status` until done|error. Throws on
// failure/timeout with a clean message; returns the terminal status dict on done.
async function pollArtifactJob(mode: 'page' | 'slides', opts?: any): Promise<any> {
	const { data, error } = await useMyFetch(`/reports/${report_id}/${mode}/generate`, { method: 'POST', ...(opts ? { body: opts } : {}) })
	if (error.value) {
		throw new Error((error.value as any)?.data?.detail || 'Could not start generation.')
	}
	const started: any = data.value || {}
	// Back-compat: if a build ever returns an artifact synchronously, take it.
	if (started?.artifact_id) return started
	const deadline = Date.now() + 180000
	while (Date.now() < deadline) {
		await new Promise((r) => setTimeout(r, 1500))
		const { data: sd } = await useMyFetch(`/reports/${report_id}/${mode}/generate-status`)
		const s: any = sd.value || {}
		if (s.status === 'done') return s
		if (s.status === 'error') throw new Error(s.error || 'Generation failed.')
		// 'running' | 'idle' → keep polling
	}
	throw new Error('Generation is taking longer than expected. Please try again.')
}

async function generateSlideDeck(opts?: any) {
	if (slideGenLoading.value) return
	slideGenLoading.value = true
	slideGenError.value = null
	try {
		const res: any = await pollArtifactJob('slides', opts)
		if (res?.error && !res?.artifact_id) {
			throw new Error(res.error)
		}
		// Refetch artifacts → hasSlidesArtifact flips true → ArtifactFrame renders.
		await checkHasArtifacts()
	} catch (e: any) {
		const msg = e?.message || ''
		// Offline builder needs existing success-status charts; if this report has
		// none, build them via chat (full agent) instead of dead-ending.
		if (/no charts yet|No valid visualizations/i.test(msg)) {
			const focus = opts?.describe || lastUserQuestion.value || (report.value as any)?.title || 'this data'
			handleExampleClick(`Create a slide deck summarizing: ${focus}`)
			slideGenError.value = null
			return
		}
		slideGenError.value = msg || 'Slide generation failed. Please try again.'
	} finally {
		slideGenLoading.value = false
	}
}

async function generateDashboard(opts?: any) {
	if (dashGenLoading.value) return
	dashGenLoading.value = true
	dashGenError.value = null
	try {
		const res: any = await pollArtifactJob('page', opts)
		if (res?.error && !res?.artifact_id) {
			throw new Error(res.error)
		}
		// Refetch artifacts → hasPageArtifact flips true → ArtifactFrame renders.
		await checkHasArtifacts()
	} catch (e: any) {
		const msg = e?.message || ''
		// Offline builder needs existing success-status charts; if this report has
		// none (e.g. a prior run was stopped), build them via chat instead of
		// dead-ending with a raw error.
		if (/no charts yet|No valid visualizations/i.test(msg)) {
			const focus = opts?.describe || lastUserQuestion.value || (report.value as any)?.title || 'this data'
			handleExampleClick(`Build an interactive dashboard with KPI cards and charts for: ${focus}`)
			dashGenError.value = null
			return
		}
		dashGenError.value = msg || 'Dashboard generation failed. Please try again.'
	} finally {
		dashGenLoading.value = false
	}
}

// Check if the report has any artifacts
async function checkHasArtifacts(): Promise<boolean> {
    try {
        const { data } = await useMyFetch(`/artifacts/report/${report_id}`)
        const artifacts = Array.isArray(data.value) ? data.value : []
        reportArtifacts.value = artifacts
        hasArtifacts.value = artifacts.length > 0
        await loadPageArtifactSpec()
        return hasArtifacts.value
    } catch (e) {
        reportArtifacts.value = []
        hasArtifacts.value = false
        pageArtifactSpec.value = null
        pageArtifactIdForSpec.value = null
        return false
    }
}

// Sidebar control (for collapsing when entering split screen)
const { collapse: collapseSidebar } = useSidebar()

function toggleSplitScreen() {
	// On mobile there is no split layout — surface the dashboard as a
	// full-screen tab instead of opening the side panel.
	if (isMobile.value) {
		mobileView.value = mobileView.value === 'dashboard' ? 'chat' : 'dashboard'
		return
	}
	nextTick(() => {
		isSplitScreen.value = !isSplitScreen.value
		if (isSplitScreen.value) {
			leftPanelWidth.value = panelLeftWidthFor(rightPanelView.value)
			collapseSidebar()
		}
        safeScrollToBottom()
	})
}

function startResize(e: MouseEvent) {
	isResizing.value = true
	initialMouseX.value = e.clientX
	initialPanelWidth.value = leftPanelWidth.value
		document.addEventListener('mousemove', handleResize)
	document.addEventListener('mouseup', stopResize)
	document.body.style.userSelect = 'none'
}

function handleResize(e: MouseEvent) {
	if (!isResizing.value) return
	const minWidth = 280
	const maxWidth = availWidth() * 0.8
	const dx = e.clientX - initialMouseX.value
	// Under RTL the chat panel is visually on the right and the resizer sits
	// on its right edge, so a rightward drag shrinks it.
	const newWidth = initialPanelWidth.value + (isRtl.value ? -dx : dx)
	leftPanelWidth.value = Math.min(Math.max(newWidth, minWidth), maxWidth)
	// Trigger scroll to bottom during live resize to maintain scroll position
    safeScrollToBottom()
}

function stopResize() {
	isResizing.value = false
	document.removeEventListener('mousemove', handleResize)
	document.removeEventListener('mouseup', stopResize)
	document.body.style.userSelect = 'auto'
	// Remember this width for the current output view so it sticks next time.
	savePanelWidth(rightPanelView.value, leftPanelWidth.value)
}

onUnmounted(() => {
	try { _webhookWs?.close() } catch {}
	if (_webhookReloadTimer) clearTimeout(_webhookReloadTimer)
	if (nowTickHandle != null) { clearInterval(nowTickHandle); nowTickHandle = null }
	if (dockTickHandle != null) { clearInterval(dockTickHandle); dockTickHandle = null }
	if (import.meta.client) {
		window.removeEventListener('resize', checkMobile)
	}
	window.removeEventListener('message', handleOfficeJsResult)
	try { document.removeEventListener('visibilitychange', onVisibleReconnect) } catch {}
	document.removeEventListener('mousemove', handleResize)
	document.removeEventListener('mouseup', stopResize)
	document.body.style.userSelect = 'auto'
    window.removeEventListener('resize', safeScrollToBottom)
	try { scrollContainer.value?.removeEventListener('scroll', onScroll) } catch {}
	// Cancel any pending animation frame for scroll
	if (scrollRAF !== null && typeof window !== 'undefined') {
		window.cancelAnimationFrame(scrollRAF)
	}
	// Stop any polling timers
	clearStreamWatchdog()
	stopPollingInProgressCompletion()
	stopScheduledCompletionsPoll()
	markdownAutoDir.value?.stop()
	// Clear reasoning refs
	reasoningRefs.value.clear()
})


// Handle Add to dashboard from ToolWidgetPreview
async function handleAddWidgetFromPreview(payload: { widget?: any, step?: any, visualization?: any }) {
    try {
        const viz = payload?.visualization
        const widget = payload?.widget
        if (viz?.id) {
            const block = { type: 'visualization', visualization_id: viz.id, x: 0, y: 0, width: 6, height: 7 }
            await useMyFetch(`/api/reports/${report_id}/layouts/active/blocks`, { method: 'PATCH', body: { blocks: [block] } })
        } else if (widget?.id) {
            const block = { type: 'widget', widget_id: widget.id, x: 0, y: 0, width: 6, height: 7 }
            await useMyFetch(`/api/reports/${report_id}/layouts/active/blocks`, { method: 'PATCH', body: { blocks: [block] } })
        } else {
            return
        }
        
        // Update the local widget status immediately to reflect the change in UI
        // Find the tool execution that contains this widget and update its status
        messages.value.forEach(message => {
            if (message.completion_blocks) {
                message.completion_blocks.forEach(block => {
                    if (viz?.id && (block.tool_execution as any)?.created_visualizations) {
                        const list = (block.tool_execution as any).created_visualizations as any[]
                        const found = list.find(v => v?.id === viz.id)
                        if (found) found.status = 'published'
                    }
                    if (widget?.id && block.tool_execution?.created_widget?.id === widget.id && block.tool_execution) {
                        block.tool_execution.created_widget.status = 'published'
                    }
                })
            }
        })
        
        		if (!isSplitScreen.value) toggleSplitScreen()
		await loadVisualizations()
        // Ask dashboard to refresh layout immediately so item appears
        try {
            const dash = dashboardRef.value
            if (dash && typeof dash.refreshLayout === 'function') await dash.refreshLayout()
        } catch {}
		// Scroll to bottom when dashboard opens after adding widget
		await nextTick()
        safeScrollToBottom()
    } catch (e) {
        console.error('Failed to add widget from preview:', e)
    }
}

// Handle opening an artifact from CreateArtifactTool
function handleOpenArtifact(payload: { artifactId?: string; loading?: boolean }) {
	// Switch to artifact view and ensure split screen is open
	if (!isSplitScreen.value) toggleSplitScreen()
	// Route by artifact MODE: a slides deck opens the slide viewer — the dashboard
	// frame renders blank for it (that was the "Open does nothing" bug).
	const opened = (reportArtifacts.value || []).find((x: any) => String(x?.id) === String(payload.artifactId || ''))
	if (opened?.mode === 'slides') {
		setPanelView('slides')
		return
	}
	// Switch to artifact panel
	rightPanelView.value = 'artifact'
	// If artifactId provided, dispatch event to ArtifactFrame to select this artifact
	// If loading is true, just open the pane - ArtifactFrame will show loading state
	// and artifact:created event will trigger selection when ready
	if (payload.artifactId) {
		try {
			window.dispatchEvent(new CustomEvent('artifact:select', {
				detail: { artifact_id: payload.artifactId }
			}))
		} catch {}
	}
}

function abortStream() {
	clearStreamWatchdog()
	if (currentController) {
		currentController.abort()
		currentController = null
	}
	// Signal backend to stop the running agent loop if we know the server-side id
	try {
					const sysMsg = [...messages.value].reverse().find(m => m.role === 'system' && m.status === 'in_progress')
		const systemId = (sysMsg as any)?.system_completion_id
		if (systemId) {
			useMyFetch(`/api/completions/${systemId}/sigkill`, { method: 'POST' })
			// Mark locally as stopped for immediate UI feedback
			const msgIndex = messages.value.findIndex(m => m.id === sysMsg?.id)
			if (msgIndex !== -1) {
				// Force Vue reactivity by replacing the entire array
				const newMessages = [...messages.value]
				const updatedMessage = { ...newMessages[msgIndex], status: 'stopped' as ChatStatus }
				
				// Also update all completion blocks and their tool executions to stopped status
				if (updatedMessage.completion_blocks) {
					updatedMessage.completion_blocks = updatedMessage.completion_blocks.map(block => ({
						...block,
						status: block.status === 'in_progress' ? 'stopped' as ChatStatus : block.status,
						completed_at: block.completed_at || new Date().toISOString(),
						tool_execution: block.tool_execution?.status === 'running' ? { ...block.tool_execution, status: 'stopped' } : block.tool_execution
					}))
				}
				
				newMessages[msgIndex] = updatedMessage
				messages.value = newMessages
				
				// Force a nextTick update
				nextTick(() => {
				})
			}
		}
	} catch (e) {
		console.error('Failed to send sigkill:', e)
	}
	isStreaming.value = false
	isCompletionInProgress.value = false
	pendingApprovals.value = []
}

function openTraceModal(completionId: string) {
	selectedCompletionForTrace.value = completionId
	showTraceModal.value = true
}

function handleExampleClick(starter: string) {
	if (starter) {
		onSubmitCompletion({ text: starter, mentions: [], mode: currentPromptMode.value });
	}
}

// ── Deep Analysis (P3, HYBRID_DEEP_ANALYSIS) ──────────────────────────────
// One-click rigorous, cited deep-dive. Pure preset over the existing engine —
// drives the agent through a fixed multi-section analysis and writes a report.
// Pairs with the P1 autonomy dial (Plan mode → it plans first) and Sources chips.
function runDeepAnalysis() {
	try {
		const focus = (lastUserQuestion.value || report.value?.title || 'this dataset').toString().trim()
		const prompt =
			`Run a DEEP ANALYSIS of ${focus}. Be rigorous and ground every number in a real query on the ` +
			`connected data — never estimate. Work through these sections in order and show your steps:\n` +
			`1. Overview — the headline KPIs for the whole period.\n` +
			`2. Segment breakdown — compare the key dimensions; call out the best and worst, excluding tiny (n<30) or null buckets.\n` +
			`3. Trend — how the main metrics move over time; note the direction and any inflection.\n` +
			`4. Drivers — what is actually moving the top-line metric (mix, volume, rate).\n` +
			`5. Anomalies & risks — outliers, data-quality caveats, and what to watch.\n` +
			`6. Recommendations — 3–5 concrete, prioritized actions.\n` +
			`Finish with a clear DECISION (Watch / Act / Hold) and a confidence level. ` +
			`Write it up as a structured report with the key findings; cite the tables you used.`
		handleExampleClick(prompt.replace(/\s+\n/g, '\n').trim())
	} catch { /* fail-soft */ }
}

// Fetch 3-4 suggested follow-up questions for a finished system message.
// Fail-soft: any error/flag-off just clears loading and shows nothing.
async function fetchFollowups(m: any) {
	try {
		if (!m || m.role !== 'system') return
		if (m.status !== 'success') return
		if ((report.value as any)?.mode === 'training') return
		// Already loaded or in-flight → skip.
		if (Array.isArray(m.followups) || m.followups_loading) return
		// Clarify turn = the agent asked the user a question; there is no answer to
		// follow up on → suppress (never request follow-ups).
		if (hasClarifyBlock(m)) { m.followups = []; return }
		if (!report.value?.id) return

		// Derive the rendered answer text: walk completion_blocks from the end,
		// fall back to cache-served completion.content (0-block answers).
		let answer_text = ''
		const blocks = (m.completion_blocks || []).filter(
			(b: any) => b && b.phase !== 'knowledge_harness'
		)
		for (let i = blocks.length - 1; i >= 0; i--) {
			const b = blocks[i]
			if (String(b?.status || '').toLowerCase() === 'error') continue
			if (b?.tool_execution?.tool_name === 'clarify') continue
			const text = b?.content || b?.plan_decision?.final_answer || b?.plan_decision?.assistant
			if (text && String(text).trim()) { answer_text = String(text); break }
		}
		if (!answer_text && m?.completion?.content && String(m.completion.content).trim()) {
			answer_text = String(m.completion.content)
		}

		// Best-effort question text from the preceding user message (optional).
		let question_text = ''
		try {
			const idx = messages.value.findIndex((x: any) => x.id === m.id)
			for (let i = idx - 1; i >= 0; i--) {
				const um: any = messages.value[i]
				if (um?.role === 'user' && um?.prompt?.content) { question_text = String(um.prompt.content); break }
			}
		} catch { /* optional */ }

		m.followups_loading = true
		const { data, error } = await useMyFetch(`/reports/${report.value.id}/followups`, {
			method: 'POST',
			body: { answer_text, question_text }
		})
		const res: any = data.value
		if (error.value) {
			m.followups = []
		} else if (res?.disabled) {
			m.followups = []
		} else {
			m.followups = Array.isArray(res?.followups) ? res.followups : []
		}
	} catch {
		m.followups = []
	} finally {
		if (m) m.followups_loading = false
	}
}

// Handlers for feedback-triggered instruction suggestions
function handleSuggestionsLoading(message: ChatMessage) {
	message.instruction_suggestions_loading = true
}

function handleSuggestionsReceived(message: ChatMessage, suggestions: any[]) {
	message.instruction_suggestions_loading = false
	if (suggestions && suggestions.length > 0) {
		// Append new suggestions to existing ones (if any)
		if (!message.instruction_suggestions) {
			message.instruction_suggestions = []
		}
		message.instruction_suggestions.push(...suggestions)
	}
}

// ── Continuous in-chat training (HYBRID_CONTINUOUS_TRAINING) ────────────────────
// All fail-soft: any error hides/leaves the affordance, never breaks the page.

// Derive the rendered answer text of a system message (mirrors the followups walk).
function extractAnswerText(m: ChatMessage): string {
	try {
		let answer_text = ''
		const blocks = (m.completion_blocks || []).filter((b: any) => b && b.phase !== 'knowledge_harness')
		for (let i = blocks.length - 1; i >= 0; i--) {
			const b: any = blocks[i]
			if (String(b?.status || '').toLowerCase() === 'error') continue
			if (b?.tool_execution?.tool_name === 'clarify') continue
			const text = b?.content || b?.plan_decision?.final_answer || b?.plan_decision?.assistant
			if (text && String(text).trim()) { answer_text = String(text); break }
		}
		if (!answer_text && (m as any)?.completion?.content && String((m as any).completion.content).trim()) {
			answer_text = String((m as any).completion.content)
		}
		return answer_text
	} catch { return '' }
}

// Best-effort question text from the preceding user message.
function extractQuestionText(m: ChatMessage): string {
	try {
		const idx = messages.value.findIndex((x: any) => x.id === m.id)
		for (let i = idx - 1; i >= 0; i--) {
			const um: any = messages.value[i]
			if (um?.role === 'user' && um?.prompt?.content) return String(um.prompt.content)
		}
	} catch { /* optional */ }
	return ''
}

// Save this answer as a rule via the EXISTING studio teach route (classify+preview →
// approve). Lands the derived span(s) in the studio's pending Review queue.
async function saveAnswerAsRule(m: ChatMessage) {
	const studioId = reportStudioId.value
	if (!studioId || savingRuleState[m.id] || savedRuleState[m.id]) return
	const answer_text = extractAnswerText(m)
	if (!answer_text || answer_text.trim().length < 12) {
		useToast().add({ title: 'Nothing to save', description: 'This answer is too short to turn into a rule.', color: 'orange', icon: 'i-heroicons-light-bulb' })
		return
	}
	const question_text = extractQuestionText(m)
	const teachText = (question_text ? `Q: ${question_text}\nA: ${answer_text}` : answer_text).slice(0, 20000)
	savingRuleState[m.id] = true
	try {
		// 1) classify + preview a span from this answer's text (same shape as StudioTeach)
		const { data: pv, error: e1 } = await useMyFetch<any>(`/studios/${studioId}/teach`, {
			method: 'POST', body: { text: teachText },
		})
		if (e1.value) throw e1.value
		const spans: any[] = ((pv.value as any)?.spans) || []
		if (!spans.length) {
			useToast().add({ title: 'Nothing teachable detected', description: 'Couldn’t derive a rule from this answer.', color: 'orange', icon: 'i-heroicons-light-bulb' })
			return
		}
		// 2) approve (apply) — items are born pending in the review queue
		const { error: e2 } = await useMyFetch<any>(`/studios/${studioId}/teach/approve`, {
			method: 'POST', body: { spans, train: false },
		})
		if (e2.value) throw e2.value
		savedRuleState[m.id] = true
		useToast().add({ title: 'Saved to Review', description: 'Captured a rule from this answer.', color: 'green', icon: 'i-heroicons-check-circle' })
		if (continuousTrainingEnabled.value) loadTrainingInbox()
	} catch (err: any) {
		useToast().add({ title: 'Couldn’t save rule', description: String(err?.data?.detail || err?.message || err), color: 'red', icon: 'i-heroicons-exclamation-triangle' })
	} finally {
		savingRuleState[m.id] = false
	}
}

// Load the read-only review inbox for this report. Fail-soft: 404/err/disabled → hide.
async function loadTrainingInbox() {
	if (!report.value?.id) return
	try {
		const { data, error } = await useMyFetch<any>(`/reports/${report.value.id}/training-inbox`)
		if (error.value) { trainingInboxEnabled.value = false; return }
		const res: any = data.value
		if (!res || res.enabled === false) { trainingInboxEnabled.value = false; return }
		trainingInboxEnabled.value = true
		trainingInboxCounts.value = res.counts || {}
		trainingInboxSections.value = Array.isArray(res.sections) ? res.sections : []
	} catch {
		trainingInboxEnabled.value = false
	}
}

// Approve/Dismiss an inbox item. Optimistically drop the row (snappy), POST the
// action, then reload to reconcile counts. On failure, reload restores the row.
async function onTrainingInboxAction(p: { section: string; id: string; kind?: string; action: 'approve' | 'dismiss' }) {
	if (!report.value?.id) return
	// optimistic removal
	trainingInboxSections.value = (trainingInboxSections.value || []).map((s: any) =>
		s.key === p.section ? { ...s, items: (s.items || []).filter((it: any) => String(it.id) !== String(p.id)) } : s
	)
	try {
		await useMyFetch(`/reports/${report.value.id}/training-inbox/action`, {
			method: 'POST',
			body: { section: p.section, id: p.id, kind: p.kind, action: p.action },
		} as any)
	} catch { /* reload below reconciles */ }
	loadTrainingInbox()
}

function onLearnFromChatChange(v: boolean) {
	learnFromChat.value = !!v
}

// State for QueryCodeEditorModal
const showQueryEditor = ref(false)
const queryEditorProps = ref<{
	queryId: string | null
	stepId: string | null
	initialCode: string
	title: string
}>({
	queryId: null,
	stepId: null,
	initialCode: '',
	title: ''
})

function handleEditQuery(payload: { queryId: string; stepId: string | null; initialCode: string; title: string }) {
	queryEditorProps.value = {
		queryId: payload.queryId,
		stepId: payload.stepId,
		initialCode: payload.initialCode,
		title: payload.title
	}
	showQueryEditor.value = true
}

function closeQueryEditor() {
	showQueryEditor.value = false
}

function onStepCreated(step: any) {
	// Handle step creation - could refresh the current view or update state
	console.log('Step created:', step)
	// Optionally refresh the completion or update the UI
}

function onSubmitCompletion(data: { text: string, mentions: any[]; mode?: string; model_id?: string; depts?: string[]; files?: { id: string; filename: string; content_type: string }[] }) {
	const text = data.text.trim()
	if (!text) return
	suppressAutoPanel.value = false   // user acted → fresh outputs may auto-open the panel

	// A new turn supersedes any stale cowork approval cards.
	pendingApprovals.value = []
	// A fresh turn clears any transient steer-ack chips from the prior run.
	steerAcks.value = []

	// Append user message with attached files (for immediate display)
	const userMsg: ChatMessage = {
		id: `user-${Date.now()}`,
		role: 'user',
		prompt: { content: text },
		files: data.files || [],
		created_at: new Date().toISOString()
	}
	messages.value.push(userMsg)

	// Optimistic auto-title (mirrors the backend stream hook): on the FIRST question,
	// set the header title + notify the rail so it updates instantly instead of after
	// a refresh. Backend persists the same value.
	try {
		if (messages.value.length === 1 && report.value) {
			const _ph = ['', 'untitled report', 'untitled_report', 'new report', 'untitled']
			if (_ph.includes(((report.value.title || '') as string).trim().toLowerCase())) {
				const _t = text.replace(/\s+/g, ' ').trim()
				report.value.title = _t.length > 60 ? _t.slice(0, 60) + '…' : _t
				window.dispatchEvent(new CustomEvent('report:titled', { detail: { id: report.value.id, title: report.value.title } }))
			}
		}
	} catch {}

	// Append placeholder system message for streaming
	const sysId = `system-${Date.now()}`
	const sysMsg: ChatMessage = {
		id: sysId,
		role: 'system',
		status: 'in_progress',
		completion_blocks: [],
		// Activity-tab step timeline (Claude-style). Populated additively by
		// reduceStepEvent() in handleStreamingEvent for every SSE event.
		steps: []
	} as any
	messages.value.push(sysMsg)
	scrollToBottom()

	// Stop any background polling and start streaming
	stopPollingInProgressCompletion()

	// Start streaming
	if (isStreaming.value) abortStream()
	currentController = new AbortController()
	isStreaming.value = true
	isCompletionInProgress.value = true
	runSound.playStart()

	const requestBody = {
		prompt: {
			content: text,
			mentions: data.mentions || [],
			depts: data.depts || [],
			mode: data.mode || 'chat',
			model_id: data.model_id || null,
			platform: isExcel.value ? 'excel' : null,
			platform_context: isExcel.value && excelSelection.value ? {
				address: excelSelection.value.address,
				sheetName: excelSelection.value.sheetName,
				selectionValues: excelSelection.value.selectionValues,
				cellCount: excelSelection.value.cellCount,
				totalCellCount: excelSelection.value.totalCellCount,
				truncated: excelSelection.value.truncated,
				rowCount: excelSelection.value.rowCount,
				columnCount: excelSelection.value.columnCount,
			} : null,
		},
		stream: true
	}

	startStreaming(requestBody, sysId)
}

// Consume an SSE Response body: parse frames, drive handleStreamingEvent, and
// (HYBRID_STREAM_RESUME) track the last `id:` seen on the sys message so a
// reconnect can resume from it. Returns true if a terminal event
// ([DONE]/completion.finished/completion.error) was observed. Shared by the
// initial POST stream and the GET reconnect stream — one parser, no drift.
async function consumeSSE(res: Response, sysId: string): Promise<boolean> {
	const reader = res.body!.getReader()
	const decoder = new TextDecoder()
	let buffer = ''
	let currentEvent: string | null = null

	const ensureSys = () => messages.value.findIndex(m => m.id === sysId)

	// Watchdog: arm now; reset on every received chunk. Fires if the stream stalls.
	armStreamWatchdog(sysId)
	// Tracks whether a terminal SSE event ([DONE]/completion.finished/completion.error)
	// was seen, so a silent stream close (done with no terminal) can be flagged.
	let sawTerminal = false

	while (true) {
		const { done, value } = await reader.read()
		if (done) {
			break
		}
		// Reset the stall watchdog on every chunk received from the stream.
		armStreamWatchdog(sysId)

		// Check if stream was aborted
		if (currentController?.signal.aborted) {
			break
		}

		buffer += decoder.decode(value, { stream: true })

		let nlIndex: number
		while ((nlIndex = buffer.indexOf('\n')) >= 0) {
			const line = buffer.slice(0, nlIndex).trimEnd()
			buffer = buffer.slice(nlIndex + 1)

			if (line.startsWith('id:')) {
				// HYBRID_STREAM_RESUME: remember the last event id on the sys message
				// so a reconnect can send it as Last-Event-ID and skip replayed frames.
				const idNum = parseInt(line.slice(3).trim(), 10)
				if (!Number.isNaN(idNum)) {
					const im = messages.value[ensureSys()]
					if (im) (im as any)._lastEventId = idNum
				}
			} else if (line.startsWith('event:')) {
				currentEvent = line.slice(6).trim()
			} else if (line.startsWith('data:')) {
				const dataStr = line.slice(5).trim()
				if (dataStr === '[DONE]') {
					sawTerminal = true
					clearStreamWatchdog()
					isStreaming.value = false
					currentController = null
					pendingApprovals.value = []
					const rm = messages.value[ensureSys()]
					if (rm) (rm as any)._reconnecting = false
					// Refresh report data and context estimate after stream fully ends
					loadReport()
					loadReportSummary()
					// A skill file-lane (deck/workbook/doc) attaches produced files
					// to the report at turn end — reload so the Agent Folder + the
					// chat download card surface them WITHOUT a manual page refresh.
					loadReportFiles()
					promptBoxRef.value?.refreshContextEstimate?.()
					return true
				}
				try {
					const parsed = JSON.parse(dataStr)
					const payload = parsed.data ?? parsed
					if (currentEvent === 'completion.finished' || currentEvent === 'completion.error') {
						sawTerminal = true
					}
					const idx = ensureSys()
					if (idx !== -1) {
						await handleStreamingEvent(currentEvent, payload, idx)
						// Debounced scroll: batch multiple token events into a single frame
						if (!pendingScroll.value) {
							pendingScroll.value = true
							if (typeof window !== 'undefined') {
								scrollRAF = window.requestAnimationFrame(() => {
									autoScrollIfNearBottom()
									pendingScroll.value = false
								})
							} else {
								autoScrollIfNearBottom()
								pendingScroll.value = false
							}
						}
					}
				} catch (e) {
					// ignore non-JSON data lines
				}
			}
		}
	}
	return sawTerminal
}

// HYBRID_STREAM_RESUME: reconnect a dropped stream. Re-issues the stream as a GET
// with Last-Event-ID for this turn's system completion, replays the missed frames,
// and continues live. Bounded retries with backoff; a "reconnecting…" chip shows on
// the active turn while in flight. Returns true if the run reconnected + finished
// (or is no longer in progress), false to let the caller fall back to watchdog+reload.
async function tryReconnectStream(sysId: string): Promise<boolean> {
	if (!streamResumeEnabled.value) return false
	const m0 = messages.value.find(x => x.id === sysId)
	if (!m0) return false
	// Need the REAL backend completion id to key the shared buffer. During a live
	// stream it's on `system_completion_id` (m.id is a temp `system-<ts>`); after a
	// refresh the reloaded row's own `m.id` IS the persisted completion id.
	const cid = m0.system_completion_id
		|| (typeof m0.id === 'string' && !m0.id.startsWith('system-') && !m0.id.startsWith('user-') ? m0.id : null)
	if (!cid) return false
	if (m0.status && m0.status !== 'in_progress') return true  // already finished

	try { currentController?.abort() } catch {}
	currentController = new AbortController()
	isStreaming.value = true
	;(m0 as any)._reconnecting = true

	try {
		// Retry only on a transient HTTP/network failure (max 3). A CLEAN reconnect
		// that ends without a terminal frame means the server-side live generator is
		// gone (the run's buffer stalled) → hand off to the completions poll rather
		// than reconnect-spamming.
		for (let attempt = 0; attempt < 3; attempt++) {
			if (currentController?.signal.aborted) return false
			const lastId = Number((messages.value.find(x => x.id === sysId) as any)?._lastEventId || 0)
			try {
				const options: any = {
					method: 'GET',
					headers: { 'Last-Event-ID': String(lastId) },
					signal: currentController?.signal,
					stream: true,
				}
				const raw: any = await useMyFetch(`/reports/${report_id}/completions/${cid}/stream?last_event_id=${lastId}`, options as any)
				const res: Response = (raw?.data?.value ?? raw?.data) as unknown as Response
				if (!res?.ok || !res?.body) throw new Error(`Reconnect HTTP error: ${res?.status}`)
				const rm = messages.value.find(x => x.id === sysId)
				if (rm) (rm as any)._reconnecting = false
				const term = await consumeSSE(res, sysId)
				if (term) return true
				// Clean end without a terminal frame. If the run finished meanwhile,
				// done; otherwise let the caller fall back to the completions poll.
				const mm = messages.value.find(x => x.id === sysId)
				if (!mm || (mm.status && mm.status !== 'in_progress')) return true
				return false
			} catch (e: any) {
				if (currentController?.signal?.aborted) return false
				const mm = messages.value.find(x => x.id === sysId)
				if (mm) (mm as any)._reconnecting = true
				await new Promise(r => setTimeout(r, 800 * (attempt + 1)))
			}
		}
		return false
	} finally {
		// The reconnect reader is no longer active on exit (finished or handing off
		// to poll) — clear the streaming flag so the poll guard passes and the
		// spinner can't hang. A successful [DONE] already cleared it in consumeSSE.
		isStreaming.value = false
		const mm = messages.value.find(x => x.id === sysId)
		if (mm) (mm as any)._reconnecting = false
	}
}

// visibilitychange handler (HYBRID_STREAM_RESUME): on returning to a visible tab
// with an in-progress run that is NOT actively streaming, reconnect. Guarded so it
// never double-connects over a live reader.
async function onVisibleReconnect() {
	if (typeof document === 'undefined' || document.hidden) return
	if (!streamResumeEnabled.value || isStreaming.value) return
	const sys = getLastInProgressSystem()
	if (!sys || !sys.system_completion_id) return
	const ok = await tryReconnectStream(sys.id)
	if (!ok && !isStreaming.value && getLastInProgressSystem()) {
		startPollingInProgressCompletion()
	}
}

async function startStreaming(requestBody: any, sysId: string) {

	try {
		const options: any = {
			method: 'POST',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify(requestBody),
			signal: currentController?.signal,
			stream: true
		}
		const raw: any = await useMyFetch(`/reports/${report_id}/completions`, options as any)
		const res: Response = (raw?.data?.value ?? raw?.data) as unknown as Response

		if (!res?.ok || !res?.body) throw new Error(`Stream HTTP error: ${res?.status}`)

		const sawTerminal = await consumeSSE(res, sysId)
		// consumeSSE returns after the [DONE] cleanup (true). If it returns here,
		// the reader closed. sawTerminal true = finished/error already seen → done.
		if (sawTerminal) return
		// Stream closed (done) without a terminal event ([DONE]/completion.finished/
		// completion.error) — the run died silently mid-stream. Before the blunt
		// watchdog+reload, try a real reconnect (HYBRID_STREAM_RESUME): replay the
		// gap and continue. Only fall through to failRunUnexpectedly if reconnect
		// fails. (User aborts set status away from in_progress, so they're no-ops.)
		if (!currentController?.signal.aborted) {
			if (await tryReconnectStream(sysId)) return
			// Reconnect couldn't attach (buffer stalled / gone) but the backend agent
			// task runs independently of the request — poll for the final state
			// instead of falsely erroring. Only error if resume is off or the run is
			// no longer in progress.
			if (streamResumeEnabled.value && getLastInProgressSystem()) {
				isStreaming.value = false  // let the poll's guard pass
				startPollingInProgressCompletion()
				return
			}
			failRunUnexpectedly(sysId)
		}
	} catch (err) {
		// HYBRID_STREAM_RESUME: a network drop (reader error) mid-run is exactly the
		// case resume exists for — attempt a reconnect before surfacing an error.
		const isAbort = err instanceof Error && err.name === 'AbortError'
		if (!isAbort && streamResumeEnabled.value) {
			try {
				if (await tryReconnectStream(sysId)) return
				// Reconnect declined but the run may still be alive server-side.
				if (getLastInProgressSystem()) { isStreaming.value = false; startPollingInProgressCompletion(); return }
			} catch { /* fall through to normal error handling */ }
		}
		console.error('Streaming error:', err)
		const idx = messages.value.findIndex(m => m.id === sysId)
		if (idx !== -1) {
			let errorMessage = 'An error occurred during streaming.'
			
			if (err instanceof Error) {
				if (err.name === 'AbortError') {
					// Check if this was a user-initiated stop (sigkill) vs connection abort
					const sysMsg = messages.value[idx]
					// If the main analysis already left 'in_progress', the SSE stream was
					// only still open for the knowledge-harness tail. Aborting it on a new
					// user submit should not downgrade the result to "Generation stopped" —
					// preserve whatever status the user has already seen (success with
					// thumbs up, error, or an existing 'stopped').
					if (sysMsg && sysMsg.status && sysMsg.status !== 'in_progress') {
						return
					}
					if (sysMsg && sysMsg.system_completion_id) {
						// This was likely a user stop, mark as stopped without error
						messages.value[idx] = { ...messages.value[idx], status: 'stopped' }
						return // Don't add error block for user stops
					} else {
						// Connection was aborted for other reasons
						errorMessage = 'Stream was cancelled.'
						messages.value[idx] = { ...messages.value[idx], status: 'stopped' }
					}
				} else if (err.message.includes('Stream HTTP error')) {
					errorMessage = `Connection error: ${err.message}`
					messages.value[idx] = { ...messages.value[idx], status: 'error' }
				} else {
					errorMessage = `Error: ${err.message}`
					messages.value[idx] = { ...messages.value[idx], status: 'error' }
				}
			} else {
				messages.value[idx] = { ...messages.value[idx], status: 'error' }
			}
			
			// Add error block if not already present
			if (!messages.value[idx].completion_blocks?.some(b => b.status === 'error')) {
				if (!messages.value[idx].completion_blocks) {
					messages.value[idx].completion_blocks = []
				}
				messages.value[idx].completion_blocks!.push({
					id: `error-${Date.now()}`,
					block_index: 999,
					status: 'error',
					content: errorMessage,
					title: 'Error',
					icon: '❌'
				})
			}
		}
	} finally {
		clearStreamWatchdog()
		isStreaming.value = false
		isCompletionInProgress.value = false
		currentController = null
	}
}

// Run is paused waiting for the user to answer a clarify question: the LAST
// message carries an (unanswered) clarify block and nothing is streaming.
// Used to swap the fake "Loading…/follow-ups" spinners for a calm paused chip.
const awaitingClarify = computed<boolean>(() => {
	const last = messages.value[messages.value.length - 1]
	return !!last && !isStreaming.value && hasClarifyBlock(last)
})

// === Minimal polling for refresh resume (no SSE resume) ===
const isPolling = ref<boolean>(false)
const pollIntervalMs = 1200
let pollHandle: number | null = null

function getLastInProgressSystem(): ChatMessage | undefined {
	return [...messages.value].reverse().find(m => m.role === 'system' && m.status === 'in_progress')
}

function stopPollingInProgressCompletion() {
	if (pollHandle !== null) {
		clearTimeout(pollHandle)
		pollHandle = null
	}
	isPolling.value = false
}

async function startPollingInProgressCompletion() {
	if (isStreaming.value || isPolling.value) return
	const sys = getLastInProgressSystem()
	if (!sys) return

	isPolling.value = true
	const startTs = Date.now()
	const maxDurationMs = 2 * 60 * 1000

	const tick = async () => {
		// If SSE streaming has (re)started, stop polling — SSE is the source of truth
		// and loadCompletions would wipe in-memory stream state.
		if (isStreaming.value) {
			stopPollingInProgressCompletion()
			return
		}
		try {
			await loadCompletions({ skipEstimate: true })
			autoScrollIfNearBottom()
			const still = getLastInProgressSystem()
			if (!still) {
				stopPollingInProgressCompletion()
				promptBoxRef.value?.refreshContextEstimate?.()
				return
			}
			if (Date.now() - startTs > maxDurationMs) {
				stopPollingInProgressCompletion()
				return
			}
			// Schedule next tick only if we should continue polling
			pollHandle = window.setTimeout(tick, pollIntervalMs)
		} catch (e) {
			// keep polling on transient errors
			pollHandle = window.setTimeout(tick, pollIntervalMs)
		}
	}

	pollHandle = window.setTimeout(tick, pollIntervalMs)
}

// === Background poll to detect new scheduled completions ===
let scheduledPollHandle: number | null = null
const scheduledPollIntervalMs = 15_000

function startScheduledCompletionsPoll() {
	if (scheduledPollHandle !== null) return
	// Only poll if this report actually has scheduled prompts that can fire in the background
	if (!scheduledPrompts.value || scheduledPrompts.value.length === 0) return
	const tick = async () => {
		// Skip while streaming (SSE is authoritative) or while tab is hidden
		if (isStreaming.value || (typeof document !== 'undefined' && document.hidden)) {
			scheduledPollHandle = window.setTimeout(tick, scheduledPollIntervalMs)
			return
		}
		try {
			const lastId = messages.value.length > 0 ? messages.value[messages.value.length - 1].id : null
			const { data } = await useMyFetch(`/reports/${report_id}/completions?limit=${pageLimit}`)
			const response = data.value as any
			const list: any[] = response?.completions || []
			const newLastId = list.length > 0 ? list[list.length - 1].id : null
			if (newLastId && newLastId !== lastId) {
				await loadCompletions()
				loadReportFiles()
				autoScrollIfNearBottom()
			}
		} catch {}
		scheduledPollHandle = window.setTimeout(tick, scheduledPollIntervalMs)
	}
	scheduledPollHandle = window.setTimeout(tick, scheduledPollIntervalMs)
}

function stopScheduledCompletionsPoll() {
	if (scheduledPollHandle !== null) {
		clearTimeout(scheduledPollHandle)
		scheduledPollHandle = null
	}
}

onMounted(async () => {
	// Load report metadata first (fast), then open sidebar based on counts
	// loadCompletions is slow (~30s) so don't block sidebar on it
	const fastLoads = Promise.all([
		loadReport(),
		loadVisualizations(),
		checkHasArtifacts(),
		loadReportFiles(),
		loadActiveLayoutHasBlocks(),
		loadScheduledPrompts(),
		loadReportSummary(),
		loadReportInstructions(),
		loadSessionSummary()
	])
	// W3: in durable Work-task view the request-scoped completion stream is
	// consumed server-side (empty here) — skip the completions replay so it
	// can't render a stale/blank transcript that fights the durable log.
	const slowLoads = isWorkTaskView.value ? Promise.resolve() : loadCompletions()
	connectWebhookSocket()

	await fastLoads

	// Auto-open right pane based on report metadata (available immediately from loadReport)
	// Skip auto-open in Excel mode — the taskpane is too narrow for split screen
	if (!isExcel.value) {
		if (hasArtifacts.value || hasLegacyLayout.value || (report.value as any)?.artifact_count > 0) {
			isSplitScreen.value = true
			rightPanelView.value = 'artifact'
			leftPanelWidth.value = Math.round(availWidth() * 0.37)
			collapseSidebar()
		} else if ((report.value as any)?.query_count > 0 || (report.value as any)?.instruction_count > 0 || (report.value as any)?.has_scheduled_prompts) {
			isSplitScreen.value = true
			rightPanelView.value = 'summary'
			leftPanelWidth.value = Math.round(availWidth() * 0.55)
		}
	}

	// Dashboard-first layout entry point (URL ?focus=dashboard). Runs AFTER the
	// auto-open block so it owns the final layout. Sets userPinnedView so the
	// auto-pilot watchers don't flip away from the dashboard. Falls back to the
	// existing full-screen dashboard tab on mobile.
	if (route.query.focus === 'dashboard' && !isExcel.value) {
		if (isMobile.value) {
			mobileView.value = 'dashboard'
		} else {
			dashboardFirst.value = true
			userPinnedView.value = true
			if (!isSplitScreen.value) toggleSplitScreen()
			setPanelView('artifact', true)
		}
	}

	// Slides-first layout (URL ?focus=slides) — presentation on the big main
	// panel with the chat docked on the right. Reuses the dashboard-first flip,
	// just pointing the main panel at the slides view instead of the dashboard.
	if (route.query.focus === 'slides' && !isExcel.value) {
		if (isMobile.value) {
			mobileView.value = 'dashboard'
		} else {
			dashboardFirst.value = true
			slidesFocus.value = true
			dockCollapsed.value = false
			userPinnedView.value = true
			if (!isSplitScreen.value) toggleSplitScreen()
			setPanelView('slides', true)
		}
	}

	await slowLoads

	// Handle new_message query parameter after everything is loaded
	if (route.query.new_message && messages.value.length == 0) {
		let mentions: any[] = []
		try {
			const raw = typeof route.query.mentions === 'string' ? decodeURIComponent(route.query.mentions) : ''
			if (raw) mentions = JSON.parse(raw)
		} catch {}
		const mode = typeof route.query.mode === 'string' ? route.query.mode : 'chat'
		const model_id = typeof route.query.model_id === 'string' ? route.query.model_id : null
		onSubmitCompletion({ text: route.query.new_message as string, mentions, mode, model_id: model_id || undefined })
	} else if (route.query.prompt && messages.value.length == 0) {
		// Pre-fill the prompt box without submitting (e.g. a training session draft).
		prefillText.value = route.query.prompt as string
	}

	// If a system message is still in progress (after refresh), resume it.
	// HYBRID_STREAM_RESUME: reconnect to the live SSE buffer (replay the gap +
	// continue) instead of only polling; fall back to polling if resume is off or
	// the reconnect can't attach (no buffer / Redis unavailable).
	if (!isStreaming.value && getLastInProgressSystem()) {
		const sys = getLastInProgressSystem()
		if (streamResumeEnabled.value && sys) {
			tryReconnectStream(sys.id).then((ok) => {
				if (!ok && !isStreaming.value && getLastInProgressSystem()) {
					startPollingInProgressCompletion()
				}
			}).catch(() => startPollingInProgressCompletion())
		} else {
			startPollingInProgressCompletion()
		}
	}

	// HYBRID_STREAM_RESUME: when a backgrounded tab (esp. mobile) becomes visible
	// again while a run is in progress and the live reader has died, reconnect.
	if (typeof document !== 'undefined') {
		document.addEventListener('visibilitychange', onVisibleReconnect)
	}

	// Start background poll for new scheduled completions
	startScheduledCompletionsPoll()
	
    // Aggressive initial scroll to handle async content mounting
	scheduleInitialScroll()
    window.addEventListener('resize', safeScrollToBottom)
	// Attach scroll listener for infinite scroll up
	try { scrollContainer.value?.addEventListener('scroll', onScroll) } catch {}
    // Initialize scroll position state
    try {
        const c = scrollContainer.value
        if (c) {
            lastScrollTop.value = c.scrollTop
            const dist = c.scrollHeight - (c.scrollTop + c.clientHeight)
            isUserAtBottom.value = dist <= RETURN_TO_BOTTOM_PX
            suppressAutoScroll.value = false
        }
    } catch {}
})

</script>

<style scoped>
/* HYBRID_ROLLING_COMPACT: subtle "conversation compacted" fold divider. */
.ca-compact-divider {
	display: flex;
	align-items: center;
	gap: 10px;
	margin: 6px 0 14px;
	user-select: none;
}
.ca-compact-line {
	flex: 1 1 0;
	height: 0;
	border-top: 1px dashed #E7EAEE;
}
.ca-compact-label {
	flex: none;
	font-size: 11px;
	letter-spacing: .02em;
	color: #9aa0aa;
	white-space: nowrap;
}

/* Home-parity hero (empty/new-report state). Mirrors pages/index.vue .home-*,
   renamed .rhero-* to avoid any collision with existing report-page classes. */
.rhero { position: relative; text-align: center; }
.rhero-eyebrow {
	margin: 0 0 6px; font-size: 13px; letter-spacing: .04em;
	color: #9aa0aa; text-transform: uppercase;
}
.rhero-h1 {
	margin: 0 auto; font-family: 'Spectral', ui-serif, Georgia, 'Times New Roman', serif;
	font-size: 40px; line-height: 1.1; font-weight: 500; color: #1c1e22;
}
.rhero-h1-em { font-style: italic; color: #A8330F; }
.rhero-sub {
	position: relative; margin: 12px auto 0;
	font-size: 16.5px; color: #6E6356; max-width: 480px;
}
.rhero-wave {
	position: relative; width: 220px; max-width: 62%; height: 24px; margin: 20px auto 0; opacity: .92;
}
.rhero-wave svg { width: 100%; height: 100%; display: block; overflow: visible; }
.rhero-wave .rhw { fill: none; stroke-width: 2; stroke-linecap: round; transform-origin: center; }
.rhero-wave .rhw1 { animation: rhero-wob 2.6s ease-in-out infinite; opacity: .8; }
.rhero-wave .rhw2 { animation: rhero-wob 2.6s ease-in-out infinite .35s; opacity: .5; }
.rhero-wave .rhw3 { animation: rhero-wob 2.6s ease-in-out infinite .7s; opacity: .32; }
@keyframes rhero-wob { 0%, 100% { transform: scaleY(.5); } 50% { transform: scaleY(1); } }
.rhero-ready {
	position: relative; margin: 9px 0 0; font-size: 12px; letter-spacing: .04em;
	color: #9aa0aa; text-transform: lowercase;
}
@media (prefers-reduced-motion: reduce) { .rhero-wave .rhw { animation: none; } }

.overflow-y-auto {
	overflow-y: auto !important;
}

/* Claude-flow (HYBRID_CHAT_CLAUDE_FLOW): quiet grey summary line per tool block,
   with its rich output folded into a collapsed click-to-expand detail. */
.ccf-tool{ margin:6px 0; }
.ccf-sum{ display:flex; align-items:center; gap:8px; width:100%; text-align:left; padding:4px 6px; border-radius:8px; color:#6b7280; font-size:13px; }
.ccf-sum:hover{ background:#F5F6F8; }
.ccf-ic{ width:15px; height:15px; color:#8B4427; flex:none; }
.ccf-title{ font-weight:500; color:#262a30; }
.ccf-dur{ margin-left:auto; font-size:11px; color:#9aa0aa; font-variant-numeric:tabular-nums; }
.ccf-chev{ width:13px; height:13px; color:#9aa0aa; transition:transform .15s; flex:none; }
.ccf-sum .ccf-dur + .ccf-chev{ margin-left:8px; }
.ccf-detail{ margin:4px 0 8px 4px; }
.ccf-working{ display:flex; align-items:center; gap:10px; color:#6b7280; font-size:14px; margin:8px 0 4px; }
.ccf-burst{ width:18px; height:18px; color:#C2541E; display:inline-flex; flex:none; animation:ccf-spin 3.2s linear infinite; }
.ccf-burst svg{ width:18px; height:18px; display:block; }
.ccf-word{ font-weight:600; color:#57534E; }
@keyframes ccf-spin{ to{ transform:rotate(360deg); } }
@media (prefers-reduced-motion:reduce){ .ccf-burst{ animation:none; } }


/* Phase 2 — Claude-style step thread: a status dot + connector rail on each
   tool step so the thought process reads as a threaded activity log. Cosmetic
   only; applied to tool_execution blocks via :class in the template. */
.cc-step {
	position: relative;
	padding-inline-start: 20px;
	margin-top: 2px;
}
.cc-step::before {            /* connector rail */
	content: "";
	position: absolute;
	inset-inline-start: 5px;
	top: 15px;
	bottom: -2px;
	width: 1.5px;
	background: #E7EAEE;
}
.cc-step::after {             /* status dot (pending) */
	content: "";
	position: absolute;
	inset-inline-start: 0;
	top: 3px;
	width: 11px;
	height: 11px;
	border-radius: 9999px;
	background: #FBFBFC;
	border: 1.5px solid #E0DACD;
	box-sizing: border-box;
}
.cc-step--done::after {      /* success = green */
	background: #3F7A4F;
	border-color: #3F7A4F;
}
.cc-step--err::after {       /* error/recovered = amber */
	background: #C08A2D;
	border-color: #C08A2D;
}

/* Running "wave · what's happening · wave" indicator (Claude-style). */
.cai-wave { width: 42px; height: 20px; display: inline-block; flex: none; }
.cai-wave svg { width: 100%; height: 100%; display: block; overflow: visible; }
.cai-wave.cai-flip { transform: scaleX(-1); }
.cai-wave .wv { fill: none; stroke-width: 2.6; stroke-linecap: round; transform-origin: center; }
.cai-wave .wv1 { animation: caiWob 1.3s ease-in-out infinite; }
.cai-wave .wv2 { animation: caiWob 1.3s ease-in-out infinite 0.32s; }
/* taller pulse so it reads as a live wave, not a flat dash */
@keyframes caiWob { 0%, 100% { transform: scaleY(0.35); } 50% { transform: scaleY(1.15); } }
@media (prefers-reduced-motion: reduce) { .cai-wave .wv { animation: none; transform: scaleY(0.85); } }

/* Docked "Thinking…" run indicator (upstream #684) — pulsing dot. */
.dock-dot { width: 7px; height: 7px; border-radius: 9999px; background: #C2541E; flex: none; animation: dockPulse 1.3s ease-in-out infinite; }
@keyframes dockPulse { 0%, 100% { opacity: 1; transform: scale(1); } 50% { opacity: 0.4; transform: scale(0.7); } }
@media (prefers-reduced-motion: reduce) {
	.dock-dot { animation: none; opacity: 0.8; }
	.dock-thinking .cc-shimmer { animation: none; }
}

/* Phase 3 — shimmer the "Working · 0:42" header text while the run streams. */
@keyframes ccShimmer { 0% { background-position: -120% 0; } 100% { background-position: 120% 0; } }
.cc-shimmer {
	background: linear-gradient(90deg, #9aa0aa 0%, #9aa0aa 35%, #d8d0c4 50%, #9aa0aa 65%, #9aa0aa 100%);
	background-size: 200% 100%;
	-webkit-background-clip: text;
	background-clip: text;
	color: transparent;
	animation: ccShimmer 1.8s linear infinite;
}

/* Phase 4 — tables + dividers in the hero answer (e.g. the Key Metrics table in
   the financial summary). Clean hairline grid, warm header. */
.markdown-wrapper :deep(.markdown-content) table {
	width: 100%;
	border-collapse: collapse;
	margin: 8px 0 16px;
	font-size: 13.5px;
}
.markdown-wrapper :deep(.markdown-content) th,
.markdown-wrapper :deep(.markdown-content) td {
	border: 1px solid #EFEAE1;
	padding: 8px 11px;
	text-align: start;
	unicode-bidi: plaintext;
}
.markdown-wrapper :deep(.markdown-content) th {
	background: #FBFBFC;
	font-weight: 600;
	color: #6b6357;
}
.markdown-wrapper :deep(.markdown-content) td:first-child { font-weight: 600; }
.markdown-wrapper :deep(.markdown-content) hr {
	border: none;
	border-top: 1px solid #E7EAEE;
	margin: 18px 0;
}

/* FIX 1: hide the horizontal scrollbar on the right-panel tab group while
   keeping it scrollable when the panel is narrow. */
.no-scrollbar {
	-ms-overflow-style: none; /* IE/Edge */
	scrollbar-width: none; /* Firefox */
}
.no-scrollbar::-webkit-scrollbar {
	display: none; /* Chrome/Safari */
}

/* Merged-Activity collapsibles: hide native marker + rotate chevron when open. */
details > summary {
	list-style: none;
}
details > summary::-webkit-details-marker {
	display: none;
}
.chev {
	transition: transform 0.15s;
}
details[open] > summary .chev {
	transform: rotate(90deg);
}

/* Icon-only tab tooltip — dark pill below the icon, instant fade, no reflow. */
.tabico .ttip {
	position: absolute;
	top: calc(100% + 7px);
	left: 50%;
	transform: translateX(-50%) translateY(-3px);
	background: #1F2937;
	color: #fff;
	font-size: 10px;
	font-weight: 500;
	letter-spacing: .2px;
	padding: 3px 8px;
	border-radius: 7px;
	white-space: nowrap;
	z-index: 50;
	opacity: 0;
	pointer-events: none;
	transition: opacity .12s ease, transform .12s ease;
	box-shadow: 0 4px 12px rgba(0,0,0,.18);
}
.tabico .ttip::before {
	content: "";
	position: absolute;
	bottom: 100%;
	left: 50%;
	transform: translateX(-50%);
	border: 4px solid transparent;
	border-bottom-color: #1F2937;
}
.tabico:hover .ttip {
	opacity: 1;
	transform: translateX(-50%) translateY(0);
}

/* Thinking box - collapsible reasoning */
.thinking-box {
	margin-bottom: 4px;
}

.thinking-header {
	display: flex;
	align-items: center;
	cursor: pointer;
	font-size: 12px;
	font-weight: 400;
	color: #6b7280;
	user-select: none;
}

.thinking-header:hover {
	color: #374151;
}

.thinking-content {
	padding-block: 4px;
	padding-inline-start: 10px;
	padding-inline-end: 0;
	margin-top: 2px;
	margin-bottom: 4px;
	border-inline-start: 1px dashed #e5e7eb;
	font-size: 12px !important;
	line-height: 1.4;
	color: #6b7280;
}

.thinking-content :deep(*) {
	font-size: 12px !important;
	line-height: 1.4 !important;
}

.thinking-content :deep(.markdown-content) {
	font-size: 12px !important;
	line-height: 1.4 !important;
}

.thinking-content :deep(p) {
	font-size: 12px !important;
	margin: 0;
}

/* In-chat PLAN checklist card — replaces the raw {"tasks":[...]} JSON in the
   thought-process box. Warm-clay tokens to match the app. */
/* Claude-style conversational plan line (replaces the numbered plan-card in chat). */
.plan-think {
	font-size: 14px;
	line-height: 1.6;
	color: #6B6154;
	font-style: italic;
	margin: 1px 0 4px;
}
/* ── HYBRID_CLAUDE_CHAT cosmetics (Items 2/4/5) ─────────────────────────── */
/* Item 2 — generic tool step: verb + mono chip + muted duration */
.cai-gen-step { display: inline-flex; align-items: center; gap: 7px; flex-wrap: wrap; }
.cai-gen-verb { font-weight: 500; color: #4A4038; }
.cai-mono-chip {
	font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
	font-size: 10.5px; line-height: 1.4;
	background: #F5F6F8; color: #7A5A44;
	border: 1px solid #E7EAEE; border-radius: 5px;
	padding: 0 5px; max-width: 220px; overflow: hidden;
	text-overflow: ellipsis; white-space: nowrap;
}
.cai-gen-dur { color: #A79C8E; font-variant-numeric: tabular-nums; }
/* Item 4 — heartbeat Stop control */
.cai-hb-stop {
	font-size: 10.5px; font-weight: 700; line-height: 1;
	color: #A8330F; background: #FBEFE4;
	border: 1px solid #E9CBB8; border-radius: 6px;
	padding: 2.5px 7px; margin-left: 6px; cursor: pointer;
	transition: background .12s, color .12s;
}
.cai-hb-stop:hover { background: #A8330F; color: #fff; border-color: #A8330F; }
/* Item 5 — right-panel rollup: collapsed step-by-step */
.cai-run-detail { margin: 0; }
.cai-run-summary {
	list-style: none; cursor: pointer; user-select: none;
	font-size: 10.5px; font-weight: 700; text-transform: uppercase;
	letter-spacing: .02em; color: #9aa1ac;
	padding: 2px 0 4px; display: flex; align-items: center; gap: 5px;
}
.cai-run-summary::-webkit-details-marker { display: none; }
.cai-run-summary::before {
	content: ''; width: 8px; height: 8px; flex: none;
	border-right: 2px solid #9aa1ac; border-bottom: 2px solid #9aa1ac;
	transform: rotate(-45deg); transition: transform .15s; margin-right: 2px;
}
details[open] > .cai-run-summary::before { transform: rotate(45deg); }
.plan-card {
	border: 1px solid #E7EAEE;
	background: #F5F6F8;
	border-radius: 10px;
	padding: 8px 10px;
	margin: 2px 0 4px;
}
.plan-card-head {
	display: flex;
	align-items: center;
	gap: 8px;
	margin-bottom: 5px;
}
.plan-card-title {
	font-size: 10px !important;
	font-weight: 700;
	letter-spacing: .05em;
	text-transform: uppercase;
	color: #6b6b6b;
}
.plan-card-count {
	font-size: 11px !important;
	font-weight: 600;
	color: #C2541E;
	font-variant-numeric: tabular-nums;
}
.plan-card-list { list-style: none; margin: 0; padding: 0; }
.plan-card-row {
	display: flex;
	align-items: flex-start;
	gap: 8px;
	padding: 3px 0;
}
.plan-card-row--run {
	border-inline-start: 2px solid #C2541E;
	margin-inline-start: -8px;
	padding-inline-start: 6px;
}
.plan-glyph {
	flex: none;
	width: 16px;
	height: 16px;
	display: grid;
	place-items: center;
	margin-top: 1px;
}
.plan-glyph--done { color: #3f9d5a; }
.plan-dot {
	width: 9px;
	height: 9px;
	border: 1.5px solid #b8ab9b;
	border-radius: 50%;
}
.plan-ring {
	width: 11px;
	height: 11px;
	border: 2px solid #C2541E;
	border-top-color: transparent;
	border-radius: 50%;
	animation: plan-spin .7s linear infinite;
}
.plan-card-text {
	flex: 1;
	font-size: 12px !important;
	line-height: 1.4;
	color: #4a4a4a;
}
.plan-card-row--run .plan-card-text {
	color: #1c1e22;
	font-weight: 600;
}
@keyframes plan-spin { to { transform: rotate(360deg); } }
@media (prefers-reduced-motion: reduce) {
	.plan-ring { animation: none; }
}

/* Tool execution - clear visual separation */
.tool-execution-container {
	margin: 8px 0;
}

/* Block content - assistant messages */
.block-content {
	margin-bottom: 4px;
	font-size: 13px;
}

/* Phase 4 — answer reads as the hero: larger, calmer line-height, serif
   headings + strong emphasis. Cosmetic; the small reasoning/thinking prose
   keeps its own .thinking-content sizing above. */
.markdown-wrapper :deep(.markdown-content) {
	@apply leading-relaxed;
	font-size: 15px;
	line-height: 1.7;
	color: #1f1d1a;
	/* Prevent layout thrashing during streaming */
	contain: content;
	content-visibility: auto;

	/* Paragraph spacing to match streaming text appearance */
	p {
		margin-bottom: 1em;
		unicode-bidi: plaintext;
	}
	p:last-child {
		margin-bottom: 0;
	}

	:where(h1, h2, h3, h4, h5, h6) {
		@apply font-bold mb-3 mt-6;
		font-family: 'Spectral', ui-serif, Georgia, serif;
		letter-spacing: -0.01em;
		unicode-bidi: plaintext;
	}

	h1 { @apply text-2xl; }
	h2 { @apply text-xl; }
	h3 { @apply text-lg; }

	/* Bold lead-ins pop a touch more than body weight. */
	strong, b { font-weight: 700; color: #15130f; }

	ul, ol { @apply ps-6 mb-4; unicode-bidi: plaintext; }
	ul { @apply list-disc; }
	ol { @apply list-decimal; }
	li { @apply mb-1.5; unicode-bidi: plaintext; }
	li > p:only-child,
	li > p:last-child { margin-bottom: 0; }

	/* Code blocks (fenced with ```) — always LTR regardless of surrounding direction */
	pre {
		@apply bg-gray-50 p-4 rounded-lg mb-4 overflow-x-auto;
		white-space: pre-wrap;
		word-wrap: break-word;
		direction: ltr;
		unicode-bidi: isolate;
		text-align: left;
	}
	pre code {
		/* Reset inline code styles for code blocks */
		background: none;
		padding: 0;
		border-radius: 0;
		font-size: 13px;
		line-height: 1.5;
		display: block;
		white-space: pre-wrap;
		word-wrap: break-word;
	}
	/* Inline code (single backticks) */
	code {
		@apply bg-gray-100 px-1.5 py-0.5 rounded font-mono;
		font-size: 12px;
		color: #374151;
		unicode-bidi: isolate;
		direction: ltr;
	}
	a { 
		@apply text-gray-900 no-underline relative;
		transition: color 0.15s ease;
	}
	a:hover {
		@apply text-gray-700;
	}
	a::before {
		content: '';
		position: absolute;
		left: -18px;
		top: 50%;
		transform: translateY(-50%);
		width: 14px;
		height: 14px;
		background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' fill='none' viewBox='0 0 24 24' stroke-width='1.5' stroke='%236b7280'%3E%3Cpath stroke-linecap='round' stroke-linejoin='round' d='M13.5 6H5.25A2.25 2.25 0 003 8.25v10.5A2.25 2.25 0 005.25 21h10.5A2.25 2.25 0 0018 18.75V10.5m-10.5 6L21 3m0 0h-5.25M21 3v5.25'/%3E%3C/svg%3E");
		background-size: contain;
		background-repeat: no-repeat;
		opacity: 0;
		transition: opacity 0.15s ease;
	}
	a:hover::before {
		opacity: 1;
	}
	blockquote { @apply border-l-4 border-gray-200 pl-4 italic my-4; unicode-bidi: plaintext; }
	table { @apply w-full border-collapse mb-4; unicode-bidi: plaintext; }
	table th, table td { @apply border border-gray-200 p-2 text-xs bg-white; unicode-bidi: plaintext; }
}



/* Compact mode (Excel add-in) — smaller text throughout */
.compact-messages .block-content {
	font-size: 13px;
}
.compact-messages .markdown-wrapper :deep(.markdown-content) {
	font-size: 13px;
}
.compact-messages .markdown-wrapper :deep(.markdown-content pre code) {
	font-size: 12px;
}
.compact-messages .markdown-wrapper :deep(.markdown-content code) {
	font-size: 12px;
}
.compact-messages .thinking-header {
	font-size: 11px;
}
.compact-messages .thinking-content,
.compact-messages .thinking-content :deep(*),
.compact-messages .thinking-content :deep(.markdown-content),
.compact-messages .thinking-content :deep(p) {
	font-size: 11px !important;
}
.compact-messages li {
	font-size: 13px;
}

@keyframes simple-ellipsis { 0% { content: '.'; } 33% { content: '..'; } 66% { content: '...'; } }
.simple-dots::after { content: '.'; display: inline-block; margin-top: 5px; animation: simple-ellipsis 1.5s infinite; font-weight: 400; font-size: 14px; color: #888; }

@keyframes shimmer {
	0% { background-position: -100% 0; }
	100% { background-position: 100% 0; }
}

@keyframes ellipsis {
	0% { content: 'Thinking.'; }
	33% { content: 'Thinking..'; }
	66% { content: 'Thinking...'; }
}

.dots::after {
	content: 'Thinking...';
	display: inline-block;
	background: linear-gradient(90deg, #888 0%, #999 25%, #ccc 50%, #999 75%, #888 100%);
	background-size: 200% 100%;
	-webkit-background-clip: text;
	background-clip: text;
	color: transparent;
	animation: shimmer 2s linear infinite, ellipsis 1s infinite;
	font-weight: 400;
	font-size: 12px;
	opacity: 1;
}

/* Add fade transitions */
.fade-enter-active,
.fade-leave-active {
	transition: opacity 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
	opacity: 0;
}

.fade-in {
    animation: fadeIn 0.6s ease-in;
}

@keyframes fadeIn {
    0% {
        opacity: 0;
        transform: translateY(10px);
    }
    100% {
        opacity: 1;
        transform: translateY(0);
    }
}

/* Minimal shimmer for reconnect banner */
.poll-shimmer {
	background: linear-gradient(90deg, #888 0%, #999 25%, #ccc 50%, #999 75%, #888 100%);
	background-size: 200% 100%;
	-webkit-background-clip: text;
	background-clip: text;
	color: transparent;
	animation: shimmer 2s linear infinite;
	font-weight: 400;
	opacity: 1;
}

/* =========================================================================
   DASHBOARD-FIRST NARROW CHAT DOCK (.dash-dock)
   Gated ONLY when dashboardFirst is active. Makes the ~360px dock content
   fit/wrap so the dock never scrolls left-right or clips text. All rules
   scoped under .dash-dock so chat-first (no ?focus=dashboard) is unchanged.
   Child message content is rendered by child components -> use :deep().
   ========================================================================= */

/* the whole chat pane + every descendant may shrink; never force horizontal
   scroll. Applies in BOTH the dashboard-first dock AND the chat-first split
   view so content always reflows to the panel width. */
.chat-pane,
.chat-pane :deep(*) {
	min-width: 0;
}
.chat-pane {
	overflow-x: hidden;
}

/* long words / URLs break instead of widening the pane */
.chat-pane :deep(p),
.chat-pane :deep(li),
.chat-pane :deep(a),
.chat-pane :deep(span),
.chat-pane :deep(.markdown-content),
.chat-pane :deep(.block-content),
.chat-pane :deep(code) {
	overflow-wrap: anywhere;
	word-break: break-word;
}

/* TABLES scroll inside their OWN block, never the pane */
.chat-pane :deep(table) {
	display: block;
	width: max-content;
	max-width: 100%;
	overflow-x: auto;
}

/* neutralize any fixed min-width on composer / message containers that
   would exceed the pane width */
.chat-pane :deep([class*="min-w-["]) {
	min-width: 0 !important;
}

/* dock header report title: ReportHeader's <h1> is a fixed w-[500px] which is
   wider than the dock -> force it to flex/shrink + truncate (ellipsis). */
.dash-dock :deep(header h1) {
	width: auto !important;
	min-width: 0;
	flex: 1 1 auto;
	overflow: hidden;
	white-space: nowrap;
	text-overflow: ellipsis;
}
.dash-dock :deep(header h1 input) {
	text-overflow: ellipsis;
}

/* follow-up chips stack vertically in the narrow dock, each chip auto-fits its
   text (left-aligned), capped at the column width and wrapping long questions
   onto multiple lines so nothing is ever clipped. */
.chat-pane :deep(.dock-followups) {
	flex-direction: column;
	align-items: flex-start;
}
.chat-pane :deep(.dock-followups > button) {
	width: auto;
	max-width: 100%;
	text-align: start;
	white-space: normal;
	overflow-wrap: anywhere;
	line-height: 1.35;
	border-radius: 14px;
}

/* Phase 1/2 — chat "thinking" + activity warm-up shimmer. Mirrors the
   dashboard-build skeleton's warm-clay moving-gradient idiom (DashboardSkeleton's
   .sk classes are component-scoped, so the keyframes are replicated locally here)
   so the chat skeleton reads as native. All motion is disabled under
   prefers-reduced-motion. */
.cai-sk-line,
.cai-sk-dot,
.cai-sk-chip {
	background: linear-gradient(90deg, #E7EAEE 25%, #f4f3ee 37%, #E7EAEE 63%);
	background-size: 400% 100%;
	animation: caiThinkSk 1.4s ease infinite;
	border-radius: 6px;
}
.cai-sk-line { height: 10px; }
.cai-sk-dot { border-radius: 9999px; }
.cai-sk-chip { display: inline-block; height: 22px; border-radius: 9999px; }
@keyframes caiThinkSk {
	0% { background-position: 100% 0; }
	100% { background-position: -100% 0; }
}

/* Claude-style live PLANNING / THINKING strip (replaces the old gray-bars
   skeleton). Warm design tokens only (accent #C2541E, ink #1c1e22, muted
   #6b7280, line #E7EAEE). Sits in the pre-first-content window. */
.cai-plan-strip {
	border: 1px solid #E7EAEE;
	background: #FBFBFC;
	border-radius: 14px;
	padding: 12px 14px;
	margin-bottom: 8px;
	display: flex;
	flex-direction: column;
	gap: 8px;
}
.cai-plan-strip-head { display: flex; align-items: center; gap: 8px; }
.cai-plan-spin {
	width: 13px; height: 13px; flex: none; border-radius: 9999px;
	border: 2px solid #E9C9B6; border-top-color: #C2541E;
	animation: caiPlanSpin 0.8s linear infinite;
}
.cai-plan-strip-title { font-size: 13px; font-weight: 600; color: #1c1e22; }
.cai-plan-strip-now { font-size: 12.5px; color: #6b7280; }
.cai-plan-strip-list { list-style: none; margin: 2px 0 0; padding: 0; display: flex; flex-direction: column; gap: 2px; }
.cai-plan-strip-row { display: flex; align-items: flex-start; gap: 10px; padding: 1px 0; }
.cai-plan-strip-num {
	width: 20px; height: 20px; flex: none; border-radius: 9999px;
	display: grid; place-items: center; font-size: 10.5px; font-weight: 700;
	border-width: 1px; border-style: solid;
}
.cai-plan-strip-runspin {
	width: 8px; height: 8px; border-radius: 9999px;
	border: 2px solid #C2541E; border-top-color: transparent;
	animation: caiPlanSpin 0.8s linear infinite;
}
.cai-plan-strip-text { font-size: 12.5px; color: #1c1e22; padding-top: 1px; line-height: 1.35; }
.cai-plan-strip-text--done { color: #9aa0aa; text-decoration: line-through; }
.cai-plan-strip-text--run { font-weight: 600; }
.cai-plan-strip-hint { font-size: 12px; color: #9aa0aa; font-style: italic; }
@keyframes caiPlanSpin { to { transform: rotate(360deg); } }

/* pending plan number badge gets a soft pulse while the run warms up */
.cai-plan-warm { animation: caiPlanWarm 1.4s ease-in-out infinite; }
@keyframes caiPlanWarm { 0%, 100% { opacity: 0.5; } 50% { opacity: 1; } }

/* Chat Stream v2 (chatStreamV2Enabled): clean single-line planning/thinking
   status on a connector rail — replaces the bordered .cai-plan-strip box.
   Accent #C2541E, connector line #E7EAEE, shimmer via .cc-shimmer. */
.cs2-status {
	display: flex;
	align-items: center;
	gap: 7px;
	margin: 2px 0 8px;
	padding-inline-start: 10px;
	border-inline-start: 1.5px solid #E7EAEE;
	font-size: 13px;
	line-height: 1.4;
}
.cs2-spark {
	width: 14px; height: 14px; flex: none; color: #C2541E;
	animation: caiPlanSpin 1.1s linear infinite;
}
.cs2-word { font-weight: 600; }
.cs2-now { font-size: 12.5px; }

/* HYBRID_STREAM_RESUME reconnecting chip */
.sr-reconnecting {
	display: inline-flex;
	align-items: center;
	gap: 6px;
	margin: 2px 0 8px;
	padding: 2px 9px;
	border-radius: 9999px;
	background: #FBF0E9;
	border: 1px solid #EDD9CD;
	color: #A8330F;
	font-size: 12px;
	line-height: 1.4;
}
.sr-reconnecting-dot {
	width: 7px; height: 7px; flex: none; border-radius: 9999px;
	background: #C2541E;
	animation: srReconnPulse 1s ease-in-out infinite;
}
@keyframes srReconnPulse { 0%, 100% { opacity: .35; } 50% { opacity: 1; } }

@media (prefers-reduced-motion: reduce) {
	.cai-sk-line, .cai-sk-dot, .cai-sk-chip, .cai-plan-warm,
	.cai-plan-spin, .cai-plan-strip-runspin, .cs2-spark, .sr-reconnecting-dot { animation: none !important; }
}

/* Inline step outputs (HYBRID_STEP_INLINE_OUTPUT) — Claude-Code-style trace: a
   terracotta rail of step rows, each with its own output card indented beneath.
   Warm tokens only (accent #C2541E, ink #262a30, muted #6b7280, line #E7EAEE). */
.sio-rail {
	border-inline-start: 2px solid #E7EAEE;
	margin-inline-start: 0.375rem;
}
.sio-item { position: relative; padding-inline-start: 1.25rem; margin-bottom: 2px; }
.sio-node {
	position: absolute;
	inset-inline-start: -6px;
	top: 11px;
	width: 11px;
	height: 11px;
	border-radius: 9999px;
	box-sizing: border-box;
}
.sio-node.sio-node-done { background: #C2541E; border: 2px solid #C2541E; }
.sio-node.sio-node-run {
	background: transparent; border: 2px solid #C2541E;
	animation: sioPulse 1.2s infinite;
}
.sio-node.sio-node-warn { background: #B5822F; border: 2px solid #B5822F; }
.sio-node.sio-node-err { background: #A8330F; border: 2px solid #A8330F; }
.sio-row {
	width: 100%;
	display: flex;
	align-items: center;
	gap: 8px;
	padding: 6px 8px;
	border-radius: 8px;
	text-align: start;
}
.sio-row:hover { background: #F5F6F8; }
.sio-title { font-weight: 500; font-size: 13.5px; }
.sio-badge {
	font-family: ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace;
	font-size: 10.5px; line-height: 1; color: #8A7B6C;
	background: #F1E9DE; border: 1px solid #E6DCCD; border-radius: 5px;
	padding: 2px 5px; white-space: nowrap;
}
.sio-pill {
	font-size: 10.5px; font-weight: 600; padding: 2px 6px; border-radius: 9999px;
	background: #FBF1E0; color: #B5822F;
}
.sio-why {
	padding: 0 8px 4px; font-size: 12px; color: #9aa0aa;
	font-style: italic; line-height: 1.35;
}
.sio-output { margin: 2px 8px 10px; }
.sio-spin { animation: sioSpin 1s linear infinite; }
@keyframes sioSpin { to { transform: rotate(360deg); } }
@keyframes sioPulse {
	0%, 100% { box-shadow: 0 0 0 0 rgba(194, 84, 30, 0.45); }
	50% { box-shadow: 0 0 0 5px rgba(194, 84, 30, 0); }
}
@media (prefers-reduced-motion: reduce) {
	.sio-spin, .sio-node.sio-node-run { animation: none; }
}
@media (prefers-color-scheme: dark) {
	:root[data-theme='dark'] .sio-rail { border-inline-start-color: #3A342C; }
	:root[data-theme='dark'] .sio-row:hover { background: #241F19; }
	:root[data-theme='dark'] .sio-badge { color: #B7A691; background: #2A241D; border-color: #3A342C; }
}

/* HYBRID_CHAT_WIDTH_TIERED — tiered chat width (additive, gated by .chat-tiered).
   The column widens to 1040 so DATA blocks (tables / charts / pre) breathe, while
   running PROSE keeps a readable ~65-75ch measure. OFF = class absent = no effect. */
.chat-tiered :deep(.markdown-content) { max-width: 1040px; }
.chat-tiered :deep(.markdown-content p),
.chat-tiered :deep(.markdown-content ul),
.chat-tiered :deep(.markdown-content ol),
.chat-tiered :deep(.markdown-content blockquote),
.chat-tiered :deep(.markdown-content h1),
.chat-tiered :deep(.markdown-content h2),
.chat-tiered :deep(.markdown-content h3),
.chat-tiered :deep(.markdown-content h4),
.chat-tiered :deep(.markdown-content h5),
.chat-tiered :deep(.markdown-content h6) { max-width: 720px; }
/* data-shaped children fill the full widened track */
.chat-tiered :deep(.markdown-content table),
.chat-tiered :deep(.markdown-content pre),
.chat-tiered :deep(.markdown-content img) { max-width: 100%; }
</style>



