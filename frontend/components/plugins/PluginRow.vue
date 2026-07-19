<!-- Shared plugin/connector row — one source of truth for every surface that lists
     connectors (Plugins hub + plugin detail Apps list). The WHOLE row is clickable
     (emits `open` → the caller navigates to that connector's page), so a connected
     connector is never a dead "Connected" label. Not-connected shows a primary
     action button (Install / Upload / Connect via `ctaLabel`).
     ⚠️ Nuxt auto-imports this as <PluginsPluginRow>; callers EXPLICIT-import it as
     `import PluginRow from '~/components/plugins/PluginRow.vue'` to use <PluginRow>. -->
<template>
  <div
    class="group flex items-center gap-3 py-3.5 border-b border-[#EEF0F3] cursor-pointer hover:bg-[#F5F6F8] rounded-lg px-2 -mx-2"
    @click="$emit('open')"
  >
    <span v-if="da" class="w-9 h-9 rounded-[11px] grid place-items-center text-white shrink-0" :style="daGradient">
      <Icon name="heroicons:chart-bar" class="w-5 h-5" />
    </span>
    <span v-else class="w-9 h-9 rounded-[11px] bg-white border border-[#E7EAEE] grid place-items-center overflow-hidden shrink-0">
      <DataSourceIcon :type="iconType" class="w-5 h-5" />
    </span>

    <div class="min-w-0 flex-1">
      <div class="text-[14px] font-medium text-[#1c1e22] truncate">{{ title }}</div>
      <div class="text-[13px] text-[#6b7280] truncate">{{ subtitle || '' }}</div>
    </div>

    <!-- Connected → status chip + Open (row is also clickable). -->
    <div v-if="!da && cta === 'connected'" class="flex items-center gap-2 shrink-0">
      <span class="text-[11px] font-semibold text-[#2F7D52]">{{ connectedChip }}</span>
      <button :class="outlineBtn" @click.stop="$emit('open')">Open</button>
    </div>
    <!-- Not connected → ONE primary action (Install / Upload / Connect). -->
    <button
      v-else-if="!da && cta === 'connect'"
      class="shrink-0 rounded-lg bg-[#C2541E] text-white px-3.5 py-1 text-[13px] font-semibold hover:bg-[#A8330F]"
      @click.stop="$emit('action')"
    >{{ ctaLabel || 'Install' }}</button>
    <!-- Data Agent / already-open → Open. -->
    <button v-else :class="outlineBtn" @click.stop="$emit('open')">Open</button>
  </div>
</template>

<script setup lang="ts">
import DataSourceIcon from '~/components/DataSourceIcon.vue'

const props = defineProps<{
  title?: string
  subtitle?: string
  iconType?: string
  da?: boolean
  cta?: string          // 'connected' | 'connect' | 'open'
  ctaLabel?: string     // primary-button label when cta==='connect' (default 'Install')
  dataSourceId?: string
  connectorKey?: string
  readiness?: number
}>()
defineEmits(['open', 'action', 'disconnected'])

const outlineBtn = 'shrink-0 rounded-lg border border-[#E7EAEE] bg-white px-3.5 py-1 text-[13px] font-medium text-[#1c1e22] hover:bg-[#F5F6F8] hover:border-[#E8C9B5]'
const daGradient = 'background: linear-gradient(135deg,#7aa8ff,#a78bfa 55%,#f0a0c0);'
const connectedChip = computed(() =>
  typeof props.readiness === 'number' ? `● Connected · ${props.readiness}% ready` : '● Connected')
</script>
