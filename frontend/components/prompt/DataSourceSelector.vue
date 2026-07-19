<template>
    <div class="inline-block relative" ref="containerRef">
        <!-- tabbed: 'fixed' strategy so the panel escapes the composer context bar's
             overflow-x-auto clip (absolute would be clipped invisible). -->
        <!-- tabbed: drop the default `overflow-hidden` on the panel so the
             Connect-plugins floating flyout card can extend past the panel edge. -->
        <UPopover :popper="tabbed ? { strategy: 'fixed', placement: 'bottom-start', offset: [0,8] } : { strategy: 'absolute', placement: 'bottom-start', offset: [0,8] }" :ui="tabbed ? { base: 'overflow-visible focus:outline-none relative' } : undefined">
            <!-- SINGLE trigger root (UPopover binds the popover click to ONE slot root;
                 a v-if/v-else pair would leave the trigger wired to a comment node).
                 Tabbed mode swaps only the button CONTENT via the #trigger slot. -->
            <UTooltip :text="tabbed ? '' : (isCompactFinal ? dataTooltip : '')" :popper="{ strategy: 'fixed', placement: 'bottom-start' }">
                <button
                    :class="tabbed ? 'inline-flex items-center gap-1.5 whitespace-nowrap text-gray-700 hover:text-gray-900 disabled:opacity-60' : 'inline-flex items-center text-gray-500 hover:text-gray-900 hover:bg-gray-50 rounded-md p-2 text-xs'"
                    :disabled="isLoading"
                >
                    <slot v-if="tabbed" name="trigger"><span class="text-xs font-semibold">Plugins</span></slot>
                    <span v-else-if="isLoading" class="flex items-center">
                        <Spinner class="w-4 h-4 text-gray-400 animate-spin" />
                    </span>
                    <span v-else-if="selectedStudio" class="flex items-center">
                        <span class="text-sm leading-none">{{ selectedStudio.avatar || '🎬' }}</span>
                        <span v-if="!isCompactFinal" class="ms-1 text-xs truncate max-w-[120px]">{{ selectedStudio.name }}</span>
                    </span>
                    <span v-else-if="(isAutoMode || STUDIOS_ONLY) && internalSelectedDataSources.length === 0" class="flex items-center">
                        <Icon name="heroicons-bolt" class="h-4 w-4" />
                        <span v-if="!isCompactFinal" class="ms-1 text-xs">Auto</span>
                    </span>
                    <span v-else-if="internalSelectedDataSources.length > 0" class="flex items-center">
                        <template v-if="isCompactFinal">
                            <!-- Compact: show only first icon (connector logo when known) -->
                            <img v-if="dsLogo(internalSelectedDataSources[0])" :src="dsLogo(internalSelectedDataSources[0])" :alt="dsLabel(internalSelectedDataSources[0])" class="h-4 w-4 object-contain" />
                            <DataSourceIcon v-else :type="internalSelectedDataSources[0].type" class="h-4" />
                        </template>
                        <template v-else>
                            <!-- Non-compact: show stacked icons (connector logo when known) -->
                            <div class="flex -space-x-1">
                                <template v-for="ds in internalSelectedDataSources.slice(0, 3)" :key="ds.id">
                                    <img v-if="dsLogo(ds)" :src="dsLogo(ds)" :alt="dsLabel(ds)" class="h-4 w-4 ring-1 ring-white rounded flex-shrink-0 object-contain bg-white" />
                                    <DataSourceIcon v-else :type="ds.type" class="h-4 ring-1 ring-white rounded flex-shrink-0" />
                                </template>
                            </div>
                            <span v-if="internalSelectedDataSources.length > 3" class="ms-1 text-[10px] text-gray-400">
                                +{{ internalSelectedDataSources.length - 3 }}
                            </span>
                        </template>
                    </span>
                    <span v-else class="flex items-center">
                        <AgentIcon class="h-4 w-4" />
                    </span>
                </button>
            </UTooltip>
            <template #panel="{ close }">
                <div class="text-xs rounded-xl" :class="tabbed ? 'p-1.5 w-auto max-w-[92vw]' : 'p-2 max-h-64 overflow-y-auto w-max min-w-[260px] max-w-[420px]'">
                    <div v-if="isLoading" class="flex items-center justify-center py-6 text-gray-500 space-x-2">
                        <Spinner class="w-4 h-4 text-gray-400 animate-spin" />
                        <span>Loading data sources…</span>
                    </div>

                    <!-- ═══ MENU PLUGINS PICKER — two columns: root + right flyout (Codex) ═══ -->
                    <template v-else-if="tabbed">
                      <div class="flex items-start gap-1.5">
                        <!-- ═ LEFT COLUMN: search + root/search-results ═ -->
                        <div class="w-[232px] flex-shrink-0">
                        <!-- Search -->
                        <div class="flex items-center gap-1.5 px-2 py-1.5 mb-1.5 rounded-lg bg-[#F5F6F8] border border-[#E7EAEE]">
                            <Icon name="heroicons-magnifying-glass" class="w-3 h-3 text-gray-400 shrink-0" />
                            <input v-model="pluginSearch" type="text" placeholder="Search plugins…" class="bg-transparent outline-none text-[12px] w-full text-gray-800 placeholder-gray-400" />
                        </div>

                        <!-- SEARCH MODE: flat results across everything -->
                        <template v-if="pluginSearching">
                            <div v-for="s in filteredStudios" :key="'s'+s.id" class="px-2 py-1.5 rounded hover:bg-gray-50 cursor-pointer flex items-center justify-between" @click="selectStudio(s)">
                                <div class="flex items-center min-w-0"><span class="w-6 h-6 rounded-lg bg-[#6C5CE0] text-white text-[10px] font-bold flex items-center justify-center flex-shrink-0">{{ (s.name || '?').slice(0,2).toUpperCase() }}</span><span class="ms-2 text-[12px] truncate">{{ s.name }}</span></div>
                                <Icon v-if="internalSelectedStudioId === s.id" name="heroicons-check" class="w-4 h-4 text-[#C2541E] flex-shrink-0" />
                            </div>
                            <div v-for="ds in filteredDataAgents" :key="'d'+ds.id" class="px-2 py-1.5 rounded hover:bg-gray-50 cursor-pointer flex items-center justify-between" @click="() => { toggleDataSource(ds); }">
                                <div class="flex items-center min-w-0">
                                    <img v-if="dsLogo(ds)" :src="dsLogo(ds)" :alt="dsLabel(ds)" class="h-4 w-4 flex-shrink-0 object-contain" />
                                    <DataSourceIcon v-else :type="ds.type" class="h-4 flex-shrink-0" />
                                    <span class="ms-2 text-[12px] truncate">{{ dsLabel(ds) }}</span>
                                    <span v-if="isBiSource(ds)" class="ms-2 flex-shrink-0 text-[9px] font-bold text-[#B4772E] bg-[#F6ECDD] rounded px-1 py-0.5">BI</span>
                                </div>
                                <Icon v-if="!autoActive && isSelected(ds)" name="heroicons-check" class="w-4 h-4 text-[#C2541E] flex-shrink-0" />
                            </div>
                            <div v-for="ds in connectorConnectables" :key="'c'+ds.id" class="px-2 py-1.5 rounded hover:bg-gray-50 cursor-pointer flex items-center justify-between gap-2" @click="openCredentialsModal(ds)">
                                <div class="flex items-center min-w-0"><DataSourceIcon :type="ds.type" class="h-4 flex-shrink-0" /><span class="ms-2 text-[12px] truncate">{{ ds.name }}</span></div>
                                <span class="flex-shrink-0 inline-flex items-center gap-1 px-2 py-0.5 text-[11px] text-[#C2541E] bg-[#F5F6F8] border border-[#E8C9B5] rounded-md"><Icon name="heroicons-plus" class="w-3 h-3" /> Connect</span>
                            </div>
                            <div v-if="!filteredStudios.length && !filteredDataAgents.length && !connectorConnectables.length" class="px-2 py-3 text-center text-gray-400 text-[12px]">No matches</div>
                        </template>

                        <!-- FLAT MENU MODE (HYBRID_PICKER_FLAT) — one scannable column: Auto,
                             agents + data agents with colored icons, then a Connect footer. -->
                        <template v-else-if="pickerFlatOn">
                            <div class="px-2 py-1.5 rounded-md hover:bg-gray-100 cursor-pointer flex items-center gap-2.5" @click="selectAuto()">
                                <span class="w-5 h-5 rounded-md bg-[#EEE9FB] text-[#6C5CE0] flex items-center justify-center flex-shrink-0"><Icon name="heroicons-bolt" class="w-3 h-3" /></span>
                                <span class="text-[12.5px] text-gray-800 truncate">Auto — Lead Agent</span>
                                <Icon v-if="autoActive && !internalSelectedStudioId" name="heroicons-check" class="w-4 h-4 text-[#C2541E] ms-auto flex-shrink-0" />
                            </div>
                            <div class="my-1 border-t border-gray-100" />
                            <div class="max-h-72 overflow-y-auto">
                                <div v-for="a in flatAgents" :key="a.kind + a.id" class="px-2 py-1.5 rounded-md hover:bg-gray-100 cursor-pointer flex items-center gap-2.5" @click="pickInline(a)">
                                    <img v-if="a.kind === 'bucket' && a.logo" :src="a.logo" class="w-5 h-5 rounded-md object-contain flex-shrink-0" />
                                    <span v-else class="w-5 h-5 rounded-md flex items-center justify-center flex-shrink-0" :class="a.kind === 'studio' ? 'bg-[#E6F0FA] text-[#2C6EB5]' : 'bg-[#E7F6EE] text-[#1F9D57]'">
                                        <Icon :name="a.kind === 'studio' ? 'heroicons-document-text' : 'heroicons-circle-stack'" class="w-3 h-3" />
                                    </span>
                                    <span class="text-[12.5px] text-gray-800 truncate">{{ a.name }}</span>
                                    <span v-if="a.kind === 'bucket' && a.ids.length > 1" class="ms-0.5 flex-shrink-0 text-[11px] text-gray-400">· {{ a.ids.length }}</span>
                                    <span v-if="a.kind === 'bucket' && a.bi" class="ms-1 flex-shrink-0 text-[9px] font-bold text-[#B4772E] bg-[#F6ECDD] rounded px-1 py-0.5">BI</span>
                                    <Icon v-if="inlineSelected(a)" name="heroicons-check" class="w-4 h-4 text-[#C2541E] ms-auto flex-shrink-0" />
                                </div>
                                <div v-if="!flatAgents.length" class="px-2 py-2 text-center text-gray-400 text-[12px]">No agents yet</div>
                            </div>
                            <div class="my-1 border-t border-gray-100" />
                            <!-- Connect plugins → separate FLOATING card anchored to this row
                                 (ChatGPT-Work style): offset down-right, own border+shadow;
                                 grows down, or up when the row sits near the viewport bottom. -->
                            <div class="relative">
                                <div class="px-2 py-1.5 rounded-md cursor-pointer flex items-center gap-2.5 text-gray-700 text-[12.5px]" :class="flatConnectOpen ? 'bg-[#F5F6F8]' : 'hover:bg-gray-100'" @click="toggleFlatConnect($event)" @mouseenter="toggleFlatConnect($event, true)">
                                    <span class="w-5 h-5 rounded-md bg-[#E8F0FE] text-[#3B7AF0] flex items-center justify-center flex-shrink-0"><Icon name="heroicons-puzzle-piece" class="w-3 h-3" /></span>
                                    <span class="truncate">Connect plugins</span>
                                    <Icon name="heroicons-chevron-right" class="w-4 h-4 text-gray-400 ms-auto flex-shrink-0" />
                                </div>
                                <div v-if="flatConnectOpen" class="absolute z-[60] w-[248px] rounded-xl border border-gray-200 bg-white shadow-xl p-1.5" :class="flatConnectUp ? 'bottom-0' : 'top-0'" style="inset-inline-start: calc(100% + 14px)">
                                    <div class="flex items-center gap-1.5 px-2 py-1 mb-1 rounded-md bg-[#F5F6F8] border border-[#E7EAEE]">
                                        <Icon name="heroicons-magnifying-glass" class="w-3 h-3 text-gray-400 shrink-0" />
                                        <input v-model="flatConnectQuery" type="text" placeholder="Search plugins…" class="bg-transparent outline-none text-[11px] w-full text-gray-800 placeholder-gray-400" />
                                    </div>
                                    <div class="max-h-56 overflow-y-auto">
                                        <div v-for="ds in flatConnectables" :key="ds.id" class="px-2 py-1.5 rounded-md hover:bg-gray-100 cursor-pointer flex items-center justify-between gap-2" @click="openCredentialsModal(ds)">
                                            <div class="flex items-center min-w-0">
                                                <DataSourceIcon :type="ds.type" class="h-4 flex-shrink-0" />
                                                <span class="ms-2 text-[12px] truncate">{{ ds.name }}</span>
                                                <span v-if="isBiSource(ds)" class="ms-2 flex-shrink-0 text-[9px] font-bold text-[#B4772E] bg-[#F6ECDD] rounded px-1 py-0.5">BI</span>
                                            </div>
                                            <span class="flex-shrink-0 w-5 h-5 rounded-md hover:bg-[#F4E5DA] text-[#C2541E] flex items-center justify-center" :title="isBiSource(ds) ? 'Sign in' : 'Connect'">
                                                <Spinner v-if="connectingId === ds.id" class="w-3 h-3" />
                                                <Icon v-else :name="isBiSource(ds) ? 'heroicons-key' : 'heroicons-plus'" class="w-3.5 h-3.5" />
                                            </span>
                                        </div>
                                        <div v-if="!flatConnectables.length" class="px-2 py-2 text-center text-gray-400 text-[12px]">{{ flatConnectQuery ? 'No matches' : 'All plugins connected' }}</div>
                                    </div>
                                    <div class="my-1 border-t border-gray-100" />
                                    <NuxtLink to="/plugins" class="px-2 py-1.5 rounded-md hover:bg-gray-100 cursor-pointer flex items-center gap-2 text-gray-700 text-[12px]" @click="close && close()">
                                        <span class="truncate">Browse all plugins</span>
                                        <Icon name="heroicons-arrow-top-right-on-square" class="w-3.5 h-3.5 text-gray-400 ms-auto flex-shrink-0" />
                                    </NuxtLink>
                                </div>
                            </div>
                        </template>

                        <!-- MENU MODE: compact root rows + RIGHT-SIDE flyout column (Codex) -->
                        <template v-else>
                            <!-- ═ INLINE DATA AGENTS (HYBRID_INLINE_AGENTS) — flat, always on top ═ -->
                            <template v-if="inlineAgentsOn && inlineAgents.length">
                                <div
                                    v-for="a in inlineAgents"
                                    :key="a.kind + a.id"
                                    class="px-2 py-1 rounded-md hover:bg-gray-100 cursor-pointer flex items-center gap-2.5"
                                    @click="pickInline(a)"
                                >
                                    <span class="w-4 h-4 rounded-md flex items-center justify-center flex-shrink-0"
                                        :class="a.kind === 'studio' ? 'bg-[#FBEFE4] text-[#C2541E]' : 'bg-[#E7F6EE] text-[#1F9D57]'">
                                        <Icon :name="a.kind === 'studio' ? 'heroicons-squares-2x2' : 'heroicons-circle-stack'" class="w-3 h-3" />
                                    </span>
                                    <span class="text-[12px] text-gray-800 truncate">{{ a.name }}</span>
                                    <Icon v-if="inlineSelected(a)" name="heroicons-check" class="w-4 h-4 text-[#C2541E] ms-auto flex-shrink-0" />
                                </div>
                                <div class="my-1 border-t border-gray-100" />
                            </template>

                            <!-- ═ ROOT — compact single-line rows; each opens a right column ═ -->
                            <div class="px-2 py-1 rounded-md hover:bg-gray-100 cursor-pointer flex items-center gap-2.5" @click="selectAuto()">
                                <span class="w-4 h-4 rounded-md bg-[#EEE9FB] text-[#6C5CE0] flex items-center justify-center flex-shrink-0"><Icon name="heroicons-bolt" class="w-3 h-3" /></span>
                                <span class="text-[12px] text-gray-800 truncate">Auto — Lead Agent</span>
                                <Icon v-if="autoActive && !internalSelectedStudioId" name="heroicons-check" class="w-4 h-4 text-[#C2541E] ms-auto flex-shrink-0" />
                            </div>
                            <div class="my-1 border-t border-gray-100" />
                            <div class="px-2 py-1 rounded-md cursor-pointer flex items-center gap-2.5" :class="pluginOpenSub === 'agent' ? 'bg-[#F5F6F8]' : 'hover:bg-gray-100'" @click="togglePluginSub('agent')" @mouseenter="pluginOpenSub = 'agent'">
                                <span class="w-4 h-4 rounded-md bg-[#EEE9FB] text-[#6C5CE0] flex items-center justify-center flex-shrink-0"><Icon name="heroicons-user-group" class="w-3 h-3" /></span>
                                <span class="text-[12px] text-gray-800 truncate">@ Agent</span>
                                <Icon name="heroicons-chevron-right" class="w-4 h-4 text-gray-400 ms-auto flex-shrink-0" />
                            </div>
                            <div class="px-2 py-1 rounded-md cursor-pointer flex items-center gap-2.5" :class="pluginOpenSub === 'data' ? 'bg-[#F5F6F8]' : 'hover:bg-gray-100'" @click="togglePluginSub('data')" @mouseenter="pluginOpenSub = 'data'">
                                <span class="w-4 h-4 rounded-md bg-[#E7F6EE] text-[#1F9D57] flex items-center justify-center flex-shrink-0"><Icon name="heroicons-circle-stack" class="w-3 h-3" /></span>
                                <span class="text-[12px] text-gray-800 truncate">@ Data Agent</span>
                                <span v-if="!autoActive && internalSelectedDataSources.length" class="ms-auto text-[10px] font-bold text-gray-500 bg-[#E7EAEE] rounded-full px-1.5 py-0.5 flex-shrink-0">{{ internalSelectedDataSources.length }}</span>
                                <Icon name="heroicons-chevron-right" class="w-4 h-4 text-gray-400 flex-shrink-0" :class="!autoActive && internalSelectedDataSources.length ? 'ms-1' : 'ms-auto'" />
                            </div>
                            <div class="px-2 py-1 rounded-md cursor-pointer flex items-center gap-2.5" :class="pluginOpenSub === 'conn' ? 'bg-[#F5F6F8]' : 'hover:bg-gray-100'" @click="togglePluginSub('conn')" @mouseenter="pluginOpenSub = 'conn'">
                                <span class="w-4 h-4 rounded-md bg-[#E8F0FE] text-[#3B7AF0] flex items-center justify-center flex-shrink-0"><Icon name="heroicons-puzzle-piece" class="w-3 h-3" /></span>
                                <span class="text-[12px] text-gray-800 truncate">@ Connector</span>
                                <Icon name="heroicons-chevron-right" class="w-4 h-4 text-gray-400 ms-auto flex-shrink-0" />
                            </div>
                        </template>
                        </div>

                        <!-- ═ RIGHT COLUMN: flyout as a flex sibling (not absolute → not clipped).
                             Header shows the count, a filter box appears past 4 items, and the
                             list scrolls (~4 rows) with the selected pinned to the top. ═ -->
                        <div v-if="pluginOpenSub && !pluginSearching && !pickerFlatOn" class="w-[224px] flex-shrink-0 self-stretch border-s border-gray-100 ps-1.5 flex flex-col">
                                <!-- @ Agent -->
                                <template v-if="pluginOpenSub === 'agent'">
                                    <div class="px-2 py-1 text-[10px] uppercase tracking-wide text-gray-400 font-semibold flex-shrink-0">Agents · {{ filteredStudios.length }} · pick one to lead</div>
                                    <div v-if="filteredStudios.length > 4" class="flex items-center gap-1.5 px-2 py-1 mb-1 mx-1 rounded-md bg-[#F5F6F8] border border-[#E7EAEE] flex-shrink-0">
                                        <Icon name="heroicons-magnifying-glass" class="w-3 h-3 text-gray-400 shrink-0" />
                                        <input v-model="subQuery" type="text" placeholder="Filter agents…" class="bg-transparent outline-none text-[11px] w-full text-gray-800 placeholder-gray-400" />
                                    </div>
                                    <div class="max-h-56 overflow-y-auto">
                                        <div v-for="s in subStudios" :key="s.id" class="px-2 py-1 rounded-md hover:bg-gray-100 cursor-pointer flex items-center justify-between" @click="selectStudio(s)">
                                            <div class="flex items-center min-w-0"><span class="w-4 h-4 rounded-md bg-[#6C5CE0] text-white text-[9px] font-bold flex items-center justify-center flex-shrink-0">{{ (s.name || '?').slice(0,2).toUpperCase() }}</span><span class="ms-2 text-[12px] truncate">{{ s.name }}</span></div>
                                            <Icon v-if="internalSelectedStudioId === s.id" name="heroicons-check" class="w-4 h-4 text-[#C2541E] flex-shrink-0" />
                                        </div>
                                        <div v-if="!subStudios.length" class="px-2 py-2 text-center text-gray-400 text-[12px]">{{ subQuery ? 'No matches' : 'No studio agents yet' }}</div>
                                    </div>
                                    <NuxtLink to="/studios" class="px-2 py-1.5 mt-1 rounded-md hover:bg-gray-100 cursor-pointer flex items-center gap-2 text-[#C2541E] text-[12px] font-semibold flex-shrink-0" @click="close && close()">
                                        <Icon name="heroicons-plus" class="w-3 h-3" /> Build an agent in Studio
                                    </NuxtLink>
                                </template>
                                <!-- @ Data Agent -->
                                <template v-else-if="pluginOpenSub === 'data'">
                                    <div class="px-2 py-1 text-[10px] uppercase tracking-wide text-gray-400 font-semibold flex-shrink-0">Data agents · {{ filteredDataAgents.length }} · pick any</div>
                                    <div v-if="(filteredDataAgents.length + biConnectables.length) > 4" class="flex items-center gap-1.5 px-2 py-1 mb-1 mx-1 rounded-md bg-[#F5F6F8] border border-[#E7EAEE] flex-shrink-0">
                                        <Icon name="heroicons-magnifying-glass" class="w-3 h-3 text-gray-400 shrink-0" />
                                        <input v-model="subQuery" type="text" placeholder="Filter data agents…" class="bg-transparent outline-none text-[11px] w-full text-gray-800 placeholder-gray-400" />
                                    </div>
                                    <div class="px-2 py-1 rounded-md hover:bg-gray-100 cursor-pointer flex items-center justify-between flex-shrink-0" @click="selectAuto()">
                                        <div class="flex items-center min-w-0"><span class="w-4 h-4 rounded-md bg-[#FBF0E7] text-[#C2541E] flex items-center justify-center flex-shrink-0"><Icon name="heroicons-bolt" class="w-3 h-3" /></span><span class="ms-2 text-[12px]">All data · Auto</span></div>
                                        <Icon v-if="autoActive" name="heroicons-check" class="w-4 h-4 text-[#C2541E] flex-shrink-0" />
                                    </div>
                                    <div class="my-1 border-t border-gray-100 flex-shrink-0" />
                                    <div class="max-h-52 overflow-y-auto">
                                        <div v-for="ds in subDataAgents" :key="ds.id" class="px-2 py-1 rounded-md hover:bg-gray-100 cursor-pointer flex items-center justify-between" @click="() => { toggleDataSource(ds); }">
                                            <div class="flex items-center min-w-0">
                                                <img v-if="dsLogo(ds)" :src="dsLogo(ds)" :alt="dsLabel(ds)" class="h-4 w-4 flex-shrink-0 object-contain" />
                                                <DataSourceIcon v-else :type="ds.type" class="h-4 flex-shrink-0" />
                                                <span class="ms-2 text-[12px] truncate">{{ dsLabel(ds) }}</span>
                                                <span v-if="isBiSource(ds)" class="ms-2 flex-shrink-0 text-[9px] font-bold text-[#B4772E] bg-[#F6ECDD] rounded px-1 py-0.5">BI</span>
                                            </div>
                                            <Icon v-if="!autoActive && isSelected(ds)" name="heroicons-check" class="w-4 h-4 text-[#C2541E] flex-shrink-0" />
                                        </div>
                                        <div v-for="ds in subBiConnectables" :key="ds.id" class="px-2 py-1 rounded-md hover:bg-gray-100 cursor-pointer flex items-center justify-between gap-2" @click="openCredentialsModal(ds)">
                                            <div class="flex items-center min-w-0"><DataSourceIcon :type="ds.type" class="h-4 flex-shrink-0 opacity-50" /><span class="ms-2 text-[12px] truncate opacity-60">{{ ds.name }}</span><span class="ms-2 flex-shrink-0 text-[9px] font-bold text-[#B4772E] bg-[#F6ECDD] rounded px-1 py-0.5">BI</span></div>
                                            <span class="flex-shrink-0 inline-flex items-center gap-1 px-2 py-0.5 text-[11px] text-[#C2541E] bg-[#F5F6F8] border border-[#E8C9B5] rounded-md"><Icon name="heroicons-key" class="w-3 h-3" /> Sign in</span>
                                        </div>
                                        <div v-if="!subDataAgents.length && !subBiConnectables.length" class="px-2 py-2 text-center text-gray-400 text-[12px]">{{ subQuery ? 'No matches' : 'No data agents yet' }}</div>
                                    </div>
                                </template>
                                <!-- @ Connector -->
                                <template v-else-if="pluginOpenSub === 'conn'">
                                    <div class="px-2 py-1 text-[10px] uppercase tracking-wide text-gray-400 font-semibold flex-shrink-0">Connectors · {{ connectorConnectables.length }}</div>
                                    <div v-if="connectorConnectables.length > 4" class="flex items-center gap-1.5 px-2 py-1 mb-1 mx-1 rounded-md bg-[#F5F6F8] border border-[#E7EAEE] flex-shrink-0">
                                        <Icon name="heroicons-magnifying-glass" class="w-3 h-3 text-gray-400 shrink-0" />
                                        <input v-model="subQuery" type="text" placeholder="Filter connectors…" class="bg-transparent outline-none text-[11px] w-full text-gray-800 placeholder-gray-400" />
                                    </div>
                                    <div class="max-h-56 overflow-y-auto">
                                        <div v-for="ds in subConnectors" :key="ds.id" class="px-2 py-1 rounded-md hover:bg-gray-100 cursor-pointer flex items-center justify-between gap-2" @click="openCredentialsModal(ds)">
                                            <div class="flex items-center min-w-0"><DataSourceIcon :type="ds.type" class="h-4 flex-shrink-0" /><span class="ms-2 text-[12px] truncate">{{ ds.name }}</span></div>
                                            <span class="flex-shrink-0 inline-flex items-center gap-1 px-2 py-0.5 text-[11px] text-[#C2541E] bg-[#F5F6F8] border border-[#E8C9B5] rounded-md"><Icon name="heroicons-plus" class="w-3 h-3" /> Connect</span>
                                        </div>
                                        <div v-if="!subConnectors.length" class="px-2 py-2 text-center text-gray-400 text-[12px]">{{ subQuery ? 'No matches' : 'All connectors added' }}</div>
                                    </div>
                                    <NuxtLink to="/agents" class="px-2 py-1.5 mt-1 rounded-md hover:bg-gray-100 cursor-pointer flex items-center gap-2 text-[#C2541E] text-[12px] font-semibold flex-shrink-0" @click="close && close()">
                                        <Icon name="heroicons-arrow-top-right-on-square" class="w-3 h-3" /> Manage connectors
                                    </NuxtLink>
                                </template>
                            </div>

                        </div>
                    </template>

                    <template v-else>
                        <div v-if="(!STUDIOS_ONLY && visibleDataSources.length === 0 && connectableDataSources.length === 0 && studios.length === 0)" class="text-center text-gray-500 py-4">
                            No data sources found
                        </div>
                        <template v-else>
                            <!-- Auto — let the agent auto-select the right studio/sources
                                 for the question (no manual pin). Active when no studio
                                 is chosen. Always shown in Studios-only mode. -->
                            <template v-if="STUDIOS_ONLY">
                                <div class="px-2 pt-1 pb-1 text-[10px] uppercase tracking-wide text-gray-400 font-semibold">Context</div>
                                <div
                                    class="px-2 py-1.5 rounded hover:bg-gray-50 cursor-pointer flex items-center justify-between"
                                    @click="selectAuto()"
                                >
                                    <div class="flex items-center">
                                        <Icon name="heroicons-bolt" class="h-4 w-4 text-gray-500 me-2" />
                                        <span class="text-[13px]">Auto</span>
                                        <span class="ms-2 text-[11px] text-gray-400">picks for you</span>
                                    </div>
                                    <Icon v-if="!internalSelectedStudioId && autoActive" name="heroicons-check" class="w-4 h-4 text-[#C2541E] flex-shrink-0" />
                                </div>
                                <div class="my-1 border-t border-gray-100" />
                            </template>

                            <!-- Studios (hybrid Studios): wrap Data Agents with persona +
                                 grounded scope. Picking one is exclusive. Hidden when the
                                 feature is off (backend returns no studios). -->
                            <template v-if="studios.length > 0">
                                <div class="px-2 pt-1 pb-1 text-[10px] uppercase tracking-wide text-gray-400 font-semibold">Agent Studios</div>
                                <div
                                    v-for="s in studios"
                                    :key="s.id"
                                    class="px-2 py-1.5 rounded hover:bg-gray-50 cursor-pointer flex items-center justify-between"
                                    @click="selectStudio(s)"
                                    @mouseenter="onStudioHover(s, $event)"
                                    @mouseleave="onDataSourceHoverLeave()"
                                >
                                    <div class="flex items-center min-w-0">
                                        <span class="text-sm leading-none">{{ s.avatar || '🎬' }}</span>
                                        <span class="ms-2 text-[13px] truncate">{{ s.name }}</span>
                                    </div>
                                    <Icon v-if="internalSelectedStudioId === s.id" name="heroicons-check" class="w-4 h-4 text-[#C2541E] flex-shrink-0" />
                                </div>
                                <NuxtLink
                                    v-if="STUDIOS_ONLY"
                                    to="/studios"
                                    class="px-2 py-1.5 rounded hover:bg-gray-50 cursor-pointer flex items-center text-gray-400 hover:text-gray-600"
                                >
                                    <Icon name="heroicons-plus" class="w-4 h-4 me-2" />
                                    <span class="text-[13px]">New Agent Studio</span>
                                </NuxtLink>
                                <div class="my-1 border-t border-gray-100" />
                            </template>

                            <!-- No studios yet: still offer to create one (Auto stays above) -->
                            <NuxtLink
                                v-if="STUDIOS_ONLY && studios.length === 0"
                                to="/studios"
                                class="px-2 py-1.5 rounded hover:bg-gray-50 cursor-pointer flex items-center text-gray-400 hover:text-gray-600"
                            >
                                <Icon name="heroicons-plus" class="w-4 h-4 me-2" />
                                <span class="text-[13px]">New Agent Studio</span>
                            </NuxtLink>

                            <!-- Data Agents: selectable directly (alongside Studios). Auto
                                 is already shown above, so no duplicate here. -->
                            <template v-if="visibleDataSources.length > 0">
                                <div class="my-1 border-t border-gray-100" />
                                <div class="px-2 pt-1 pb-1 text-[10px] uppercase tracking-wide text-gray-400 font-semibold">Data Agents</div>
                                <div
                                    v-for="ds in visibleDataSources"
                                    :key="ds.id"
                                    class="px-2 py-1.5 rounded hover:bg-gray-50 cursor-pointer flex items-center justify-between"
                                    @click="() => { toggleDataSource(ds); }"
                                    @mouseenter="onDataSourceHover(ds.id, $event)"
                                    @mouseleave="onDataSourceHoverLeave()"
                                >
                                    <div class="flex items-center min-w-0">
                                        <img v-if="dsLogo(ds)" :src="dsLogo(ds)" :alt="dsLabel(ds)" class="h-4 w-4 flex-shrink-0 object-contain" />
                                        <DataSourceIcon v-else :type="ds.type" class="h-4 flex-shrink-0" />
                                        <span class="ms-2 text-[13px] truncate">{{ dsLabel(ds) }}</span>
                                        <!-- Non-published agents only reach here for managers; flag
                                             them so it's clear they aren't live for consumers yet. -->
                                        <span
                                            v-if="ds.publish_status && ds.publish_status !== 'published'"
                                            :class="['ms-2 flex-shrink-0 text-[10px] rounded border px-1 py-0.5', publishStatusBadgeClass(ds.publish_status)]"
                                        >{{ publishStatusLabel(ds.publish_status) }}</span>
                                        <!-- Running via the connection's system (service principal) creds -->
                                        <span
                                            v-if="isServiceAccount(ds)"
                                            class="ms-2 flex-shrink-0 text-[10px] text-gray-400 border border-gray-200 rounded px-1 py-0.5"
                                        >Service account</span>
                                    </div>
                                    <div class="flex items-center gap-1.5 flex-shrink-0">
                                        <!-- Readiness pill: green = synced tables, red = connected but empty -->
                                        <span
                                            v-if="readyState(ds).kind !== 'unknown'"
                                            :class="[
                                                'inline-flex items-center gap-1 text-[10px] rounded-full px-1.5 py-0.5 flex-shrink-0',
                                                readyState(ds).kind === 'ready'
                                                    ? 'bg-[#EBF6EF] text-[#3f9e6a]'
                                                    : 'bg-[#FBEAE5] text-[#C2541E]'
                                            ]"
                                        >
                                            <span
                                                :class="['w-1.5 h-1.5 rounded-full', readyState(ds).kind === 'ready' ? 'bg-[#3f9e6a]' : 'bg-[#C2541E]']"
                                            />
                                            {{ readyState(ds).label }}
                                        </span>
                                        <span
                                            class="w-4 h-4 rounded-full bg-gray-100 text-[9px] font-semibold text-gray-500 flex items-center justify-center"
                                            :title="dsEmail(ds)"
                                        >{{ dsInitial(ds) }}</span>
                                        <Icon v-if="!autoActive && isSelected(ds)" name="heroicons-check" class="w-4 h-4 text-[#C2541E]" />
                                    </div>
                                </div>
                            </template>

                            <!-- Not-yet-connected (user_required) data sources: grayed out
                                 with a Connect action. These are NOT selectable and are
                                 never persisted to the report until connected. -->
                            <template v-if="connectableDataSources.length > 0">
                                <div v-if="visibleDataSources.length > 0" class="my-1 border-t border-gray-100" />
                                <div
                                    v-for="ds in connectableDataSources"
                                    :key="ds.id"
                                    class="px-2 py-1.5 rounded hover:bg-gray-50 cursor-pointer flex items-center justify-between gap-2"
                                    @click="openCredentialsModal(ds)"
                                >
                                    <div class="flex items-center min-w-0">
                                        <DataSourceIcon :type="ds.type" class="h-4 flex-shrink-0 opacity-50" />
                                        <span class="ms-2 text-[13px] truncate opacity-50">{{ ds.name }}</span>
                                        <!-- Amber pill: connected source needs a personal sign-in first -->
                                        <span class="ms-2 inline-flex items-center gap-1 text-[10px] rounded-full px-1.5 py-0.5 bg-[#FBF0E1] text-[#B26A16] flex-shrink-0">
                                            <span class="w-1.5 h-1.5 rounded-full bg-[#E0A93B]" />
                                            sign in
                                        </span>
                                    </div>
                                    <button
                                        type="button"
                                        :disabled="connectingId === ds.id"
                                        class="flex-shrink-0 inline-flex items-center gap-1 px-2 py-0.5 text-[11px] text-[#C2541E] bg-[#F5F6F8] border border-[#E8C9B5] rounded-md hover:bg-[#F4E5DA] transition-colors disabled:opacity-60 disabled:cursor-not-allowed"
                                        @click.stop="openCredentialsModal(ds)"
                                    >
                                        <Spinner v-if="connectingId === ds.id" class="w-3 h-3" />
                                        <Icon v-else name="heroicons-key" class="w-3 h-3" />
                                        {{ $t('data.connect') }}
                                    </button>
                                </div>
                            </template>
                        </template>
                    </template>
                </div>
            </template>
        </UPopover>

        <!-- Agent flyout component -->
        <AgentFlyout
            v-if="!hoveredStudioId"
            :agent-id="hoveredDataSourceId"
            :visible="flyout.visible"
            :position="flyout"
            @mouseenter="onFlyoutEnter"
            @mouseleave="onFlyoutLeave"
            @connect="openCredentialsModal"
        />

        <!-- Studio flyout component (hover preview for Studio rows) -->
        <StudioFlyout
            v-if="flyout.visible && hoveredStudioId"
            :studio-id="hoveredStudioId"
            :name="hoveredStudioName"
            :avatar="hoveredStudioAvatar"
            :visible="flyout.visible"
            :position="flyout"
            @mouseenter="onFlyoutEnter"
            @mouseleave="onFlyoutLeave"
        />

        <!-- User credentials / OAuth modal for connecting user_required sources -->
        <UserDataSourceCredentialsModal
            v-model="showCredsModal"
            :data-source="selectedConnectDs"
            @saved="onCredentialsSaved"
        />
    </div>

</template>

<script lang="ts" setup>
import Spinner from '@/components/Spinner.vue'
import AgentFlyout from '~/components/AgentFlyout.vue'
import StudioFlyout from '~/components/StudioFlyout.vue'
import AgentIcon from '~/components/icons/AgentIcon.vue'
import UserDataSourceCredentialsModal from '~/components/UserDataSourceCredentialsModal.vue'
import { usePermissions, usePermissionsLoaded, useResourcePermissions } from '~/composables/usePermissions'
import { publishStatusBadgeClass, publishStatusLabel } from '~/composables/useDataSourcePublishStatus'
import { useAgent } from '~/composables/useAgent'

// The real connector kinds (Power BI / Fabric / SharePoint / OneDrive).
const CONNECTOR_KINDS = new Set(['powerbi_user', 'powerbi', 'ms_fabric', 'ms_fabric_user', 'sharepoint', 'onedrive'])

// A top-level picker row = a real connector OR a standalone Data Agent. Studio-
// bound uploads (studio_bound) are hidden here and reached through their Studio
// row instead (child-under-parent grouping, Codex unified-picker style) so the
// same data never appears twice. Fail-open: a source with no studio_bound flag
// is treated as standalone and shown.
const isTopLevelAgent = (ds: any) => CONNECTOR_KINDS.has(ds?.connector_kind) || !ds?.studio_bound

// Global studio state — shared with AgentSelector (top-bar picker).
// Aliased to avoid clashing with the local prop/ref names used below.
const {
    selectedStudioId: globalStudioId,
    studios: globalStudios,
    selectStudio: selectStudioGlobal,
    clearStudio: clearStudioGlobal,
    initStudios,
    // Mirror the raw data-source pick into the shared store so the top-bar
    // AgentSelector reflects it (and vice-versa via the watcher below).
    selectAgents: selectAgentsGlobal,
    selectedAgents: globalSelectedAgents,
} = useAgent()

type DataSource = { id: string; name: string; type?: string; auth_policy?: string; publish_status?: string; connections?: any[]; user_status?: { effective_auth?: string; has_user_credentials?: boolean; uses_fallback?: boolean } }
type Studio = { id: string; name: string; avatar?: string | null }
const internalSelectedDataSources = ref<DataSource[]>([])
const dataSources = ref<DataSource[]>([])
// Studios (hybrid Studios): NotebookLM-style containers that wrap Data Agents.
// Listed as a separate section above data sources. Selecting one is EXCLUSIVE
// (clears data-source selection) — the studio defines its own grounded scope.
// We use the GLOBAL studios list from useAgent() so this dropdown and the top
// AgentSelector share the same fetched list (no double-fetch).
const studios = computed<Studio[]>(() => globalStudios.value as Studio[])
const internalSelectedStudioId = ref<string>('')
// user_required data sources the user hasn't connected yet — shown grayed out
// with a Connect action. Kept separate so they never enter selection/auto-mode
// and are never persisted to the report.
const connectableDataSources = ref<DataSource[]>([])
const isLoading = ref(true)
const isOpen = ref(false)
const containerRef = ref<HTMLElement | null>(null)
const isCompact = ref(false)
const isCompactFinal = computed(() => isCompact.value)
const isAutoMode = computed(() =>
    visibleDataSources.value.length > 0 &&
    visibleDataSources.value.every(ds => internalSelectedDataSources.value.some(s => s.id === ds.id))
)
// EXPLICIT Auto flag. The all-selected heuristic above can't tell "Auto" from
// "the user pinned the only Data Agent" when there is a single source — both
// look like "everything selected". This flag records the user's actual intent
// so the checkmark reflects the real pick even with one Data Agent.
const autoActive = ref(true)

// ── Tabbed Plugins picker (HYBRID_LEAD_DEFAULT) ────────────────────────────
// When `tabbed`, the dropdown renders a search box + 3 tabs (Agents / Data
// Agents / Connectors) instead of the flat stacked sections. Same selection
// logic + persist path (setReportBinding) — this is a presentation-only shell.
// When `tabbed` is false (default) the picker is byte-identical to before.
const activePluginTab = ref<'agent' | 'data' | 'conn'>('data')
const pluginSearch = ref('')
// BI connectors are Data Agents (grounding); everything else is a Connector.
const BI_KINDS = new Set(['powerbi_user', 'powerbi', 'ms_fabric', 'ms_fabric_user'])
const isBiSource = (ds: any) => BI_KINDS.has(ds?.connector_kind) || BI_KINDS.has(ds?.type)
function _matchQ(...vals: any[]) {
    const q = pluginSearch.value.trim().toLowerCase()
    if (!q) return true
    return vals.some(v => String(v || '').toLowerCase().indexOf(q) >= 0)
}
// Agents tab = studios (single-select).
const filteredStudios = computed(() => (studios.value as Studio[]).filter(s => _matchQ(s.name)))
// Data Agents tab = connected data agents + BI sources awaiting sign-in.
const filteredDataAgents = computed(() => (visibleDataSources.value as any[]).filter(ds => _matchQ(dsLabel(ds), ds.type)))
const biConnectables = computed(() => (connectableDataSources.value as any[]).filter(ds => isBiSource(ds) && _matchQ(ds.name, ds.type)))
// Connectors tab = non-BI user_required sources awaiting connect.
const connectorConnectables = computed(() => (connectableDataSources.value as any[]).filter(ds => !isBiSource(ds) && _matchQ(ds.name, ds.type)))
const dataAgentCount = computed(() => internalSelectedDataSources.value.length)
function setPluginTab(k: string) { activePluginTab.value = k as 'agent' | 'data' | 'conn' }
// Flat-menu submenus (Codex-style): one open at a time, inline accordion.
const pluginOpenSub = ref<'agent' | 'data' | 'conn' | null>(null)
function togglePluginSub(k: 'agent' | 'data' | 'conn') { pluginOpenSub.value = pluginOpenSub.value === k ? null : k }
const pluginSearching = computed(() => !!pluginSearch.value.trim())

// In-flyout filter (per open submenu) + pin the selected item(s) to the top so
// they stay visible when a long list scrolls. Reset when switching submenu.
const subQuery = ref('')
watch(pluginOpenSub, () => { subQuery.value = '' })
function _subMatch(name: any) {
    const q = subQuery.value.trim().toLowerCase()
    return !q || String(name || '').toLowerCase().includes(q)
}
const subStudios = computed(() => {
    const list = (filteredStudios.value as any[]).filter(s => _subMatch(s.name))
    return [...list].sort((a, b) => (b.id === internalSelectedStudioId.value ? 1 : 0) - (a.id === internalSelectedStudioId.value ? 1 : 0))
})
const subDataAgents = computed(() => {
    const sel = new Set(internalSelectedDataSources.value.map((x: any) => x.id))
    const list = (filteredDataAgents.value as any[]).filter(ds => _subMatch(dsLabel(ds)))
    return [...list].sort((a, b) => (sel.has(b.id) ? 1 : 0) - (sel.has(a.id) ? 1 : 0))
})
const subBiConnectables = computed(() => (biConnectables.value as any[]).filter(ds => _subMatch(ds.name)))
const subConnectors = computed(() => (connectorConnectables.value as any[]).filter(ds => _subMatch(ds.name)))
const activeStudioLabel = computed(() => (studios.value as Studio[]).find(s => s.id === internalSelectedStudioId.value)?.name || '')

// BUG1 guards: seed the OPEN report's data_sources ONCE per report (on report
// identity change) and NEVER after the user has interacted, so a live pick
// (agent/studio) is never snapped back to the report's original binding.
const _seededReportKey = ref<string>('')
const _userPicked = ref(false)

// Hover flyout state
const hoveredDataSourceId = ref<string | null>(null)
const flyout = reactive({ visible: false, bottom: 0, left: 0, maxHeight: 0 })
let flyoutHideTimer: ReturnType<typeof setTimeout> | null = null

// On touch/coarse-pointer devices there is no hover. Tapping a row would
// otherwise fire `mouseenter` and pop the fixed flyout overlay on top of the
// list, swallowing the tap so the selection never registers. Detect touch and
// skip the flyout entirely so rows stay tappable on mobile.
const isTouchDevice = ref(false)
onMounted(() => {
    if (typeof window !== 'undefined' && typeof window.matchMedia === 'function') {
        isTouchDevice.value = window.matchMedia('(pointer: coarse)').matches
    }
})

// ── HYBRID_INLINE_AGENTS — Codex-style flat Data Agents at the top of the
//    picker (studios + connected data agents), always visible. OFF → the
//    classic root menu renders exactly as before. Fail-soft.
const inlineAgentsOn = ref(false)
onMounted(async () => {
    try {
        const resp = await useMyFetch('/organization/hybrid-flags', { method: 'GET' })
        const rows = ((resp as any)?.data?.value as any[]) || []
        inlineAgentsOn.value = !!rows.find((r) => r?.env_name === 'HYBRID_INLINE_AGENTS')?.effective
        pickerFlatOn.value = !!rows.find((r) => r?.env_name === 'HYBRID_PICKER_FLAT')?.effective
    } catch { inlineAgentsOn.value = false; pickerFlatOn.value = false }
})
// The flat list: the user's studios + connected data agents, capped so the
// picker stays compact. Overflow is still reachable via @ Data Agent below.
const inlineAgents = computed<any[]>(() => {
    const out: any[] = []
    for (const s of (studios.value as any[])) out.push({ kind: 'studio', id: s.id, name: s.name, raw: s })
    for (const ds of (visibleDataSources.value as any[])) out.push({ kind: 'ds', id: ds.id, name: dsLabel(ds), raw: ds })
    return out.slice(0, 5)
})
// HYBRID_PICKER_FLAT — flat single-column picker: agents + data agents (uncapped),
// no submenus / right panel. OFF → the two-column picker renders as today.
const pickerFlatOn = ref(false)
// "Connect plugins" inline expander (flat picker): searchable list of every
// connectable source (BI sign-in + connectors) instead of navigating to /plugins.
const flatConnectOpen = ref(false)
const flatConnectQuery = ref('')
// Card grows DOWN from the row (ChatGPT style) unless the row sits too close to
// the viewport bottom — then bottom-align to the row and grow up (never off-screen).
const flatConnectUp = ref(false)
function toggleFlatConnect(evt: MouseEvent, open?: boolean) {
    const el = evt?.currentTarget as HTMLElement | null
    if (el && typeof window !== 'undefined') {
        flatConnectUp.value = (window.innerHeight - el.getBoundingClientRect().top) < 340
    }
    flatConnectOpen.value = open === undefined ? !flatConnectOpen.value : open
}
const flatConnectables = computed(() => {
    const q = flatConnectQuery.value.trim().toLowerCase()
    return (connectableDataSources.value as any[]).filter(ds =>
        !q || String(ds?.name || '').toLowerCase().includes(q) || String(ds?.type || '').toLowerCase().includes(q))
})
// Group each data source into its PLUGIN bucket (matches the Plugins page: the
// picker lists connected plugins/connector-types, not every individual file).
// e.g. 4 uploaded CSVs collapse into one "Spreadsheet · 4" row; Power BI stays
// "Power BI"; a sqlite/pg upload lands in the generic "Data Agent" bucket.
function pluginBucket(ds: any): { key: string; label: string; bi?: boolean } {
    const k = ds?.connector_kind
    if (k === 'powerbi_user' || k === 'powerbi') return { key: 'powerbi', label: 'Power BI', bi: true }
    if (k === 'ms_fabric' || k === 'ms_fabric_user') return { key: 'fabric', label: 'Microsoft Fabric', bi: true }
    if (k === 'sharepoint') return { key: 'sharepoint', label: 'SharePoint' }
    if (k === 'onedrive') return { key: 'onedrive', label: 'OneDrive' }
    if (dsType(ds) === 'spreadsheet') return { key: 'spreadsheet', label: 'Spreadsheet' }
    return { key: 'data_agent', label: 'Data Agent' }
}
const pluginBuckets = computed<any[]>(() => {
    const map = new Map<string, any>()
    for (const ds of (visibleDataSources.value as any[])) {
        const b = pluginBucket(ds)
        if (!map.has(b.key)) map.set(b.key, { kind: 'bucket', key: b.key, id: 'bucket:' + b.key, name: b.label, bi: !!b.bi, ids: [] as string[], raw: [] as any[], logo: '' })
        const e = map.get(b.key)
        e.ids.push(ds.id); e.raw.push(ds)
        if (!e.logo) e.logo = dsLogo(ds)
    }
    return Array.from(map.values())
})
const flatAgents = computed<any[]>(() => {
    const out: any[] = []
    for (const s of (studios.value as any[])) out.push({ kind: 'studio', id: s.id, name: s.name, raw: s })
    for (const b of pluginBuckets.value) out.push(b)
    return out
})
function inlineSelected(a: any): boolean {
    if (a.kind === 'studio') return internalSelectedStudioId.value === a.id
    if (autoActive.value) return false
    // A plugin bucket reads "selected" only when EVERY source behind it is pinned.
    const sel = new Set(internalSelectedDataSources.value.map((x: any) => x.id))
    return a.ids.length > 0 && a.ids.every((id: string) => sel.has(id))
}
function pickInline(a: any) {
    if (a.kind === 'studio') selectStudio(a.raw)
    else selectBucket(a)
}
// Toggle a whole plugin bucket: pin every source behind it, or (if all already
// pinned) unpin them — falling back to Auto when nothing is left. Persists the
// underlying data-source ids (the label is presentation-only) through the single
// setReportBinding writer, so the report-binding invariant holds.
async function selectBucket(a: any) {
    _userPicked.value = true
    clearStudio()
    const sel = new Set(internalSelectedDataSources.value.map((x: any) => x.id))
    const allOn = !autoActive.value && a.ids.length > 0 && a.ids.every((id: string) => sel.has(id))
    if (allOn) {
        const next = internalSelectedDataSources.value.filter((x: any) => !a.ids.includes(x.id))
        if (next.length === 0) { await selectAuto(); return }
        internalSelectedDataSources.value = next
    } else if (autoActive.value) {
        autoActive.value = false
        internalSelectedDataSources.value = [...a.raw]
    } else {
        const add = a.raw.filter((ds: any) => !sel.has(ds.id))
        internalSelectedDataSources.value = [...internalSelectedDataSources.value, ...add]
    }
    handleSelectionChange()
    mirrorSelectionToGlobal()
    await setReportBinding({ studioId: null, agentIds: internalSelectedDataSources.value.map((x: any) => x.id) })
}

// Connect (user credentials / OAuth) modal state
const showCredsModal = ref(false)
const selectedConnectDs = ref<DataSource | null>(null)
const signIn = useConnectionSignIn()
const { t } = useI18n()
const toast = useToast()

// Mirror the agents page: if the source's pending-sign-in connection has
// OAuth as its only user auth mode, redirect straight to the provider
// instead of showing an empty modal. Falls back to the modal otherwise.
function findPendingSignInConnection(ds: DataSource): any | null {
    for (const conn of (ds.connections || [])) {
        if (conn.auth_policy === 'user_required' && !conn.user_status?.has_user_credentials) {
            return conn
        }
    }
    return null
}

// Data source id whose Connect button is mid-sign-in (awaiting the authorize
// redirect). Stays set through a redirect so the spinner persists until the
// browser unloads the page.
const connectingId = ref<string | null>(null)

async function openCredentialsModal(ds: DataSource) {
    const pending = findPendingSignInConnection(ds)
    if (pending) {
        // Spin the clicked button while we fetch the authorize URL — for
        // SSO/Entra/OBO this round-trip hits Azure and is slow enough that the
        // button otherwise looks frozen before the browser navigates away.
        connectingId.value = ds.id
        const result = await signIn.triggerUserSignIn(pending)
        if (result.redirecting) return // keep spinning; the page is navigating to the provider
        connectingId.value = null
        if (result.error) {
            toast.add({ title: t('data.oauthStartFailed'), description: result.error, color: 'red' })
        }
    }
    selectedConnectDs.value = ds
    showCredsModal.value = true
}

async function onCredentialsSaved() {
    showCredsModal.value = false
    // Re-fetch so a freshly-connected source moves into the selectable list.
    await getDataSources()
    // A connected connector auto-lands in Data Agents — open that submenu.
    if (props.tabbed) pluginOpenSub.value = 'data'
}

const showFlyoutAtEvent = (evt: MouseEvent) => {
    const el = evt.currentTarget as HTMLElement | null
    if (!el) return

    // Find the dropdown panel to align with it
    const panel = el.closest('.rounded-xl') as HTMLElement | null
    const panelRect = panel?.getBoundingClientRect()
    const rect = el.getBoundingClientRect()

    // Matches AgentFlyout's max width (it grows to fit long names) so a
    // left-placed flyout reserves enough room and never overlaps the dropdown.
    const flyoutWidth = 520
    const gap = 8

    // Position to the right of the dropdown panel
    let left = (panelRect?.right ?? rect.right) + gap

    // If not enough space on right, position to the left
    if (left + flyoutWidth > window.innerWidth - 12) {
        left = (panelRect?.left ?? rect.left) - flyoutWidth - gap
    }

    // Clamp left to viewport
    left = Math.max(12, Math.min(left, window.innerWidth - flyoutWidth - 12))

    // Anchor the flyout's BOTTOM to the hovered ROW's bottom, so it sits beside
    // the row (cursor can bridge onto it) and grows UPWARD into the empty space
    // above — the composer picker lives at the bottom of the screen, so there's
    // always room above and never below. Two earlier bugs this avoids: anchoring
    // to the panel bottom detached it from the row (gap → hover dropped); anchor-
    // ing the TOP to a low row pushed it off the bottom of the viewport. Clamp so
    // the top never runs off-screen; content scrolls internally.
    const bottom = Math.max(12, window.innerHeight - rect.bottom - 8)
    flyout.left = left
    flyout.bottom = bottom
    flyout.maxHeight = Math.max(160, window.innerHeight - bottom - 12)
    flyout.visible = true
}

const onDataSourceHover = (dataSourceId: string, evt: MouseEvent) => {
    // No hover flyout on touch devices — keep rows tappable.
    if (isTouchDevice.value) return
    if (flyoutHideTimer) {
        clearTimeout(flyoutHideTimer)
        flyoutHideTimer = null
    }
    if (typeof window !== 'undefined') showFlyoutAtEvent(evt)
    hoveredStudioId.value = null
    hoveredDataSourceId.value = dataSourceId
}

// Plan A — Studios-only composer picker. Raw connectors/data agents and the
// "Auto" toggle are hidden; a connector is only reachable once pinned inside a
// Studio (which the user selects here). Flip to false to restore the legacy
// raw-source picker.
const STUDIOS_ONLY = true

// Studio hover preview (shares the same flyout position object; mutually
// exclusive with the agent flyout).
const hoveredStudioId = ref<string | null>(null)
const hoveredStudioName = ref<string | null>(null)
const hoveredStudioAvatar = ref<string | null>(null)

const onStudioHover = (s: any, evt: MouseEvent) => {
    if (isTouchDevice.value) return
    if (flyoutHideTimer) {
        clearTimeout(flyoutHideTimer)
        flyoutHideTimer = null
    }
    if (typeof window !== 'undefined') showFlyoutAtEvent(evt)
    hoveredDataSourceId.value = null
    hoveredStudioId.value = String(s.id)
    hoveredStudioName.value = s.name || null
    hoveredStudioAvatar.value = s.avatar || null
}

const onDataSourceHoverLeave = () => {
    // Give the user time to move cursor from list → flyout
    if (flyoutHideTimer) clearTimeout(flyoutHideTimer)
    flyoutHideTimer = setTimeout(() => {
        flyout.visible = false
        hoveredDataSourceId.value = null
        hoveredStudioId.value = null
    }, 120)
}

const onFlyoutEnter = () => {
    if (flyoutHideTimer) {
        clearTimeout(flyoutHideTimer)
        flyoutHideTimer = null
    }
    flyout.visible = true
}

const onFlyoutLeave = () => {
    onDataSourceHoverLeave()
}

const props = defineProps({
    selectedDataSources: {
        type: Array,
        default: () => [],
    },
    // The OPEN report's persisted data_sources binding (display-truth). When
    // provided AND non-empty, the composer picker initializes its selection from
    // THIS (the report's real binding) instead of the global localStorage-sticky
    // useAgent() store — so an existing report always shows the source it queries.
    // Empty/absent (brand-new report) → keep inheriting the global sticky pick.
    reportDataSources: {
        type: Array,
        default: () => [],
    },
    reportId: {
        type: String,
        default: () => '',
    },
    // Studios (hybrid Studios): currently-bound studio id (v-model). Empty = none.
    selectedStudioId: {
        type: String,
        default: () => '',
    },
    // When set, only show data sources the user has this permission on
    // (either org-wide or via a per-DS resource grant).
    permission: {
        type: String,
        default: '',
    },
    // Render the 3-tab + search "Plugins" layout (HYBRID_LEAD_DEFAULT one-box
    // composer). Off (default) = the original flat stacked dropdown.
    tabbed: {
        type: Boolean,
        default: false,
    }
});


const emit = defineEmits(['update:selectedDataSources', 'update:selectedStudioId', 'update:autoActive', 'binding-updated']);
// Surface Auto (all-data) state so the composer can collapse the chip strip to one
// "All data · Auto" chip instead of listing every source.
watch(autoActive, (v) => emit('update:autoActive', v), { immediate: true })

const selectedStudio = computed<Studio | null>(() =>
    // internalSelectedStudioId is kept in sync with both the prop and the global,
    // so a single lookup covers all cases.
    (studios.value as Studio[]).find(s => s.id === internalSelectedStudioId.value) || null
)

// Optionally restrict visible data sources to those the user has `permission`
// for. Uses the resource-grant tier directly (NOT the org-perm implication
// tier) so that org-wide perms don't auto-grant the action on every DS the
// user can access — the user must have an explicit per-DS grant. Org admins
// (full_admin_access) still see everything.
const orgPerms = usePermissions()
const permsLoaded = usePermissionsLoaded()
const resourcePerms = useResourcePermissions()
const visibleDataSources = computed(() => {
    if (!props.permission) return dataSources.value
    if (!permsLoaded.value) return []
    if (orgPerms.value.includes('full_admin_access')) return dataSources.value
    return dataSources.value.filter((ds: any) => {
        const key = `data_source:${ds.id}`
        return resourcePerms.value[key]?.includes(props.permission) ?? false
    })
})

async function getDataSources() {
    try {
        const response = await useMyFetch('/data_sources/active', {
            method: 'GET',
            query: { include_unconnected: true },
        })
        const allSources = (response.data.value as any[]) || []
        // A source is usable (selectable) when it doesn't require per-user
        // credentials, or the user already has them / falls back to system auth.
        const isUsable = (ds: any) => {
            if (ds.auth_policy !== 'user_required') return true
            const status = ds.user_status
            if (status?.has_user_credentials) return true
            // effective_auth === 'system' means the user can run via system/service-
            // principal creds — including the owner/admin fallback (uses_fallback).
            // Treat that as usable so admins aren't forced through "Connect" for a
            // source they can already query.
            return status?.effective_auth === 'system'
        }
        dataSources.value = allSources.filter((ds: any) => isUsable(ds) && isTopLevelAgent(ds))
        // Everything else returned is a user_required source the user can connect.
        connectableDataSources.value = allSources.filter((ds: any) => !isUsable(ds))
        // Initialize selection from prop if provided, otherwise leave empty for parent to decide.
        // Prefer the OPEN report's persisted binding (reportDataSources = display-truth) over the
        // v-model selectedDataSources so an existing report never shows the global sticky pick.
        const _reportSeed = Array.isArray(props.reportDataSources) ? (props.reportDataSources as any[]) : []
        const _seedSource = _reportSeed.length ? _reportSeed : ((props.selectedDataSources as any[]) || [])
        if (_seedSource.length) {
            // Align to the objects from the current dataSources list by id
            const ids = new Set(_seedSource.map((x: any) => x?.id).filter(Boolean))
            const picked = dataSources.value.filter((ds: any) => ids.has(ds.id))
            internalSelectedDataSources.value = picked
            // Explicit pin unless it happens to equal every source (= Auto). With a
            // single visible source "all" and "pinned" are indistinguishable — treat
            // it as an explicit pin so a Power BI-only binding doesn't read as Auto.
            autoActive.value = visibleDataSources.value.length > 1 && picked.length === visibleDataSources.value.length
            handleSelectionChange()
        } else if (!props.reportId) {
            // Landing page (no report): default to all data sources (auto).
            autoActive.value = true
            internalSelectedDataSources.value = [...visibleDataSources.value]
            handleSelectionChange()
        }
        // Reflect any sticky selection made in the top-bar AgentSelector (landing
        // page only) now that the concrete source objects are loaded.
        if (!props.reportId && globalSelectedAgents.value?.length) {
            applyGlobalSelection([...globalSelectedAgents.value])
        }
    } finally {
        isLoading.value = false
    }
}


function handleSelectionChange() {
    emit('update:selectedDataSources', internalSelectedDataSources.value);
}

async function selectStudio(studio: Studio) {
    _userPicked.value = true
    if (internalSelectedStudioId.value === studio.id) {
        // Deselect -> back to no studio. Fall back to Auto so studio_id is
        // cleared AND report.data_sources resets to full scope (persist+emit).
        internalSelectedStudioId.value = ''
        // Propagate clear to global (explicit user action — no watcher feedback loop)
        clearStudioGlobal()
        emit('update:selectedStudioId', '')
        selectAuto()
        return
    }
    internalSelectedStudioId.value = studio.id
    // Propagate to global so AgentSelector (top bar) reflects this pick
    // and the selection persists to localStorage workspace-wide.
    selectStudioGlobal(studio.id)
    emit('update:selectedStudioId', internalSelectedStudioId.value)
    // The Working Folder + "Grounded on" strip read report.data_sources, so a
    // studio pick must ALSO set data_sources to the studio's member data agents
    // (single source of truth). Resolve the members (fail-soft; empty on
    // error/none), then bind studio_id + members in ONE atomic PUT below — so
    // studio_id is persisted even if the sources fetch fails.
    let memberIds: string[] = []
    try {
        const { data, error } = await useMyFetch(`/studios/${studio.id}/sources`, { method: 'GET' })
        if (!error?.value) {
            const rows = (data?.value as any[]) || []
            if (rows.length) {
                // Studio source rows key the data-source id on `agent_id`.
                const ids = new Set(rows.map((r: any) => r?.agent_id).filter(Boolean).map((x: any) => String(x)))
                let picked: any[] = dataSources.value.filter((ds: any) => ids.has(String(ds.id)))
                if (!picked.length) {
                    // Sources not in our loaded connector list — build minimal picker
                    // objects (need an `id` for the emit/persist path).
                    picked = rows
                        .map((r: any) => ({ name: r.name || r.agent_name, ...r, id: String(r.agent_id) }))
                        .filter((x: any) => x.id && x.id !== 'undefined')
                }
                if (picked.length) {
                    autoActive.value = false
                    internalSelectedDataSources.value = picked as any
                    // Reuse the existing dedupe/emit path.
                    handleSelectionChange()
                    memberIds = picked.map((p: any) => String(p.id))
                }
            }
        }
    } catch (e) {
        console.error('Failed to load studio sources:', e)
    }
    // ONE PUT sets BOTH studio_id (a real id) and its member data_sources —
    // replaces the old persistStudioIfReport + persistSelectionIfReport split.
    await setReportBinding({ studioId: studio.id, agentIds: memberIds })
}

function clearStudio() {
    if (!internalSelectedStudioId.value) return
    internalSelectedStudioId.value = ''
    emit('update:selectedStudioId', '')
    // Propagate clear to global so AgentSelector and localStorage stay in sync.
    clearStudioGlobal()
}

function isSelected(option: any) {
    return internalSelectedDataSources.value.some((ds: any) => ds.id === option.id)
}

// Clean connector display (parity with the top-nav AgentSelector): show the
// product logo + short name ("Power BI") + signed-in user initial instead of
// the raw stored name "Power BI (User Sign-in) · email".
const CONNECTOR_NAMES: Record<string, string> = {
    powerbi: 'Power BI', powerbi_user: 'Power BI',
    ms_fabric: 'Microsoft Fabric', ms_fabric_user: 'Microsoft Fabric',
    sharepoint: 'SharePoint', onedrive: 'OneDrive',
}
const CONNECTOR_LOGOS: Record<string, string> = {
    powerbi: '/data_sources_icons/powerbi.png', powerbi_user: '/data_sources_icons/powerbi.png',
    ms_fabric: '/data_sources_icons/ms_fabric.png', ms_fabric_user: '/data_sources_icons/ms_fabric.png',
    sharepoint: '/data_sources_icons/sharepoint.png', onedrive: '/data_sources_icons/onedrive.png',
}
function dsType(ds: any): string { return ds?.connections?.[0]?.type || ds?.type || '' }
function dsLogo(ds: any): string { return CONNECTOR_LOGOS[dsType(ds)] || '' }
function dsLabel(ds: any): string {
    const t = dsType(ds)
    if (CONNECTOR_NAMES[t]) return CONNECTOR_NAMES[t]
    return String(ds?.name || '').split('·')[0].replace(/\(user\s*sign-?in\)/i, '').trim() || 'Data Agent'
}
function dsEmail(ds: any): string {
    const n = String(ds?.name || '')
    return n.includes('·') ? n.split('·').pop()!.trim() : (ds?.owner_email || '')
}
function dsInitial(ds: any): string {
    const src = dsEmail(ds) || dsLabel(ds)
    return (src.trim()[0] || '?').toUpperCase()
}

// The user can use this user_required source via the connection's system
// (service principal) credentials — admin/owner fallback, no personal sign-in.
function isServiceAccount(ds: any) {
    return ds?.auth_policy === 'user_required'
        && ds?.user_status?.effective_auth === 'system'
        && !ds?.user_status?.has_user_credentials
}

// Auto (Studios-only): clear any pinned studio and fall back to auto scope so
// the agent selects the right sources/skills for the question itself.
async function selectAuto() {
    _userPicked.value = true
    if (internalSelectedStudioId.value) {
        internalSelectedStudioId.value = ''
        clearStudioGlobal()
        emit('update:selectedStudioId', '')
    }
    autoActive.value = true
    internalSelectedDataSources.value = [...visibleDataSources.value]
    handleSelectionChange()
    mirrorSelectionToGlobal()
    // Auto = no studio, global-inherit scope → clear studio_id AND data_sources.
    await setReportBinding({ studioId: null, agentIds: [] })
}

function toggleAutoMode() {
    clearStudio()
    if (isAutoMode.value) {
        internalSelectedDataSources.value = []
    } else {
        internalSelectedDataSources.value = [...visibleDataSources.value]
    }
    handleSelectionChange()
    persistSelectionIfReport()
}

async function toggleDataSource(ds: DataSource) {
    _userPicked.value = true
    clearStudio()
    if (autoActive.value) {
        // Leaving Auto: pin only this source (explicit pick).
        autoActive.value = false
        internalSelectedDataSources.value = [ds]
    } else {
        const exists = internalSelectedDataSources.value.find((x) => x.id === ds.id)
        if (exists) {
            const next = internalSelectedDataSources.value.filter((x) => x.id !== ds.id)
            // Deselecting the last pinned source falls back to Auto rather than
            // an empty (invalid) selection.
            if (next.length === 0) {
                selectAuto()
                return
            }
            internalSelectedDataSources.value = next
        } else {
            internalSelectedDataSources.value = [...internalSelectedDataSources.value, ds]
        }
    }
    handleSelectionChange()
    // Mirror the pick into the shared store so the top-bar AgentSelector highlights it.
    mirrorSelectionToGlobal()
    // Picking a Data Agent CLEARS any studio_id and sets the picked agents in ONE
    // PUT — the core fix for "picking a Data Agent doesn't clear the studio".
    await setReportBinding({
        studioId: null,
        agentIds: internalSelectedDataSources.value.map((x: any) => x.id),
    })
}

// Write the current logical selection into the shared useAgent store so the
// top-bar AgentSelector mirrors it. Auto (all sources) → empty selection (the
// store's "Auto"); an explicit pin → those ids. Single-write only; the watcher
// below reads back but skips when the id set already matches (no feedback loop).
function mirrorSelectionToGlobal() {
    if (autoActive.value) {
        selectAgentsGlobal([])
    } else {
        selectAgentsGlobal(internalSelectedDataSources.value.map((x: any) => x.id))
    }
}

// Apply a selection coming FROM the shared store (a pick made in the top-bar
// AgentSelector) into this composer picker. Guarded by an id-set diff so it
// never fights the local write above.
function applyGlobalSelection(ids: string[]) {
    const globalIds = [...(ids || [])]
    const internalIds = internalSelectedDataSources.value.map((x: any) => x.id)
    // Empty global selection = Auto. Only react if we're not already in Auto.
    if (globalIds.length === 0) {
        if (!autoActive.value) {
            autoActive.value = true
            internalSelectedDataSources.value = [...visibleDataSources.value]
            handleSelectionChange()
        }
        return
    }
    const sameSet = globalIds.length === internalIds.length
        && globalIds.every((id) => internalIds.includes(id))
    if (sameSet && !autoActive.value) return
    const picked = dataSources.value.filter((ds: any) => globalIds.includes(ds.id))
    if (picked.length === 0) return  // ids not in our list yet (still loading)
    autoActive.value = false
    internalSelectedDataSources.value = picked
    handleSelectionChange()
}

// A specific source is "ready" when it has synced tables (table_count > 0).
// ready===true is the backend's authoritative flag; table_count is the fallback.
// When neither field is present yet (backend contract not deployed) → 'unknown'
// so we render no pill and never falsely flag a source as empty.
function readyState(ds: any): { kind: 'ready' | 'blocked' | 'unknown'; label: string } {
    const hasReady = typeof ds?.ready === 'boolean'
    const hasCount = ds?.table_count !== undefined && ds?.table_count !== null
    if (!hasReady && !hasCount) return { kind: 'unknown', label: '' }
    const tc = Number(ds?.table_count ?? 0)
    const ready = ds?.ready === true || tc > 0
    if (ready) return { kind: 'ready', label: `ready · ${tc} table${tc === 1 ? '' : 's'}` }
    return { kind: 'blocked', label: 'no data' }
}

onMounted(() => {
    nextTick(async () => {
        const { organization, ensureOrganization } = useOrganization()
        
        try {
            // Wait for organization to be available before making API calls
            await ensureOrganization()
            
            if (organization.value?.id) {
                getDataSources()
                // Use the global studios list (shared with AgentSelector). initStudios()
                // is a no-op if AgentSelector already called it; the shared ref stays
                // populated so no double-fetch in practice.
                initStudios()
                // Seed internal studio id from the global sticky selection when the
                // parent hasn't provided one via the prop yet (e.g. landing page).
                if (!props.selectedStudioId && globalStudioId.value) {
                    internalSelectedStudioId.value = globalStudioId.value
                }
            } else {
                console.warn('DataSourceSelectorComponentExcel: Organization not available, skipping API calls')
            }
        } catch (error) {
            console.error('DataSourceSelectorComponentExcel: Error during initialization:', error)
        }
        // Setup resize observer for compact mode
        // Look for the nearest parent container that's likely the prompt box
        const findPromptContainer = () => {
            let parent = containerRef.value?.parentElement
            while (parent && parent.clientWidth < 300) {
                parent = parent.parentElement
            }
            return parent || containerRef.value
        }
        
        const ro = new ResizeObserver(() => {
            const targetEl = findPromptContainer()
            const w = targetEl?.clientWidth || 0
            // Use a more reasonable threshold - compact if container is less than 420px
            isCompact.value = w > 0 && w < 420
        })
        
        // Observe the container initially, then try to find a better parent
        if (containerRef.value) {
            ro.observe(containerRef.value)
            // Also try to observe a parent container after a short delay
            setTimeout(() => {
                const betterTarget = findPromptContainer()
                if (betterTarget && betterTarget !== containerRef.value) {
                    ro.unobserve(containerRef.value!)
                    ro.observe(betterTarget)
                }
            }, 100)
        }
    })
})
// Keep internal selection in sync with parent-provided selectedDataSources
watch(() => props.selectedDataSources, (newVal: any[]) => {
    if (!Array.isArray(newVal)) return
    const ids = new Set(newVal.map((x: any) => x.id))
    // Map to known dataSources, or fall back to the raw objects if not present yet
    const mapped = dataSources.value.length
        ? dataSources.value.filter((ds: any) => ids.has(ds.id))
        : newVal
    internalSelectedDataSources.value = mapped as any
}, { immediate: true, deep: true })

// The OPEN report's persisted binding is display-truth. It usually arrives AFTER
// mount (the report is fetched async), so seed the picker from it whenever it
// becomes non-empty — this overrides any global sticky value that seeded first.
// Empty/malformed prop → no-op (brand-new report keeps the global-inherited pick).
watch(() => props.reportDataSources, (newVal: any) => {
    // Never override a live user pick.
    if (_userPicked.value) return
    if (!Array.isArray(newVal) || newVal.length === 0) return
    const ids = new Set(newVal.map((x: any) => x?.id).filter(Boolean))
    if (!ids.size) return
    // One seed per report identity — reportId when available, else the incoming
    // id-set. Skip if we've already seeded this same report.
    const key = props.reportId || Array.from(ids).sort().join(',')
    if (key === _seededReportKey.value) return
    const mapped = dataSources.value.length
        ? dataSources.value.filter((ds: any) => ids.has(ds.id))
        : newVal
    internalSelectedDataSources.value = mapped as any
    // Same single-source rule as the mount seed: 1 visible source = explicit pin, not Auto.
    autoActive.value = visibleDataSources.value.length > 1 && mapped.length === visibleDataSources.value.length
    handleSelectionChange()
    _seededReportKey.value = key
}, { immediate: true, deep: true })

// Opening a DIFFERENT report re-seeds: clear the live-pick lock and the seeded
// marker so the reportDataSources watcher above seeds the newly-opened report.
watch(() => props.reportId, () => {
    _userPicked.value = false
    _seededReportKey.value = ''
})

// SINGLE atomic writer for a report's agent binding. Every persist channel
// (Auto / Studio / Data Agent) routes through here so studio_id and
// data_sources can never fall out of sync: BOTH fields are ALWAYS written
// together — studio_id is a real id OR an explicit null (never omitted), so
// switching away from a Studio actually clears studio_id in the DB.
// Landing page (no reportId) → no persist (new reports inherit the global pick).
async function setReportBinding({ studioId, agentIds }: { studioId?: string | null; agentIds?: string[] }) {
    try {
        if (!props.reportId) return
        await useMyFetch(`/reports/${props.reportId}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ studio_id: studioId ?? null, data_sources: (agentIds || []) })
        })
        // Binding committed. Tell the parent so it can refetch report-scoped
        // views (e.g. the INPUT FILES panel) — safe here because the PUT has
        // already returned, unlike the pre-commit @update:selectedDataSources.
        emit('binding-updated')
    } catch (e) {
        console.error('Failed to update report binding:', e)
    }
}

// Thin wrappers preserved for existing call-sites — both delegate to the single
// atomic writer, so each ALWAYS writes studio_id (value|null) + data_sources
// together (never one field alone).
async function persistSelectionIfReport() {
    await setReportBinding({
        studioId: internalSelectedStudioId.value || null,
        agentIds: internalSelectedDataSources.value.map((x: any) => x.id),
    })
}

async function persistStudioIfReport() {
    await setReportBinding({
        studioId: internalSelectedStudioId.value || null,
        agentIds: internalSelectedDataSources.value.map((x: any) => x.id),
    })
}

// Keep internal studio selection in sync with parent-provided prop.
watch(() => props.selectedStudioId, (v) => {
    internalSelectedStudioId.value = v || ''
}, { immediate: true })

// Mirror global sticky selection → internal display.
// Only reads from the global; never writes back (avoids feedback loops).
// The prop watcher above takes priority when a prop value is set (PromptBoxV2
// explicitly passes a studio id). When the prop is empty the global wins.
watch(globalStudioId, (v) => {
    // Avoid overwriting a locally-set prop value — prop takes priority.
    if (!props.selectedStudioId) {
        internalSelectedStudioId.value = v || ''
    }
})

// Mirror a data-source pick made in the top-bar AgentSelector into this composer
// picker. Landing page only — on a live report the report owns its bound sources,
// so we don't let the sticky top-bar selection rewrite them. The guarded id-set
// diff inside applyGlobalSelection prevents any feedback loop with mirrorSelectionToGlobal.
watch(globalSelectedAgents, (ids) => {
    if (props.reportId) return
    applyGlobalSelection([...(ids || [])])
}, { deep: true })

const dataTooltip = computed<string>(() => {
    if (internalSelectedDataSources.value.length <= 1) return ''
    const rest = internalSelectedDataSources.value.slice(1).map(s => s.name).join(', ')
    return rest
})

// Parent hook: picking/changing a project folder resets grounding to Auto —
// the folder's own sources take over, a stale explicit pin would contradict them.
defineExpose({ selectAuto })

</script>