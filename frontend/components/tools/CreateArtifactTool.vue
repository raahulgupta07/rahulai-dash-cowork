<template>
  <div class="mb-2" :class="{ 'opacity-60': superseded }">
    <!-- Main Header -->
    <div class="flex items-center text-xs text-gray-500 cursor-pointer hover:text-gray-700" @click="toggleCollapsed">
      <Icon :name="isCollapsed ? 'heroicons-chevron-right' : 'heroicons-chevron-down'" class="w-3 h-3 me-1.5 text-gray-400 rtl-flip" />
      <Spinner v-if="status === 'running'" class="w-3 h-3 me-1.5 text-gray-400" />
      <Icon v-else-if="status === 'success'" name="heroicons-check" class="w-3 h-3 me-1.5 text-green-500" />
      <Icon v-else-if="status === 'stopped'" name="heroicons-stop-circle" class="w-3 h-3 me-1.5 text-gray-400" />
      <Icon v-else-if="status === 'error'" name="heroicons-exclamation-circle" class="w-3 h-3 me-1.5 text-amber-500" />

      <span v-if="status === 'running'" class="tool-shimmer">{{ runningLabel }}</span>
      <span v-else-if="status === 'success'" class="text-gray-700">{{ successLabel }}</span>
      <span v-else-if="status === 'stopped'" class="text-gray-700 italic">{{ runningLabel }}</span>
      <span v-else-if="status === 'error'" class="text-gray-700">{{ errorLabel }}</span>
      <span v-else class="text-gray-700">{{ $t('tools.createArtifact.create') }}</span>

      <!-- Mode Badge -->
      <Transition name="fade-in" appear>
        <span
          v-if="artifactMode"
          :class="[
            'ms-2 px-1.5 py-0.5 rounded text-[10px] font-medium',
            artifactMode === 'slides'
              ? 'bg-purple-100 text-purple-700'
              : 'bg-[#F4E5DA] text-[#A8330F]'
          ]"
        >
          {{ artifactMode === 'slides' ? $t('tools.createArtifact.slides') : $t('tools.createArtifact.dashboard') }}
        </span>
      </Transition>

      <span v-if="formatDuration" class="ms-1.5 text-gray-400">{{ formatDuration }}</span>
      <span v-if="superseded" class="ms-1.5 text-[10px] text-gray-400 italic">superseded</span>
    </div>

    <!-- Expanded content -->
    <template v-if="!isCollapsed">
      <!-- Clean build timeline (Claude-style) — same buildLines data, no CLI/terminal.
           Section rows (tool) = bold + check; sub/step rows = muted; running = spinner. -->
      <div
        v-if="status === 'running' || status === 'success'"
        class="mt-1.5 ms-[18px]"
      >
        <div class="cai-build">
          <div
            v-for="line in buildLines"
            :key="line.key"
            class="cai-build-row"
            :class="{ 'is-head': line.tool, 'is-sub': line.sub, 'is-active': line.level === 'active' }"
          >
            <span class="cai-build-ic">
              <Spinner v-if="line.level === 'active'" class="w-3 h-3 text-[#C2541E]" />
              <Icon v-else-if="line.level === 'warn'" name="heroicons-exclamation-triangle" class="w-3.5 h-3.5 text-amber-500" />
              <Icon v-else-if="line.tool || line.level === 'ok'" name="heroicons-check-circle" class="w-3.5 h-3.5 text-green-600" />
              <span v-else class="cai-build-dot" />
            </span>
            <span class="cai-build-txt">
              {{ line.msg }}
              <span v-if="line.kpi" class="cai-build-kpi">{{ line.kpi }}</span>
            </span>
          </div>
        </div>
      </div>

      <!-- Stopped/Error message -->
      <div v-if="status === 'stopped'" class="mt-1 ms-[18px] text-xs text-gray-400 italic">{{ $t('tools.createArtifact.generationStopped') }}</div>
      <div v-else-if="status === 'error' && errorMessage" class="mt-1 ms-[18px] text-xs text-gray-500">
        {{ errorMessage }}
      </div>

      <!-- Confirmation card -->
      <div v-if="confirmation && progressStage === 'awaiting_confirmation'" class="mt-2 ms-[18px] rounded-md border border-amber-200 bg-amber-50 p-2.5 space-y-2">
        <div class="text-xs font-medium text-gray-700">{{ $t('tools.createArtifact.confirm') }}</div>
        <div v-if="confirmation.visualizations?.length" class="flex flex-wrap gap-1">
          <span
            v-for="viz in confirmation.visualizations"
            :key="viz.id"
            class="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-medium bg-white border border-amber-200 text-gray-600"
          >
            {{ viz.title }}
          </span>
        </div>
        <input
          v-model="editableTitle"
          class="w-full px-2 py-1 text-xs border border-gray-200 rounded bg-white focus:outline-none focus:border-[#C2541E]"
          :placeholder="$t('tools.createArtifact.titlePlaceholder')"
        />
        <div class="flex items-center gap-2">
          <button class="px-2.5 py-1 text-xs font-medium text-white bg-[#C2541E] rounded hover:bg-[#A8330F] transition-colors" @click="approveConfirmation">{{ $t('tools.createArtifact.approve') }}</button>
          <button class="px-2.5 py-1 text-xs font-medium text-gray-600 bg-white border border-gray-200 rounded hover:bg-gray-50 transition-colors" @click="rejectConfirmation">{{ $t('tools.createArtifact.cancel') }}</button>
          <span class="text-[10px] text-gray-400">{{ $t('tools.createArtifact.autoApprovingIn', { n: confirmationCountdown }) }}</span>
        </div>
      </div>
      <!-- Preview Card -->
      <div
        v-if="(status === 'success' && createdArtifact) || status === 'running'"
        class="mt-1.5 ms-[18px] cursor-pointer group"
        @click="openArtifact"
      >
      <div class="flex items-center gap-2.5 px-2 py-1.5 rounded-md border border-gray-200 hover:border-gray-300 hover:bg-gray-50 transition-all max-w-xs">
        <!-- Thumbnail -->
        <div
          :class="[
            'w-10 h-10 rounded flex-shrink-0 overflow-hidden flex items-center justify-center',
            artifactMode === 'slides' ? 'bg-slate-800' : 'bg-[#F5F6F8]'
          ]"
        >
          <img
            v-if="thumbnailUrl && !thumbnailError"
            :src="thumbnailUrl"
            :alt="artifactTitle"
            class="w-full h-full object-cover"
            @error="thumbnailError = true"
          />
          <template v-else>
            <Spinner v-if="status === 'running'" class="w-4 h-4 text-[#C2541E]" />
            <Icon
              v-else
              :name="artifactMode === 'slides' ? 'heroicons:presentation-chart-bar' : 'heroicons:chart-bar-square'"
              :class="['w-4 h-4', artifactMode === 'slides' ? 'text-slate-400' : 'text-[#C2541E]']"
            />
          </template>
        </div>
        <!-- Title and info -->
        <div class="flex-1 min-w-0">
          <div class="text-xs font-medium text-gray-700 truncate">{{ artifactTitle || $t('tools.createArtifact.untitled') }}</div>
          <div class="text-[10px] text-gray-400">
            <span v-if="status === 'running'">{{ $t('tools.createArtifact.generating') }}</span>
            <span v-else>{{ artifactMode === 'slides' ? $t('tools.createArtifact.presentation') : $t('tools.createArtifact.dashboard') }}</span>
          </div>
          <button
            v-if="createdArtifact && !isCollapsed"
            @click.stop="copyArtifactId"
            class="flex items-center gap-0.5 text-[10px] text-gray-400 hover:text-gray-600 font-mono mt-0.5"
            :title="$t('tools.createArtifact.copyIdTooltip')"
          >
            <Icon name="heroicons:clipboard-document" class="w-3 h-3" />
            {{ createdArtifact.slice(0, 8) }}
          </button>
        </div>
        <Icon name="heroicons:arrow-top-right-on-square" class="w-3.5 h-3.5 text-gray-400 group-hover:text-gray-600 flex-shrink-0" />
      </div>
    </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch, onUnmounted } from 'vue'
import { useI18n } from 'vue-i18n'
import Spinner from '~/components/Spinner.vue'

const { t } = useI18n()

interface Props {
  toolExecution: {
    id: string
    tool_name: string
    tool_action?: string
    arguments_json?: {
      title?: string
      mode?: string
      prompt?: string
    }
    result_json?: {
      artifact_id?: string
      title?: string
      mode?: string
      error?: string
    }
    status: string
    result_summary?: string
    duration_ms?: number
    progress_stage?: string
    progress_payload?: any
  }
  readonly?: boolean
  superseded?: boolean
}

const props = defineProps<Props>()
const emit = defineEmits(['openArtifact', 'toggleSplitScreen'])
const toast = useToast()

const isCollapsed = ref(props.superseded === true)
const thumbnailError = ref(false)

// Basic computed values
const status = computed(() => props.toolExecution.status)
const progressStage = computed(() => (props.toolExecution as any).progress_stage || '')
const progressPayload = computed(() => (props.toolExecution as any).progress_payload || {})
const progressChars = computed(() => progressPayload.value?.chars)

// Validation progress
const validationAttempt = computed(() => progressPayload.value?.attempt || 0)
const validationMaxAttempts = computed(() => progressPayload.value?.max_attempts || 3)
const fixingErrors = computed(() => progressPayload.value?.errors || [])

// Artifact info
const artifactPrompt = computed(() => props.toolExecution.arguments_json?.prompt || '')
const artifactTitle = computed(() =>
  props.toolExecution.result_json?.title ||
  props.toolExecution.arguments_json?.title ||
  ''
)
const artifactMode = computed(() =>
  props.toolExecution.result_json?.mode ||
  props.toolExecution.arguments_json?.mode ||
  'page'
)
const createdArtifact = computed(() => props.toolExecution.result_json?.artifact_id)
const pendingArtifactId = computed(() => (props.toolExecution as any).pending_artifact_id)

const config = useRuntimeConfig()
const thumbnailUrl = computed(() => {
  const id = createdArtifact.value
  if (!id) return null
  return `${config.public.baseURL}/thumbnails/${id}.png`
})

// Slide progress tracking
const slideProgress = computed(() => (props.toolExecution as any).progress_slides || [])

// Confirmation state
const confirmation = computed(() => (props.toolExecution as any).confirmation || null)
const resolvedVisualizations = computed(() => (props.toolExecution as any).progress_visualizations || [])
const editableTitle = ref('')
const confirmationCountdown = ref(5)
let countdownInterval: ReturnType<typeof setInterval> | null = null

watch(confirmation, (val) => {
  if (val) {
    editableTitle.value = val.title || ''
    confirmationCountdown.value = 5
    if (countdownInterval) clearInterval(countdownInterval)
    countdownInterval = setInterval(() => {
      confirmationCountdown.value--
      if (confirmationCountdown.value <= 0) {
        if (countdownInterval) clearInterval(countdownInterval)
        countdownInterval = null
      }
    }, 1000)
  }
}, { immediate: true })

onUnmounted(() => {
  if (countdownInterval) clearInterval(countdownInterval)
})

async function approveConfirmation() {
  if (!confirmation.value?.confirmation_id) return
  if (countdownInterval) { clearInterval(countdownInterval); countdownInterval = null }
  try {
    await $fetch(`/api/artifacts/confirm/${confirmation.value.confirmation_id}`, {
      method: 'POST',
      body: { approved: true, title: editableTitle.value || null },
    })
  } catch {}
}

async function rejectConfirmation() {
  if (!confirmation.value?.confirmation_id) return
  if (countdownInterval) { clearInterval(countdownInterval); countdownInterval = null }
  try {
    await $fetch(`/api/artifacts/confirm/${confirmation.value.confirmation_id}`, {
      method: 'POST',
      body: { approved: false },
    })
  } catch {}
}

// Labels
const runningLabel = computed(() => artifactMode.value === 'slides' ? t('tools.createArtifact.creatingPresentation') : t('tools.createArtifact.creatingDashboard'))
const successLabel = computed(() => artifactMode.value === 'slides' ? t('tools.createArtifact.presentationCreated') : t('tools.createArtifact.dashboardCreated'))
const errorLabel = computed(() => artifactMode.value === 'slides' ? t('tools.createArtifact.failedPresentation') : t('tools.createArtifact.failedDashboard'))
const errorMessage = computed(() => props.toolExecution.result_json?.error || '')

const formatDuration = computed(() => {
  if (!props.toolExecution.duration_ms) return ''
  const seconds = (props.toolExecution.duration_ms / 1000).toFixed(1)
  return `${seconds}s`
})

// CLI terminal lines — turns the reactive build state into streamed CLI lines
const buildLines = computed(() => {
  const lines: any[] = []
  const mode = artifactMode.value
  const st = status.value

  // Plan phase — header + parsed "## " headers from the raw plan markdown
  lines.push({ key: 'plan-h', tool: true, msg: 'Plan — ' + (artifactTitle.value || 'dashboard') })
  const prompt = artifactPrompt.value || ''
  const headers = prompt
    .split('\n')
    .filter((l) => l.trim().startsWith('## '))
    .map((l) => l.replace(/^\s*##\s*/, '').trim())
    .filter((t) => t)
  if (headers.length) {
    for (const text of headers.slice(0, 6)) {
      lines.push({ key: 'plan-' + text, level: st === 'success' ? 'ok' : 'step', msg: text })
    }
  } else if (prompt.trim()) {
    const summary = prompt.trim().slice(0, 90)
    lines.push({
      key: 'plan-sum',
      level: st === 'success' ? 'ok' : 'step',
      msg: summary + (prompt.trim().length > 90 ? '…' : ''),
    })
  }

  // Analyze phase — one line per resolved visualization/query
  const vizzes = resolvedVisualizations.value || []
  if (vizzes.length) {
    lines.push({ key: 'analyze-h', tool: true, msg: 'Analyze — ' + vizzes.length + ' queries' })
    for (const viz of vizzes.slice(0, 8)) {
      lines.push({ key: 'viz-' + viz.id, level: 'ok', msg: viz.title })
    }
  }

  // Insights phase — real findings emitted by the backend (analysis-first phase B)
  const insights = progressPayload.value?.insight_lines
  if (Array.isArray(insights) && insights.length) {
    lines.push({ key: 'ins-h', tool: true, msg: 'Insights' })
    insights.slice(0, 8).forEach((it: any, i: number) => {
      lines.push({
        key: 'ins-' + i,
        level: it.level === 'warn' ? 'warn' : 'ok',
        msg: it.sub
          ? it.msg
          : (it.level === 'warn' ? ('WATCH ' + String(it.msg).replace(/^WATCH\s+/i, '')) : String(it.msg)),
        kpi: it.kpi || undefined,
        sub: !!it.sub,
      })
    })
  }

  // Running step — the currently-active stage
  if (st === 'running') {
    let label = 'processing'
    if (mode === 'slides' && slideProgress.value.length) {
      const done = slideProgress.value.filter((s: any) => s.status === 'done').length
      label = 'building slides (' + done + '/' + slideProgress.value.length + ')'
    } else {
      const stage = progressStage.value
      if (stage === 'generating' || stage === 'generating_code') {
        label = 'generating code' + (progressChars.value ? ' (' + progressChars.value + ' chars)' : '')
      } else if (stage === 'validating') {
        label = 'validating (attempt ' + validationAttempt.value + '/' + validationMaxAttempts.value + ')'
      } else if (stage === 'fixing_errors') {
        label = 'fixing errors (attempt ' + validationAttempt.value + '/' + validationMaxAttempts.value + ')'
      } else if (stage === 'saving_artifact') {
        label = 'saving artifact'
      }
    }
    lines.push({ key: 'run', level: 'active', msg: label })
  }

  // Done
  if (st === 'success') {
    lines.push({
      key: 'done',
      tool: true,
      level: 'ok',
      msg: mode === 'slides' ? 'Presentation ready' : 'Dashboard ready',
    })
  }

  return lines
})

// Actions
function toggleCollapsed() {
  isCollapsed.value = !isCollapsed.value
}

function openArtifact() {
  if (createdArtifact.value) {
    emit('openArtifact', { artifactId: createdArtifact.value })
  } else if (status.value === 'running' && pendingArtifactId.value) {
    emit('openArtifact', { artifactId: pendingArtifactId.value })
  } else if (status.value === 'running') {
    emit('openArtifact', { loading: true })
  }
}

async function copyArtifactId() {
  if (!createdArtifact.value) return
  try {
    await navigator.clipboard.writeText(createdArtifact.value)
    toast.add({ title: t('tools.createArtifact.copied'), description: t('tools.createArtifact.copiedDesc'), color: 'green' })
  } catch {
    toast.add({ title: t('tools.createArtifact.copyFailed'), color: 'red' })
  }
}
</script>

<style scoped>
.fade-enter-active,
.fade-leave-active { transition: opacity 0.3s ease; }
.fade-enter-from,
.fade-leave-to { opacity: 0; }

@keyframes shimmer { 0% { background-position: -100% 0; } 100% { background-position: 100% 0; } }
.tool-shimmer {
  background: linear-gradient(90deg, #888 0%, #999 25%, #ccc 50%, #999 75%, #888 100%);
  background-size: 200% 100%;
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  animation: shimmer 2s linear infinite;
  font-weight: 400;
  opacity: 1;
}

/* Clean build timeline (Claude-style) — replaces the black CLI terminal */
.cai-build {
  padding-left: 16px;
  border-left: 1.5px solid #E4DACB;
}
.cai-build-row {
  position: relative;
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 3px 0 3px 4px;
  font-size: 13px;
  color: #4b4640;
  line-height: 1.45;
}
.cai-build-row.is-head {
  font-weight: 600;
  color: #1c1e22;
  margin-top: 7px;
}
.cai-build-row.is-head:first-child { margin-top: 0; }
.cai-build-row.is-sub .cai-build-txt { color: #8a827a; font-size: 12.5px; }
.cai-build-row.is-active .cai-build-txt { color: #A8330F; }
.cai-build-ic {
  position: absolute;
  left: -25px;
  top: 3px;
  width: 16px;
  height: 16px;
  display: grid;
  place-items: center;
  background: #F5F6F8;
}
.cai-build-dot {
  width: 6px; height: 6px; border-radius: 50%;
  background: #d8cdbb;
}
.cai-build-txt { flex: 1; min-width: 0; }
.cai-build-kpi {
  margin-inline-start: 6px;
  font-size: 11px;
  font-variant-numeric: tabular-nums;
  color: #8a827a;
  background: #F5F6F8;
  border-radius: 5px;
  padding: 0 5px;
}
</style>
