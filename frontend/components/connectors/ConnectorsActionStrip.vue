<template>
  <!-- Consistent connector action strip: Test · ⟳ Sync now · Reconnect · Disconnect.
       FLAG-GATED (HYBRID_CONNECTOR_ACTIONS) + self-hides with no dataSourceId, so it
       renders NOTHING (byte-identical UI) when off or unresolved. -->
  <div
    v-if="flagOn && dataSourceId"
    :class="compact
      ? 'inline-flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity'
      : 'inline-flex items-center flex-wrap gap-2'"
    @click.stop
  >
    <!-- Test -->
    <button
      type="button"
      :disabled="testing"
      @click="doTest"
      :title="'Test connection'"
      :class="compact ? iconBtn : textBtn"
    >
      <UIcon v-if="testing" name="i-heroicons-arrow-path" class="w-4 h-4 animate-spin" />
      <UIcon v-else name="i-heroicons-signal" class="w-4 h-4" />
      <span v-if="!compact">Test</span>
    </button>

    <!-- Sync now -->
    <button
      type="button"
      :disabled="syncing"
      @click="doSync"
      :title="syncing ? 'Syncing…' : 'Sync now'"
      :class="compact ? iconBtn : textBtn"
    >
      <UIcon name="i-heroicons-arrow-path" class="w-4 h-4" :class="syncing ? 'animate-spin' : ''" />
      <span v-if="!compact">{{ syncing ? 'Syncing…' : 'Sync now' }}</span>
    </button>

    <!-- Reconnect (only when we know the connector key/template) -->
    <button
      v-if="connectorKey"
      type="button"
      @click="openReconnect"
      title="Reconnect"
      :class="compact ? iconBtn : textBtn"
    >
      <UIcon name="i-heroicons-arrow-right-on-rectangle" class="w-4 h-4" />
      <span v-if="!compact">Reconnect</span>
    </button>

    <!-- Disconnect -->
    <button
      type="button"
      @click="openDisconnect"
      title="Disconnect"
      :class="compact ? iconDangerBtn : dangerBtn"
    >
      <UIcon name="i-heroicons-x-mark" class="w-4 h-4" />
      <span v-if="!compact">Disconnect</span>
    </button>

    <!-- Test result chip (full mode only; compact relies on the toast) -->
    <span
      v-if="!compact && testResult"
      class="inline-flex items-center gap-1 text-[12px] font-medium"
      :class="testResult.ok ? 'text-[#15803D]' : 'text-[#B4432B]'"
    >
      <UIcon :name="testResult.ok ? 'i-heroicons-check-circle' : 'i-heroicons-x-circle'" class="w-3.5 h-3.5" />
      <span class="truncate max-w-[220px]">{{ testResult.ok ? 'Connection OK' : (testResult.reason || 'Connection failed') }}</span>
    </span>

    <!-- Reconnect modal (adaptive email+pw → device-code fallback) -->
    <ConnectorsRegisterModal
      v-if="reconnectTemplate"
      v-model="showReconnect"
      :template="reconnectTemplate"
      @registered="onReconnected"
    />

    <!-- Two-step disconnect confirm (Teleported to body) -->
    <Teleport to="body">
      <div
        v-if="disconnectStage"
        class="fixed inset-0 z-[70] flex items-center justify-center p-4 bg-black/30"
        @click.self="closeDisconnect"
      >
        <div class="w-full max-w-md bg-[#FBFBFC] border border-[#E7EAEE] rounded-lg shadow-xl p-6">
          <div class="flex items-start gap-3">
            <span class="shrink-0 w-9 h-9 rounded-full bg-[#F6E3DD] flex items-center justify-center">
              <UIcon name="i-heroicons-x-mark" class="w-4.5 h-4.5 text-[#A8330F]" />
            </span>
            <div class="min-w-0">
              <h2 class="text-[20px] font-medium text-[#1c1e22]" style="font-family:'Spectral',ui-serif,Georgia,serif">
                {{ disconnectStage === 1 ? 'Disconnect this connector?' : 'Are you absolutely sure?' }}
              </h2>
              <p class="mt-1.5 text-[13px] text-[#6b7280] leading-relaxed">
                <template v-if="disconnectStage === 1">
                  The agent stops answering questions against this data source until it is reconnected.
                </template>
                <template v-else>
                  Are you absolutely sure? Members lose access until it is reconnected.
                </template>
              </p>
            </div>
          </div>
          <div class="mt-6 flex items-center justify-end gap-2">
            <button
              @click="closeDisconnect"
              :disabled="disconnecting"
              class="px-3.5 py-2 text-[13px] font-medium rounded-lg text-[#6b7280] hover:bg-[#EEF0F3] transition-colors disabled:opacity-50"
            >Cancel</button>
            <button
              @click="confirmDisconnect"
              :disabled="disconnecting"
              class="inline-flex items-center gap-2 px-4 py-2 text-[13px] font-medium rounded-lg text-white transition-colors disabled:opacity-50"
              :class="disconnectStage === 1 ? 'bg-[#C2541E] hover:bg-[#A8330F]' : 'bg-[#A8330F] hover:bg-[#8C2508]'"
            >
              <UIcon v-if="disconnecting" name="i-heroicons-arrow-path" class="w-3.5 h-3.5 animate-spin" />
              {{ disconnectStage === 1 ? 'Disconnect' : 'Yes, disconnect' }}
            </button>
          </div>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<script lang="ts" setup>
import { ref, onMounted } from 'vue'
import ConnectorsRegisterModal from '~/components/connectors/ConnectorsRegisterModal.vue'

const props = defineProps<{
  dataSourceId: string | null
  connectorKey?: string | null
  compact?: boolean
}>()
const emit = defineEmits<{ (e: 'disconnected'): void }>()

const toast = useToast?.()

// Shared button styles (match app grammar: 12-13px, rounded-lg, terracotta primary).
const textBtn = 'inline-flex items-center gap-1.5 rounded-lg border border-[#E7EAEE] bg-white px-3 py-1.5 text-[12.5px] font-medium text-[#44403C] hover:bg-[#F5F6F8] hover:border-[#E8C9B5] disabled:opacity-50'
const dangerBtn = 'inline-flex items-center gap-1.5 rounded-lg border border-[#E9C9BE] bg-white px-3 py-1.5 text-[12.5px] font-medium text-[#A8330F] hover:bg-[#FDF6F4] disabled:opacity-50'
const iconBtn = 'w-7 h-7 grid place-items-center rounded-lg border border-[#E7EAEE] bg-white text-[#78716C] hover:bg-[#F5F6F8] disabled:opacity-50'
const iconDangerBtn = 'w-7 h-7 grid place-items-center rounded-lg border border-[#E9C9BE] bg-white text-[#A8330F] hover:bg-[#FDF6F4] disabled:opacity-50'

// ── flag gate ────────────────────────────────────────────────────────────────
const flagOn = ref(false)
async function loadFlag() {
  try {
    const resp = await useMyFetch('/organization/hybrid-flags', { method: 'GET' })
    const rows = ((resp as any)?.data?.value as any[]) || []
    const row = rows.find((r) => r.key === 'CONNECTOR_ACTIONS' || r.env_name === 'HYBRID_CONNECTOR_ACTIONS')
    flagOn.value = !!row?.effective
  } catch { flagOn.value = false }
}

// ── Test ─────────────────────────────────────────────────────────────────────
const testing = ref(false)
const testResult = ref<{ ok: boolean; reason?: string } | null>(null)
async function doTest() {
  if (testing.value || !props.dataSourceId) return
  testing.value = true
  testResult.value = null
  try {
    const { data, error } = await useMyFetch(`/data_sources/${props.dataSourceId}/test_connection`, { method: 'GET' })
    if (error?.value) throw error.value
    const r = data.value as any
    testResult.value = { ok: !!r?.success, reason: r?.message || '' }
    toast?.add?.({
      title: r?.success ? 'Connection OK' : 'Connection failed',
      description: r?.message || '',
      color: r?.success ? 'green' : 'red',
      icon: r?.success ? 'i-heroicons-check-circle' : 'i-heroicons-x-circle',
    })
  } catch (e: any) {
    testResult.value = { ok: false, reason: e?.data?.detail || e?.message || 'Connection failed' }
    toast?.add?.({ title: 'Connection failed', description: e?.data?.detail || e?.message || '', color: 'red' })
  } finally {
    testing.value = false
  }
}

// ── Sync now ─────────────────────────────────────────────────────────────────
const syncing = ref(false)
async function doSync() {
  if (syncing.value || !props.dataSourceId) return
  syncing.value = true
  toast?.add?.({ title: 'Sync started', description: 'Re-discovering data and re-training…', icon: 'i-heroicons-arrow-path' })
  try {
    const { error } = await useMyFetch(`/connectors/${props.dataSourceId}/sync?learn=true`, { method: 'POST' })
    if (error?.value) throw error.value
    const deadline = Date.now() + 5 * 60 * 1000
    while (Date.now() < deadline) {
      await new Promise((r) => setTimeout(r, 2000))
      const { data } = await useMyFetch(`/data_sources/${props.dataSourceId}/sync-status`, { method: 'GET' })
      const run: any = (data as any)?.value || {}
      if (run.phase === 'done') {
        const n = run.tables_done ?? run.tables_total
        toast?.add?.({ title: 'Sync complete', description: n != null ? `${n} tables synced — agent re-trained` : 'Agent re-trained', icon: 'i-heroicons-check-circle' })
        return
      }
      if (run.phase === 'error') {
        toast?.add?.({ title: 'Sync failed', description: run.error || 'See the Activity tab for details', color: 'red' })
        return
      }
    }
    toast?.add?.({ title: 'Sync still running', description: 'Check the Activity tab for progress', icon: 'i-heroicons-clock' })
  } catch (e: any) {
    toast?.add?.({ title: 'Sync failed', description: e?.data?.detail || e?.message || '', color: 'red' })
  } finally {
    syncing.value = false
  }
}

// ── Reconnect (resolve the connector template → open the adaptive modal) ───────
const showReconnect = ref(false)
const reconnectTemplate = ref<any>(null)
async function openReconnect() {
  if (!props.connectorKey) return
  try {
    const { data } = await useMyFetch('/connectors/available', { method: 'GET' })
    const tpls = ((data as any)?.value as any[]) || []
    const tpl = tpls.find((t) => t?.type === props.connectorKey || t?.key === props.connectorKey)
    if (!tpl) {
      toast?.add?.({ title: 'Cannot reconnect', description: 'No connector template configured', color: 'red' })
      return
    }
    reconnectTemplate.value = tpl
    showReconnect.value = true
  } catch (e: any) {
    toast?.add?.({ title: 'Cannot reconnect', description: e?.data?.detail || e?.message || '', color: 'red' })
  }
}
function onReconnected() {
  showReconnect.value = false
  toast?.add?.({ title: 'Reconnected', icon: 'i-heroicons-check-circle' })
  emit('disconnected') // parents refetch either way
}

// ── Disconnect (two-step) ─────────────────────────────────────────────────────
const disconnectStage = ref(0)   // 0 = closed, 1 = confirm, 2 = final
const disconnecting = ref(false)
function openDisconnect() { disconnectStage.value = 1 }
function closeDisconnect() { if (!disconnecting.value) disconnectStage.value = 0 }
async function confirmDisconnect() {
  if (disconnecting.value || !props.dataSourceId) return
  if (disconnectStage.value === 1) { disconnectStage.value = 2; return }
  disconnecting.value = true
  try {
    // Resolve owned connections first so we can clean up the private clone's connections.
    let conns: any[] = []
    try {
      const { data } = await useMyFetch(`/data_sources/${props.dataSourceId}`, { method: 'GET' })
      conns = [...(((data as any)?.value?.connections) || [])]
    } catch { /* fall through — deleting the data source cascades its children */ }
    const { error } = await useMyFetch(`/data_sources/${props.dataSourceId}`, { method: 'DELETE' })
    if (error?.value) throw error.value
    for (const conn of conns) {
      try { await useMyFetch(`/connections/${conn.id}`, { method: 'DELETE' }) } catch { /* ignore */ }
    }
    toast?.add?.({ title: 'Disconnected', icon: 'i-heroicons-check-circle' })
    disconnectStage.value = 0
    emit('disconnected')
  } catch (e: any) {
    toast?.add?.({ title: 'Disconnect failed', description: e?.data?.detail || e?.message || '', color: 'red' })
    disconnecting.value = false
  } finally {
    disconnecting.value = false
  }
}

onMounted(loadFlag)
</script>
