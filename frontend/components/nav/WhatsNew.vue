<template>
  <div class="relative">
    <!-- Bell button (single, merged) — default top-bar trigger -->
    <button
      v-if="triggerAs !== 'row'"
      type="button"
      class="relative inline-flex items-center justify-center w-9 h-9 rounded-lg text-[#6b6b6b] hover:text-[#1c1e22] hover:bg-[#EEF0F3] transition-colors cursor-pointer"
      title="Notifications & What's new"
      @click="togglePanel"
    >
      <UIcon name="i-heroicons-bell-alert" class="w-5 h-5" />
      <!-- Combined badge: unread notifications + unseen changelog -->
      <span
        v-if="badge > 0"
        class="absolute -top-0.5 -right-0.5 min-w-[16px] h-[16px] px-1 rounded-full bg-[#C2541E] text-white text-[10px] font-semibold leading-[16px] text-center"
      >{{ badge > 9 ? '9+' : badge }}</span>
    </button>

    <!-- Row trigger — used inside the ProfileDock popup (matches other popup rows) -->
    <button
      v-else
      type="button"
      class="w-full flex items-center gap-2.5 px-2.5 py-1.5 text-[13px] text-[#1c1e22] hover:bg-[#E3E6EB] rounded-md transition-colors"
      @click="togglePanel"
    >
      <UIcon name="i-heroicons-bell" class="w-4 h-4 shrink-0 text-[#868d98]" />
      <span class="flex-1 min-w-0 truncate text-start">Notifications</span>
      <span
        v-if="badge > 0"
        class="shrink-0 min-w-[16px] h-[16px] px-1 rounded-full bg-[#C2541E] text-white text-[10px] font-semibold leading-[16px] text-center"
      >{{ badge > 9 ? '9+' : badge }}</span>
    </button>

    <!-- Popover panel -->
    <div
      v-if="open"
      class="absolute w-[360px] max-w-[92vw] rounded-2xl border border-[#E7EAEE] bg-white shadow-lg z-50 overflow-hidden"
      :class="triggerAs === 'row' ? 'left-full bottom-0 ml-2' : 'right-0 mt-2'"
    >
      <!-- Header: tabs + close -->
      <div class="flex items-center gap-4 px-4 pt-3 border-b border-[#E7EAEE]">
        <button
          type="button"
          class="relative pb-2 text-sm font-medium transition-colors cursor-pointer"
          :class="activeTab === 'activity' ? 'text-[#1c1e22]' : 'text-[#9aa0aa] hover:text-[#6b6b6b]'"
          @click="activeTab = 'activity'"
        >
          Notifications
          <span
            v-if="unread > 0"
            class="ms-1 align-top min-w-[16px] h-[16px] px-1 rounded-full bg-[#C2683F] text-white text-[10px] font-semibold leading-[16px] text-center inline-block"
          >{{ unread > 9 ? '9+' : unread }}</span>
          <span v-if="activeTab === 'activity'" class="absolute left-0 -bottom-px h-[2px] w-full bg-[#C2541E]" />
        </button>
        <button
          type="button"
          class="relative pb-2 text-sm font-medium transition-colors cursor-pointer"
          :class="activeTab === 'whatsnew' ? 'text-[#1c1e22]' : 'text-[#9aa0aa] hover:text-[#6b6b6b]'"
          @click="activeTab = 'whatsnew'"
        >
          What's new
          <span
            v-if="unseen > 0"
            class="ms-1 align-top min-w-[16px] h-[16px] px-1 rounded-full bg-[#C2541E] text-white text-[10px] font-semibold leading-[16px] text-center inline-block"
          >{{ unseen > 9 ? '9+' : unseen }}</span>
          <span v-if="activeTab === 'whatsnew'" class="absolute left-0 -bottom-px h-[2px] w-full bg-[#C2541E]" />
        </button>
        <button
          type="button"
          class="ms-auto -mt-1 mb-1 w-7 h-7 inline-flex items-center justify-center rounded-md text-[#9aa0aa] hover:text-[#1c1e22] hover:bg-[#EEF0F3] transition-colors cursor-pointer"
          title="Close"
          @click="open = false"
        >
          <UIcon name="i-heroicons-x-mark" class="w-4 h-4" />
        </button>
      </div>

      <!-- Version chip line (only on What's new) -->
      <div
        v-if="activeTab === 'whatsnew'"
        class="flex items-center gap-2 px-4 py-2 text-[11px] text-[#6b6b6b] bg-[#F5F6F8] border-b border-[#E7EAEE]"
      >
        <span class="font-mono text-[#1c1e22]">v{{ current || '—' }}</span>
        <span class="text-[#cfcabf]">·</span>
        <span>baked</span>
        <span class="text-[#cfcabf]">·</span>
        <span class="inline-flex items-center gap-1">
          <span class="w-[7px] h-[7px] rounded-full" style="background:#2f9e6f" />
          <span class="text-[#2f9e6f] font-medium">Up to date</span>
        </span>
      </div>

      <!-- Body -->
      <div class="max-h-[420px] overflow-y-auto">
        <!-- Notifications tab (real inbox, merged from NotificationBell) -->
        <template v-if="activeTab === 'activity'">
          <!-- Mark-all-read header -->
          <div
            v-if="unread > 0"
            class="flex items-center justify-end px-4 pt-2"
          >
            <button
              type="button"
              class="text-[12px] text-[#6b6b6b] hover:text-[#1c1e22] px-2 py-1 rounded-md hover:bg-[#EEF0F3] transition-colors cursor-pointer"
              @click="markAllRead"
            >{{ $t('notifications.markAllRead') }}</button>
          </div>

          <!-- Empty state -->
          <div v-if="!items.length" class="py-14 flex flex-col items-center text-center gap-2 px-6">
            <div class="flex items-center justify-center w-12 h-12 rounded-full bg-[#F5F6F8]">
              <UIcon name="i-heroicons-bell-slash" class="w-6 h-6 text-[#cfcabf]" />
            </div>
            <p class="text-sm font-medium text-[#1c1e22]">{{ $t('notifications.emptyTitle') }}</p>
            <p class="text-xs text-[#9aa0aa]">{{ $t('notifications.emptyBody') }}</p>
          </div>

          <!-- List -->
          <ul v-else class="divide-y divide-[#E7EAEE]">
            <li
              v-for="n in items"
              :key="n.id"
              class="group relative flex gap-3 px-4 py-3 transition-colors hover:bg-[#F5F6F8] cursor-pointer"
              :class="!n.is_read ? 'bg-[#FBEFE4]/50' : ''"
              @click="onRowClick(n)"
            >
              <div class="mt-1 shrink-0">
                <span
                  class="block w-1.5 h-1.5 rounded-full"
                  :class="!n.is_read ? 'bg-[#C2683F]' : 'bg-transparent'"
                />
              </div>
              <div class="min-w-0 flex-1 pe-5">
                <span
                  class="block text-[13px] truncate"
                  :class="!n.is_read ? 'font-semibold text-[#1c1e22]' : 'font-medium text-[#4b4b4b]'"
                >{{ n.title }}</span>
                <p v-if="n.body" class="text-[12px] text-[#6b6b6b] mt-0.5 line-clamp-2">{{ n.body }}</p>
                <span class="text-[11px] text-[#9aa0aa] mt-1 block">{{ relativeTime(n.created_at) }}</span>
              </div>
            </li>
          </ul>
        </template>

        <!-- What's new tab (changelog) -->
        <template v-else>
          <div class="flex items-center justify-between px-4 pt-3 pb-1">
            <h3
              class="text-[15px] font-semibold text-[#1c1e22]"
              style="font-family: 'Spectral', ui-serif, Georgia, serif"
            >&#10022; What's new</h3>
            <NuxtLink
              to="/changelog"
              class="text-xs font-medium text-[#C2541E] hover:text-[#A8330F] transition-colors cursor-pointer"
              @click="open = false"
            >See all ({{ entries.length }})</NuxtLink>
          </div>

          <div v-if="entries.length" class="px-4 pb-4 pt-1 space-y-2.5">
            <div
              v-for="(e, i) in entries"
              :key="e.version + '-' + i"
              class="rounded-xl border border-[#f0ddd0] bg-[#FBF4EF] p-3"
            >
              <button
                type="button"
                class="w-full flex items-start gap-2 text-left cursor-pointer"
                @click="toggleEntry(i)"
              >
                <div class="flex-1 min-w-0">
                  <div class="text-[11px] font-mono text-[#C2541E]">v{{ e.version }}</div>
                  <div class="text-sm font-semibold text-[#1c1e22] truncate">{{ e.title }}</div>
                </div>
                <div class="flex items-center gap-1.5 flex-none">
                  <span class="text-[11px] text-[#9aa0aa]">{{ e.date }}</span>
                  <UIcon
                    name="i-heroicons-chevron-down"
                    class="w-4 h-4 text-[#9aa0aa] transition-transform"
                    :class="isExpanded(i) ? 'rotate-180' : ''"
                  />
                </div>
              </button>
              <ul
                v-if="isExpanded(i) && e.features && e.features.length"
                class="mt-2.5 space-y-1.5"
              >
                <li
                  v-for="(f, fi) in e.features"
                  :key="fi"
                  class="flex items-start gap-2 text-[13px] text-[#444] leading-snug"
                >
                  <span class="mt-1.5 w-1 h-1 rounded-full flex-none" style="background:#C2541E" />
                  <span>{{ f }}</span>
                </li>
              </ul>
            </div>
          </div>

          <div v-else class="px-4 py-10 text-center text-sm text-[#9aa0aa]">
            Nothing new yet.
          </div>
        </template>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useMyFetch } from '~/composables/useMyFetch'

interface InboxNotification {
  id: string
  title: string
  body?: string | null
  link?: string | null
  is_read: boolean
  created_at?: string | null
}

// triggerAs: 'bell' (default, top-bar) | 'row' (full-width row inside a popup).
// Backward-compatible — default keeps the original bell trigger byte-identical.
withDefaults(defineProps<{ triggerAs?: 'bell' | 'row' }>(), { triggerAs: 'bell' })

const router = useRouter()

const open = ref(false)
const activeTab = ref<'activity' | 'whatsnew'>('activity')

// --- What's new (changelog) state ---
const current = ref<string>('')
const entries = ref<any[]>([])
const unseen = ref<number>(0)

// --- Notifications inbox state (merged from NotificationBell) ---
const items = ref<InboxNotification[]>([])
const unread = ref<number>(0)
let pollTimer: ReturnType<typeof setInterval> | null = null

// Combined bell badge
const badge = computed(() => unread.value + unseen.value)

// Locally-expanded older changelog cards (latest is always expanded)
const expanded = ref<Set<number>>(new Set())
function isExpanded(i: number) {
  return i === 0 || expanded.value.has(i)
}
function toggleEntry(i: number) {
  if (i === 0) return
  const next = new Set(expanded.value)
  if (next.has(i)) next.delete(i)
  else next.add(i)
  expanded.value = next
}

// --- Changelog fetches ---
async function loadChangelog() {
  try {
    const { data, error } = await useMyFetch<any>('/changelog', { method: 'GET' })
    if (error.value) throw error.value
    const d = data.value || {}
    current.value = d.current || ''
    entries.value = Array.isArray(d.entries) ? d.entries : []
  } catch {
    current.value = ''
    entries.value = []
  }
}
async function loadUnseen() {
  try {
    const { data, error } = await useMyFetch<any>('/changelog/unseen', { method: 'GET' })
    if (error.value) throw error.value
    const d = data.value || {}
    unseen.value = typeof d.count === 'number' ? d.count : 0
    if (d.current && !current.value) current.value = d.current
  } catch {
    unseen.value = 0
  }
}
async function markSeen() {
  try {
    await useMyFetch('/changelog/seen', { method: 'POST' })
  } catch {
    // fail-soft
  }
}

// --- Notifications fetches ---
async function loadCount() {
  try {
    const { data, error } = await useMyFetch<any>('/notifications/count', { method: 'GET' })
    if (error.value) throw error.value
    unread.value = typeof data.value?.unread === 'number' ? data.value.unread : 0
  } catch {
    unread.value = 0
  }
}
async function loadItems() {
  try {
    const { data, error } = await useMyFetch<any>('/notifications', { method: 'GET' })
    if (error.value) throw error.value
    const d = data.value || {}
    items.value = Array.isArray(d.items) ? d.items : []
    if (typeof d.unread === 'number') unread.value = d.unread
  } catch {
    items.value = []
  }
}
async function markRead(id: string) {
  try {
    await useMyFetch(`/notifications/${id}/read`, { method: 'POST' })
  } catch {
    // fail-soft
  }
}
async function markAllRead() {
  try {
    await useMyFetch('/notifications/read-all', { method: 'POST' })
  } catch {
    // fail-soft
  }
  items.value = items.value.map(n => ({ ...n, is_read: true }))
  unread.value = 0
}
function onRowClick(n: InboxNotification) {
  if (!n.is_read) {
    n.is_read = true
    unread.value = Math.max(0, unread.value - 1)
    markRead(n.id)
  }
  if (n.link) {
    open.value = false
    router.push(n.link)
  }
}

function relativeTime(iso?: string | null): string {
  if (!iso) return ''
  const then = new Date(iso).getTime()
  if (Number.isNaN(then)) return ''
  const s = Math.max(0, Math.floor((Date.now() - then) / 1000))
  if (s < 60) return 'just now'
  const m = Math.floor(s / 60)
  if (m < 60) return `${m}m ago`
  const h = Math.floor(m / 60)
  if (h < 24) return `${h}h ago`
  const d = Math.floor(h / 24)
  return `${d}d ago`
}

function togglePanel() {
  open.value = !open.value
  if (open.value) {
    // default tab: notifications if unread, else what's new
    activeTab.value = unread.value > 0 ? 'activity' : (unseen.value > 0 ? 'whatsnew' : 'activity')
    loadItems()
    if (unseen.value > 0) {
      markSeen()
      unseen.value = 0 // optimistic
    }
  }
}

onMounted(async () => {
  await Promise.all([loadChangelog(), loadUnseen(), loadCount()])
  pollTimer = setInterval(loadCount, 60000)
})
onBeforeUnmount(() => {
  if (pollTimer) clearInterval(pollTimer)
})
</script>
