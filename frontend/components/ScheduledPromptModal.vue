<template>
    <UModal v-model="isOpen" :ui="{ width: 'sm:max-w-2xl' }">
        <UCard :ui="{ body: { padding: 'px-5 py-4 sm:p-5' }, header: { padding: 'px-5 py-3 sm:px-5 sm:py-3' }, footer: { padding: 'px-5 py-3 sm:px-5 sm:py-3' } }">
            <template #header>
                <div class="flex items-center justify-between">
                    <div class="min-w-0">
                        <h3 class="text-sm font-semibold text-gray-900">{{ isEditing ? $t('scheduledPrompt.editTitle') : $t('scheduledPrompt.newTitle') }}</h3>
                        <NuxtLink
                            v-if="isEditing && reportId"
                            :to="`/reports/${reportId}`"
                            class="mt-0.5 inline-flex items-center gap-1 text-[11px] text-[#C2541E] hover:text-[#A8330F]"
                            @click="isOpen = false"
                        >
                            <Icon name="heroicons:chat-bubble-left-right" class="w-3 h-3" />
                            {{ reportTitle }}
                        </NuxtLink>
                    </div>
                    <UButton color="gray" variant="ghost" icon="i-heroicons-x-mark-20-solid" size="xs" @click="isOpen = false" />
                </div>
            </template>

            <!-- Source: a new task, or convert a past chat/summary (no second composer) -->
            <div v-if="!isEditing" class="mb-3">
                <div class="text-[10px] font-semibold uppercase tracking-wide text-gray-400 mb-1.5">Source</div>
                <div class="inline-flex gap-0.5 p-0.5 bg-gray-100 rounded-lg">
                    <button type="button" class="px-3 py-1 text-[12px] rounded-md font-medium transition-colors flex items-center gap-1.5"
                        :class="taskSource === 'new' ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-400 hover:text-gray-600'"
                        @click="taskSource = 'new'"><span v-if="taskSource === 'new'" class="w-1.5 h-1.5 rounded-full bg-[#C2541E]" />New task</button>
                    <button type="button" class="px-3 py-1 text-[12px] rounded-md font-medium transition-colors flex items-center gap-1.5"
                        :class="taskSource === 'hist' ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-400 hover:text-gray-600'"
                        @click="openHistory"><Icon name="heroicons:clock" class="w-3.5 h-3.5" />From history</button>
                </div>
            </div>

            <!-- From history: pick a past chat/summary → fills the task -->
            <div v-if="!isEditing && taskSource === 'hist'" class="mb-3">
                <div class="border border-gray-200 rounded-xl overflow-hidden bg-[#F7F3EC]">
                    <div class="flex items-center gap-2 px-3 py-2 border-b border-gray-200">
                        <Icon name="heroicons:magnifying-glass" class="w-3.5 h-3.5 text-gray-400" />
                        <input v-model="histQuery" placeholder="Search your chats & summaries…" class="bg-transparent outline-none text-[13px] w-full" />
                    </div>
                    <div class="max-h-44 overflow-y-auto bg-white">
                        <div v-for="r in filteredHistory" :key="r.id"
                            class="flex items-center gap-2.5 px-3 py-2 cursor-pointer hover:bg-[#F5F6F8]"
                            :class="histSelectedId === r.id ? 'bg-[#F5F6F8]' : ''"
                            @click="pickHistory(r)">
                            <Icon name="heroicons:chat-bubble-left-right" class="w-4 h-4 text-[#C2541E] flex-shrink-0" />
                            <span class="text-[13px] font-medium truncate">{{ r.title }}</span>
                            <span class="ms-auto text-[11px] text-gray-400 flex-shrink-0">{{ r._ago }}</span>
                            <Icon v-if="histSelectedId === r.id" name="heroicons:check" class="w-4 h-4 text-[#C2541E] flex-shrink-0" />
                        </div>
                        <div v-if="histLoading" class="px-3 py-3 text-center text-gray-400 text-[12px]">Loading…</div>
                        <div v-else-if="!filteredHistory.length" class="px-3 py-3 text-center text-gray-400 text-[12px]">{{ histQuery ? 'No matches' : 'No chats yet' }}</div>
                    </div>
                </div>
                <p class="text-[11.5px] text-gray-500 mt-1.5">Fills the task from that chat. Tweak it below before scheduling.</p>
            </div>

            <!-- Task -->
            <div>
                <div class="text-[10px] font-semibold uppercase tracking-wide text-gray-400 mb-1.5">Task</div>
                <div class="border border-gray-200 rounded-xl bg-white px-3 py-2.5 focus-within:border-[#C2541E] transition-colors">
                    <textarea v-model="promptText" rows="2" placeholder="Ask a question, or give a task…"
                        class="w-full border-0 outline-none resize-none text-[14px] leading-relaxed text-gray-900 bg-transparent"></textarea>
                </div>
            </div>

            <!-- Runs on: inherited context (read-only — set on the main composer) -->
            <div class="mt-3">
                <div class="text-[10px] font-semibold uppercase tracking-wide text-gray-400 mb-1.5">Runs on</div>
                <div class="flex flex-wrap items-center gap-1.5 text-[12px]">
                    <span v-for="d in ctxChips" :key="d" class="inline-flex items-center gap-1 bg-white border border-gray-200 rounded-full px-2.5 py-0.5">{{ d }}</span>
                    <span v-if="!ctxChips.length" class="inline-flex items-center gap-1 bg-[#FBF0E7] border border-[#E8C9B5] text-[#A8330F] font-semibold rounded-full px-2.5 py-0.5">
                        <Icon name="heroicons:bolt" class="w-3 h-3" /> All data · Auto
                    </span>
                </div>
            </div>

            <!-- Schedule -->
            <div class="mt-3">
                <div class="text-xs text-gray-500 mb-1.5">{{ $t('scheduledPrompt.schedule') }}</div>

                <div class="flex gap-0.5 p-0.5 bg-gray-100 rounded w-fit mb-2">
                    <button
                        v-for="t in scheduleTypes"
                        :key="t.value"
                        class="px-2 py-0.5 text-[11px] rounded transition-colors"
                        :class="scheduleType === t.value ? 'bg-white text-gray-900 shadow-sm font-medium' : 'text-gray-400 hover:text-gray-600'"
                        @click="scheduleType = t.value"
                    >
                        {{ t.label }}
                    </button>
                </div>

                <div v-if="scheduleType === 'once'" class="flex items-center gap-1.5 text-xs text-gray-600">
                    <span>{{ $t('scheduledPrompt.runIn') }}</span>
                    <input v-model.number="delayAmount" type="number" min="1" class="w-14 rounded border border-gray-200 px-1.5 py-1 text-xs text-center" />
                    <select v-model="delayUnit" class="rounded border border-gray-200 px-1.5 py-1 text-xs">
                        <option value="minutes">{{ $t('scheduledPrompt.unitMinutes') }}</option>
                        <option value="hours">{{ $t('scheduledPrompt.unitHours') }}</option>
                        <option value="days">{{ $t('scheduledPrompt.unitDays') }}</option>
                    </select>
                </div>

                <div v-else class="flex items-center gap-1.5 text-xs text-gray-600 flex-wrap">
                    <span>{{ $t('scheduledPrompt.every') }}</span>
                    <template v-if="recurInterval === 'minutes' || recurInterval === 'hours'">
                        <input v-model.number="recurEveryN" type="number" min="1" :max="recurInterval === 'minutes' ? 59 : 23"
                            class="w-12 rounded border border-gray-200 px-1 py-1 text-xs text-center" />
                    </template>
                    <select v-model="recurInterval" class="rounded border border-gray-200 px-1.5 py-1 text-xs">
                        <option value="minutes">{{ $t('scheduledPrompt.intervalMinutes') }}</option>
                        <option value="hours">{{ $t('scheduledPrompt.intervalHours') }}</option>
                        <option value="day">{{ $t('scheduledPrompt.intervalDay') }}</option>
                        <option value="weekdays">{{ $t('scheduledPrompt.intervalWeekdays') }}</option>
                        <option value="week">{{ $t('scheduledPrompt.intervalWeek') }}</option>
                        <option value="month">{{ $t('scheduledPrompt.intervalMonth') }}</option>
                    </select>
                    <template v-if="recurInterval === 'day' || recurInterval === 'weekdays' || recurInterval === 'week' || recurInterval === 'month'">
                        <span>{{ $t('scheduledPrompt.at') }}</span>
                        <select v-model="recurHour" class="rounded border border-gray-200 px-1.5 py-1 text-xs">
                            <option v-for="h in 24" :key="h - 1" :value="h - 1">{{ String(h - 1).padStart(2, '0') }}:00</option>
                        </select>
                    </template>
                    <template v-if="recurInterval === 'week'">
                        <span>{{ $t('scheduledPrompt.on') }}</span>
                        <div class="flex items-center gap-1">
                            <button
                                v-for="d in weekdays"
                                :key="d.value"
                                type="button"
                                @click="toggleRecurDay(d.value)"
                                :title="d.label"
                                :aria-pressed="recurDays.includes(d.value)"
                                class="flex items-center justify-center w-6 h-6 rounded-full text-[11px] font-medium border transition-colors"
                                :class="recurDays.includes(d.value)
                                    ? 'bg-[#C2541E] text-white border-[#C2541E]'
                                    : 'bg-white text-gray-500 border-gray-200 hover:border-gray-300'"
                            >
                                {{ d.short }}
                            </button>
                        </div>
                    </template>
                    <template v-if="recurInterval === 'month'">
                        <span>{{ $t('scheduledPrompt.onDay') }}</span>
                        <select v-model="recurDayOfMonth" class="rounded border border-gray-200 px-1.5 py-1 text-xs">
                            <option v-for="d in 28" :key="d" :value="d">{{ d }}</option>
                        </select>
                    </template>
                </div>
            </div>

            <!-- Active toggle (edit mode) -->
            <div v-if="isEditing" class="mt-3 flex items-center justify-between">
                <span class="text-xs text-gray-500">{{ $t('scheduledPrompt.active') }}</span>
                <button
                    @click="isActive = !isActive"
                    class="relative inline-flex h-4 w-7 items-center rounded-full transition-colors"
                    :class="isActive ? 'bg-[#C2541E]' : 'bg-gray-300'"
                >
                    <span class="inline-block h-3 w-3 rounded-full bg-white transition-transform" :class="isActive ? 'translate-x-3.5' : 'translate-x-0.5'" />
                </button>
            </div>

            <!-- Notification subscribers -->
            <div v-if="smtpEnabled" class="border-t border-gray-100 pt-3 mt-3">
                <label class="flex items-start gap-2 cursor-pointer select-none">
                    <UCheckbox v-model="sendSummaryEmail" @change="userTouchedEmailToggle = true" class="mt-0.5" />
                    <span class="flex items-center gap-1.5 text-xs text-gray-600">
                        <Icon name="heroicons:envelope" class="w-3 h-3" />
                        {{ $t('scheduledPrompt.notifyAfterRun') }}
                    </span>
                </label>
                <p v-if="promptMentionsEmail" class="text-[11px] text-amber-600 mt-1 ms-6">
                    {{ $t('scheduledPrompt.promptSendsEmailHint') }}
                </p>
                <div v-if="sendSummaryEmail" class="flex flex-wrap items-center gap-1 border border-gray-200 rounded px-2 py-1 min-h-[30px] mt-2 ms-6 focus-within:ring-1 focus-within:ring-[#C2541E] focus-within:border-[#C2541E] bg-white">
                    <span v-for="(sub, idx) in subscribers" :key="idx"
                        class="inline-flex items-center gap-0.5 bg-gray-100 text-gray-600 text-[11px] px-1.5 py-0.5 rounded-full">
                        {{ sub.type === 'user' ? getMemberName(sub.id) : sub.address }}
                        <button @click="removeSubscriber(idx)" class="hover:text-red-500 outline-none">
                            <Icon name="heroicons:x-mark" class="w-2.5 h-2.5" />
                        </button>
                    </span>
                    <div class="relative flex-1 min-w-[120px]">
                        <input ref="inputRef" v-model="inputValue" type="text"
                            class="w-full border-none outline-none text-xs bg-transparent p-0"
                            :placeholder="$t('scheduledPrompt.emailOrMemberPlaceholder')"
                            @keydown.enter.prevent="handleEnter"
                            @keydown.,.prevent="handleComma"
                            @keydown.backspace="handleBackspace"
                            @input="onMemberInput"
                            @focus="showMemberDropdown = true"
                            @blur="onBlur" />
                        <div v-if="showMemberDropdown && filteredMembers.length > 0"
                            class="absolute start-0 top-full mt-1 w-56 bg-white border border-gray-200 rounded shadow-lg z-50 max-h-32 overflow-y-auto">
                            <button v-for="member in filteredMembers" :key="member.id"
                                class="w-full text-start px-2 py-1.5 text-xs hover:bg-gray-50 flex flex-col"
                                @mousedown.prevent="addMember(member)">
                                <span class="text-gray-900">{{ member.name || member.email }}</span>
                                <span v-if="member.name" class="text-[10px] text-gray-400">{{ member.email }}</span>
                            </button>
                        </div>
                    </div>
                </div>
            </div>

            <template #footer>
                <div class="flex justify-end gap-2">
                    <UButton color="gray" variant="ghost" size="xs" @click="isOpen = false">{{ $t('scheduledPrompt.cancel') }}</UButton>
                    <UButton color="primary" size="xs" :loading="isSaving" @click="saveFromCurrentState">{{ isEditing ? $t('scheduledPrompt.update') : $t('scheduledPrompt.scheduleAction') }}</UButton>
                </div>
            </template>
        </UCard>
    </UModal>
</template>

<script lang="ts" setup>
import Spinner from '@/components/Spinner.vue'

const { t } = useI18n()
const toast = useToast()
const { smtpEnabled } = useAppSettings()
const { data: currentUser } = useAuth()

const props = defineProps<{
    reportId: string
    scheduledPrompt?: any
    initialDataSources?: any[]
    draftContent?: string
    draftMode?: 'chat' | 'deep'
    draftModel?: string
}>()

const emit = defineEmits(['saved'])

const isOpen = defineModel<boolean>({ default: false })
const isSaving = ref(false)

const isEditing = computed(() => !!props.scheduledPrompt)
const reportTitle = computed(() => props.scheduledPrompt?.report?.title || t('scheduledPrompt.viewReport'))

const initialContent = computed(() => props.scheduledPrompt?.prompt?.content || props.draftContent || '')
const initialMode = computed(() => (props.scheduledPrompt?.prompt?.mode as 'chat' | 'deep') || props.draftMode || 'chat')
const initialModel = computed(() => props.scheduledPrompt?.prompt?.model_id || props.draftModel || '')
const initialDataSources = computed(() => props.initialDataSources || [])

const isActive = ref(props.scheduledPrompt?.is_active ?? true)

// ---- Summary-email toggle + prompt-intent heuristic ----
// Phrases that signal the prompt itself asks to email/notify the user. When the
// prompt expresses email intent, the agent's send_email tool delivers the
// message during the run, so we default the static summary email OFF to avoid
// sending two emails for one run. The user can always override the checkbox.
const EMAIL_INTENT_RE = /\b(e-?mail\s+(me|us|to\s+me)|(send|mail|notify|alert|ping|message|text)\s+(me|us)\b|let\s+(me|us)\s+know|(send|shoot|drop)\s+.{0,40}?\be-?mail\b|\be-?mail\b.{0,40}?\b(summary|report|results?|me|us)\b)/i

const promptText = ref(initialContent.value)
const userTouchedEmailToggle = ref(isEditing.value)
const sendSummaryEmail = ref(
    isEditing.value
        ? (props.scheduledPrompt?.notification_subscribers || []).length > 0
        : !EMAIL_INTENT_RE.test(initialContent.value)
)

const promptMentionsEmail = computed(() => EMAIL_INTENT_RE.test(promptText.value))

// Keep the summary-email default in sync with the task's intent until the user
// manually toggles the checkbox (promptText is now a plain v-model textarea).
watch(promptText, () => {
    if (!userTouchedEmailToggle.value) {
        sendSummaryEmail.value = !promptMentionsEmail.value
    }
})

// ---- Task source: new, or convert a past chat/summary ----
const taskSource = ref<'new' | 'hist'>('new')
const histQuery = ref('')
const recentReports = ref<any[]>([])
const histSelectedId = ref('')
const histLoading = ref(false)

function _ago(iso?: string): string {
    if (!iso) return ''
    const d = new Date(iso).getTime()
    if (!d) return ''
    const s = Math.max(0, Math.floor((Date.now() - d) / 1000))
    if (s < 3600) return `${Math.floor(s / 60)}m`
    if (s < 86400) return `${Math.floor(s / 3600)}h`
    return `${Math.floor(s / 86400)}d`
}

async function openHistory() {
    taskSource.value = 'hist'
    if (recentReports.value.length) return
    histLoading.value = true
    try {
        const { data } = await useMyFetch('/api/reports')
        const rows = (data.value as any[]) || []
        recentReports.value = rows
            .filter((r: any) => r?.title && String(r.title).trim())
            .map((r: any) => ({ id: r.id, title: r.title, _ago: _ago(r.updated_at || r.created_at) }))
            .slice(0, 40)
    } catch {
        recentReports.value = []
    } finally {
        histLoading.value = false
    }
}
const filteredHistory = computed(() => {
    const q = histQuery.value.trim().toLowerCase()
    return recentReports.value.filter((r: any) => !q || String(r.title).toLowerCase().includes(q))
})
function pickHistory(r: any) {
    histSelectedId.value = r.id
    promptText.value = r.title
}

// Inherited context chips (read-only — set on the main composer).
const ctxChips = computed<string[]>(() => {
    const names = (initialDataSources.value || []).map((d: any) => d?.name || d?.label).filter(Boolean)
    const chips = names.slice(0, 3)
    if (names.length > 3) chips.push(`+${names.length - 3} more`)
    return chips
})

// Schedule type: one-time or recurring
const scheduleTypes = computed(() => [
    { value: 'once' as const, label: t('scheduledPrompt.typeOnce') },
    { value: 'recurring' as const, label: t('scheduledPrompt.typeRecurring') },
])
const scheduleType = ref<'once' | 'recurring'>('recurring')
const delayAmount = ref(1)
const delayUnit = ref<'minutes' | 'hours' | 'days'>('hours')

// Recurring structured inputs
type RecurInterval = 'minutes' | 'hours' | 'day' | 'weekdays' | 'week' | 'month'
const recurInterval = ref<RecurInterval>('day')
const recurEveryN = ref(15)
const recurHour = ref(8)
const recurDays = ref<number[]>([1])
const recurDayOfMonth = ref(1)
const weekdays = computed(() => [
    { value: 0, label: t('scheduledPrompt.dowSun'), short: t('scheduledPrompt.dowSunShort') },
    { value: 1, label: t('scheduledPrompt.dowMon'), short: t('scheduledPrompt.dowMonShort') },
    { value: 2, label: t('scheduledPrompt.dowTue'), short: t('scheduledPrompt.dowTueShort') },
    { value: 3, label: t('scheduledPrompt.dowWed'), short: t('scheduledPrompt.dowWedShort') },
    { value: 4, label: t('scheduledPrompt.dowThu'), short: t('scheduledPrompt.dowThuShort') },
    { value: 5, label: t('scheduledPrompt.dowFri'), short: t('scheduledPrompt.dowFriShort') },
    { value: 6, label: t('scheduledPrompt.dowSat'), short: t('scheduledPrompt.dowSatShort') },
])

function toggleRecurDay(value: number) {
    const idx = recurDays.value.indexOf(value)
    if (idx === -1) {
        recurDays.value = [...recurDays.value, value].sort((a, b) => a - b)
    } else if (recurDays.value.length > 1) {
        // Keep at least one day selected so the cron stays valid.
        recurDays.value = recurDays.value.filter((d) => d !== value)
    }
}

function parseCronToStructured(cron: string) {
    if (!cron) return
    const parts = cron.split(' ')
    if (parts.length < 5) return
    const [min, hour, dom, , dow] = parts
    if (min.startsWith('*/')) {
        recurInterval.value = 'minutes'
        recurEveryN.value = parseInt(min.slice(2)) || 15
    } else if (hour.startsWith('*/')) {
        recurInterval.value = 'hours'
        recurEveryN.value = parseInt(hour.slice(2)) || 1
    } else if (dow === '1-5') {
        recurInterval.value = 'weekdays'
        recurHour.value = parseInt(hour) || 0
    } else if (dom !== '*' && dow === '*') {
        recurInterval.value = 'month'
        recurHour.value = parseInt(hour) || 0
        recurDayOfMonth.value = parseInt(dom) || 1
    } else if (dow !== '*') {
        recurInterval.value = 'week'
        recurHour.value = parseInt(hour) || 0
        // Parse a comma list of days ("1,3,5" -> [1,3,5]). Guard NaN but keep 0
        // (Sunday). Fall back to Monday if nothing valid parsed.
        const parsedDays = dow.split(',')
            .map((d) => parseInt(d, 10))
            .filter((d) => !Number.isNaN(d) && d >= 0 && d <= 6)
        recurDays.value = parsedDays.length > 0 ? [...new Set(parsedDays)].sort((a, b) => a - b) : [1]
    } else {
        recurInterval.value = 'day'
        recurHour.value = parseInt(hour) || 0
    }
}

// Reset form when scheduledPrompt changes
watch(() => props.scheduledPrompt, (sp) => {
    isActive.value = sp?.is_active ?? true
    subscribers.value = (sp?.notification_subscribers || []).map((s: any) => ({ ...s }))
    promptText.value = sp?.prompt?.content || props.draftContent || ''
    if (sp) {
        // Editing an existing task: honor its saved email setting, don't re-guess.
        sendSummaryEmail.value = (sp.notification_subscribers || []).length > 0
        userTouchedEmailToggle.value = true
    } else {
        userTouchedEmailToggle.value = false
        sendSummaryEmail.value = !EMAIL_INTENT_RE.test(promptText.value)
    }
    scheduleType.value = 'recurring'
    if (sp?.cron_schedule) {
        parseCronToStructured(sp.cron_schedule)
    } else {
        recurInterval.value = 'day'
        recurEveryN.value = 15
        recurHour.value = 8
        recurDays.value = [1]
        recurDayOfMonth.value = 1
    }
})

// Reset the source/task each time the modal opens for a NEW task (seed from the
// composer draft). Editing keeps the scheduledPrompt watch above.
watch(isOpen, (open) => {
    if (open && !isEditing.value) {
        taskSource.value = 'new'
        histSelectedId.value = ''
        histQuery.value = ''
        promptText.value = props.draftContent || ''
    }
})

async function saveFromCurrentState() {
    const fallback = props.scheduledPrompt?.prompt || {}
    if (!promptText.value.trim()) {
        toast.add({ title: t('scheduledPrompt.toastError'), color: 'red', description: 'Add a task first.' })
        return
    }
    // Task text comes from the plain field; run context (mode/model/data) is
    // inherited from the report/composer this modal was opened from.
    await saveScheduledPrompt({
        content: promptText.value,
        mentions: fallback.mentions,
        mode: initialMode.value || fallback.mode || 'chat',
        model_id: initialModel.value || fallback.model_id,
    })
}

function computeCronSchedule(): string {
    if (scheduleType.value === 'once') {
        const now = new Date()
        const multiplier = delayUnit.value === 'minutes' ? 1 : delayUnit.value === 'hours' ? 60 : 1440
        const target = new Date(now.getTime() + delayAmount.value * multiplier * 60_000)
        return `${target.getMinutes()} ${target.getHours()} ${target.getDate()} ${target.getMonth() + 1} *`
    }
    if (recurInterval.value === 'minutes') return `*/${recurEveryN.value} * * * *`
    if (recurInterval.value === 'hours') return `0 */${recurEveryN.value} * * *`
    if (recurInterval.value === 'weekdays') return `0 ${recurHour.value} * * 1-5`
    if (recurInterval.value === 'week') {
        const days = [...recurDays.value].sort((a, b) => a - b)
        return `0 ${recurHour.value} * * ${(days.length > 0 ? days : [1]).join(',')}`
    }
    if (recurInterval.value === 'month') return `0 ${recurHour.value} ${recurDayOfMonth.value} * *`
    return `0 ${recurHour.value} * * *`
}

function buildNotificationSubscribers(): Subscriber[] | null {
    if (!smtpEnabled.value || !sendSummaryEmail.value) return null
    if (subscribers.value.length > 0) return subscribers.value
    // Checkbox on but no explicit recipients: default to the current user.
    const me = currentUser.value as any
    if (me?.id) return [{ type: 'user', id: String(me.id) }]
    if (me?.email) return [{ type: 'email', address: String(me.email) }]
    return null
}

async function saveScheduledPrompt(prompt: { content: string; mentions?: any[]; mode?: string; model_id?: string }) {
    isSaving.value = true
    try {
        const body: any = {
            prompt,
            cron_schedule: computeCronSchedule(),
            is_active: isActive.value,
            notification_subscribers: buildNotificationSubscribers(),
        }

        let response
        if (isEditing.value) {
            response = await useMyFetch(`/api/reports/${props.reportId}/scheduled-prompts/${props.scheduledPrompt.id}`, {
                method: 'PUT',
                body,
            })
        } else {
            response = await useMyFetch(`/api/reports/${props.reportId}/scheduled-prompts`, {
                method: 'POST',
                body,
            })
        }

        if (response.data.value) {
            toast.add({
                title: isEditing.value ? t('scheduledPrompt.toastUpdated') : t('scheduledPrompt.toastScheduled'),
                color: 'green',
            })
            isOpen.value = false
            emit('saved')
        } else {
            toast.add({ title: t('scheduledPrompt.toastError'), color: 'red', description: t('scheduledPrompt.toastSaveFailed') })
        }
    } catch {
        toast.add({ title: t('scheduledPrompt.toastError'), color: 'red', description: t('scheduledPrompt.toastSaveFailed') })
    } finally {
        isSaving.value = false
    }
}

// ---- Subscriber management ----

type Subscriber = { type: 'user'; id: string } | { type: 'email'; address: string }

const subscribers = ref<Subscriber[]>(
    (props.scheduledPrompt?.notification_subscribers || []).map((s: any) => ({ ...s }))
)

const inputRef = ref<HTMLInputElement | null>(null)
const inputValue = ref('')
const showMemberDropdown = ref(false)

const members = ref<{ id: string; name: string; email: string }[]>([])
const fetchMembers = async () => {
    try {
        const res = await useMyFetch('/organization/members')
        if (res.data.value) {
            members.value = (res.data.value as any[]).map((u: any) => ({
                id: u.id,
                name: u.name || '',
                email: u.email,
            }))
        }
    } catch {}
}
fetchMembers()

const getMemberName = (userId: string | undefined) => {
    if (!userId) return t('scheduledPrompt.unknownMember')
    const m = members.value.find((m) => m.id === userId)
    return m ? (m.name || m.email) : userId
}

const subscriberEmails = computed(() => {
    return subscribers.value.map((s) => {
        if (s.type === 'email') return s.address
        const m = members.value.find((m) => m.id === (s as any).id)
        return m?.email
    })
})

const filteredMembers = computed(() => {
    const q = inputValue.value.toLowerCase().trim()
    if (!q) return []
    return members.value.filter(
        (m) =>
            !subscriberEmails.value.includes(m.email) &&
            (m.email.toLowerCase().includes(q) || m.name.toLowerCase().includes(q))
    ).slice(0, 5)
})

const isValidEmail = (email: string) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)

const addEmail = (email: string) => {
    const clean = email.trim().toLowerCase()
    if (clean && isValidEmail(clean) && !subscriberEmails.value.includes(clean)) {
        subscribers.value.push({ type: 'email', address: clean })
        inputValue.value = ''
    }
}

const addMember = (member: { id: string; name: string; email: string }) => {
    if (!subscribers.value.some((s) => s.type === 'user' && (s as any).id === member.id)) {
        subscribers.value.push({ type: 'user', id: member.id })
    }
    inputValue.value = ''
    showMemberDropdown.value = false
}

const removeSubscriber = (idx: number) => {
    subscribers.value.splice(idx, 1)
}

const handleEnter = () => {
    if (filteredMembers.value.length > 0) {
        addMember(filteredMembers.value[0])
    } else {
        addEmail(inputValue.value)
    }
}

const handleComma = () => {
    addEmail(inputValue.value)
}

const handleBackspace = () => {
    if (!inputValue.value && subscribers.value.length > 0) {
        subscribers.value.pop()
    }
}

const onMemberInput = () => {
    showMemberDropdown.value = true
}

const onBlur = () => {
    setTimeout(() => {
        showMemberDropdown.value = false
        if (inputValue.value && isValidEmail(inputValue.value)) {
            addEmail(inputValue.value)
        }
    }, 200)
}
</script>
