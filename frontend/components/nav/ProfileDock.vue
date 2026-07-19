<template>
  <div class="border-t border-[#E7EAEE] p-2 relative">
    <!-- Popup (opens ABOVE the docked row) -->
    <div
      v-if="open"
      class="absolute bottom-full left-2 right-2 mb-2 bg-white border border-[#E7EAEE] rounded-lg shadow py-1 z-50"
    >
      <!-- Notifications / What's new — its own popover opens from this row.
           @click.stop keeps the ProfileDock popup open (don't route through go()). -->
      <div @click.stop>
        <WhatsNew trigger-as="row" />
      </div>

      <!-- Changelog / What's new full page (above the admin Settings item, all users) -->
      <button
        type="button"
        @click="go('/changelog')"
        class="w-full flex items-center gap-2.5 px-2.5 py-1.5 text-[13px] text-[#1c1e22] hover:bg-[#E3E6EB] rounded-md transition-colors"
      >
        <UIcon name="heroicons-sparkles" class="w-4 h-4 shrink-0 text-[#868d98]" />
        <span class="flex-1 min-w-0 truncate text-start">Changelog</span>
        <span v-if="appVersion" class="shrink-0 text-[11px] text-[#9aa0aa]">v{{ appVersion }}</span>
      </button>

      <!-- My Settings — personal settings, visible to EVERY member. Lands on
           Profile; the rail then shows Profile + My Groups. -->
      <div class="border-t border-[#EEF0F3] my-1"></div>
      <button
        type="button"
        @click="go('/profile')"
        class="w-full flex items-center gap-2.5 px-2.5 py-1.5 text-[13px] text-[#1c1e22] hover:bg-[#E3E6EB] rounded-md transition-colors"
      >
        <UIcon name="heroicons-user-circle" class="w-4 h-4 shrink-0 text-[#868d98]" />
        <span class="flex-1 min-w-0 truncate text-start">My Settings</span>
      </button>

      <!-- ADMIN — Admin Settings (Manage rail removed; it duplicated Admin Settings) -->
      <template v-if="isAdmin">
        <div class="border-t border-[#EEF0F3] my-1"></div>
        <div class="text-[10px] font-semibold tracking-wide text-[#9aa0aa] px-2 pt-2 pb-1">ADMIN</div>
        <button
          type="button"
          @click="go('/settings/general')"
          class="w-full flex items-center gap-2.5 px-2.5 py-1.5 text-[13px] text-[#1c1e22] hover:bg-[#E3E6EB] rounded-md transition-colors"
        >
          <UIcon name="heroicons-cog-6-tooth" class="w-4 h-4 shrink-0 text-[#868d98]" />
          <span class="flex-1 min-w-0 truncate text-start">Admin Settings</span>
          <span class="shrink-0 text-[11px] text-[#9aa0aa]">⌘,</span>
        </button>
      </template>

      <div class="border-t border-[#EEF0F3] my-1"></div>
      <button
        type="button"
        @click="logout"
        class="w-full flex items-center gap-2.5 px-2.5 py-1.5 text-[13px] text-[#A8330F] hover:bg-[#E3E6EB] rounded-md transition-colors"
      >
        <UIcon name="heroicons-arrow-right-on-rectangle" class="w-4 h-4 shrink-0" />
        <span class="flex-1 min-w-0 truncate text-start">Log out</span>
      </button>
    </div>

    <!-- Docked row -->
    <button
      type="button"
      @click.stop="open = !open"
      class="w-full flex items-center gap-2.5 px-1.5 py-1.5 rounded-md hover:bg-[#E3E6EB] transition-colors"
    >
      <span
        class="shrink-0 flex items-center justify-center w-[26px] h-[26px] rounded-full bg-[#C2541E] text-white text-[11px] font-semibold"
      >{{ initials }}</span>
      <span class="flex-1 min-w-0 truncate text-start text-[13px] text-[#1c1e22]">{{ name }}</span>
      <UIcon name="heroicons-chevron-up" class="w-4 h-4 shrink-0 text-[#868d98]" />
    </button>
  </div>
</template>

<script setup>
  import WhatsNew from '~/components/nav/WhatsNew.vue'

  const { signOut, data: currentUser } = useAuth()
  const router = useRouter()

  const open = ref(false)

  // Current app version (shown as a hint on the Changelog row). Fail-soft.
  const appVersion = ref('')
  onMounted(async () => {
    try {
      const resp = await useMyFetch('/changelog')
      const body = resp.data?.value || {}
      appVersion.value = body.current || body.current_version || body.version || ''
    } catch {}
  })

  // Gate the ADMIN section (Build / Manage / Settings) to super-admins only.
  const isAdmin = computed(() => !!(currentUser.value)?.is_superuser)

  const name = computed(() => {
    const u = currentUser.value
    return u?.name || u?.email || 'Account'
  })
  const initials = computed(() => {
    const u = currentUser.value
    const base = (u?.name || u?.email || 'Account').trim()
    return base.slice(0, 2).toUpperCase()
  })

  const go = (path) => {
    open.value = false
    router.push(path)
  }

  const logout = async () => {
    open.value = false
    await signOut({ callbackUrl: '/' })
  }

  // Close popup on outside click.
  const onDocClick = () => { open.value = false }
  onMounted(() => document.addEventListener('click', onDocClick))
  onUnmounted(() => document.removeEventListener('click', onDocClick))
</script>
