<template>
  <div class="bg-[#F5F6F8] h-full overflow-hidden flex flex-col">
    <div class="px-6 md:px-8 py-6 text-sm bg-[#FBFBFC] flex-1 overflow-y-auto text-[#1c1e22]">

      <div class="max-w-[1120px] mx-auto">

      <!-- header: title (inline count) + subtitle -->
      <div class="mb-1">
        <h1 class="text-[28px] leading-tight font-medium text-[#1c1e22]" style="font-family: 'Spectral', ui-serif, Georgia, serif">Agent Templates<span class="text-[13px] font-normal text-[#9aa0aa] ms-1" style="font-family: ui-sans-serif, system-ui, sans-serif">{{ templates.length }}</span></h1>
        <p class="text-[13.5px] text-[#6b7280] mt-1.5 max-w-[520px]">
          Reusable agent know-how — rules, metric formulas &amp; example patterns. Bind one to your
          columns; <span class="text-[#2F6F4F] font-semibold">your data never leaves.</span>
        </p>
      </div>

      <!-- search (client filter), full width on its own line -->
      <div class="mt-4 relative">
        <UIcon
          name="i-heroicons-magnifying-glass"
          class="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-[#9aa0aa]"
        />
        <input
          v-model="search"
          type="text"
          placeholder="Search templates…"
          class="w-full pl-10 pr-3 py-2.5 text-[13px] rounded-xl border border-[#E7EAEE] bg-white text-[#1c1e22] placeholder:text-[#9aa0aa] focus:outline-none focus:border-[#C2541E] transition-colors"
        />
      </div>

      <!-- scope pills + primary: new template -->
      <div class="mt-3 flex items-center gap-2 flex-wrap mb-2">
        <button
          v-for="opt in scopes"
          :key="opt.value"
          type="button"
          class="px-3.5 py-1.5 rounded-full text-[13px] font-medium border transition-colors"
          :class="scope === opt.value
            ? 'bg-[#C2541E] text-white border-[#C2541E]'
            : 'bg-white text-[#565b64] border-[#E7EAEE] hover:bg-[#F5F6F8]'"
          @click="setScope(opt.value)"
        >{{ opt.label }}</button>

        <!-- primary: new template (publish from a studio) -->
        <NuxtLink
          to="/studios"
          class="ms-auto inline-flex items-center gap-1.5 rounded-lg bg-[#C2541E] hover:bg-[#A8330F] px-3.5 py-2 text-[13px] font-medium text-white transition-colors"
        >
          <UIcon name="i-heroicons-plus" class="w-4 h-4" />
          New template
        </NuxtLink>
      </div>

      <!-- folder header + flush grid -->
      <div class="flex items-center gap-2 mt-6 mb-3">
        <span class="text-[12px] font-bold uppercase tracking-[0.08em] text-[#9aa0aa]">Your templates</span>
        <span class="text-[11px] px-2 py-0.5 rounded-full bg-[#EEF0F3] text-[#6b7280]">{{ filteredTemplates.length }}</span>
      </div>

      <!-- loading skeletons -->
      <div v-if="loading" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 mt-1">
          <div
            v-for="n in 6"
            :key="n"
            class="animate-pulse rounded-xl border border-[#E7EAEE] bg-white p-4"
          >
            <div class="h-12 bg-[#EEF0F3] rounded-xl mb-3" />
            <div class="h-3 w-1/2 bg-[#EEF0F3] rounded mb-2" />
            <div class="h-3 w-1/3 bg-[#EEF0F3] rounded mb-4" />
            <div class="h-8 bg-[#EEF0F3] rounded-xl" />
          </div>
        </div>

        <!-- grid -->
        <div
          v-else-if="filteredTemplates.length"
          class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 mt-1"
        >
          <div
            v-for="t in filteredTemplates"
            :key="t.id"
            class="group flex flex-col rounded-xl border border-[#E7EAEE] bg-gradient-to-b from-white to-[#fdfcf9] overflow-hidden hover:border-[#E4D4C2] hover:shadow-[0_14px_34px_-22px_rgba(60,40,20,.34)] transition-all cursor-pointer"
            @click="openDetail(t.id)"
          >
            <!-- tinted header strip -->
            <div class="h-20 bg-[#F6EBE3] flex items-center justify-center text-[#A8330F]">
              <UIcon name="i-heroicons-square-3-stack-3d" class="w-7 h-7" />
            </div>

            <!-- body -->
            <div class="flex flex-col flex-1 p-3">
              <h3 class="text-[13px] font-semibold text-[#1c1e22] leading-snug truncate" style="font-family: 'Spectral', ui-serif, Georgia, serif">{{ t.name }}</h3>
              <p class="text-[10.5px] text-[#9aa0aa] mt-0.5">
                v{{ t.version || '1.0.0' }} · {{ t.scope || 'org' }} · by {{ t.author || t.owner || 'Unknown' }}
              </p>

              <!-- badges -->
              <div class="flex flex-wrap items-center gap-1.5 mt-2">
                <span
                  class="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold"
                  :class="(t.status === 'published')
                    ? 'bg-[#E7F1EB] text-[#2F6F4F]'
                    : 'bg-[#F5F6F8] text-[#6b6b6b]'"
                >{{ t.status || 'draft' }}</span>
                <span class="inline-flex items-center gap-0.5 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-[#F6EEDD] text-[#9A6A12]">
                  ★ {{ t.stars ?? t.uses ?? 0 }}
                </span>
              </div>

              <!-- actions (equal-width) -->
              <div class="grid grid-cols-2 gap-2 mt-auto pt-3">
                <button
                  type="button"
                  class="inline-flex items-center justify-center px-3 py-1.5 text-[12px] font-semibold rounded-lg border border-[#E7EAEE] bg-white text-[#1c1e22] hover:border-[#C9BEAF] transition-colors cursor-pointer whitespace-nowrap"
                  @click.stop="openDetail(t.id)"
                >Preview</button>
                <button
                  type="button"
                  class="inline-flex items-center justify-center px-3 py-1.5 text-[12px] font-semibold rounded-lg bg-[#C2541E] text-white hover:bg-[#A8330F] transition-colors cursor-pointer whitespace-nowrap"
                  @click.stop="openWizard(t)"
                >Use template</button>
              </div>
            </div>
          </div>

          <!-- new-template dashed ADD card -->
          <NuxtLink
            to="/studios"
            class="flex flex-col items-center justify-center text-center rounded-xl border border-dashed border-[#d8cfc0] bg-gradient-to-b from-white to-[#fdfcf9] p-4 hover:border-[#C2541E] transition-colors cursor-pointer min-h-[180px]"
          >
            <span class="w-10 h-10 rounded-lg bg-[#F6EBE3] flex items-center justify-center mb-2">
              <UIcon name="i-heroicons-plus" class="w-5 h-5 text-[#C2541E]" />
            </span>
            <div class="text-[13px] font-semibold text-[#1c1e22]" style="font-family: 'Spectral', ui-serif, Georgia, serif">New template</div>
            <div class="text-[11px] text-[#9aa0aa] mt-0.5">Export an agent's best practices</div>
          </NuxtLink>
        </div>

        <!-- empty -->
        <div
          v-else
          class="flex flex-col items-center justify-center py-24 text-center"
        >
          <div class="w-12 h-12 rounded-2xl bg-[#FBEFE4] border border-[#E8C9B5] text-[#C2541E] flex items-center justify-center mb-3">
            <UIcon name="i-heroicons-square-3-stack-3d" class="w-6 h-6" />
          </div>
          <p class="text-[15px] text-[#1c1e22] font-medium">
            No templates {{ search ? 'match your search' : 'yet' }}
          </p>
          <p class="text-[13px] text-[#9aa0aa] mt-1 max-w-sm">
            Export an agent's know-how from a Studio to share it here.
          </p>
        </div>

      </div>

    </div>

    <!-- Use-template popup journey -->
    <BindWizard v-model="wizardOpen" :template-id="wizardTemplateId" :template-name="wizardName" />
  </div>
</template>

<script setup lang="ts">
import { useMyFetch } from '~/composables/useMyFetch'
import BindWizard from '~/components/templates/BindWizard.vue'

const scopes = [
  { value: 'org', label: 'Org' },
  { value: 'global', label: 'Global' },
  { value: 'all', label: 'All' },
]

const scope = ref<string>('all')
const q = ref<string>('')
const search = ref<string>('')
const templates = ref<any[]>([])
const loading = ref(true)

// Client-side instant filter over already-fetched templates.
const filteredTemplates = computed(() => {
  const s = search.value.trim().toLowerCase()
  if (!s) return templates.value
  return templates.value.filter((t: any) =>
    [t.name, t.slug, t.description, t.author, t.owner]
      .filter(Boolean)
      .some((v: any) => String(v).toLowerCase().includes(s))
  )
})

let searchTimer: any = null
function onSearch() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(loadTemplates, 300)
}

function setScope(v: string) {
  if (scope.value === v) return
  scope.value = v
  loadTemplates()
}

function openDetail(id: string) {
  navigateTo(`/templates/${id}`)
}

// Use-template popup
const wizardOpen = ref(false)
const wizardTemplateId = ref('')
const wizardName = ref('')
function openWizard(t: any) {
  wizardTemplateId.value = t.id
  wizardName.value = t.name || ''
  wizardOpen.value = true
}

async function loadTemplates() {
  loading.value = true
  try {
    const params = new URLSearchParams()
    params.set('scope', scope.value)
    if (q.value.trim()) params.set('q', q.value.trim())
    const { data, error } = await useMyFetch<any>(`/templates?${params.toString()}`, { method: 'GET' })
    if (error.value) throw error.value
    const d = data.value || {}
    templates.value = Array.isArray(d.templates) ? d.templates : []
  } catch {
    templates.value = []
  } finally {
    loading.value = false
  }
}

onMounted(loadTemplates)
</script>
