<template>
  <div />
</template>

<script setup lang="ts">
// Department profiles live under /plugins/department/[slug] now — forward old links.
definePageMeta({ auth: true, layout: 'default' })
const route = useRoute()
navigateTo(`/plugins/department/${String(route.params.slug || '')}`, { replace: true })
</script>
