// Shared agent-readiness scoring — the SAME math the Data-Agent Overview page uses
// (pages/agents/[id]/index.vue `readiness`/`readinessDescribed`), extracted so the
// plugins hub cards + the plugin detail page can show one consistent number.
//
// Score = 70% fraction of curated tables that carry a purpose/description
//        + 15% joins present + 15% conversation starters present.
// All inputs already served by existing endpoints; every fetch is fail-soft → null.

export interface AgentReadiness {
  score: number                                   // 0..100
  described: number                               // tables with a purpose/description
  total: number                                   // curated tables considered for scoring
  tables: number                                  // active tables (grounding)
  columns: number                                 // total columns (grounding)
  lastSyncAt?: string                             // ISO string, best-effort
  stages?: Record<string, { status: string; count?: number }>  // sync-status stage_details
}

export function useAgentReadiness() {
  /**
   * Resolve readiness for ONE connected data source. Returns null on any error,
   * on a source with no overview, or a source with zero curated tables (nothing
   * meaningful to score) — callers render nothing rather than a "0/0" parade.
   */
  async function fetchAgentReadiness(dataSourceId: string): Promise<AgentReadiness | null> {
    if (!dataSourceId) return null
    try {
      const [ovRes, dsRes, syncRes] = await Promise.all([
        useMyFetch<any>(`/data_sources/${dataSourceId}/overview`, { method: 'GET' }).catch(() => null),
        useMyFetch<any>(`/data_sources/${dataSourceId}`, { method: 'GET' }).catch(() => null),
        useMyFetch<any>(`/data_sources/${dataSourceId}/sync-status`, { method: 'GET' }).catch(() => null),
      ])

      const ov = (ovRes as any)?.data?.value
      if (!ov || !ov.stats) return null
      const tableRows: any[] = Array.isArray(ov.tables) ? ov.tables : []
      if (!tableRows.length) return null

      const total = tableRows.length
      const described = tableRows.filter((t) => String(t?.purpose || '').trim().length > 0).length
      const joins = Array.isArray(ov.joins) ? ov.joins : []

      // starters live on the data-source object, not the overview.
      const ds = (dsRes as any)?.data?.value
      const starters = Array.isArray(ds?.conversation_starters) ? ds.conversation_starters : []

      const describedFrac = total > 0 ? described / total : 0
      const hasJoins = joins.length > 0 ? 1 : 0
      const hasStarters = starters.length > 0 ? 1 : 0
      const score = Math.round((describedFrac * 0.7 + hasJoins * 0.15 + hasStarters * 0.15) * 100)

      // sync-status → stages + a best-effort last-sync timestamp (updated_at on a
      // finished run, else the source's own last_synced_at).
      const sync = (syncRes as any)?.data?.value || {}
      const stagesRaw = sync?.stage_details
      const stages = (stagesRaw && typeof stagesRaw === 'object') ? stagesRaw : undefined
      const lastSyncAt =
        ds?.last_synced_at ||
        (String(sync?.phase || '').toLowerCase() === 'done' ? sync?.updated_at : undefined) ||
        undefined

      return {
        score,
        described,
        total,
        tables: Number(ov.stats.active_tables ?? total) || total,
        columns: Number(ov.stats.total_columns ?? 0) || 0,
        lastSyncAt: lastSyncAt || undefined,
        stages,
      }
    } catch {
      return null
    }
  }

  return { fetchAgentReadiness }
}
