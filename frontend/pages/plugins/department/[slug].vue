<template>
  <DepartmentProfile :slug="slug" context="plugins" />
</template>

<script setup lang="ts">
import { computed } from 'vue'
// Explicit import — dir "departments" ≠ filename prefix "DepartmentProfile",
// so Nuxt's auto-import would register it as <DepartmentsDepartmentProfile>.
import DepartmentProfile from '~/components/departments/DepartmentProfile.vue'

definePageMeta({ auth: true, layout: 'default' })

const route = useRoute()
const slug = computed(() => String(route.params.slug || ''))
</script>
