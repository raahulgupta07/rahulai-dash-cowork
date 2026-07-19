<template>
  <div class="cdash mb-2" @click="toggleCollapsed">
    <!-- dashboard icon tile -->
    <div class="cdash-ic" :class="{ 'is-running': status === 'running' }">▦</div>

    <!-- action label -->
    <span v-if="status === 'running'" class="cdash-label tool-shimmer">
      {{ $t('tools.createDashboard.creating') }}
    </span>
    <span v-else-if="status === 'success'" class="cdash-label">{{ $t('tools.createDashboard.created') }}</span>
    <span v-else class="cdash-label">{{ $t('tools.createDashboard.create') }}</span>

    <!-- right-aligned status -->
    <span class="cdash-status">
      <template v-if="status === 'running'">
        <Spinner class="w-3 h-3 text-[#C2541E]" />
        <span class="cdash-status-text is-building">Building…</span>
      </template>
      <template v-else-if="status === 'success'">
        <Icon name="heroicons-check-circle" class="w-3.5 h-3.5 text-[#0e8a5f]" />
        <span class="cdash-status-text is-built">Built</span>
      </template>
      <template v-else-if="status === 'error'">
        <Icon name="heroicons-x-circle" class="w-3.5 h-3.5 text-red-500" />
        <span class="cdash-status-text is-error">Failed</span>
      </template>
    </span>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import Spinner from '~/components/Spinner.vue'
interface ToolExecution { status: string }

const props = defineProps<{
  toolExecution: ToolExecution
}>()

const status = computed(() => props.toolExecution.status)


const isCollapsed = ref(false)

function toggleCollapsed() {
  isCollapsed.value = !isCollapsed.value
}


</script>

<style scoped>
.cdash {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 9px 12px;
  background: #fff;
  border: 1px solid #E7EAEE;
  border-radius: 11px;
  cursor: pointer;
  transition: border-color 0.15s ease, box-shadow 0.15s ease;
}
.cdash:hover {
  border-color: #efe9df;
  box-shadow: 0 1px 3px rgba(33, 27, 20, 0.05);
}

.cdash-ic {
  flex: none;
  width: 26px;
  height: 26px;
  border-radius: 7px;
  background: #fdf0e7;
  color: #A8330F;
  display: grid;
  place-items: center;
  font-size: 14px;
  line-height: 1;
}
.cdash-ic.is-running {
  animation: cdash-pulse 1.4s ease-in-out infinite;
}

.cdash-label {
  font-size: 13px;
  font-weight: 500;
  color: #1c1e22;
}

.cdash-status {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 6px;
}
.cdash-status-text {
  font-size: 11px;
}
.cdash-status-text.is-building { color: #8a827a; }
.cdash-status-text.is-built { color: #0e8a5f; font-weight: 600; }
.cdash-status-text.is-error { color: #dc2626; }

@keyframes cdash-pulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(168, 51, 15, 0.18); }
  50% { box-shadow: 0 0 0 4px rgba(168, 51, 15, 0); }
}
</style>