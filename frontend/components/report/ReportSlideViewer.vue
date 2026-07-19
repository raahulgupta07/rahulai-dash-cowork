<template>
  <!-- Overlay (full-viewport) or inline (fills the right panel). Backdrop click
       closes only in overlay mode. -->
  <div :class="['rsv-overlay', { 'rsv-inline': inline }]" @click.self="!inline && close()">
    <div ref="rootRef" class="rsv-panel">
      <!-- Top bar: title + kind/count + fullscreen + download + close -->
      <div class="rsv-topbar">
        <div class="rsv-title-wrap">
          <div class="rsv-icon">
            <Icon :name="kindIcon" class="w-4 h-4" />
          </div>
          <div class="rsv-title-text">
            <div class="rsv-title" :title="displayName">{{ displayName }}</div>
            <div class="rsv-sub">{{ subLabel }}</div>
          </div>
        </div>

        <div class="rsv-actions">
          <select
            v-if="versionList.length > 1"
            class="rsv-ver"
            :value="props.fileId"
            title="Version"
            @change="onVersionChange"
          >
            <option v-for="v in versionList" :key="v.id" :value="v.id">{{ v.label }}</option>
          </select>
          <button type="button" class="rsv-btn" title="Refresh" @click="refreshPreviews">
            <Icon name="heroicons:arrow-path" class="w-4 h-4" />
          </button>
          <button
            v-if="mode === 'carousel'"
            type="button"
            class="rsv-btn"
            :title="isFullscreen ? 'Exit full screen' : 'Full screen'"
            @click="toggleFullscreen"
          >
            <Icon
              :name="isFullscreen ? 'heroicons:arrows-pointing-in' : 'heroicons:arrows-pointing-out'"
              class="w-4 h-4"
            />
          </button>
          <button type="button" class="rsv-btn" title="Download" @click="downloadFile">
            <Icon name="heroicons:arrow-down-tray" class="w-4 h-4" />
          </button>
          <button type="button" class="rsv-btn rsv-btn-close" title="Close" @click="close">
            <Icon name="heroicons:x-mark" class="w-4 h-4" />
          </button>
        </div>
      </div>

      <!-- Body -->
      <div class="rsv-body">
        <!-- Loading meta -->
        <div v-if="mode === 'loading'" class="rsv-center">
          <span class="rsv-spinner" />
          <span class="rsv-center-text">Loading preview&hellip;</span>
        </div>

        <!-- Empty / not available -->
        <div v-else-if="mode === 'empty'" class="rsv-center">
          <Icon name="heroicons:document-magnifying-glass" class="w-9 h-9 rsv-empty-icon" />
          <div class="rsv-center-title">Preview not available</div>
          <div class="rsv-center-text">Download the file to open it.</div>
          <button type="button" class="rsv-download-cta" @click="downloadFile">
            <Icon name="heroicons:arrow-down-tray" class="w-4 h-4" />
            <span>Download</span>
          </button>
        </div>

        <!-- Sheet preview: HTML tables -->
        <div v-else-if="mode === 'sheet'" class="rsv-sheet">
          <div v-if="sheets.length > 1" class="rsv-sheet-tabs">
            <button
              v-for="(sh, i) in sheets"
              :key="i"
              type="button"
              class="rsv-sheet-tab"
              :class="{ 'rsv-sheet-tab-active': i === activeSheet }"
              @click="activeSheet = i"
            >
              {{ sh.name || ('Sheet ' + (i + 1)) }}
            </button>
          </div>
          <div class="rsv-sheet-scroll">
            <table v-if="currentSheet" class="rsv-table">
              <thead>
                <tr>
                  <th v-for="(col, ci) in currentSheet.columns" :key="ci">{{ col }}</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(row, ri) in currentSheet.rows" :key="ri">
                  <td v-for="(cell, ci) in row" :key="ci">{{ formatCell(cell) }}</td>
                </tr>
              </tbody>
            </table>
            <div v-else class="rsv-center rsv-center-dark">
              <span class="rsv-center-text">This sheet is empty.</span>
            </div>
          </div>
        </div>

        <!-- Image carousel -->
        <div v-else class="rsv-carousel">
          <!-- Vertical thumbnail rail -->
          <div ref="railRef" class="rsv-rail">
            <button
              v-for="n in count"
              :key="n"
              type="button"
              :data-slide="n"
              class="rsv-thumb"
              :class="{ 'rsv-thumb-active': n === current }"
              @click="go(n)"
            >
              <img
                v-if="slideUrls[n]"
                :src="slideUrls[n]"
                :alt="'Slide ' + n"
                class="rsv-thumb-img"
                @error="onImgError(n)"
              />
              <div v-else-if="slideState[n] === 'error'" class="rsv-thumb-ph rsv-thumb-err">
                <Icon name="heroicons:photo" class="w-4 h-4" />
              </div>
              <div v-else class="rsv-thumb-ph">
                <span class="rsv-thumb-n">{{ n }}</span>
              </div>
            </button>
          </div>

          <!-- Main stage -->
          <div class="rsv-main">
            <div class="rsv-stage">
              <button
                type="button"
                class="rsv-nav rsv-nav-prev"
                :disabled="current <= 1"
                title="Previous"
                @click="prev"
              >
                <Icon name="heroicons:chevron-left" class="w-6 h-6" />
              </button>

              <div class="rsv-canvas">
                <img
                  v-if="currentUrl"
                  :src="currentUrl"
                  :alt="'Slide ' + current"
                  class="rsv-canvas-img"
                  @error="onImgError(current)"
                />
                <div v-else-if="currentState === 'error'" class="rsv-canvas-ph">
                  <Icon name="heroicons:exclamation-triangle" class="w-8 h-8" />
                  <span>Couldn&rsquo;t load this slide</span>
                </div>
                <div v-else class="rsv-canvas-ph">
                  <span class="rsv-spinner rsv-spinner-light" />
                </div>
              </div>

              <button
                type="button"
                class="rsv-nav rsv-nav-next"
                :disabled="current >= count"
                title="Next"
                @click="next"
              >
                <Icon name="heroicons:chevron-right" class="w-6 h-6" />
              </button>
            </div>

            <div class="rsv-counter">{{ unitWord }} {{ current }} / {{ count }}</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
interface SheetData {
  name: string
  columns: any[]
  rows: any[][]
}

const props = defineProps<{
  fileId: string
  filename?: string
  // When true, render in-flow filling the parent (right panel) instead of a
  // full-viewport overlay. Fullscreen button still works via the Fullscreen API.
  inline?: boolean
  // Other versions of the same file (newest first). When >1, a version dropdown
  // shows in the header; picking one emits 'select-version' so the parent can
  // swap :file-id (which this component already reacts to).
  versions?: Array<{ id: string; label: string; filename?: string }>
}>()

const emit = defineEmits<{
  (e: 'close'): void
  (e: 'select-version', id: string): void
}>()

const versionList = computed(() => props.versions || [])
function onVersionChange(e: Event) {
  const id = (e.target as HTMLSelectElement).value
  if (id && id !== props.fileId) emit('select-version', id)
}

// ---- Meta / mode ------------------------------------------------------------
const kind = ref<'slides' | 'pdf' | 'sheet' | 'doc' | 'sheet_img' | 'none'>('none')
const count = ref(0)
const metaFilename = ref('')
// mode drives the whole template: loading | empty | sheet | carousel.
const mode = ref<'loading' | 'empty' | 'sheet' | 'carousel'>('loading')

// ---- Carousel state ---------------------------------------------------------
const current = ref(1)
// n -> object URL (blob). Kept cached; all revoked on unmount.
const slideUrls = reactive<Record<number, string>>({})
// n -> 'loading' | 'loaded' | 'error'
const slideState = reactive<Record<number, string>>({})
const rootRef = ref<HTMLElement | null>(null)
const railRef = ref<HTMLElement | null>(null)
let thumbObserver: IntersectionObserver | null = null

// ---- Sheet state ------------------------------------------------------------
const sheets = ref<SheetData[]>([])
const activeSheet = ref(0)
const currentSheet = computed<SheetData | null>(() => sheets.value[activeSheet.value] || null)

// ---- Fullscreen -------------------------------------------------------------
const isFullscreen = ref(false)

// ---- Derived labels ---------------------------------------------------------
const displayName = computed(() => props.filename || metaFilename.value || 'File')
const unitWord = computed(() => (kind.value === 'slides' ? 'Slide' : 'Page'))
const kindIcon = computed(() => {
  if (kind.value === 'sheet' || kind.value === 'sheet_img') return 'heroicons:table-cells'
  if (kind.value === 'doc') return 'heroicons:document-text'
  if (kind.value === 'pdf') return 'heroicons:document-text'
  return 'heroicons:presentation-chart-bar'
})
const subLabel = computed(() => {
  if (mode.value === 'sheet') {
    const n = sheets.value.length
    return `Spreadsheet · ${n} sheet${n === 1 ? '' : 's'}`
  }
  if (mode.value === 'carousel') {
    const noun = kind.value === 'doc' ? 'Document'
      : kind.value === 'sheet_img' ? 'Workbook'
      : kind.value === 'pdf' ? 'PDF' : 'Slides'
    const unit = kind.value === 'slides' ? 'slide' : 'page'
    return `${noun} · ${count.value} ${unit}${count.value === 1 ? '' : 's'}`
  }
  return kind.value === 'none' ? 'No preview' : ''
})

const currentUrl = computed(() => slideUrls[current.value] || '')
const currentState = computed(() => slideState[current.value] || 'loading')

function formatCell(v: any): string {
  if (v === null || v === undefined) return ''
  return String(v)
}

// ---- Auth'd image loading ---------------------------------------------------
// A bare <img :src> would 401 (auth is a Bearer header, not a cookie). Fetch the
// bytes as a blob through useMyFetch, then use an object URL as the src.
async function ensureLoaded(n: number) {
  if (n < 1 || n > count.value) return
  if (slideUrls[n] || slideState[n] === 'loading') return
  slideState[n] = 'loading'
  try {
    const { data, error } = await useMyFetch(`/files/${props.fileId}/preview/${n}`, {
      responseType: 'blob',
    } as any)
    const blob = (error?.value ? null : (data.value as Blob | null)) || null
    if (!blob || blob.size === 0) {
      slideState[n] = 'error'
      return
    }
    slideUrls[n] = URL.createObjectURL(blob)
    slideState[n] = 'loaded'
  } catch {
    // Fail-soft: a failed image shows a placeholder, never a broken-image icon.
    slideState[n] = 'error'
  }
}

function onImgError(n: number) {
  // The blob decoded to nothing usable — drop it and mark errored (placeholder).
  const url = slideUrls[n]
  if (url) {
    URL.revokeObjectURL(url)
    delete slideUrls[n]
  }
  slideState[n] = 'error'
}

// Prefetch current + next; the rest lazy-load as thumbnails scroll into view.
function prefetchAround() {
  ensureLoaded(current.value)
  ensureLoaded(current.value + 1)
}

// ---- Navigation -------------------------------------------------------------
function go(n: number) {
  const clamped = Math.min(Math.max(n, 1), count.value || 1)
  current.value = clamped
  prefetchAround()
  scrollActiveThumbIntoView()
}
function prev() {
  if (current.value > 1) go(current.value - 1)
}
function next() {
  if (current.value < count.value) go(current.value + 1)
}

function scrollActiveThumbIntoView() {
  nextTick(() => {
    const rail = railRef.value
    if (!rail) return
    const el = rail.querySelector(`[data-slide="${current.value}"]`) as HTMLElement | null
    el?.scrollIntoView({ block: 'nearest', behavior: prefersReducedMotion() ? 'auto' : 'smooth' })
  })
}

function prefersReducedMotion(): boolean {
  return typeof window !== 'undefined'
    && window.matchMedia
    && window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

// Lazily load each thumbnail's image once it scrolls into the rail viewport.
function setupThumbObserver() {
  teardownThumbObserver()
  const rail = railRef.value
  if (!rail || typeof IntersectionObserver === 'undefined') {
    // No observer available — fall back to loading everything (small decks only).
    for (let n = 1; n <= count.value; n++) ensureLoaded(n)
    return
  }
  thumbObserver = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue
        const n = Number((entry.target as HTMLElement).dataset.slide)
        if (n) ensureLoaded(n)
      }
    },
    { root: rail, rootMargin: '200px 0px' }
  )
  rail.querySelectorAll('[data-slide]').forEach((el) => thumbObserver!.observe(el))
}
function teardownThumbObserver() {
  if (thumbObserver) {
    thumbObserver.disconnect()
    thumbObserver = null
  }
}

// ---- Download (blob-save, copies the report page railDownload approach) ------
async function downloadFile() {
  try {
    const { data } = await useMyFetch(`/files/${props.fileId}/content`, {
      responseType: 'blob',
    } as any)
    const blob = data.value as Blob | null
    if (!blob) return
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = displayName.value || 'download'
    document.body.appendChild(a)
    a.click()
    a.remove()
    setTimeout(() => URL.revokeObjectURL(url), 1500)
  } catch {
    /* ignore */
  }
}

// ---- Fullscreen -------------------------------------------------------------
function toggleFullscreen() {
  const el = rootRef.value
  if (!el) return
  if (document.fullscreenElement) {
    document.exitFullscreen().catch(() => {})
    return
  }
  // Best-effort: if the API rejects, the overlay is already full-viewport.
  if (typeof el.requestFullscreen === 'function') {
    el.requestFullscreen().catch(() => {})
  }
}
function onFullscreenChange() {
  isFullscreen.value = !!document.fullscreenElement
}

// ---- Keyboard ---------------------------------------------------------------
function onKeydown(e: KeyboardEvent) {
  // In inline mode the viewer shares the page with the chat composer — never
  // hijack keys while the user is typing in a field.
  const el = document.activeElement as HTMLElement | null
  const typing = !!el && (
    el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' ||
    el.tagName === 'SELECT' || el.isContentEditable
  )
  if (props.inline && typing) return
  if (e.key === 'Escape') {
    e.preventDefault()
    close()
  } else if (mode.value === 'carousel') {
    if (e.key === 'ArrowLeft') {
      e.preventDefault()
      prev()
    } else if (e.key === 'ArrowRight') {
      e.preventDefault()
      next()
    }
  }
}

function close() {
  emit('close')
}

// ---- Load meta on mount -----------------------------------------------------
async function loadMeta() {
  mode.value = 'loading'
  try {
    const { data, error } = await useMyFetch(`/files/${props.fileId}/preview/meta`)
    if (error?.value) {
      mode.value = 'empty'
      return
    }
    const payload: any = (data as any)?.value || {}
    kind.value = payload.kind || 'none'
    count.value = Number(payload.count) || 0
    metaFilename.value = payload.filename || ''

    if (kind.value === 'sheet') {
      await loadSheet()
      return
    }
    if (kind.value === 'none' || count.value === 0) {
      mode.value = 'empty'
      return
    }
    mode.value = 'carousel'
    current.value = 1
    prefetchAround()
    nextTick(setupThumbObserver)
  } catch {
    mode.value = 'empty'
  }
}

async function loadSheet() {
  try {
    const { data, error } = await useMyFetch(`/files/${props.fileId}/preview/sheet`)
    if (error?.value) {
      mode.value = 'empty'
      return
    }
    const payload: any = (data as any)?.value || {}
    const list = Array.isArray(payload.sheets) ? payload.sheets : []
    sheets.value = list.map((s: any) => ({
      name: s?.name || '',
      columns: Array.isArray(s?.columns) ? s.columns : [],
      rows: Array.isArray(s?.rows) ? s.rows : [],
    }))
    activeSheet.value = 0
    mode.value = sheets.value.length ? 'sheet' : 'empty'
  } catch {
    mode.value = 'empty'
  }
}

onMounted(() => {
  document.addEventListener('fullscreenchange', onFullscreenChange)
  window.addEventListener('keydown', onKeydown)
  // Prevent the page behind the overlay from scrolling — overlay mode only;
  // inline mode lives inside the panel and must not lock the page.
  if (!props.inline) document.body.style.overflow = 'hidden'
  loadMeta()
})

onUnmounted(() => {
  document.removeEventListener('fullscreenchange', onFullscreenChange)
  window.removeEventListener('keydown', onKeydown)
  if (!props.inline) document.body.style.overflow = ''
  teardownThumbObserver()
  // Revoke every object URL we created.
  for (const key of Object.keys(slideUrls)) {
    const url = slideUrls[Number(key)]
    if (url) URL.revokeObjectURL(url)
  }
  if (document.fullscreenElement) {
    document.exitFullscreen().catch(() => {})
  }
})

// Re-fetch previews for the current fileId, busting the cached blobs.
function refreshPreviews() {
  teardownThumbObserver()
  for (const key of Object.keys(slideUrls)) {
    const url = slideUrls[Number(key)]
    if (url) URL.revokeObjectURL(url)
    delete slideUrls[Number(key)]
    delete slideState[Number(key)]
  }
  sheets.value = []
  loadMeta()
}

// If the file changes while mounted, reload from scratch.
watch(() => props.fileId, () => {
  teardownThumbObserver()
  for (const key of Object.keys(slideUrls)) {
    const url = slideUrls[Number(key)]
    if (url) URL.revokeObjectURL(url)
    delete slideUrls[Number(key)]
    delete slideState[Number(key)]
  }
  sheets.value = []
  loadMeta()
})
</script>

<style scoped>
/* Theme-aware chrome variables. The slide canvas stays dark in both themes. */
.rsv-panel {
  --chrome-bg: #F5F6F8;
  --chrome-fg: #1c1e22;
  --chrome-sub: #6b6b6b;
  --chrome-border: #E7EAEE;
  --chrome-hover: #EDE4D8;
  --rail-bg: #EFE7DB;
  --accent: #C2541E;
}
@media (prefers-color-scheme: dark) {
  .rsv-panel {
    --chrome-bg: #1C1712;
    --chrome-fg: #F3E9DE;
    --chrome-sub: #B7A78F;
    --chrome-border: #3A2E24;
    --chrome-hover: #2A2119;
    --rail-bg: #17120D;
  }
}
/* Explicit theme toggle wins in both directions. */
:root[data-theme='light'] .rsv-panel {
  --chrome-bg: #F5F6F8;
  --chrome-fg: #1c1e22;
  --chrome-sub: #6b6b6b;
  --chrome-border: #E7EAEE;
  --chrome-hover: #EDE4D8;
  --rail-bg: #EFE7DB;
}
:root[data-theme='dark'] .rsv-panel {
  --chrome-bg: #1C1712;
  --chrome-fg: #F3E9DE;
  --chrome-sub: #B7A78F;
  --chrome-border: #3A2E24;
  --chrome-hover: #2A2119;
  --rail-bg: #17120D;
}

.rsv-overlay {
  position: fixed;
  inset: 0;
  z-index: 1000;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: clamp(8px, 3vw, 40px);
  background: rgba(12, 9, 6, 0.72);
  backdrop-filter: blur(2px);
}

/* Inline mode: fill the right panel, no dim backdrop, no floating card chrome. */
.rsv-inline {
  position: relative;
  inset: auto;
  z-index: auto;
  padding: 0;
  height: 100%;
  background: transparent;
  backdrop-filter: none;
}
.rsv-inline .rsv-panel {
  max-width: none;
  max-height: none;
  height: 100%;
  border-radius: 0;
  border: 0;
  box-shadow: none;
}

.rsv-panel {
  display: flex;
  flex-direction: column;
  width: 100%;
  max-width: 1200px;
  height: 100%;
  max-height: 92vh;
  overflow: hidden;
  background: var(--chrome-bg);
  color: var(--chrome-fg);
  border: 1px solid var(--chrome-border);
  border-radius: 16px;
  box-shadow: 0 24px 64px rgba(0, 0, 0, 0.45);
}
.rsv-panel:fullscreen {
  max-width: none;
  max-height: none;
  border-radius: 0;
  border: 0;
}

/* Top bar */
.rsv-topbar {
  flex: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 12px;
  border-bottom: 1px solid var(--chrome-border);
}
.rsv-title-wrap {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}
.rsv-icon {
  flex: none;
  width: 28px;
  height: 28px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(194, 84, 30, 0.14);
  color: var(--accent);
}
.rsv-title-text {
  min-width: 0;
}
.rsv-title {
  font-size: 13px;
  font-weight: 600;
  line-height: 1.2;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.rsv-sub {
  font-size: 11px;
  line-height: 1.2;
  color: var(--chrome-sub);
}
.rsv-actions {
  flex: none;
  display: flex;
  align-items: center;
  gap: 2px;
}
.rsv-ver {
  height: 30px;
  border-radius: 8px;
  border: 1px solid var(--chrome-border);
  background: var(--chrome-bg);
  color: var(--chrome-fg);
  font-size: 12px;
  font-weight: 600;
  padding: 0 6px;
  cursor: pointer;
}
.rsv-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border-radius: 8px;
  color: var(--chrome-fg);
  transition: background-color 0.15s ease;
}
.rsv-btn:hover {
  background: var(--chrome-hover);
}
.rsv-btn-close:hover {
  background: rgba(200, 60, 40, 0.16);
  color: #c8392a;
}

/* Body */
.rsv-body {
  flex: 1 1 auto;
  min-height: 0;
  display: flex;
}

/* Centered states */
.rsv-center {
  flex: 1 1 auto;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  text-align: center;
  padding: 24px;
}
.rsv-center-dark {
  color: #cdbca6;
}
.rsv-empty-icon {
  color: var(--accent);
  opacity: 0.85;
}
.rsv-center-title {
  font-size: 15px;
  font-weight: 600;
}
.rsv-center-text {
  font-size: 12.5px;
  color: var(--chrome-sub);
}
.rsv-download-cta {
  margin-top: 6px;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  border-radius: 10px;
  font-size: 13px;
  font-weight: 600;
  color: #fff;
  background: var(--accent);
  transition: background-color 0.15s ease;
}
.rsv-download-cta:hover {
  background: #A8330F;
}

/* Carousel */
.rsv-carousel {
  flex: 1 1 auto;
  min-width: 0;
  display: flex;
}
.rsv-rail {
  flex: none;
  width: 128px;
  overflow-y: auto;
  overflow-x: hidden;
  padding: 10px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  background: var(--rail-bg);
  border-right: 1px solid var(--chrome-border);
}
.rsv-thumb {
  flex: none;
  width: 100%;
  aspect-ratio: 16 / 9;
  border-radius: 6px;
  overflow: hidden;
  border: 2px solid transparent;
  background: #14100C;
  transition: border-color 0.15s ease, transform 0.15s ease;
}
.rsv-thumb:hover {
  transform: translateY(-1px);
}
.rsv-thumb-active {
  border-color: var(--accent);
}
.rsv-thumb-img {
  width: 100%;
  height: 100%;
  object-fit: contain;
  display: block;
}
.rsv-thumb-ph {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #6b5c48;
}
.rsv-thumb-err {
  color: #9a5a3a;
}
.rsv-thumb-n {
  font-size: 12px;
  font-weight: 600;
  color: #8a7a63;
}

.rsv-main {
  flex: 1 1 auto;
  min-width: 0;
  display: flex;
  flex-direction: column;
  background: #14100C;
}
.rsv-stage {
  flex: 1 1 auto;
  min-height: 0;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px;
}
.rsv-canvas {
  flex: 1 1 auto;
  min-width: 0;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #14100C;
  border-radius: 8px;
  overflow: hidden;
}
.rsv-canvas-img {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
  display: block;
  box-shadow: 0 6px 28px rgba(0, 0, 0, 0.5);
}
.rsv-canvas-ph {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  color: #8a7a63;
  font-size: 12.5px;
}
.rsv-nav {
  flex: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  border-radius: 999px;
  color: #f3e9de;
  background: rgba(255, 255, 255, 0.08);
  transition: background-color 0.15s ease, opacity 0.15s ease;
}
.rsv-nav:hover:not(:disabled) {
  background: rgba(194, 84, 30, 0.55);
}
.rsv-nav:disabled {
  opacity: 0.25;
  cursor: default;
}
.rsv-counter {
  flex: none;
  text-align: center;
  padding: 8px;
  font-size: 12px;
  font-weight: 500;
  letter-spacing: 0.02em;
  color: #cdbca6;
  border-top: 1px solid rgba(255, 255, 255, 0.06);
}

/* Sheet */
.rsv-sheet {
  flex: 1 1 auto;
  min-width: 0;
  display: flex;
  flex-direction: column;
}
.rsv-sheet-tabs {
  flex: none;
  display: flex;
  gap: 4px;
  padding: 8px 10px;
  overflow-x: auto;
  border-bottom: 1px solid var(--chrome-border);
}
.rsv-sheet-tab {
  flex: none;
  padding: 5px 12px;
  border-radius: 8px;
  font-size: 12px;
  font-weight: 500;
  color: var(--chrome-sub);
  background: transparent;
  white-space: nowrap;
  transition: background-color 0.15s ease, color 0.15s ease;
}
.rsv-sheet-tab:hover {
  background: var(--chrome-hover);
}
.rsv-sheet-tab-active {
  color: #fff;
  background: var(--accent);
}
.rsv-sheet-scroll {
  flex: 1 1 auto;
  min-height: 0;
  overflow: auto;
  padding: 12px;
}
.rsv-table {
  border-collapse: collapse;
  font-size: 12px;
  width: max-content;
  min-width: 100%;
}
.rsv-table th,
.rsv-table td {
  border: 1px solid var(--chrome-border);
  padding: 6px 10px;
  text-align: left;
  white-space: nowrap;
  max-width: 320px;
  overflow: hidden;
  text-overflow: ellipsis;
}
.rsv-table th {
  position: sticky;
  top: 0;
  background: var(--chrome-hover);
  font-weight: 600;
  z-index: 1;
}
.rsv-table tbody tr:nth-child(even) td {
  background: rgba(0, 0, 0, 0.02);
}

/* Spinner */
.rsv-spinner {
  width: 22px;
  height: 22px;
  border-radius: 999px;
  border: 2.5px solid rgba(194, 84, 30, 0.25);
  border-top-color: var(--accent);
  animation: rsv-spin 0.8s linear infinite;
}
.rsv-spinner-light {
  border-color: rgba(255, 255, 255, 0.18);
  border-top-color: #e2c9b6;
}
@keyframes rsv-spin {
  to {
    transform: rotate(360deg);
  }
}

@media (prefers-reduced-motion: reduce) {
  .rsv-thumb,
  .rsv-nav,
  .rsv-btn,
  .rsv-download-cta,
  .rsv-sheet-tab {
    transition: none;
  }
  .rsv-thumb:hover {
    transform: none;
  }
  .rsv-spinner {
    animation-duration: 1.6s;
  }
}

/* Small screens: rail becomes a shorter horizontal strip. */
@media (max-width: 640px) {
  .rsv-carousel {
    flex-direction: column-reverse;
  }
  .rsv-rail {
    width: 100%;
    flex-direction: row;
    max-height: 92px;
    border-right: 0;
    border-top: 1px solid var(--chrome-border);
  }
  .rsv-thumb {
    width: auto;
    height: 100%;
    aspect-ratio: 16 / 9;
  }
}
</style>
