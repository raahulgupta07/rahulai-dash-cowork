<template>
    <UModal v-model="isOpen" :ui="{ width: 'sm:max-w-3xl' }">
        <div class="p-6">
            <!-- Header -->
            <div class="flex items-center justify-between mb-4">
                <div class="flex items-center gap-2 min-w-0">
                    <Icon name="heroicons:arrow-down-tray" class="w-5 h-5 text-[#C2541E] shrink-0" />
                    <h2 class="text-lg font-medium text-gray-900 truncate">Install a skill</h2>
                </div>
                <button class="text-gray-400 hover:text-gray-600" @click="close">
                    <Icon name="heroicons:x-mark" class="w-5 h-5" />
                </button>
            </div>

            <!-- Tabs -->
            <div class="flex items-center gap-1 mb-4 border-b border-[#E7EAEE]">
                <button
                    v-for="t in tabs"
                    :key="t.key"
                    type="button"
                    class="px-3 py-2 text-sm font-medium -mb-px border-b-2 transition-colors"
                    :class="activeTab === t.key
                        ? 'border-[#C2541E] text-[#C2541E]'
                        : 'border-transparent text-[#6b6b6b] hover:text-[#1c1e22]'"
                    @click="activeTab = t.key"
                >
                    {{ t.label }}
                </button>
            </div>

            <div class="space-y-4">
                <!-- ── Paste SKILL.md ─────────────────────────────────────── -->
                <template v-if="activeTab === 'paste'">
                    <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
                        <label class="flex flex-col gap-1">
                            <span class="text-[11px] font-medium text-[#6b6b6b]">Name</span>
                            <input
                                v-model.trim="name"
                                type="text"
                                placeholder="e.g. cohort-retention"
                                class="rounded-lg border border-[#E7EAEE] bg-white px-2.5 py-1.5 text-sm outline-none focus:border-[#C2541E] placeholder:text-[#9aa0aa]"
                            />
                        </label>
                        <label class="flex flex-col gap-1">
                            <span class="text-[11px] font-medium text-[#6b6b6b]">Scope</span>
                            <select
                                v-model="scope"
                                class="rounded-lg border border-[#E7EAEE] bg-white px-2.5 py-1.5 text-sm outline-none focus:border-[#C2541E]"
                            >
                                <option value="org">Organization</option>
                                <option value="personal">Personal</option>
                            </select>
                        </label>
                    </div>
                    <label class="flex flex-col gap-1">
                        <span class="text-[11px] font-medium text-[#6b6b6b]">SKILL.md body</span>
                        <textarea
                            v-model="skillMd"
                            rows="12"
                            spellcheck="false"
                            placeholder="---&#10;name: cohort-retention&#10;description: ...&#10;allowed_tools: [resolve_metric, create_data]&#10;---&#10;&#10;# Steps&#10;..."
                            class="rounded-lg border border-[#E7EAEE] bg-[#FBFBFC] px-3 py-2 text-[12px] leading-relaxed outline-none focus:border-[#C2541E] placeholder:text-[#9aa0aa] resize-y"
                            style="font-family: ui-monospace, SFMono-Regular, Menlo, monospace"
                        />
                    </label>
                </template>

                <!-- ── Upload file ────────────────────────────────────────── -->
                <template v-else-if="activeTab === 'upload'">
                    <div
                        class="rounded-xl border-2 border-dashed border-[#E7EAEE] bg-[#FBFBFC] px-6 py-8 text-center cursor-pointer hover:border-[#C2541E] transition-colors"
                        @click="fileInput?.click()"
                        @dragover.prevent
                        @drop.prevent="onDrop"
                    >
                        <Icon name="heroicons:document-arrow-up" class="w-8 h-8 mx-auto text-[#9aa0aa] mb-2" />
                        <p class="text-sm text-[#1c1e22] font-medium">Drop files here or click to browse</p>
                        <p class="text-xs text-[#9aa0aa] mt-1">A .md becomes the SKILL.md; .py / .txt attach as skill files.</p>
                        <input
                            ref="fileInput"
                            type="file"
                            accept=".md,.py,.txt"
                            multiple
                            class="hidden"
                            @change="onFileInput"
                        />
                    </div>
                    <div v-if="name || uploadedFiles.length" class="text-xs text-[#6b6b6b] space-y-1">
                        <div v-if="name">Skill name: <span class="font-medium text-[#1c1e22]">{{ name }}</span></div>
                        <div v-if="skillMd">SKILL.md loaded ({{ skillMd.length }} chars).</div>
                        <div v-for="f in uploadedFiles" :key="f.path" class="flex items-center gap-1.5">
                            <Icon name="heroicons:paper-clip" class="w-3 h-3 shrink-0" />
                            <span class="font-mono">{{ f.path }}</span>
                            <span class="text-[10px] px-1.5 py-0.5 rounded-full bg-[#EEF0F3] border border-[#E7EAEE]">{{ f.kind }}</span>
                        </div>
                    </div>
                </template>

                <!-- ── From GitHub (server-side full-folder import) ───────── -->
                <template v-else-if="activeTab === 'github'">
                    <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
                        <label class="flex flex-col gap-1 sm:col-span-2">
                            <span class="text-[11px] font-medium text-[#6b6b6b]">GitHub folder or SKILL.md URL</span>
                            <input
                                v-model.trim="githubUrl"
                                type="text"
                                placeholder="https://github.com/OWNER/REPO/tree/main/skills/NAME  or  .../blob/main/.../SKILL.md"
                                class="rounded-lg border border-[#E7EAEE] bg-white px-2.5 py-1.5 text-sm outline-none focus:border-[#C2541E] placeholder:text-[#9aa0aa]"
                                @change="previewFromGithub"
                                @blur="previewFromGithub"
                            />
                            <span class="text-[10px] text-[#9aa0aa]">Pulls the WHOLE skill folder server-side — scripts + references come in too, not just SKILL.md.</span>
                        </label>
                        <label class="flex flex-col gap-1 sm:col-span-2">
                            <span class="text-[11px] font-medium text-[#6b6b6b]">Scope</span>
                            <select
                                v-model="scope"
                                class="rounded-lg border border-[#E7EAEE] bg-white px-2.5 py-1.5 text-sm outline-none focus:border-[#C2541E]"
                            >
                                <option value="org">Organization</option>
                                <option value="personal">Personal</option>
                            </select>
                        </label>
                    </div>

                    <!-- Optional token for private repos -->
                    <div>
                        <button
                            type="button"
                            class="flex items-center gap-1 text-[11px] font-medium text-[#6b6b6b] hover:text-[#1c1e22]"
                            @click="showToken = !showToken"
                        >
                            <Icon :name="showToken ? 'heroicons:chevron-down' : 'heroicons:chevron-right'" class="w-3.5 h-3.5" />
                            GitHub token (private repos)
                        </button>
                        <input
                            v-if="showToken"
                            v-model.trim="githubToken"
                            type="password"
                            placeholder="ghp_… (optional, never stored)"
                            class="mt-1.5 w-full rounded-lg border border-[#E7EAEE] bg-white px-2.5 py-1.5 text-sm outline-none focus:border-[#C2541E] placeholder:text-[#9aa0aa]"
                        />
                    </div>

                    <div class="flex items-center gap-2">
                        <UButton color="gray" variant="outline" size="xs" icon="i-heroicons-eye" :loading="previewing" :disabled="previewing || !githubUrl" @click="previewFromGithub">
                            Preview
                        </UButton>
                        <span v-if="previewing" class="text-xs text-[#6b6b6b]">Reading the repo folder…</span>
                    </div>

                    <!-- Manual paste fallback (routes to the old single-file install) -->
                    <details class="text-xs">
                        <summary class="cursor-pointer text-[#6b6b6b] hover:text-[#1c1e22]">Or paste the SKILL.md body directly (single file only, no scripts)</summary>
                        <textarea
                            v-model="skillMd"
                            rows="8"
                            spellcheck="false"
                            placeholder="Paste SKILL.md here to install just the file — this uses the classic install path, not the full-folder import."
                            class="mt-2 w-full rounded-lg border border-[#E7EAEE] bg-[#FBFBFC] px-3 py-2 text-[12px] leading-relaxed outline-none focus:border-[#C2541E] placeholder:text-[#9aa0aa] resize-y"
                            style="font-family: ui-monospace, SFMono-Regular, Menlo, monospace"
                        />
                    </details>
                </template>

                <!-- ── Upload archive (.zip / .tar.gz) ────────────────────── -->
                <template v-else-if="activeTab === 'archive'">
                    <div
                        class="rounded-xl border-2 border-dashed border-[#E7EAEE] bg-[#FBFBFC] px-6 py-8 text-center cursor-pointer hover:border-[#C2541E] transition-colors"
                        @click="archiveInput?.click()"
                        @dragover.prevent
                        @drop.prevent="onArchiveDrop"
                    >
                        <Icon name="heroicons:archive-box-arrow-down" class="w-8 h-8 mx-auto text-[#9aa0aa] mb-2" />
                        <p class="text-sm text-[#1c1e22] font-medium">Drop a .zip or .tar.gz here or click to browse</p>
                        <p class="text-xs text-[#9aa0aa] mt-1">The whole skill folder is imported server-side — scripts and references included.</p>
                        <input
                            ref="archiveInput"
                            type="file"
                            accept=".zip,.tar.gz,.tgz,.tar"
                            class="hidden"
                            @change="onArchiveInput"
                        />
                    </div>
                    <div v-if="archiveName" class="text-xs text-[#6b6b6b] flex items-center gap-1.5">
                        <Icon name="heroicons:paper-clip" class="w-3 h-3 shrink-0" />
                        <span class="font-mono">{{ archiveName }}</span>
                        <span v-if="archiveEncoding" class="text-[10px] text-[#9aa0aa]">· encoding…</span>
                    </div>
                    <label class="flex flex-col gap-1">
                        <span class="text-[11px] font-medium text-[#6b6b6b]">Scope</span>
                        <select
                            v-model="scope"
                            class="rounded-lg border border-[#E7EAEE] bg-white px-2.5 py-1.5 text-sm outline-none focus:border-[#C2541E]"
                        >
                            <option value="org">Organization</option>
                            <option value="personal">Personal</option>
                        </select>
                    </label>
                </template>

                <!-- ── From repo (bulk-install every skill in a repo) ─────── -->
                <template v-else-if="activeTab === 'bulk'">
                    <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
                        <label class="flex flex-col gap-1 sm:col-span-2">
                            <span class="text-[11px] font-medium text-[#6b6b6b]">GitHub repo URL</span>
                            <input
                                v-model.trim="bulkRepoUrl"
                                type="text"
                                placeholder="https://github.com/OWNER/REPO   (installs EVERY skill folder in the repo)"
                                class="rounded-lg border border-[#E7EAEE] bg-white px-2.5 py-1.5 text-sm outline-none focus:border-[#C2541E] placeholder:text-[#9aa0aa]"
                            />
                            <span class="text-[10px] text-[#9aa0aa]">Walks the whole repo server-side and imports every skill folder it finds (each SKILL.md + its scripts/references).</span>
                        </label>
                        <label class="flex flex-col gap-1">
                            <span class="text-[11px] font-medium text-[#6b6b6b]">Scope</span>
                            <select
                                v-model="scope"
                                class="rounded-lg border border-[#E7EAEE] bg-white px-2.5 py-1.5 text-sm outline-none focus:border-[#C2541E]"
                            >
                                <option value="org">Organization</option>
                                <option value="personal">Personal</option>
                            </select>
                        </label>
                        <label class="flex flex-col gap-1">
                            <span class="text-[11px] font-medium text-[#6b6b6b]">Max skills</span>
                            <input
                                v-model.number="maxSkills"
                                type="number"
                                min="1"
                                max="200"
                                class="rounded-lg border border-[#E7EAEE] bg-white px-2.5 py-1.5 text-sm outline-none focus:border-[#C2541E]"
                            />
                        </label>
                    </div>

                    <!-- Optional token for private repos -->
                    <div>
                        <button
                            type="button"
                            class="flex items-center gap-1 text-[11px] font-medium text-[#6b6b6b] hover:text-[#1c1e22]"
                            @click="showToken = !showToken"
                        >
                            <Icon :name="showToken ? 'heroicons:chevron-down' : 'heroicons:chevron-right'" class="w-3.5 h-3.5" />
                            GitHub token (private repos)
                        </button>
                        <input
                            v-if="showToken"
                            v-model.trim="githubToken"
                            type="password"
                            placeholder="ghp_… (optional, never stored)"
                            class="mt-1.5 w-full rounded-lg border border-[#E7EAEE] bg-white px-2.5 py-1.5 text-sm outline-none focus:border-[#C2541E] placeholder:text-[#9aa0aa]"
                        />
                    </div>

                    <div class="flex items-center gap-2">
                        <UButton
                            color="orange"
                            size="xs"
                            icon="i-heroicons-squares-plus"
                            :loading="bulkInstalling"
                            :disabled="bulkInstalling || !bulkRepoUrl"
                            @click="handleBulkImport"
                        >
                            {{ bulkInstalling ? 'Installing skills…' : 'Import all skills' }}
                        </UButton>
                        <span v-if="bulkInstalling" class="text-xs text-[#6b6b6b]">Walking the repo — this can take 10–60s for a big repo…</span>
                    </div>

                    <!-- Error -->
                    <div v-if="bulkError" class="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
                        {{ bulkError }}
                    </div>

                    <!-- Results -->
                    <div v-if="bulkResult" class="rounded-xl border border-[#E7EAEE] bg-white p-4 space-y-3">
                        <div class="text-[13px] font-medium text-[#1c1e22]">
                            Installed {{ (bulkResult.imported || []).length }} of {{ bulkResult.count }} skills from the repo<template v-if="(bulkResult.failed || []).length"> ({{ (bulkResult.failed || []).length }} failed)</template>.
                        </div>

                        <div v-if="(bulkResult.imported || []).length" class="overflow-x-auto">
                            <table class="w-full text-xs">
                                <thead>
                                    <tr class="text-left text-[#9aa0aa] border-b border-[#E7EAEE]">
                                        <th class="py-1.5 pe-2 font-medium">Skill</th>
                                        <th class="py-1.5 pe-2 font-medium">Status</th>
                                        <th class="py-1.5 pe-2 font-medium">Compatibility</th>
                                        <th class="py-1.5 pe-2 font-medium text-right">Files</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <tr v-for="(row, i) in bulkResult.imported" :key="i" class="border-b border-[#EEF0F3] last:border-0">
                                        <td class="py-1.5 pe-2">
                                            <span class="font-medium text-[#1c1e22]">{{ row.name || row.path }}</span>
                                            <span v-if="row.replaced" class="ms-1.5 text-[10px] text-[#9aa0aa]">· replaced</span>
                                        </td>
                                        <td class="py-1.5 pe-2">
                                            <span
                                                class="text-[10px] font-medium px-1.5 py-0.5 rounded-full border whitespace-nowrap"
                                                :class="row.status === 'active'
                                                    ? 'border-[#8FBF9F] bg-[#EEF6EF] text-[#3f7d53]'
                                                    : 'border-[#E0B15A] bg-[#FBEFE4] text-[#A8330F]'"
                                            >
                                                {{ row.status === 'active' ? 'Active' : 'Draft' }}
                                            </span>
                                        </td>
                                        <td class="py-1.5 pe-2">
                                            <span
                                                v-if="row.compat"
                                                class="text-[10px] font-medium px-1.5 py-0.5 rounded-full border whitespace-nowrap"
                                                :class="rowCompatPill(row.compat).cls"
                                            >
                                                {{ rowCompatPill(row.compat).label }}
                                            </span>
                                        </td>
                                        <td class="py-1.5 pe-2 text-right text-[#6b6b6b]">{{ (row.files || []).length }}</td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>

                        <div v-if="(bulkResult.failed || []).length" class="space-y-1">
                            <div class="text-[11px] font-medium text-[#6b6b6b]">Failed ({{ bulkResult.failed.length }})</div>
                            <div v-for="(f, i) in bulkResult.failed" :key="i" class="text-xs text-[#A8330F] flex items-start gap-1.5">
                                <Icon name="heroicons:exclamation-triangle" class="w-3.5 h-3.5 shrink-0 mt-0.5" />
                                <span><span class="font-mono">{{ f.path }}</span> — {{ f.error }}</span>
                            </div>
                        </div>

                        <div class="flex justify-end">
                            <UButton color="orange" size="xs" @click="bulkDone">Done</UButton>
                        </div>
                    </div>
                </template>

                <!-- ── Import preview + compat badge (github / archive) ───── -->
                <div
                    v-if="(activeTab === 'github' || activeTab === 'archive') && (preview || previewError)"
                    class="rounded-xl border border-[#E7EAEE] bg-white p-4 space-y-3"
                >
                    <div v-if="previewError" class="text-xs text-[#A8330F] flex items-start gap-2">
                        <Icon name="heroicons:exclamation-triangle" class="w-4 h-4 shrink-0 mt-0.5" />
                        <span>{{ previewError }}</span>
                    </div>

                    <template v-if="preview">
                        <!-- Name + description + compat badge -->
                        <div class="flex items-start justify-between gap-3">
                            <div class="min-w-0">
                                <div class="text-[13px] font-medium text-[#1c1e22] truncate">{{ preview.name || 'Unnamed skill' }}</div>
                                <div v-if="preview.description" class="text-xs text-[#6b6b6b] mt-0.5">{{ preview.description }}</div>
                            </div>
                            <span
                                v-if="preview.compat"
                                class="shrink-0 text-[11px] font-medium px-2 py-1 rounded-full border whitespace-nowrap"
                                :class="compatPill.cls"
                            >
                                {{ compatPill.label }}
                            </span>
                        </div>

                        <!-- Files that will be pulled -->
                        <div v-if="preview.files && preview.files.length">
                            <div class="text-[11px] font-medium text-[#6b6b6b] mb-1.5">
                                Files to import ({{ preview.files.length }})
                            </div>
                            <div class="space-y-1 max-h-40 overflow-y-auto">
                                <div v-for="f in preview.files" :key="f.path" class="flex items-center gap-1.5 text-xs">
                                    <Icon name="heroicons:document" class="w-3 h-3 shrink-0 text-[#9aa0aa]" />
                                    <span class="font-mono text-[#1c1e22] truncate">{{ f.path }}</span>
                                    <span class="text-[10px] px-1.5 py-0.5 rounded-full bg-[#EEF0F3] border border-[#E7EAEE] shrink-0">{{ f.kind }}</span>
                                </div>
                            </div>
                        </div>

                        <!-- Compat notes -->
                        <div v-if="preview.compat" class="space-y-1">
                            <div
                                v-if="preview.compat.status === 'needs_lib' && (preview.compat.missing_libs || []).length"
                                class="text-xs text-[#A8330F]"
                            >
                                Needs library: {{ (preview.compat.missing_libs || []).join(', ') }} — still installable, lands for review.
                            </div>
                            <div v-if="preview.compat.external_api" class="text-xs text-[#A8330F]">
                                Uses an external API — needs its own key, may not run.
                            </div>
                            <div
                                v-for="(note, i) in (preview.compat.notes || [])"
                                :key="i"
                                class="text-xs text-[#6b6b6b]"
                            >
                                {{ note }}
                            </div>
                        </div>
                    </template>
                </div>

                <!-- ── Live validator (paste + github-manual-paste only) ──── -->
                <div v-if="showValidator" class="rounded-xl border border-[#E7EAEE] bg-white p-4">
                    <div class="flex items-center gap-1.5 text-[13px] font-medium text-[#1c1e22] mb-2">
                        <Icon name="heroicons:shield-check" class="w-4 h-4 text-[#C2541E] shrink-0" />
                        Validator
                    </div>
                    <div class="space-y-1.5">
                        <div
                            v-for="(row, i) in validatorRows"
                            :key="i"
                            class="flex items-start gap-2 text-xs"
                            :class="row.ok ? 'text-[#3f7d53]' : 'text-[#A8330F]'"
                        >
                            <Icon
                                :name="row.ok ? 'heroicons:check-circle' : 'heroicons:exclamation-triangle'"
                                class="w-3.5 h-3.5 shrink-0 mt-0.5"
                            />
                            <span>{{ row.label }}</span>
                        </div>
                    </div>
                </div>

                <!-- ── Fixed info note ─────────────────────────────────────── -->
                <div class="rounded-lg border border-[#E7EAEE] bg-[#F5F6F8] p-3 text-xs text-[#6b6b6b] leading-relaxed">
                    <Icon name="heroicons:information-circle" class="w-3.5 h-3.5 inline -mt-0.5 me-1 text-[#9aa0aa]" />
                    No terminal. Install = one DB insert (skills + skill_files rows). Scripts run later in the
                    in-process sandbox, gated on HYBRID_SKILL_EXEC.
                </div>

                <!-- Activate / review + error -->
                <label class="flex items-center gap-2 text-sm text-[#1c1e22]">
                    <input v-model="activate" type="checkbox" class="accent-[#C2541E] w-4 h-4" />
                    Activate immediately after install
                </label>
                <label v-if="isImportTab || activeTab === 'bulk'" class="flex items-center gap-2 text-sm text-[#1c1e22]">
                    <input v-model="review" type="checkbox" class="accent-[#C2541E] w-4 h-4" />
                    Send for review instead of activating
                </label>

                <div v-if="installError" class="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
                    {{ installError }}
                </div>
            </div>

            <!-- Footer -->
            <div class="mt-6 flex items-center justify-end gap-2">
                <UButton color="gray" variant="outline" size="sm" @click="close">Cancel</UButton>
                <UButton
                    v-if="activeTab !== 'bulk'"
                    color="orange"
                    size="sm"
                    icon="i-heroicons-arrow-down-tray"
                    :loading="installing"
                    :disabled="installing || !canInstall"
                    @click="handleInstall"
                >
                    {{ isImportTab ? 'Import full skill' : 'Install & activate' }}
                </UButton>
            </div>
        </div>
    </UModal>
</template>

<script setup lang="ts">
interface SkillFile {
    path: string
    kind: 'script' | 'reference' | 'asset'
    content: string
}

interface Props {
    open: boolean
}
const props = defineProps<Props>()

const emit = defineEmits<{
    close: []
    installed: [skill: any]
}>()

const isOpen = computed({
    get: () => props.open,
    set: (v: boolean) => { if (!v) emit('close') },
})

const close = () => emit('close')

// The 6 tools this platform can wire a skill to.
const ALLOWED_TOOLS = [
    'resolve_metric',
    'create_data',
    'describe_tables',
    'run_skill_file',
    'read_skill_file',
    'create_widget',
]

const tabs = [
    { key: 'paste', label: 'Paste SKILL.md' },
    { key: 'upload', label: 'Upload file' },
    { key: 'github', label: 'From GitHub' },
    { key: 'archive', label: 'Upload archive' },
    { key: 'bulk', label: 'From repo (all skills)' },
] as const
type TabKey = typeof tabs[number]['key']
const activeTab = ref<TabKey>('paste')

// github + archive tabs import the WHOLE folder server-side.
const isImportTab = computed(() => activeTab.value === 'github' || activeTab.value === 'archive')

// ── Form state ─────────────────────────────────────────────────────────
const name = ref('')
const skillMd = ref('')
const scope = ref<'org' | 'personal'>('org')
const activate = ref(true)
const review = ref(false)
const uploadedFiles = ref<SkillFile[]>([])

const installing = ref(false)
const installError = ref<string | null>(null)

// ── Server-side import preview (github + archive) ──────────────────────
interface PreviewFile { path: string; kind: string }
interface Compat {
    status: 'ready' | 'needs_lib' | 'wont_run'
    missing_libs?: string[]
    external_api?: boolean
    notes?: string[]
}
interface ImportPreview { name: string; description?: string; files: PreviewFile[]; compat: Compat }

const previewing = ref(false)
const preview = ref<ImportPreview | null>(null)
const previewError = ref<string | null>(null)

// ── Upload tab ─────────────────────────────────────────────────────────
const fileInput = ref<HTMLInputElement | null>(null)

const readFile = (file: File): Promise<string> =>
    new Promise((resolve, reject) => {
        const reader = new FileReader()
        reader.onload = () => resolve(String(reader.result || ''))
        reader.onerror = () => reject(reader.error)
        reader.readAsText(file)
    })

const ingestFiles = async (files: File[]) => {
    for (const file of files) {
        const lower = file.name.toLowerCase()
        const content = await readFile(file)
        if (lower.endsWith('.md')) {
            skillMd.value = content
            if (!name.value) name.value = file.name.replace(/\.md$/i, '')
        } else {
            const kind: SkillFile['kind'] = lower.endsWith('.py') ? 'script' : 'reference'
            // de-dup by path
            uploadedFiles.value = uploadedFiles.value.filter(f => f.path !== file.name)
            uploadedFiles.value.push({ path: file.name, kind, content })
        }
    }
}

const onFileInput = async (e: Event) => {
    const input = e.target as HTMLInputElement
    if (input.files?.length) await ingestFiles(Array.from(input.files))
    input.value = ''
}

const onDrop = async (e: DragEvent) => {
    const files = e.dataTransfer?.files
    if (files?.length) await ingestFiles(Array.from(files))
}

// ── GitHub tab (server-side full-folder import) ────────────────────────
const githubUrl = ref('')
const githubToken = ref('')
const showToken = ref(false)

const previewFromGithub = async () => {
    const url = githubUrl.value.trim()
    if (!url) return
    if (previewing.value) return
    previewing.value = true
    previewError.value = null
    try {
        const body: Record<string, any> = { source_type: 'github', repo_url: url }
        if (githubToken.value) body.github_token = githubToken.value
        const { data, error } = await useMyFetch<ImportPreview>('/skills/import/preview', {
            method: 'POST',
            body,
        })
        if (error?.value) throw error.value
        preview.value = data.value
        if (data.value?.name && !name.value) name.value = data.value.name
    } catch (e: any) {
        preview.value = null
        previewError.value = String(e?.data?.detail || e?.message || e) || 'Could not read that repo.'
    } finally {
        previewing.value = false
    }
}

// ── Bulk tab (install EVERY skill in a repo, server-side) ──────────────
interface BulkImported {
    name?: string
    skill_id?: string
    status: 'active' | 'draft'
    compat?: Compat
    files?: any[]
    replaced?: boolean
    path?: string
}
interface BulkResult {
    count: number
    imported: BulkImported[]
    failed: Array<{ path: string; error: string }>
}

const bulkRepoUrl = ref('')
const maxSkills = ref(30)
const bulkInstalling = ref(false)
const bulkError = ref<string | null>(null)
const bulkResult = ref<BulkResult | null>(null)

// Per-row compat badge styling (mirrors compatPill, but takes any compat object).
const rowCompatPill = (c?: Compat) => {
    if (!c) return { label: '', cls: '' }
    if (c.status === 'needs_lib') {
        return {
            label: `Needs library: ${(c.missing_libs || []).join(', ') || 'yes'}`,
            cls: 'border-[#E0B15A] bg-[#FBEFE4] text-[#A8330F]',
        }
    }
    if (c.status === 'wont_run') {
        return {
            label: `Won't run here (${(c.notes || []).join('; ') || 'incompatible'})`,
            cls: 'border-red-200 bg-red-50 text-red-700',
        }
    }
    return { label: 'Ready to run', cls: 'border-[#8FBF9F] bg-[#EEF6EF] text-[#3f7d53]' }
}

const handleBulkImport = async () => {
    const url = bulkRepoUrl.value.trim()
    if (!url || bulkInstalling.value) return
    bulkInstalling.value = true
    bulkError.value = null
    bulkResult.value = null
    try {
        const body: Record<string, any> = {
            repo_url: url,
            scope: scope.value,
            activate: activate.value,
            review: review.value,
            max_skills: maxSkills.value || 30,
        }
        if (githubToken.value) body.github_token = githubToken.value
        const { data, error } = await useMyFetch<BulkResult>('/skills/import/bulk', {
            method: 'POST',
            body,
        })
        if (error?.value) throw error.value
        bulkResult.value = data.value
    } catch (e: any) {
        bulkError.value = String(e?.data?.detail || e?.message || e) || 'Bulk import failed.'
    } finally {
        bulkInstalling.value = false
    }
}

const bulkDone = () => {
    emit('installed', bulkResult.value)
    emit('close')
}

// ── Archive tab (server-side full-folder import) ───────────────────────
const archiveInput = ref<HTMLInputElement | null>(null)
const archiveName = ref('')
const archiveB64 = ref('')
const archiveEncoding = ref(false)

const fileToBase64 = (file: File): Promise<string> =>
    new Promise((resolve, reject) => {
        const reader = new FileReader()
        reader.onload = () => {
            const result = String(reader.result || '')
            // strip the "data:...;base64," prefix
            const comma = result.indexOf(',')
            resolve(comma >= 0 ? result.slice(comma + 1) : result)
        }
        reader.onerror = () => reject(reader.error)
        reader.readAsDataURL(file)
    })

const ingestArchive = async (file: File) => {
    archiveName.value = file.name
    archiveEncoding.value = true
    preview.value = null
    previewError.value = null
    try {
        archiveB64.value = await fileToBase64(file)
    } finally {
        archiveEncoding.value = false
    }
    await previewArchive()
}

const previewArchive = async () => {
    if (!archiveB64.value) return
    if (previewing.value) return
    previewing.value = true
    previewError.value = null
    try {
        const { data, error } = await useMyFetch<ImportPreview>('/skills/import/preview', {
            method: 'POST',
            body: { source_type: 'archive', archive_b64: archiveB64.value },
        })
        if (error?.value) throw error.value
        preview.value = data.value
        if (data.value?.name && !name.value) name.value = data.value.name
    } catch (e: any) {
        preview.value = null
        previewError.value = String(e?.data?.detail || e?.message || e) || 'Could not read that archive.'
    } finally {
        previewing.value = false
    }
}

const onArchiveInput = async (e: Event) => {
    const input = e.target as HTMLInputElement
    if (input.files?.length) await ingestArchive(input.files[0])
    input.value = ''
}

const onArchiveDrop = async (e: DragEvent) => {
    const files = e.dataTransfer?.files
    if (files?.length) await ingestArchive(files[0])
}

// Compat badge pill styling.
const compatPill = computed(() => {
    const c = preview.value?.compat
    if (!c) return { label: '', cls: '' }
    if (c.status === 'needs_lib') {
        return {
            label: `Needs library: ${(c.missing_libs || []).join(', ') || 'yes'}`,
            cls: 'border-[#E0B15A] bg-[#FBEFE4] text-[#A8330F]',
        }
    }
    if (c.status === 'wont_run') {
        return {
            label: `Won't run here (${(c.notes || []).join('; ') || 'incompatible'})`,
            cls: 'border-red-200 bg-red-50 text-red-700',
        }
    }
    return { label: 'Ready to run', cls: 'border-[#8FBF9F] bg-[#EEF6EF] text-[#3f7d53]' }
})

// ── Frontmatter parsing (client-side, best-effort) ─────────────────────
interface Parsed {
    hasFrontmatter: boolean
    hasDescription: boolean
    name: string
    description: string
    allowedTools: string[]
}

const parseFrontmatter = (md: string): Parsed => {
    const out: Parsed = {
        hasFrontmatter: false,
        hasDescription: false,
        name: '',
        description: '',
        allowedTools: [],
    }
    const text = (md || '').trim()
    if (!text.startsWith('---')) return out
    const end = text.indexOf('\n---', 3)
    if (end === -1) return out
    out.hasFrontmatter = true
    const body = text.slice(3, end)
    const lines = body.split('\n')
    for (const line of lines) {
        const nameM = line.match(/^\s*name\s*:\s*(.+?)\s*$/)
        if (nameM) out.name = nameM[1].replace(/^["']|["']$/g, '')
        const descM = line.match(/^\s*description\s*:\s*(.+?)\s*$/)
        if (descM) {
            out.hasDescription = true
            out.description = descM[1].replace(/^["']|["']$/g, '')
        }
    }
    out.allowedTools = extractAllowedTools(body)
    return out
}

// Extract the allowed_tools list. Supports inline `[a, b]` and YAML block `- a`.
const extractAllowedTools = (body: string): string[] => {
    const lines = body.split('\n')
    const tools: string[] = []
    for (let i = 0; i < lines.length; i++) {
        const inline = lines[i].match(/^\s*allowed[_-]tools\s*:\s*\[(.*)\]\s*$/)
        if (inline) {
            for (const p of inline[1].split(',')) {
                const t = p.trim().replace(/^["']|["']$/g, '')
                if (t) tools.push(t)
            }
            continue
        }
        const blockHead = lines[i].match(/^\s*allowed[_-]tools\s*:\s*$/)
        if (blockHead) {
            for (let j = i + 1; j < lines.length; j++) {
                const item = lines[j].match(/^\s*-\s*(.+?)\s*$/)
                if (item) tools.push(item[1].replace(/^["']|["']$/g, ''))
                else if (lines[j].trim() !== '') break
            }
        }
    }
    return tools
}

const parsed = computed(() => parseFrontmatter(skillMd.value))

const unknownTools = computed(() =>
    parsed.value.allowedTools.filter(t => !ALLOWED_TOOLS.includes(t))
)

interface ValidatorRow { ok: boolean; label: string }

const validatorRows = computed<ValidatorRow[]>(() => {
    const p = parsed.value
    const rows: ValidatorRow[] = []
    const hasName = !!(name.value || p.name)
    rows.push({ ok: hasName, label: hasName ? 'Name present' : 'Name is missing' })
    rows.push({
        ok: p.hasFrontmatter,
        label: p.hasFrontmatter ? 'YAML frontmatter present' : 'YAML frontmatter missing (must start with ---)',
    })
    rows.push({
        ok: p.hasDescription,
        label: p.hasDescription ? 'description: line present' : 'description: line missing',
    })
    if (p.allowedTools.length) {
        rows.push({
            ok: true,
            label: `allowed_tools: ${p.allowedTools.length} tool(s) declared`,
        })
        for (const t of unknownTools.value) {
            rows.push({ ok: false, label: `unknown tool ${t} → will be inert, re-wire before use` })
        }
    } else {
        rows.push({ ok: true, label: 'allowed_tools: none declared (skill has no tool bindings)' })
    }
    return rows
})

// Validator only applies to the paste path (+ a manual paste in github fallback).
const showValidator = computed(() => activeTab.value === 'paste' || (activeTab.value === 'github' && !!skillMd.value.trim()))

// A github tab with a repo URL (or an archive) = server-side full-folder import.
// A github tab with ONLY a pasted body falls back to the classic single-file install.
const isServerImport = computed(() =>
    activeTab.value === 'archive' || (activeTab.value === 'github' && !!githubUrl.value.trim())
)

// ── Install ────────────────────────────────────────────────────────────
const canInstall = computed(() => {
    if (activeTab.value === 'archive') return !!archiveB64.value
    if (activeTab.value === 'github') {
        if (githubUrl.value.trim()) return true
        // paste fallback
        return !!skillMd.value.trim() && !!(name.value || parsed.value.name)
    }
    return !!skillMd.value.trim() && !!(name.value || parsed.value.name)
})

const handleInstall = async () => {
    if (installing.value || !canInstall.value) return
    installing.value = true
    installError.value = null
    try {
        // github (with repo url) / archive → server-side full-folder import.
        if (isServerImport.value) {
            const body: Record<string, any> = {
                scope: scope.value,
                activate: activate.value,
                review: review.value,
            }
            if (activeTab.value === 'github') {
                body.source_type = 'github'
                body.repo_url = githubUrl.value.trim()
                if (githubToken.value) body.github_token = githubToken.value
            } else {
                body.source_type = 'archive'
                body.archive_b64 = archiveB64.value
            }
            const { data, error } = await useMyFetch<any>('/skills/import', {
                method: 'POST',
                body,
            })
            if (error?.value) throw error.value
            emit('installed', data.value)
            emit('close')
            return
        }

        // paste / upload → legacy install path (unchanged).
        const p = parsed.value
        const payload: Record<string, any> = {
            name: name.value || p.name,
            description: p.description || '',
            skill_md: skillMd.value,
            scope: scope.value,
            allowed_tools: p.allowedTools,
            activate: activate.value,
        }
        if (uploadedFiles.value.length) payload.files = uploadedFiles.value

        const { data, error } = await useMyFetch<any>('/api/skills/install', {
            method: 'POST',
            body: payload,
        })
        if (error?.value) throw error.value
        emit('installed', data.value)
        emit('close')
    } catch (e: any) {
        installError.value = String(e?.data?.detail || e?.message || e) || 'Install failed.'
    } finally {
        installing.value = false
    }
}

// Reset when reopened.
watch(() => props.open, (open) => {
    if (open) {
        name.value = ''
        skillMd.value = ''
        scope.value = 'org'
        activate.value = true
        review.value = false
        uploadedFiles.value = []
        githubUrl.value = ''
        githubToken.value = ''
        showToken.value = false
        archiveName.value = ''
        archiveB64.value = ''
        archiveEncoding.value = false
        preview.value = null
        previewError.value = null
        previewing.value = false
        installError.value = null
        bulkRepoUrl.value = ''
        maxSkills.value = 30
        bulkInstalling.value = false
        bulkError.value = null
        bulkResult.value = null
        activeTab.value = 'paste'
    }
})
</script>
