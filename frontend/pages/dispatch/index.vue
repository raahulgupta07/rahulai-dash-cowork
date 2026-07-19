<template>
  <div class="max-w-3xl mx-auto px-6 py-8">
    <!-- Header -->
    <div class="flex items-start justify-between mb-6">
      <div>
        <h1 class="text-xl font-semibold text-[#1c1e22]" style="font-family: ui-serif, Georgia, serif">Dispatch</h1>
        <p class="text-xs text-[#9aa0aa] mt-1 max-w-md">
          Scheduled and recurring agent runs. Each one runs on its own schedule and
          delivers to a report — pause any run to hold it, resume to bring it back.
        </p>
      </div>
    </div>

    <!-- Disabled state -->
    <div v-if="featureOff" class="rounded-xl border border-[#F5F6F8] bg-[#FBFBFC] p-6 text-center">
      <UIcon name="i-heroicons-clock" class="w-6 h-6 text-[#9aa0aa] mx-auto mb-2" />
      <p class="text-sm text-[#6b6b6b]">Dispatch is not enabled on this server.</p>
    </div>

    <!-- List -->
    <div v-else>
      <div v-if="loading" class="flex items-center justify-center py-12 text-[#9aa0aa]">
        <Spinner class="h-5 w-5" /><span class="ms-2 text-sm">Loading…</span>
      </div>

      <div v-else-if="!runs.length" class="rounded-xl border border-dashed border-[#E7EAEE] bg-white p-10 text-center">
        <UIcon name="i-heroicons-clock" class="w-7 h-7 text-[#C2541E] mx-auto mb-2" />
        <p class="text-sm text-[#1c1e22] font-medium">No scheduled runs yet.</p>
        <p class="text-xs text-[#9aa0aa] mt-1">Schedule a recurring run from a report to see it here.</p>
      </div>

      <ul v-else class="space-y-2">
        <li
          v-for="r in runs"
          :key="r.id"
          class="rounded-xl border border-[#F5F6F8] bg-white px-4 py-3"
        >
          <div class="flex items-center gap-3">
            <UIcon name="i-heroicons-clock" class="w-5 h-5 text-[#C2541E] shrink-0" />
            <div class="flex-1 min-w-0">
              <div class="flex items-center gap-2 flex-wrap">
                <span class="text-sm font-medium text-[#1c1e22] truncate">{{ r.title || 'Scheduled run' }}</span>
                <span v-if="r.agent_name" class="text-[10px] text-[#9aa0aa]">{{ r.agent_name }}</span>
                <span
                  v-if="r.last_status"
                  class="text-[10px] px-1.5 py-0.5 rounded"
                  :class="statusClass(r.last_status)"
                >{{ r.last_status }}</span>
              </div>
              <div class="text-[11px] text-[#9aa0aa] mt-0.5 flex items-center gap-3 flex-wrap">
                <span v-if="r.schedule_label">{{ r.schedule_label }}</span>
                <span v-if="r.next_run_at">next {{ fmt(r.next_run_at) }}</span>
                <span v-if="r.last_run_at">last {{ fmt(r.last_run_at) }}</span>
              </div>
            </div>
            <span
              class="text-[10px] px-1.5 py-0.5 rounded"
              :class="r.status === 'active' ? 'text-emerald-700 bg-emerald-50' : 'text-[#9aa0aa] bg-[#F5F3EC]'"
            >{{ r.status === 'active' ? 'active' : 'paused' }}</span>
            <UButton
              :color="r.status === 'active' ? 'gray' : 'orange'"
              variant="soft"
              size="2xs"
              :loading="busyId === r.id"
              :icon="r.status === 'active' ? 'i-heroicons-pause' : 'i-heroicons-play'"
              @click="togglePause(r)"
            >{{ r.status === 'active' ? 'Pause' : 'Resume' }}</UButton>
          </div>
        </li>
      </ul>
    </div>
  </div>
</template>

<script setup lang="ts">
import Spinner from '~/components/Spinner.vue'

definePageMeta({ auth: true })

interface DispatchRun {
  id: string
  title?: string
  agent_name?: string
  schedule_label?: string
  next_run_at?: string
  last_run_at?: string
  last_status?: string
  status?: string
}

const toast = useToast()

const runs = ref<DispatchRun[]>([])
const loading = ref(false)
const featureOff = ref(false)
const busyId = ref<string | null>(null)

const fmt = (t?: string) => {
  if (!t) return ''
  try { return new Date(t).toLocaleString() } catch { return String(t) }
}

const statusClass = (s?: string) => {
  const v = String(s || '').toLowerCase()
  if (v === 'success' || v === 'ok') return 'text-emerald-700 bg-emerald-50'
  if (v === 'failed' || v === 'error') return 'text-red-700 bg-red-50'
  return 'text-[#9aa0aa] bg-[#F5F3EC]'
}

const load = async () => {
  loading.value = true
  try {
    const { data, error } = await useMyFetch<DispatchRun[]>('/dispatch/runs')
    if (error?.value) {
      const status = (error.value as any)?.statusCode || (error.value as any)?.status
      if (status === 404) { featureOff.value = true; runs.value = []; return }
      throw error.value
    }
    featureOff.value = false
    const raw = data.value as any
    runs.value = Array.isArray(raw) ? raw : (raw?.runs || raw?.items || [])
  } catch (e) {
    console.error('Failed to load dispatch runs:', e)
    runs.value = []
  } finally {
    loading.value = false
  }
}

const togglePause = async (r: DispatchRun) => {
  const action = r.status === 'active' ? 'pause' : 'resume'
  busyId.value = r.id
  try {
    const { error } = await useMyFetch(`/dispatch/runs/${r.id}/${action}`, { method: 'POST' })
    if (error?.value) throw error.value
    await load()
  } catch (e) {
    toast.add({ title: 'Could not update run', color: 'red' })
  } finally {
    busyId.value = null
  }
}

onMounted(load)
</script>
