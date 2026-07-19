<template>
  <!-- Member-facing connect card. No credential fields — the admin already
       configured the org template (tenant/client/secret). The member only
       signs in as themselves. Mirrors the ChatGPT "Approved by your admin"
       connector flow. -->
  <div class="max-w-md mx-auto">
    <div class="flex items-center justify-center gap-3.5 pt-1 pb-1">
      <span class="w-12 h-12 rounded-xl grid place-items-center bg-[#17181B] text-white text-lg shadow">◈</span>
      <span class="text-[#C6CBD3] tracking-widest">•••</span>
      <span class="w-12 h-12 rounded-xl grid place-items-center bg-white border border-[#EEF0F3] shadow">
        <DataSourceIcon :type="integrationType" class="h-6" />
      </span>
    </div>

    <h2 class="text-center text-lg font-semibold text-[#1c1e22] mt-2"
        style="font-family: 'Spectral', ui-serif, Georgia, serif">
      Connect {{ integrationTitle || 'this connector' }}
    </h2>
    <p class="text-center text-[11px] text-[#9aa0aa] mb-3">Configured by your organization</p>

    <!-- Approved / not-ready banner -->
    <div v-if="template"
         class="flex items-center justify-center gap-1.5 text-[#3F7D53] text-[13px] font-semibold mb-4">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" class="w-4 h-4">
        <circle cx="12" cy="12" r="9" /><path d="M8 12l3 3 5-6" />
      </svg>
      Approved by your admin
    </div>
    <div v-else
         class="flex items-start gap-2 rounded-lg border border-[#E8C9B5] bg-[#FBF3E9] px-3 py-2.5 text-[12px] text-[#8a5a2a] mb-4">
      <UIcon name="heroicons-information-circle" class="w-4 h-4 mt-0.5 shrink-0" />
      <span>Not set up for your org yet. Ask an admin to configure {{ integrationTitle || 'this connector' }} — then you can connect in one click.</span>
    </div>

    <!-- Trust panel -->
    <div class="rounded-xl border border-[#E7EAEE] overflow-hidden">
      <div class="px-4 py-3 border-b border-[#EEF0F3]">
        <h4 class="text-[12.5px] font-semibold text-[#1c1e22] mb-0.5">Permissions always respected</h4>
        <p class="text-[11.5px] text-[#6b6b6b] leading-relaxed">CityAgent is limited to permissions you set. Disable access anytime to revoke.</p>
      </div>
      <div class="px-4 py-3 border-b border-[#EEF0F3]">
        <h4 class="text-[12.5px] font-semibold text-[#1c1e22] mb-0.5">You sign in as yourself</h4>
        <p class="text-[11.5px] text-[#6b6b6b] leading-relaxed">You authenticate individually — only your own {{ integrationTitle || '' }} data is visible. No shared service account.</p>
      </div>
      <div class="px-4 py-3">
        <h4 class="text-[12.5px] font-semibold text-[#1c1e22] mb-0.5">Connectors may introduce risk</h4>
        <p class="text-[11.5px] text-[#6b6b6b] leading-relaxed">Designed to respect your privacy, but review what you connect.</p>
      </div>
    </div>

    <button
      type="button"
      :disabled="!template"
      class="w-full mt-4 inline-flex items-center justify-center gap-2 rounded-xl bg-[#17181B] text-white text-[13.5px] font-semibold py-3.5 hover:bg-black disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
      @click="template && emit('connect', template)"
    >
      Continue to {{ integrationTitle || 'connector' }}
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" class="w-4 h-4"><path d="M7 17L17 7M17 7H9M17 7v8"/></svg>
    </button>

    <div class="flex justify-center mt-2">
      <button type="button" class="text-[12px] text-[#9aa0aa] hover:text-[#1c1e22]" @click="emit('cancel')">Cancel</button>
    </div>
  </div>
</template>

<script setup lang="ts">
import DataSourceIcon from '~/components/DataSourceIcon.vue'

defineProps<{
  integrationType: string
  integrationTitle?: string
  // The matching admin template from GET /connectors/available (null = not
  // configured for this org yet). Only the "Continue" path is enabled when set.
  template: any | null
}>()

const emit = defineEmits<{
  (e: 'connect', template: any): void
  (e: 'cancel'): void
}>()
</script>
