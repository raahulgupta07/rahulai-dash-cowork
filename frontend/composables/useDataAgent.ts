import { computed } from 'vue'

/**
 * Data Agent — Codex-style installable that unlocks the connector whitelist.
 *
 * Governance model:
 *  - Connectors are DISABLED by default. A super-admin enables the ones members
 *    may use (persisted in org settings `connectors_enabled`). When that key is
 *    unset (null / missing), we fall back to DEFAULT_WHITELIST = Microsoft
 *    connectors + Excel only. Everything else is hidden until enabled.
 *  - A member must INSTALL the Data Agent once before any connector shows. That
 *    install state is per-device (localStorage) — the gate is UX; the real
 *    enforcement is the org whitelist above.
 */

// Microsoft connectors + Excel/spreadsheet. These ship enabled out of the box.
export const DEFAULT_WHITELIST = [
  'powerbi_user', 'ms_fabric_user', 'sharepoint', 'onedrive', 'excel', 'spreadsheet',
]

const INSTALL_KEY = 'cityagent:data_agent_installed'

export function useDataAgent() {
  // Shared reactive install flag across the /plugins pages.
  const installed = useState<boolean>('dataAgentInstalled', () => {
    if (process.client) {
      try { return localStorage.getItem(INSTALL_KEY) === '1' } catch { /* ignore */ }
    }
    return false
  })

  function installDataAgent() {
    installed.value = true
    if (process.client) {
      try { localStorage.setItem(INSTALL_KEY, '1') } catch { /* ignore */ }
    }
  }
  function uninstallDataAgent() {
    installed.value = false
    if (process.client) {
      try { localStorage.removeItem(INSTALL_KEY) } catch { /* ignore */ }
    }
  }

  return { installed: computed(() => installed.value), installDataAgent, uninstallDataAgent }
}

/** Resolve the effective enabled connector set from an org-settings config blob. */
export function resolveEnabledTypes(cfg: any): Set<string> {
  const raw = cfg?.connectors_enabled
  if (Array.isArray(raw)) return new Set(raw)
  return new Set(DEFAULT_WHITELIST)
}
