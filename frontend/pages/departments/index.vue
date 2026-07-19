<template>
  <div />
</template>

<script setup lang="ts">
// Departments live INSIDE the Plugins hub (4th tab, after Agents). This
// standalone page only forwards old links/bookmarks there.
definePageMeta({ auth: true, layout: 'default' })
navigateTo('/plugins?tab=departments', { replace: true })
</script>
