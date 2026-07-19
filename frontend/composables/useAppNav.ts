// Shared app-navigation model.
//
// Single source of truth for the grouped nav (Agent Studios / Workspace / Build /
// Manage / Settings). Consumed by BOTH the top bar (TopNav) and the contextual
// left rail (AppRail) so they never drift. The top bar shows the GROUPS; clicking
// a group routes to that group's first page, and AppRail then shows that group's
// items as a left rail (one group at a time — no dropdowns).
import LibraryIcon from '~/components/icons/LibraryIcon.vue'
import ActivityIcon from '~/components/icons/ActivityIcon.vue'
import McpIcon from '~/components/icons/McpIcon.vue'
import { useCan } from '~/composables/usePermissions'

export interface NavItem {
  key: string
  label: string
  href?: string
  activePath?: string
  icon?: string
  component?: any
  adminOnly?: boolean
  permission?: string
  action?: () => void
  children?: NavItem[]
  // Optional sub-section eyebrow label shown in the rail above this item when
  // the section changes (e.g. WORKSPACE / OUTPUTS / AUTOMATE). When a group has
  // no sections the rail renders the group title once (legacy behavior).
  section?: string
}
export interface NavGroup {
  title: string
  items: NavItem[]
  // When set, the group header is a direct route link (no rail) — used for
  // standalone top-level tabs like Agent Studios.
  direct?: string
  // When set (alongside sectioned items), the rail renders a studio-style
  // header card (icon + title + badge + subtitle) on a rounded #FBFBFC panel.
  railHeader?: { subtitle?: string; badge?: string; icon?: string }
  // When true, the WHOLE group is hidden unless the user is a super-admin
  // (full_admin_access). Used to lock Manage + Settings to super-admins only,
  // regardless of any individual item being otherwise open to members.
  superAdminOnly?: boolean
}

// ---- Module-level shared state (singletons across all consumers) ----
// MCP modal lives in TopNav's template; AppRail/TopNav both flip this ref.
const showMcpModal = ref(false)
// Per-item rail count badges, keyed by NavItem.key. A page (e.g. Workspace
// Overview) populates this after fetching; the rail reads it fail-soft (missing
// key = no badge). Module-level so it survives across the page/rail boundary.
const railCounts = ref<Record<string, number>>({})
// "Pack Analytics" settings tab visibility — fetched once, fail-soft.
const domainPacksEnabled = ref(false)
let domainPacksLoaded = false
// "Prompts" (Build group) nav visibility — HYBRID_PROMPTS_LIBRARY, fail-soft.
// Piggybacks the same hybrid-flags fetch as domainPacks (one HTTP call).
const promptsLibraryEnabled = ref(false)
// "Edit profile" avatar-upload affordance — HYBRID_USER_AVATAR, fail-soft.
// Piggybacks the same hybrid-flags fetch as domainPacks (one HTTP call).
const userAvatarEnabled = ref(false)
// Notification-inbox bell visibility — HYBRID_NOTIFICATIONS_INBOX, fail-soft.
// Piggybacks the same hybrid-flags fetch as domainPacks (one HTTP call).
const notificationsInboxEnabled = ref(false)
// "Service Accounts" settings tab visibility — HYBRID_SERVICE_ACCOUNTS, fail-soft.
// Piggybacks the same hybrid-flags fetch as domainPacks (one HTTP call).
const serviceAccountsEnabled = ref(false)
// "Global Evals" node visibility — HYBRID_GLOBAL_EVALS_NODE (#478), fail-soft.
// Piggybacks the same hybrid-flags fetch as domainPacks (one HTTP call).
const globalEvalsNodeEnabled = ref(false)
// "Skills" (Build group) nav visibility — HYBRID_SKILL_INSTALL_UI, fail-soft.
// Piggybacks the same hybrid-flags fetch as domainPacks (one HTTP call).
const skillInstallUiEnabled = ref(false)
// "Dispatch" (Manage group) nav visibility — HYBRID_DISPATCH_PAGE, fail-soft.
// Piggybacks the same hybrid-flags fetch as domainPacks (one HTTP call).
const dispatchPageEnabled = ref(false)

export function useAppNav() {
  const route = useRoute()
  const { isMcpEnabled } = useOrgSettings()
  const isAdmin = computed<boolean>(() => useCan('full_admin_access'))

  const loadDomainPacksFlag = async () => {
    if (domainPacksLoaded) return
    domainPacksLoaded = true
    try {
      const { data } = await useMyFetch<any[]>('/api/organization/hybrid-flags')
      const rows = (data.value as any[]) || []
      const row = rows.find(r => r?.env_name === 'HYBRID_DOMAIN_PACKS')
      domainPacksEnabled.value = !!row?.effective
      const promptsRow = rows.find(r => r?.env_name === 'HYBRID_PROMPTS_LIBRARY')
      promptsLibraryEnabled.value = !!promptsRow?.effective
      const avatarRow = rows.find(r => r?.env_name === 'HYBRID_USER_AVATAR')
      userAvatarEnabled.value = !!avatarRow?.effective
      const inboxRow = rows.find(r => r?.env_name === 'HYBRID_NOTIFICATIONS_INBOX')
      notificationsInboxEnabled.value = !!inboxRow?.effective
      const svcAcctRow = rows.find(r => r?.env_name === 'HYBRID_SERVICE_ACCOUNTS')
      serviceAccountsEnabled.value = !!svcAcctRow?.effective
      const globalEvalsRow = rows.find(r => r?.env_name === 'HYBRID_GLOBAL_EVALS_NODE')
      globalEvalsNodeEnabled.value = !!globalEvalsRow?.effective
      const skillInstallRow = rows.find(r => r?.env_name === 'HYBRID_SKILL_INSTALL_UI')
      skillInstallUiEnabled.value = !!skillInstallRow?.effective
      const dispatchRow = rows.find(r => r?.env_name === 'HYBRID_DISPATCH_PAGE')
      dispatchPageEnabled.value = !!dispatchRow?.effective
    } catch {
      domainPacksEnabled.value = false
      promptsLibraryEnabled.value = false
      userAvatarEnabled.value = false
      notificationsInboxEnabled.value = false
      serviceAccountsEnabled.value = false
      globalEvalsNodeEnabled.value = false
      skillInstallUiEnabled.value = false
      dispatchPageEnabled.value = false
    }
  }

  // Settings sub-tabs (mirror of layouts/settings.vue), each gated by a permission.
  const settingsTabs: { name: string; label: string; permission: string; icon: string }[] = [
    { name: 'general', label: 'settings.general', permission: 'manage_settings', icon: 'heroicons-cog-6-tooth' },
    { name: 'members', label: 'settings.membersTab', permission: 'view_members', icon: 'heroicons-users' },
    { name: 'models', label: 'settings.llm', permission: 'manage_llm', icon: 'heroicons-cpu-chip' },
    { name: 'ai_settings', label: 'settings.aiSettings', permission: 'manage_settings', icon: 'heroicons-sparkles' },
    { name: 'integrations', label: 'settings.integrations.title', permission: 'manage_settings', icon: 'heroicons-squares-2x2' },
    { name: 'connectors-catalog', label: 'Connector Catalog', permission: 'manage_connections', icon: 'heroicons-squares-plus' },
    { name: 'folder-sync', label: 'Folder Sync', permission: 'manage_settings', icon: 'heroicons-folder-arrow-down' },
    { name: 'kb-sources', label: 'Knowledge Sources', permission: 'manage_settings', icon: 'heroicons-book-open' },
    { name: 'smtp', label: 'settings.smtpTab', permission: 'manage_settings', icon: 'heroicons-envelope' },
    { name: 'audit', label: 'settings.auditLogs', permission: 'view_audit_logs', icon: 'heroicons-clipboard-document-list' },
    { name: 'identity-provider', label: 'settings.identityProviderTab', permission: 'manage_identity_providers', icon: 'heroicons-finger-print' },
    { name: 'features', label: 'Feature Flags', permission: 'manage_settings', icon: 'heroicons-flag' },
  ]

  // Section eyebrow per settings tab → groups the rail like Workspace.
  const settingsSection: Record<string, string> = {
    general: 'WORKSPACE',
    members: 'WORKSPACE', models: 'WORKSPACE', ai_settings: 'WORKSPACE',
    integrations: 'INTEGRATIONS', 'connectors-catalog': 'INTEGRATIONS', 'folder-sync': 'INTEGRATIONS', 'kb-sources': 'INTEGRATIONS', smtp: 'INTEGRATIONS',
    audit: 'SECURITY', 'identity-provider': 'SECURITY', 'service-accounts': 'SECURITY',
    features: 'ADVANCED', 'pack-analytics': 'ADVANCED',
  }

  const settingsChildren = computed<NavItem[]>(() => {
    const tabs = settingsTabs.filter(tab => useCan(tab.permission))
    const children: NavItem[] = tabs.map(tab => ({ key: `settings-${tab.name}`, label: tab.label, href: `/settings/${tab.name}`, activePath: `/settings/${tab.name}`, icon: tab.icon, section: settingsSection[tab.name] || 'WORKSPACE' }))
    if (domainPacksEnabled.value && useCan('manage_settings')) {
      children.push({ key: 'settings-pack-analytics', label: 'Pack Analytics', href: '/settings/pack-analytics', activePath: '/settings/pack-analytics', icon: 'heroicons-chart-bar-square', section: 'ADVANCED' })
    }
    // Service Accounts — admin-only nav entry, gated by HYBRID_SERVICE_ACCOUNTS.
    if (serviceAccountsEnabled.value && useCan('manage_members')) {
      children.push({ key: 'settings-service-accounts', label: 'settings.serviceAccountsTab', href: '/settings/service-accounts', activePath: '/settings/service-accounts', icon: 'heroicons-key', section: 'SECURITY' })
    }

    // Manage's org-ops surfaces are also surfaced INSIDE Settings as deep-link
    // shortcuts (same pages/modal, same permissions/flags) — one config home.
    // The `?ctx=settings` query keeps the SETTINGS rail active on those pages
    // (see activeGroup) so clicking them does NOT bounce you into the Manage rail.
    // DATA
    children.push({ key: 'settings-connectors-table', label: 'Connections', href: '/connectors?ctx=settings', activePath: '/connectors', icon: 'heroicons-circle-stack', section: 'DATA' })
    // OBSERVE
    children.push({ key: 'settings-monitoring', label: 'nav.monitoring', href: '/monitoring?ctx=settings', activePath: '/monitoring', component: ActivityIcon, adminOnly: true, section: 'OBSERVE' })
    children.push({ key: 'settings-evals', label: 'nav.evals', href: '/evals?ctx=settings', activePath: '/evals', icon: 'heroicons-check-circle', permission: 'manage_evals', section: 'OBSERVE' })
    if (globalEvalsNodeEnabled.value) {
      children.push({ key: 'settings-global-evals', label: 'nav.globalEvals', href: '/evals?ctx=settings', activePath: '/evals', icon: 'heroicons-globe-alt', permission: 'manage_evals', section: 'OBSERVE' })
    }
    children.push({ key: 'settings-eval-health', label: 'Eval Health', href: '/eval-health?ctx=settings', activePath: '/eval-health', icon: 'heroicons-heart', permission: 'manage_evals', section: 'OBSERVE' })
    // AUTOMATE — Workflows (manual) + MCP Server. Automations (webhook) moved to
    // My Settings. Dispatch is redundant with the left-rail Scheduled tab (same
    // ScheduledPrompt backend) → merged there.
    children.push({ key: 'settings-workflows', label: 'Workflows', href: '/workflows?ctx=settings', activePath: '/workflows', icon: 'heroicons-arrow-path', permission: 'manage_settings', section: 'AUTOMATE' })
    children.push({ key: 'settings-mcp', label: 'nav.mcpServer', component: McpIcon, permission: 'manage_settings', section: 'AUTOMATE', action: () => { if (isMcpEnabled.value) showMcpModal.value = true } })

    return children
  })

  // Full group model.
  const allGroups = computed<NavGroup[]>(() => [
    {
      // Top-nav tab: acts like "New report" — opens a fresh City Co Work session.
      // (Agent Studio still lives in the left rail.)
      title: 'City Co Work',
      direct: '/reports/new',
      items: [
        { key: 'city-cowork', href: '/reports/new', activePath: '/reports/new', icon: 'heroicons-user-group', label: 'City Co Work' },
      ],
    },
    {
      // Personal settings — visible to EVERY member (NOT superAdminOnly). Holds
      // only per-user surfaces (each backend query is scoped to the current user).
      // The admin/org-wide config all lives in the separate 'Admin Settings' group.
      title: 'My Settings',
      railHeader: { subtitle: 'Your profile and personal groups', badge: 'YOU', icon: 'heroicons-user-circle' },
      items: [
        { key: 'profile', href: '/profile', activePath: '/profile', icon: 'heroicons-user-circle', label: 'Profile', section: 'ACCOUNT' },
        { key: 'my-groups', href: '/settings/my-groups', activePath: '/settings/my-groups', icon: 'heroicons-user-group', label: 'My Groups', section: 'ACCOUNT' },
        // Your data — user-owned connections + automations, moved out of the
        // admin-only Manage rail so members self-serve (owner-scoped views).
        { key: 'acct-connections', href: '/connectors?ctx=account', activePath: '/connectors', icon: 'heroicons-circle-stack', label: 'My Connections', section: 'YOUR DATA' },
        { key: 'acct-automations', href: '/automations?ctx=account', activePath: '/automations', icon: 'heroicons-bolt', label: 'My Automations', section: 'YOUR DATA' },
        // Library — the Build group's know-how surfaces, merged into the Home/Profile
        // rail so it all lives in one place (matches the Home mockup).
        { key: 'acct-templates', href: '/templates?ctx=account', activePath: '/templates', icon: 'heroicons-square-3-stack-3d', label: 'Agent Templates', section: 'LIBRARY' },
        { key: 'acct-knowledge', href: '/knowledge?ctx=account', activePath: '/knowledge', icon: 'heroicons-academic-cap', label: 'nav.knowledge', section: 'LIBRARY' },
        { key: 'acct-instructions', href: '/instructions?ctx=account', activePath: '/instructions', icon: 'heroicons-cube', label: 'nav.instructions', section: 'LIBRARY' },
        { key: 'acct-queries', href: '/queries?ctx=account', activePath: '/queries', component: LibraryIcon, label: 'nav.queries', section: 'LIBRARY' },
        { key: 'acct-memory', href: '/memory?ctx=account', activePath: '/memory', icon: 'heroicons-cpu-chip', label: 'Memory', section: 'LIBRARY' },
        { key: 'acct-shared-memory', href: '/memory/shared?ctx=account', activePath: '/memory/shared', icon: 'heroicons-sparkles', label: 'Shared Memory', section: 'LIBRARY' },
        // Prompts Library — flag-gated (HYBRID_PROMPTS_LIBRARY, default OFF).
        ...(promptsLibraryEnabled.value
          ? [{ key: 'acct-prompts', href: '/prompts?ctx=account', activePath: '/prompts', icon: 'heroicons-command-line', label: 'nav.prompts', section: 'LIBRARY' }]
          : []),
        // Skills — flag-gated (HYBRID_SKILL_INSTALL_UI).
        ...(skillInstallUiEnabled.value
          ? [{ key: 'acct-skills', href: '/skills?ctx=account', activePath: '/skills', icon: 'heroicons-puzzle-piece', label: 'Skills', section: 'LIBRARY' }]
          : []),
      ],
    },
    {
      // Admin / super-admin settings — org-wide config that affects EVERY member.
      // The old 'Manage' rail was removed — it duplicated Admin Settings (Connections
      // / Monitoring / Evals / Eval Health / MCP already live here as deep-links).
      // superAdminOnly hides the whole group from non-admins; every child also has
      // its own permission gate (settingsChildren filters by useCan). All the
      // super-admin options live here; personal ones live in 'My Settings' above.
      title: 'Admin Settings',
      superAdminOnly: true,
      railHeader: { subtitle: 'Workspace configuration · super admin', badge: 'ADMIN', icon: 'heroicons-cog-6-tooth' },
      items: settingsChildren.value,
    },
  ])

  const itemVisible = (item: NavItem) => {
    if (item.key === 'mcp' && !isMcpEnabled.value) return false
    if (item.children && item.children.length === 0) return false
    if (item.permission && !useCan(item.permission)) return false
    if (item.adminOnly && !isAdmin.value) return false
    return true
  }

  const visibleGroups = computed<NavGroup[]>(() =>
    allGroups.value
      // Super-admin-only groups (Manage, Settings) vanish entirely for non-admins,
      // even if a child item is otherwise open to members (e.g. Connectors).
      .filter(g => !g.superAdminOnly || isAdmin.value)
      .map(g => ({ title: g.title, direct: g.direct, railHeader: g.railHeader, items: g.items.filter(itemVisible) }))
      .filter(g => g.items.length > 0)
  )

  const isRouteActive = (path: string) => {
    if (path === '/') return route.path === '/'
    return route.path === path || route.path.startsWith(path + '/')
  }

  const isGroupActive = (group: NavGroup) =>
    group.items.some(it =>
      (it.href && isRouteActive(it.activePath || it.href)) ||
      (it.children?.some(c => c.href && isRouteActive(c.href)) ?? false)
    )

  // First navigable href in a group (where a group click should land).
  const firstHref = (group: NavGroup): string | null => {
    const it = group.items.find(i => !!i.href)
    return it?.href || group.direct || null
  }

  // The non-direct group matching the current route → drives the contextual rail.
  // When a Settings shortcut opened a Manage page (`?ctx=settings`), keep the
  // SETTINGS rail so the user stays "inside Settings" instead of bouncing to
  // the Manage rail (both groups claim routes like /monitoring).
  const activeGroup = computed<NavGroup | null>(() => {
    const groups = visibleGroups.value.filter(g => !g.direct)
    if (route.query.ctx === 'settings') {
      const s = groups.find(g => g.title === 'Admin Settings' && isGroupActive(g))
      if (s) return s
    }
    // `?ctx=account` keeps the merged Home/Profile rail (Account + Library) active
    // on the Library pages instead of bouncing to the Build rail.
    if (route.query.ctx === 'account') {
      const a = groups.find(g => g.title === 'My Settings' && isGroupActive(g))
      if (a) return a
    }
    return groups.find(g => isGroupActive(g)) || null
  })

  return {
    visibleGroups,
    activeGroup,
    isRouteActive,
    isGroupActive,
    firstHref,
    itemVisible,
    showMcpModal,
    railCounts,
    loadDomainPacksFlag,
    userAvatarEnabled,
    notificationsInboxEnabled,
    serviceAccountsEnabled,
  }
}
