<template>
  <!-- Contextual left rail: shows ONLY the active top-nav group's items.
       Hidden on pages with no group. When the active group has sub-sections +
       a railHeader (currently Workspace), it renders as a studio-style rounded
       #FBFBFC card with a header card + section eyebrows + count badges. -->
  <aside
    v-if="activeGroup"
    :class="hasSections
      ? 'cag-rail-card shrink-0 self-stretch min-h-0 overflow-hidden flex flex-col'
      : 'cag-rail shrink-0 self-stretch min-h-0 overflow-hidden flex flex-col'"
  >
    <!-- Codex-style rail header on EVERY rail: Back to app + search. No logo, no
         header card — the section eyebrows + items carry the context. -->
    <div class="shrink-0 px-3 pt-3 pb-2">
      <button class="text-[13px] text-[#6b7280] hover:text-[#1c1e22] mb-3 inline-flex items-center gap-1.5" @click="router.push('/')">
        <UIcon name="i-heroicons-arrow-left" class="w-4 h-4" /> Back to app
      </button>
      <div class="relative">
        <UIcon name="i-heroicons-magnifying-glass" class="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[#9aa0aa]" />
        <input
          v-model="search"
          type="text"
          placeholder="Search…"
          class="w-full pl-9 pr-3 py-2 text-[13px] rounded-lg bg-[#F5F6F8] border border-[#E7EAEE] text-[#1c1e22] placeholder:text-[#9aa0aa] focus:outline-none focus:border-[#C2541E] focus:bg-white transition-colors"
        />
      </div>
    </div>

    <nav :class="['flex-1 overflow-y-auto min-h-0', hasSections ? 'px-2 py-2 space-y-px' : 'px-2.5 pt-2 pb-4 space-y-0.5']">
      <template v-for="(row, i) in railRows" :key="row.item.key">
        <!-- Sub-section eyebrow (WORKSPACE / OUTPUTS / AUTOMATE …) -->
        <div v-if="row.eyebrow" class="cag-rail-eyebrow px-2" :class="i === 0 ? 'pb-1 pt-1' : 'pt-3 pb-1'">{{ row.eyebrow }}</div>

        <!-- Action item (e.g. MCP Server modal) -->
        <button
          v-if="row.item.action"
          @click="row.item.action && row.item.action()"
          :class="hasSections ? 'cag-sec-link' : 'cag-rail-link'"
        >
          <span :class="hasSections ? 'cag-sec-ic' : 'cag-rail-ic'">
            <UIcon v-if="row.item.icon" :name="row.item.icon" />
            <component v-else-if="row.item.component" :is="row.item.component" class="w-[17px] h-[17px]" />
          </span>
          <span class="flex-1 text-start truncate">{{ $t(row.item.label) }}</span>
        </button>

        <!-- Route item -->
        <NuxtLink
          v-else
          :to="row.item.href"
          :class="[
            hasSections ? 'cag-sec-link' : 'cag-rail-link',
            isRouteActive(row.item.activePath || row.item.href!) ? (hasSections ? 'cag-sec-active' : 'cag-rail-active') : '',
          ]"
        >
          <span :class="hasSections ? 'cag-sec-ic' : 'cag-rail-ic'">
            <UIcon v-if="row.item.icon" :name="row.item.icon" />
            <component v-else-if="row.item.component" :is="row.item.component" class="w-[17px] h-[17px]" />
          </span>
          <span class="flex-1 truncate">{{ $t(row.item.label) }}</span>
          <span v-if="railCounts[row.item.key]" class="text-[11px] text-[#9aa0aa] shrink-0">{{ railCounts[row.item.key] }}</span>
        </NuxtLink>
      </template>
    </nav>

    <!-- User profile dock — pinned to the bottom of the rail. -->
    <ProfileDock class="shrink-0" />
  </aside>
</template>

<script setup lang="ts">
  import ProfileDock from '~/components/nav/ProfileDock.vue'

  const router = useRouter()
  const { t } = useI18n()
  const { activeGroup, isRouteActive, railCounts } = useAppNav()

  const hasSections = computed(() => (activeGroup.value?.items || []).some(i => !!i.section))

  const search = ref('')
  // Reset the query when switching rails so a stale filter doesn't hide items.
  watch(() => activeGroup.value?.title, () => { search.value = '' })

  // Map each item to { item, eyebrow } — eyebrow set when the section changes.
  // Filter by the search query first (label match) on every rail.
  const railRows = computed(() => {
    let items = activeGroup.value?.items || []
    const q = search.value.trim().toLowerCase()
    if (q) {
      items = items.filter(it => t(it.label).toLowerCase().includes(q))
    }
    let prev = ''
    return items.map((item) => {
      const eyebrow = item.section && item.section !== prev ? item.section : ''
      if (item.section) prev = item.section
      return { item, eyebrow }
    })
  })
</script>

<style scoped>
/* ---- legacy flat rail (Build / Manage groups) ---- */
.cag-rail {
  width: 224px;
  background: #EEF0F3;
  border-right: 1px solid #E7EAEE;
  font-family: 'Hanken Grotesk', system-ui, sans-serif;
}
/* ---- studio-style rounded card rail (sectioned groups) ---- */
.cag-rail-card {
  width: 240px;
  background: #EEF0F3;
  border-right: 1px solid #E7EAEE;
  font-family: 'Hanken Grotesk', system-ui, sans-serif;
}
.cag-rail-eyebrow {
  font-size: 9px;
  letter-spacing: .1em;
  text-transform: uppercase;
  color: #9aa0aa;
  font-weight: 700;
}
/* flat rail link */
.cag-rail-link {
  display: flex; align-items: center; gap: 11px; width: 100%;
  padding: 9px 11px; border-radius: 11px;
  font-size: 13.5px; font-weight: 500; color: #565b64; text-decoration: none;
  transition: background .12s, color .12s;
}
.cag-rail-link:hover { background: rgba(0,0,0,.04); color: #1A1611; }
.cag-rail-ic { display:flex; align-items:center; justify-content:center; width:17px; height:17px; flex:0 0 17px; color:#868d98; }
.cag-rail-active { background:#E3E6EB; color:#A8330F; font-weight:600; }
.cag-rail-active .cag-rail-ic { color:#C2541E; }
/* sectioned (studio) rail link — denser, matches studio nav */
.cag-sec-link {
  display: flex; align-items: center; gap: 8px; width: 100%;
  padding: 6px 12px; border-radius: 8px;
  font-size: 12px; color: #6b6b6b; text-decoration: none; text-align: left;
  transition: background .12s, color .12s;
}
.cag-sec-link:hover { background: #FBFBFC; color: #1c1e22; }
.cag-sec-ic { display:flex; align-items:center; justify-content:center; width:14px; height:14px; flex:0 0 14px; color:#868d98; }
.cag-sec-active { background:#E3E6EB; color:#1c1e22; font-weight:500; }
.cag-sec-active .cag-sec-ic { color:#C2541E; }
</style>
