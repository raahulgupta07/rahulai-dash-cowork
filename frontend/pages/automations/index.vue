<template>
  <div class="bg-[#FBFBFC] h-full overflow-hidden flex flex-col">
    <div class="px-6 md:px-8 py-6 text-sm bg-[#FBFBFC] flex-1 overflow-y-auto text-[#1c1e22]">
      <div class="max-w-[1120px] mx-auto">

    <!-- Header -->
    <div class="flex items-start justify-between mb-6">
      <div>
        <h1 class="text-[28px] leading-tight font-medium text-[#1c1e22]" style="font-family: 'Spectral', ui-serif, Georgia, serif">
          {{ memberMode ? 'My Automations' : 'Automations' }}
          <span v-if="triggers.length" class="text-[#9aa0aa] font-normal">{{ triggers.length }}</span>
        </h1>
        <p class="text-[13.5px] text-[#6b7280] mt-1.5 max-w-[520px]">
          <template v-if="memberMode">
            Your webhook automations. An external system POSTs a signed payload and
            your agent runs automatically — each run gets its own report, or appends
            to one you pick.
          </template>
          <template v-else>
            Triggers are inbound webhooks you own. An external system POSTs a payload
            (signed with the trigger's secret) and your agent runs automatically —
            each run gets its own report, or appends to one you pick.
          </template>
        </p>
      </div>
      <button
        type="button"
        class="rounded-lg bg-[#C2541E] hover:bg-[#A8330F] px-3.5 py-2 text-[13px] font-medium text-white inline-flex items-center gap-1.5 shrink-0"
        @click="openCreate"
      >
        <UIcon name="i-heroicons-plus" class="w-4 h-4" />New trigger
      </button>
    </div>

    <!-- Disabled state -->
    <div v-if="featureOff" class="rounded-2xl border border-[#E7EAEE] bg-[#FBFBFC] p-6 text-center">
      <UIcon name="i-heroicons-bolt" class="w-6 h-6 text-[#9aa0aa] mx-auto mb-2" />
      <p class="text-sm text-[#6b7280]">Automations are not enabled on this server.</p>
    </div>

    <!-- List -->
    <div v-else>
      <div v-if="loading" class="flex items-center justify-center py-12 text-[#9aa0aa]">
        <Spinner class="h-5 w-5" /><span class="ms-2 text-sm">Loading…</span>
      </div>

      <div v-else-if="!triggers.length" class="flex flex-col items-center justify-center py-20 text-center">
        <div class="w-14 h-14 rounded-2xl bg-[#FBEFE4] border border-[#E8C9B5] text-[#C2541E] flex items-center justify-center mb-3">
          <UIcon name="i-heroicons-bolt" class="w-7 h-7" />
        </div>
        <p class="text-[15px] text-[#1c1e22] font-medium">No triggers yet</p>
        <p class="text-[13px] text-[#9aa0aa] mt-1 mb-4 max-w-sm">Create a webhook that spawns an agent run.</p>
        <button
          type="button"
          class="rounded-lg bg-[#C2541E] hover:bg-[#A8330F] px-3.5 py-2 text-[13px] font-medium text-white inline-flex items-center gap-1.5"
          @click="openCreate"
        >
          <UIcon name="i-heroicons-plus" class="w-4 h-4" />Create your first trigger
        </button>
      </div>

      <ul v-else class="space-y-2">
        <li
          v-for="t in triggers"
          :key="t.id"
          class="rounded-2xl border border-[#E7EAEE] bg-[#FBFBFC] p-3.5 hover:bg-[#F5F6F8]"
        >
          <div class="flex items-center gap-3">
            <UIcon name="i-heroicons-bolt" class="w-5 h-5 text-[#C2541E] shrink-0" />
            <div class="flex-1 min-w-0">
              <div class="flex items-center gap-2">
                <span class="text-sm font-medium text-[#1c1e22] truncate">{{ t.name }}</span>
                <span class="text-[10px] text-[#9aa0aa]">{{ t.target_report_mode === 'append' ? 'appends' : 'report per run' }}</span>
                <span
                  class="text-[10px] px-1.5 py-0.5 rounded"
                  :class="t.enabled ? 'text-emerald-700 bg-emerald-50' : 'text-[#9aa0aa] bg-[#F5F3EC]'"
                >{{ t.enabled ? 'enabled' : 'disabled' }}</span>
              </div>
              <button
                type="button"
                class="text-[11px] text-[#9aa0aa] truncate hover:text-[#C2541E]"
                :title="fullUrl(t)"
                @click="copy(fullUrl(t))"
              >{{ fullUrl(t) }}</button>
            </div>
            <UToggle :model-value="t.enabled" @update:model-value="toggle(t, $event)" />
            <UButton color="red" variant="ghost" size="2xs" icon="i-heroicons-trash" @click="confirmDelete(t)" />
          </div>
        </li>
      </ul>
    </div>

    <!-- Create modal -->
    <UModal v-model="modalOpen" :ui="{ width: 'sm:max-w-md' }">
      <div class="bg-white rounded-xl overflow-hidden">
        <div class="flex items-center justify-between px-4 py-3 border-b border-[#F5F6F8]">
          <h3 class="text-sm font-semibold text-[#1c1e22]" style="font-family: ui-serif, Georgia, serif">New trigger</h3>
          <button type="button" class="text-[#9aa0aa] hover:text-[#6b6b6b]" @click="modalOpen = false">
            <UIcon name="i-heroicons-x-mark" class="w-5 h-5" />
          </button>
        </div>

        <div class="px-4 py-3 space-y-3">
          <div>
            <label class="block text-[11px] font-medium text-[#6b6b6b] mb-1">Name</label>
            <input
              v-model="form.name"
              type="text"
              placeholder="Nightly sales digest"
              class="w-full text-xs border border-[#E7EAEE] rounded-lg px-2.5 py-2 text-[#1c1e22] placeholder-[#9aa0aa] focus:outline-none focus:border-[#C2541E]"
              @keyup.enter="save"
            />
          </div>

          <div>
            <label class="block text-[11px] font-medium text-[#6b6b6b] mb-1">Run as agent <span class="text-[#9aa0aa]">(optional)</span></label>
            <select
              v-model="form.studio_id"
              class="w-full text-xs border border-[#E7EAEE] rounded-lg px-2.5 py-2 text-[#1c1e22] focus:outline-none focus:border-[#C2541E] bg-white"
            >
              <option :value="''">My data sources (default)</option>
              <option v-for="s in studios" :key="s.id" :value="s.id">{{ s.name }}</option>
            </select>
          </div>

          <div>
            <label class="block text-[11px] font-medium text-[#6b6b6b] mb-1">Report routing</label>
            <select
              v-model="form.target_report_mode"
              class="w-full text-xs border border-[#E7EAEE] rounded-lg px-2.5 py-2 text-[#1c1e22] focus:outline-none focus:border-[#C2541E] bg-white"
            >
              <option value="per_run">New report each run</option>
              <option value="append">Append to one report</option>
            </select>
          </div>

          <div v-if="form.target_report_mode === 'append'">
            <label class="block text-[11px] font-medium text-[#6b6b6b] mb-1">Report ID</label>
            <input
              v-model="form.target_report_id"
              type="text"
              placeholder="report id to append to"
              class="w-full text-xs border border-[#E7EAEE] rounded-lg px-2.5 py-2 text-[#1c1e22] placeholder-[#9aa0aa] focus:outline-none focus:border-[#C2541E]"
            />
          </div>
        </div>

        <div class="px-4 py-3 border-t border-[#F5F6F8] flex items-center justify-end gap-2">
          <UButton color="gray" variant="ghost" size="xs" @click="modalOpen = false">Cancel</UButton>
          <UButton color="orange" size="xs" :loading="saving" :disabled="!form.name.trim()" @click="save">Create</UButton>
        </div>
      </div>
    </UModal>

    <!-- Secret-shown-once modal -->
    <UModal v-model="secretModalOpen" :ui="{ width: 'sm:max-w-lg' }" prevent-close>
      <div class="bg-white rounded-xl overflow-hidden">
        <div class="flex items-center justify-between px-4 py-3 border-b border-[#F5F6F8]">
          <h3 class="text-sm font-semibold text-[#1c1e22]" style="font-family: ui-serif, Georgia, serif">Trigger created</h3>
        </div>

        <div class="px-4 py-4 space-y-4">
          <div class="rounded-lg bg-amber-50 border border-amber-200 px-3 py-2 text-[11px] text-amber-800">
            Copy the signing secret now — it is shown only once and cannot be retrieved later.
          </div>

          <div>
            <label class="block text-[11px] font-medium text-[#6b6b6b] mb-1">Signing secret</label>
            <div class="flex items-center gap-2">
              <code class="flex-1 text-[11px] bg-[#F5F3EC] rounded-lg px-2.5 py-2 break-all text-[#1c1e22]">{{ created?.secret }}</code>
              <UButton color="gray" variant="soft" size="2xs" icon="i-heroicons-clipboard" @click="copy(created?.secret)" />
            </div>
          </div>

          <div>
            <label class="block text-[11px] font-medium text-[#6b6b6b] mb-1">Webhook URL</label>
            <div class="flex items-center gap-2">
              <code class="flex-1 text-[11px] bg-[#F5F3EC] rounded-lg px-2.5 py-2 break-all text-[#1c1e22]">{{ created ? fullUrl(created) : '' }}</code>
              <UButton color="gray" variant="soft" size="2xs" icon="i-heroicons-clipboard" @click="copy(created ? fullUrl(created) : '')" />
            </div>
          </div>

          <div>
            <label class="block text-[11px] font-medium text-[#6b6b6b] mb-1">Example call (HMAC-SHA256 over the raw body)</label>
            <div class="relative">
              <pre class="text-[10px] leading-relaxed bg-[#1b1813] text-[#e6e1d6] rounded-lg px-3 py-2.5 overflow-x-auto whitespace-pre">{{ curlExample }}</pre>
              <UButton class="absolute top-1.5 right-1.5" color="gray" variant="soft" size="2xs" icon="i-heroicons-clipboard" @click="copy(curlExample)" />
            </div>
          </div>
        </div>

        <div class="px-4 py-3 border-t border-[#F5F6F8] flex items-center justify-end">
          <UButton color="orange" size="xs" @click="closeSecret">Done</UButton>
        </div>
      </div>
    </UModal>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import Spinner from '~/components/Spinner.vue'

definePageMeta({ auth: true })

interface Trigger {
  id: string
  name: string
  studio_id?: string | null
  target_report_mode: string
  target_report_id?: string | null
  enabled: boolean
  webhook_path: string
  secret?: string | null
}
interface Studio { id: string; name: string }

const toast = useToast()
const route = useRoute()
const memberMode = computed(() => route.query.ctx === 'account')

const triggers = ref<Trigger[]>([])
const studios = ref<Studio[]>([])
const loading = ref(false)
const featureOff = ref(false)

const fullUrl = (t: Trigger) => {
  const origin = typeof window !== 'undefined' ? window.location.origin : ''
  return `${origin}${t.webhook_path}`
}

const copy = async (text?: string | null) => {
  if (!text) return
  try {
    await navigator.clipboard.writeText(text)
    toast.add({ title: 'Copied', color: 'green', icon: 'i-heroicons-clipboard-document-check' })
  } catch {
    /* clipboard unavailable — no-op */
  }
}

const load = async () => {
  loading.value = true
  try {
    const { data, error } = await useMyFetch<Trigger[]>(`/triggers`)
    if (error?.value) {
      const status = (error.value as any)?.statusCode || (error.value as any)?.status
      if (status === 404) { featureOff.value = true; triggers.value = []; return }
      throw error.value
    }
    featureOff.value = false
    triggers.value = (data.value as Trigger[]) || []
  } catch (e) {
    console.error('Failed to load triggers:', e)
    triggers.value = []
  } finally {
    loading.value = false
  }
}

const loadStudios = async () => {
  try {
    const { data, error } = await useMyFetch<any[]>(`/studios`)
    if (error?.value) return
    studios.value = ((data.value as any[]) || []).map(s => ({ id: s.id, name: s.name }))
  } catch { /* fail-soft */ }
}

// ── create ──────────────────────────────────────────────────────────────────
const modalOpen = ref(false)
const saving = ref(false)
const form = ref<{ name: string; studio_id: string; target_report_mode: string; target_report_id: string }>({
  name: '', studio_id: '', target_report_mode: 'per_run', target_report_id: '',
})

const openCreate = () => {
  form.value = { name: '', studio_id: '', target_report_mode: 'per_run', target_report_id: '' }
  modalOpen.value = true
  if (!studios.value.length) loadStudios()
}

const save = async () => {
  const nm = form.value.name.trim()
  if (!nm) return
  saving.value = true
  try {
    const { data, error } = await useMyFetch<Trigger>(`/triggers`, {
      method: 'POST',
      body: {
        name: nm,
        studio_id: form.value.studio_id || null,
        target_report_mode: form.value.target_report_mode,
        target_report_id: form.value.target_report_mode === 'append' ? (form.value.target_report_id.trim() || null) : null,
      },
    })
    if (error?.value) throw error.value
    modalOpen.value = false
    created.value = data.value as Trigger
    secretModalOpen.value = true
    await load()
  } catch (e: any) {
    const detail = e?.data?.detail || e?.response?._data?.detail
    toast.add({ title: detail || 'Could not create trigger', color: 'red' })
  } finally {
    saving.value = false
  }
}

// ── secret modal ─────────────────────────────────────────────────────────────
const secretModalOpen = ref(false)
const created = ref<Trigger | null>(null)

const curlExample = computed(() => {
  if (!created.value) return ''
  const url = fullUrl(created.value)
  const secret = created.value.secret || 'YOUR_SECRET'
  return [
    `BODY='{"prompt":"Summarize today\\'s sales"}'`,
    `SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "${secret}" | sed 's/^.* //')`,
    `curl -X POST "${url}" \\`,
    `  -H "Content-Type: application/json" \\`,
    `  -H "X-Signature: $SIG" \\`,
    `  -d "$BODY"`,
  ].join('\n')
})

const closeSecret = () => {
  secretModalOpen.value = false
  created.value = null
}

// ── enable/disable + delete ──────────────────────────────────────────────────
const toggle = async (t: Trigger, enabled: boolean) => {
  try {
    const { error } = await useMyFetch(`/triggers/${t.id}`, { method: 'PUT', body: { enabled } })
    if (error?.value) throw error.value
    t.enabled = enabled
  } catch (e) {
    toast.add({ title: 'Could not update trigger', color: 'red' })
  }
}

const confirmDelete = async (t: Trigger) => {
  if (!window.confirm(`Delete trigger "${t.name}"? Its webhook URL will stop working.`)) return
  try {
    const { error } = await useMyFetch(`/triggers/${t.id}`, { method: 'DELETE' })
    if (error?.value) throw error.value
    toast.add({ title: 'Trigger deleted', color: 'green', icon: 'i-heroicons-check-circle' })
    await load()
  } catch (e) {
    toast.add({ title: 'Could not delete trigger', color: 'red' })
  }
}

onMounted(load)
</script>
