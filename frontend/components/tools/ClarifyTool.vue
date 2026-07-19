<template>
  <div class="mt-1 mb-6" dir="auto">
    <!-- Header: spinner while running, checkmark when done -->
    <div class="flex items-center text-xs text-gray-500 mb-3">
      <Spinner v-if="status === 'running'" class="w-3 h-3 me-1.5 text-gray-400" />
      <Icon v-else name="heroicons-check" class="w-3 h-3 me-1.5 text-green-500" />
      <span v-if="status === 'running'" class="tool-shimmer">{{ $t('tools.clarify.clarifying') }}</span>
      <span v-else class="text-gray-500">{{ $t('tools.clarify.clarifying') }}</span>
    </div>

    <!-- Questions form (only when tool has finished and questions exist) -->
    <template v-if="questions.length && status !== 'running'">

    <!-- NEW: Claude-style sequential card (HYBRID_CLARIFY_CARD) -->
    <div v-if="cardModeEnabled && !isLocked" class="ms-4">
      <div class="bg-white border border-[#E7EAEE] rounded-2xl p-4 shadow-sm" dir="auto">
        <p v-if="cardDone" class="text-[13px] text-gray-400">Skipped — reply in chat below.</p>

        <template v-else-if="currentQuestion">
          <!-- Header: question + stepper -->
          <div class="flex items-start justify-between gap-3 mb-3">
            <p class="text-[14.5px] font-semibold text-gray-900 leading-snug" dir="auto">{{ currentQuestion.text }}</p>
            <div v-if="M > 1" class="flex items-center gap-1.5 flex-shrink-0 pt-0.5 text-[11.5px] text-gray-400 select-none">
              <button type="button" class="hover:text-gray-600 disabled:opacity-30" :disabled="cardIndex === 0" @click="cardIndex > 0 && (cardIndex--, focusRow = 0)">‹</button>
              <span>{{ cardIndex + 1 }} of {{ M }}</span>
              <button type="button" class="hover:text-gray-600 disabled:opacity-30" :disabled="cardIndex >= M - 1" @click="cardIndex < M - 1 && (cardIndex++, focusRow = 0)">›</button>
            </div>
          </div>

          <!-- Option rows -->
          <div v-if="currentQuestion.options?.length" class="space-y-0.5">
            <button
              v-for="(opt, j) in currentQuestion.options"
              :key="opt"
              type="button"
              @mouseenter="focusRow = j"
              @click="pickOption(j)"
              :class="[
                'flex items-center gap-2.5 w-full text-start px-2 py-1.5 rounded-xl transition-colors duration-100',
                (currentQuestion.multi_select ? isChecked(cardIndex, opt) : selectedChips[cardIndex] === opt)
                  ? 'bg-[#FBEFE4]'
                  : focusRow === j ? 'bg-[#FBFBFC]' : 'hover:bg-[#FBFBFC]',
              ]"
            >
              <span :class="[
                'w-[22px] h-[22px] rounded-md border flex-shrink-0 grid place-items-center text-[11px] font-semibold transition-colors',
                (currentQuestion.multi_select ? isChecked(cardIndex, opt) : selectedChips[cardIndex] === opt)
                  ? 'border-[#E8C9B5] bg-white text-[#A8330F]'
                  : 'border-[#E7EAEE] bg-white text-gray-400',
              ]">{{ j + 1 }}</span>
              <span class="text-[13.5px] text-gray-700" dir="auto">{{ opt }}</span>
            </button>

            <!-- "Something else…" row -->
            <button
              type="button"
              @mouseenter="focusRow = currentQuestion.options.length"
              @click="openOther()"
              :class="[
                'flex items-center gap-2.5 w-full text-start px-2 py-1.5 rounded-xl transition-colors duration-100',
                cardOtherOpen[cardIndex] ? 'bg-[#FBEFE4]' : focusRow === currentQuestion.options.length ? 'bg-[#FBFBFC]' : 'hover:bg-[#FBFBFC]',
              ]"
            >
              <span class="w-[22px] h-[22px] rounded-md border border-dashed border-[#D8DCE2] bg-white grid place-items-center text-[11px] text-gray-300 flex-shrink-0">+</span>
              <span class="text-[13.5px] text-gray-400" dir="auto">Something else…</span>
            </button>

            <!-- Free-text expander for "Something else…" -->
            <Transition name="expand">
              <div v-if="cardOtherOpen[cardIndex]" class="mt-1 px-3 py-2 rounded-xl border border-[#E8C9B5] bg-[#FBEFE4]">
                <input
                  ref="cardOtherInput"
                  v-model="otherTexts[cardIndex]"
                  type="text"
                  dir="auto"
                  placeholder="Type your answer…"
                  class="w-full text-[13.5px] bg-transparent outline-none placeholder-[#C9A48F] text-[#7A3B22]"
                  @keydown.enter.prevent="canAdvance && goNext()"
                />
              </div>
            </Transition>
          </div>

          <!-- Free-form question (no options) -->
          <div v-else class="px-3 py-2 rounded-xl border border-[#E7EAEE] bg-white focus-within:border-gray-300 transition-colors">
            <input
              v-model="freeTexts[cardIndex]"
              type="text"
              dir="auto"
              :placeholder="$t('tools.clarify.placeholder')"
              class="w-full text-[13.5px] bg-transparent outline-none placeholder-gray-400 text-gray-900"
              @keydown.enter.prevent="canAdvance && goNext()"
            />
          </div>

          <!-- Confirm / Continue (multi-select or after "Something else…") -->
          <div v-if="showAdvanceBtn" class="mt-2.5">
            <button
              type="button"
              :disabled="!canAdvance"
              @click="goNext()"
              :class="[
                'px-3 py-1.5 text-[12.5px] font-medium rounded-lg transition-colors',
                canAdvance ? 'bg-[#C2541E] text-white hover:bg-[#A8330F] cursor-pointer' : 'bg-gray-100 text-gray-400 cursor-not-allowed',
              ]"
            >{{ advanceLabel }}</button>
          </div>

          <!-- Footer: keyboard hint + Skip -->
          <div class="flex items-center justify-between gap-3 mt-3 pt-2.5 border-t border-[#F0F1F3]">
            <span class="text-[11px] text-gray-400 select-none">↑↓ navigate · Enter select · 1-9 quick pick</span>
            <button type="button" @click="skipQuestion()" class="border border-[#E7EAEE] rounded-lg px-3 py-1 text-[12px] text-gray-400 hover:bg-[#F5F6F8]">{{ cardIndex >= M - 1 ? 'Skip & finish' : 'Skip' }}</button>
          </div>
        </template>
      </div>

      <p class="text-[11.5px] text-gray-400 mt-2 ms-1">Or reply directly in the chat — typing anything answers this.</p>
    </div>

    <!-- EXISTING all-at-once form (untouched) -->
    <div v-else class="space-y-4 ms-4">

      <div v-for="(q, i) in questions" :key="i" class="space-y-1.5">
        <p class="text-sm font-medium text-gray-900" dir="auto">{{ q.text }}</p>

        <!-- Multi-pick options (select-all-that-apply) -->
        <div v-if="q.options?.length && q.multi_select" class="space-y-1">
          <button
            v-for="(opt, j) in q.options"
            :key="opt"
            type="button"
            :disabled="isLocked"
            @click="!isLocked && toggleMulti(i, opt)"
            :class="[
              'flex items-center gap-2.5 w-full text-start px-3 py-2 rounded-lg border transition-all duration-100',
              isChecked(i, opt)
                ? 'border-sky-200 bg-sky-50'
                : isLocked
                  ? 'border-gray-100 bg-white opacity-40 cursor-default'
                  : 'border-gray-200 bg-white hover:border-gray-300 hover:bg-gray-50 cursor-pointer',
            ]"
          >
            <span
              :class="[
                'w-5 h-5 rounded flex-shrink-0 flex items-center justify-center transition-colors duration-100',
                isChecked(i, opt) ? 'bg-sky-500 text-white' : 'bg-gray-100 text-gray-400',
              ]"
            >
              <Icon v-if="isChecked(i, opt)" name="heroicons-check" class="w-3.5 h-3.5" />
            </span>
            <span
              dir="auto"
              :class="[
                'text-sm transition-colors duration-100',
                isChecked(i, opt) ? 'text-sky-700 font-medium' : 'text-gray-600',
              ]"
            >
              {{ opt }}
            </span>
          </button>

          <!-- "Other…" free-text expander (multi) -->
          <Transition name="expand">
            <div
              v-if="isOtherChecked(i) && !isLocked"
              class="px-3 py-2 rounded-lg border border-sky-200 bg-sky-50"
            >
              <input
                ref="otherInputRefs"
                v-model="otherTexts[i]"
                type="text"
                dir="auto"
                placeholder="Describe…"
                class="w-full text-sm bg-transparent outline-none placeholder-sky-300 text-sky-700"
                @keydown.enter.prevent="allAnswered && submit()"
              />
            </div>
          </Transition>
        </div>

        <!-- Lettered options (single-pick) -->
        <div v-else-if="q.options?.length" class="space-y-1">
          <button
            v-for="(opt, j) in q.options"
            :key="opt"
            type="button"
            :disabled="isLocked"
            @click="!isLocked && selectOption(i, opt)"
            :class="[
              'flex items-center gap-2.5 w-full text-start px-3 py-2 rounded-lg border transition-all duration-100',
              selectedChips[i] === opt
                ? 'border-sky-200 bg-sky-50'
                : isLocked
                  ? 'border-gray-100 bg-white opacity-40 cursor-default'
                  : 'border-gray-200 bg-white hover:border-gray-300 hover:bg-gray-50 cursor-pointer',
            ]"
          >
            <span
              :class="[
                'w-5 h-5 rounded text-[10px] font-bold flex-shrink-0 flex items-center justify-center transition-colors duration-100',
                selectedChips[i] === opt ? 'bg-sky-500 text-white' : 'bg-gray-100 text-gray-500',
              ]"
            >
              {{ String.fromCharCode(65 + j) }}
            </span>
            <span
              dir="auto"
              :class="[
                'text-sm transition-colors duration-100',
                selectedChips[i] === opt ? 'text-sky-700 font-medium' : 'text-gray-600',
              ]"
            >
              {{ opt }}
            </span>
          </button>

          <!-- "Other…" free-text expander -->
          <Transition name="expand">
            <div
              v-if="isOtherSelected(i) && !isLocked"
              class="px-3 py-2 rounded-lg border border-sky-200 bg-sky-50"
            >
              <input
                ref="otherInputRefs"
                v-model="otherTexts[i]"
                type="text"
                dir="auto"
                placeholder="Describe…"
                class="w-full text-sm bg-transparent outline-none placeholder-sky-300 text-sky-700"
                @keydown.enter.prevent="allAnswered && submit()"
              />
            </div>
          </Transition>
        </div>

        <!-- Free-form question -->
        <div
          v-else-if="!isLocked"
          class="px-3 py-2 rounded-lg border border-gray-200 bg-white focus-within:border-gray-400 transition-colors"
        >
          <input
            v-model="freeTexts[i]"
            type="text"
            dir="auto"
            :placeholder="$t('tools.clarify.placeholder')"
            class="w-full text-sm bg-transparent outline-none placeholder-gray-400 text-gray-900"
            @keydown.enter.prevent="allAnswered && submit()"
          />
        </div>
        <p v-else class="text-sm text-gray-700 px-1" dir="auto">{{ freeTexts[i] || '—' }}</p>
      </div>

      <!-- Submit -->
      <button
        v-if="!isLocked"
        type="button"
        :disabled="!allAnswered"
        @click="submit"
        :class="[
          'px-2.5 py-1 text-xs font-medium rounded-md transition-colors duration-100',
          allAnswered
            ? 'bg-sky-500 text-white hover:bg-sky-600 cursor-pointer'
            : 'bg-gray-100 text-gray-400 cursor-not-allowed',
        ]"
      >
        {{ hasMulti ? `Confirm (${multiSelectedCount})` : $t('tools.clarify.submit') }}
      </button>
    </div>

    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, nextTick, watch } from 'vue'
import Spinner from '~/components/Spinner.vue'

interface ClarifyQuestion {
  text: string
  options?: string[]
  // HYBRID_CLARIFY_MULTI: only present when the model emitted it (flag on) —
  // absent/false = single-pick, byte-identical to before.
  multi_select?: boolean
}

// Separator used to join multi-pick selections into the single answer string
// AND to persist/rehydrate the checked labels (see persist + applyPersistedResponse).
const MULTI_SEP = ', '

interface ClarifyResponse {
  selected_chips?: string[]
  other_texts?: string[]
  free_texts?: string[]
}

interface ToolExecution {
  id: string
  tool_name: string
  status: string
  arguments_json?: {
    questions?: ClarifyQuestion[]
    context?: string
  }
  result_json?: {
    status?: string
    user_response?: ClarifyResponse | null
  } | null
}

const props = withDefaults(
  defineProps<{
    toolExecution: ToolExecution
    alreadyAnswered?: boolean
    systemCompletionId?: string | null
  }>(),
  { alreadyAnswered: false, systemCompletionId: null }
)

const storageKey = computed(() => `clarify:${props.toolExecution.id}`)
const status = computed(() => props.toolExecution.status)

// Normalize the raw tool-call args. `arguments_json.questions` is whatever the
// model emitted — a weak model sometimes returns plain STRINGS (or objects with
// `question`/`label` instead of `text`) instead of the `{text, options}` shape.
// Coerce every item to `{text, options}` and drop truly-empty ones so the form
// never renders an unlabeled, dead-end text box.
const questions = computed<ClarifyQuestion[]>(() => {
  const raw = props.toolExecution?.arguments_json?.questions
  const list = Array.isArray(raw) ? raw : []
  return list
    .map((q: any): ClarifyQuestion => {
      if (typeof q === 'string') return { text: q }
      if (q && typeof q === 'object') {
        return { text: q.text ?? q.question ?? q.label ?? '', options: q.options, multi_select: !!q.multi_select }
      }
      return { text: '' }
    })
    .filter((q) => (q.text ?? '').trim().length > 0)
})

const persistedResponse = computed<ClarifyResponse | null>(
  () => props.toolExecution?.result_json?.user_response ?? null
)
const hasPersistedResponse = computed(() => {
  const r = persistedResponse.value
  if (!r) return false
  return (r.selected_chips?.some(Boolean) || r.other_texts?.some(Boolean) || r.free_texts?.some(Boolean)) ?? false
})

const selectedChips = ref<string[]>([])
const otherTexts = ref<string[]>([])
const freeTexts = ref<string[]>([])
// HYBRID_CLARIFY_MULTI: per-question array of checked option labels (only used
// for questions where multi_select is true). Single-pick uses selectedChips.
const multiSelected = ref<string[][]>([])
const submitted = ref(false)
const otherInputRefs = ref<HTMLInputElement[]>([])

// HYBRID_CLARIFY_CARD: Claude-style sequential single-question card. Self-read from
// the hybrid-flags API (same pattern as ConnectorsActionStrip.vue / DecisionCard.vue),
// fail-soft OFF. When ON, one card renders one question at a time; when OFF the existing
// all-at-once markup is byte-identical.
const cardModeEnabled = ref(false)
const cardIndex = ref(0)      // which question the card is showing
const focusRow = ref(0)       // keyboard focus highlight within the current question
const cardDone = ref(false)   // all questions skipped → dismiss (no submit)
const cardOtherOpen = ref<boolean[]>([])          // per-question "Something else…" input revealed
const cardOtherInput = ref<HTMLInputElement | null>(null)

const isLocked = computed(() =>
  submitted.value || hasPersistedResponse.value || props.alreadyAnswered
)

function isOtherOption(opt: string) {
  return /^other/i.test(opt.trim())
}

function isOtherSelected(i: number) {
  return isOtherOption(selectedChips.value[i] ?? '')
}

// --- multi-pick helpers (HYBRID_CLARIFY_MULTI) ---
function isChecked(i: number, opt: string): boolean {
  return (multiSelected.value[i] ?? []).includes(opt)
}
function isOtherChecked(i: number): boolean {
  return (multiSelected.value[i] ?? []).some(isOtherOption)
}
function toggleMulti(i: number, opt: string) {
  const cur = multiSelected.value[i] ? [...multiSelected.value[i]] : []
  const at = cur.indexOf(opt)
  if (at >= 0) cur.splice(at, 1)
  else cur.push(opt)
  multiSelected.value[i] = cur
  if (isOtherOption(opt) && at < 0) {
    nextTick(() => otherInputRefs.value[0]?.focus())
  }
}

const hasMulti = computed(() =>
  questions.value.some((q) => q.multi_select && (q.options?.length ?? 0) > 0)
)
const multiSelectedCount = computed(() =>
  questions.value.reduce(
    (n, q, i) => n + (q.multi_select && q.options?.length ? (multiSelected.value[i]?.length ?? 0) : 0),
    0
  )
)

function effectiveAnswer(i: number): string {
  const q = questions.value[i]
  if (!q) return ''
  if (q.options?.length && q.multi_select) {
    const picks = multiSelected.value[i] ?? []
    if (!picks.length) return ''
    const parts = picks
      .map((opt) => (isOtherOption(opt) ? (otherTexts.value[i]?.trim() ?? '') : opt))
      .filter(Boolean)
    return parts.join(MULTI_SEP)
  }
  if (q.options?.length) {
    if (isOtherSelected(i)) return otherTexts.value[i]?.trim() ?? ''
    return selectedChips.value[i] ?? ''
  }
  return freeTexts.value[i]?.trim() ?? ''
}

const allAnswered = computed(() =>
  questions.value.length > 0 &&
  questions.value.every((_, i) => effectiveAnswer(i) !== '')
)

// Auto-submit when all chip-only questions are answered (no free-form pending).
// Multi-pick questions are excluded — they require an explicit Confirm click.
const allChipBased = computed(() =>
  questions.value.every((q, i) => (q.options?.length ?? 0) > 0 && !q.multi_select && !isOtherSelected(i))
)

watch(allAnswered, (val) => {
  // Card mode owns its own advance/submit flow — never auto-submit from the shared watcher.
  if (val && allChipBased.value && !isLocked.value && !cardModeEnabled.value) submit()
})

function initArrays(len: number) {
  selectedChips.value = Array(len).fill('')
  otherTexts.value = Array(len).fill('')
  freeTexts.value = Array(len).fill('')
  multiSelected.value = Array.from({ length: len }, () => [])
  cardOtherOpen.value = Array(len).fill(false)
}

function applyPersistedResponse(r: ClarifyResponse) {
  const n = questions.value.length
  const pad = (arr: string[] | undefined) => {
    const out = Array(n).fill('')
    ;(arr || []).slice(0, n).forEach((v, idx) => { out[idx] = v ?? '' })
    return out
  }
  selectedChips.value = pad(r.selected_chips)
  otherTexts.value = pad(r.other_texts)
  freeTexts.value = pad(r.free_texts)
  // Multi-pick persists its checked labels joined into selected_chips[i]; rebuild
  // the per-question array (defensively keep only labels that are real options,
  // preserving option order).
  multiSelected.value = questions.value.map((q, i) => {
    if (q.multi_select && q.options?.length) {
      const raw = selectedChips.value[i] || ''
      if (!raw) return []
      const labels = raw.split(MULTI_SEP).map((s) => s.trim()).filter(Boolean)
      return q.options.filter((o) => labels.includes(o))
    }
    return []
  })
}

onMounted(() => {
  initArrays(questions.value.length)
  loadCardFlag()
  window.addEventListener('keydown', onCardKey)
  // Prefer backend-persisted response (survives reload + cross-device)
  if (hasPersistedResponse.value && persistedResponse.value) {
    applyPersistedResponse(persistedResponse.value)
    return
  }
  // Fall back to sessionStorage for in-flight, unsaved selections
  const saved = sessionStorage.getItem(storageKey.value)
  if (saved) {
    try {
      const parsed = JSON.parse(saved)
      submitted.value = parsed.submitted ?? false
      if (parsed.selectedChips) selectedChips.value = parsed.selectedChips
      if (parsed.otherTexts) otherTexts.value = parsed.otherTexts
      if (parsed.freeTexts) freeTexts.value = parsed.freeTexts
      if (parsed.multiSelected) multiSelected.value = parsed.multiSelected
    } catch { /* ignore */ }
  }
})

watch(questions, (qs) => {
  if (qs.length && selectedChips.value.length === 0) initArrays(qs.length)
}, { immediate: false })

// If clarify_response_json arrives via SSE after mount, rehydrate the form.
watch(persistedResponse, (r) => {
  if (r && hasPersistedResponse.value) applyPersistedResponse(r)
})

function selectOption(index: number, option: string) {
  selectedChips.value[index] = selectedChips.value[index] === option ? '' : option
  if (isOtherOption(option)) {
    nextTick(() => otherInputRefs.value[0]?.focus())
  }
}

function assemblePrompt(): string {
  // Same "Q: …  \nA: …" format as before. In the all-at-once UI every question is
  // answered (allAnswered guard) so this is unchanged; the card may skip questions,
  // which contribute nothing (dropped here rather than emitting an empty A:).
  return questions.value
    .map((q, i) => ({ q, a: effectiveAnswer(i) }))
    .filter((x) => x.a !== '')
    .map((x) => `Q: ${x.q.text}  \nA: ${x.a}`)
    .join('\n\n')
}

// selected_chips carries single-pick labels as before; for a multi-pick question
// it carries the checked labels joined by MULTI_SEP so the existing string[] shape
// (and backend schema) is unchanged and rehydration can split them back.
function selectedChipsForPersist(): string[] {
  return questions.value.map((q, i) =>
    q.multi_select && q.options?.length
      ? (multiSelected.value[i] ?? []).join(MULTI_SEP)
      : (selectedChips.value[i] ?? '')
  )
}

async function persistResponseToBackend() {
  if (!props.systemCompletionId) return
  const res = await useMyFetch(
    `/completions/${props.systemCompletionId}/tool_executions/${props.toolExecution.id}/clarify_response`,
    {
      method: 'POST',
      body: {
        selected_chips: selectedChipsForPersist(),
        other_texts: [...otherTexts.value],
        free_texts: [...freeTexts.value],
      },
    }
  )
  if (res?.error?.value) {
    // Non-blocking: sessionStorage still holds the answer for this tab.
    console.warn('Failed to persist clarify response', res.error.value)
  }
}

function submit() {
  if (!allAnswered.value) return
  emitAnswer()
}

// Shared final emit — identical outgoing contract for BOTH the all-at-once UI and the
// card: persist to sessionStorage, POST the clarify_response, and dispatch the same
// `prompt:prefill` event with the assembled Q/A text. The card just fills the SAME
// selectedChips/otherTexts/freeTexts/multiSelected arrays before calling this.
function emitAnswer() {
  submitted.value = true
  sessionStorage.setItem(
    storageKey.value,
    JSON.stringify({ submitted: true, selectedChips: [...selectedChips.value], otherTexts: [...otherTexts.value], freeTexts: [...freeTexts.value], multiSelected: multiSelected.value.map((a) => [...(a || [])]) })
  )
  persistResponseToBackend()
  window.dispatchEvent(new CustomEvent('prompt:prefill', { detail: { text: assemblePrompt(), autoSubmit: true } }))
}

// ── HYBRID_CLARIFY_CARD (sequential card) ────────────────────────────────────
async function loadCardFlag() {
  try {
    const resp = await useMyFetch('/organization/hybrid-flags', { method: 'GET' })
    const rows = ((resp as any)?.data?.value as any[]) || []
    const row = rows.find((r) => r?.key === 'CLARIFY_CARD' || r?.env_name === 'HYBRID_CLARIFY_CARD')
    cardModeEnabled.value = !!row?.effective
  } catch { cardModeEnabled.value = false }
}

const M = computed(() => questions.value.length)
const currentQuestion = computed<ClarifyQuestion | null>(() => questions.value[cardIndex.value] ?? null)

const showAdvanceBtn = computed(() => {
  const q = currentQuestion.value
  if (!q) return false
  if (q.multi_select && (q.options?.length ?? 0) > 0) return true
  return !!cardOtherOpen.value[cardIndex.value]
})
const canAdvance = computed(() => effectiveAnswer(cardIndex.value) !== '')
const advanceLabel = computed(() => {
  const q = currentQuestion.value
  if (q?.multi_select && (q.options?.length ?? 0) > 0) {
    return `Confirm (${multiSelected.value[cardIndex.value]?.length ?? 0})`
  }
  return cardIndex.value >= M.value - 1 ? 'Done' : 'Continue'
})

function pickOption(idx: number) {
  const i = cardIndex.value
  const q = questions.value[i]
  if (isLocked.value || !q || !q.options) return
  const opt = q.options[idx]
  if (opt == null) return
  if (q.multi_select) {
    toggleMulti(i, opt)
    if (isOtherOption(opt)) cardOtherOpen.value[i] = isChecked(i, opt)
    return
  }
  if (isOtherOption(opt)) {
    selectedChips.value[i] = opt
    cardOtherOpen.value[i] = true
    nextTick(() => cardOtherInput.value?.focus())
    return
  }
  selectedChips.value[i] = opt
  cardOtherOpen.value[i] = false
  window.setTimeout(() => { if (!isLocked.value && cardIndex.value === i) goNext() }, 250)
}

function openOther() {
  const i = cardIndex.value
  const q = questions.value[i]
  if (isLocked.value || !q) return
  if (q.multi_select && (q.options?.length ?? 0) > 0) {
    if (!isOtherChecked(i)) toggleMulti(i, 'Other')
  } else if ((q.options?.length ?? 0) > 0) {
    selectedChips.value[i] = 'Other'
  }
  cardOtherOpen.value[i] = true
  nextTick(() => cardOtherInput.value?.focus())
}

function goNext() {
  if (isLocked.value) return
  if (cardIndex.value < M.value - 1) {
    cardIndex.value++
    focusRow.value = 0
  } else {
    finishCard()
  }
}

function skipQuestion() {
  const i = cardIndex.value
  selectedChips.value[i] = ''
  otherTexts.value[i] = ''
  freeTexts.value[i] = ''
  multiSelected.value[i] = []
  cardOtherOpen.value[i] = false
  goNext()
}

function finishCard() {
  const anyAnswered = questions.value.some((_, i) => effectiveAnswer(i) !== '')
  if (!anyAnswered) { cardDone.value = true; return }  // all skipped → dismiss, no submit
  emitAnswer()
}

function onCardKey(e: KeyboardEvent) {
  if (!cardModeEnabled.value || isLocked.value || cardDone.value) return
  const t = e.target as HTMLElement | null
  const tag = (t?.tagName || '').toLowerCase()
  if (tag === 'input' || tag === 'textarea' || t?.isContentEditable) return
  const q = currentQuestion.value
  if (!q) return
  const opts = q.options ?? []
  if (!opts.length) return  // free-form question is driven by its input (Enter), not these keys
  const lastRow = opts.length  // index of the "Something else…" row
  if (e.key >= '1' && e.key <= '9') {
    const idx = parseInt(e.key, 10) - 1
    if (idx < opts.length) { e.preventDefault(); pickOption(idx) }
    return
  }
  if (e.key === 'ArrowDown') { e.preventDefault(); focusRow.value = Math.min(focusRow.value + 1, lastRow) }
  else if (e.key === 'ArrowUp') { e.preventDefault(); focusRow.value = Math.max(focusRow.value - 1, 0) }
  else if (e.key === 'Enter') {
    e.preventDefault()
    if (focusRow.value >= lastRow) openOther()
    else pickOption(focusRow.value)
  }
}

onUnmounted(() => { window.removeEventListener('keydown', onCardKey) })
</script>

<style scoped>
.tool-shimmer {
  background: linear-gradient(90deg, #888 0%, #999 25%, #ccc 50%, #999 75%, #888 100%);
  background-size: 200% 100%;
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  animation: shimmer 2s linear infinite;
}
@keyframes shimmer {
  0% { background-position: -100% 0; }
  100% { background-position: 100% 0; }
}
.expand-enter-active,
.expand-leave-active {
  transition: opacity 0.15s ease, transform 0.15s ease;
}
.expand-enter-from,
.expand-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
</style>
