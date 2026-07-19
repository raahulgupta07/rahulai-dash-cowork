// workTraceMap.ts — pure, dependency-free normalizer for the durable Work-task
// event log (GET /api/tasks/{id}/events). Folds the append-only event stream
// (tool.started/finished/progress, block.upsert, skills.used, cowork.approval_*,
// answer, error, + assorted context events) into ONE normalized trace model that
// components/work/WorkTrace.vue renders like the approved mockup.
//
// Everything here is fail-soft: any missing/oddly-shaped field degrades to a
// sensible default, never throws. Keep it plain TS (no imports) so it can be
// unit-sanity-checked in isolation.

export interface PlanTask {
  label: string
  state: 'done' | 'now' | 'todo'
}

export type NodeColor = 'terra' | 'violet' | 'green' | 'amber' | 'answer'

export interface SubAgent {
  key: string
  initials: string
  who: string
  desc: string
  skill?: string
  status: string
  running: boolean
}

export interface TableOutput {
  type: 'table'
  title?: string
  columns: string[]
  rows: any[][]
}
export interface ChartOutput {
  type: 'chart'
  title?: string
  bars: { label: string; value: number; display: string }[]
}
export interface FileOutput {
  type: 'file'
  name: string
  meta?: string
  fileId?: string
}
export interface DecisionOutput {
  type: 'decision'
  level: 'act' | 'watch' | 'hold'
  text: string
}
export interface BriefOutput {
  type: 'brief'
  text: string
}
export type WorkOutput = TableOutput | ChartOutput | FileOutput | DecisionOutput | BriefOutput

export interface WorkStep {
  id: string
  icon: string // heroicon name
  label: string
  skill?: string // violet skill chip
  tag?: string // mono tool tag
  node: NodeColor
  live: boolean
  status?: 'success' | 'error' | 'stopped' | string
  meta?: string // right-aligned mono meta ("5 rows · +2.0s")
  metaTone?: 'green' | 'live' | ''
  detail?: string // secondary mono detail line
  output?: WorkOutput
  subagents?: SubAgent[]
}

export interface TraceGate {
  confirmationId: string
  title: string
  question: string
  resolved: boolean
  approved?: boolean
}

export interface TraceModel {
  understood: { summary: string; planTasks: PlanTask[]; skills: string[] }
  steps: WorkStep[]
  answer: string | null
  error: string | null
  gate: TraceGate | null
  contextChips: string[]
}

// ── helpers ────────────────────────────────────────────────────────────────

function asStr(v: any): string {
  return v == null ? '' : String(v)
}

function fmtDuration(ms: any): string {
  const n = Number(ms)
  if (!isFinite(n) || n <= 0) return ''
  return `+${(n / 1000).toFixed(1)}s`
}

function fmtRows(n: any): string {
  const v = Number(n)
  if (!isFinite(v) || v < 0) return ''
  return `${v} ${v === 1 ? 'row' : 'rows'}`
}

function joinMeta(...parts: (string | undefined)[]): string {
  return parts.filter((p) => p && p.length).join(' · ')
}

// Parse the plan-checklist out of a `block.upsert` (source_type==='plan') event.
function extractPlanTasks(block: any): PlanTask[] {
  if (!block || typeof block !== 'object') return []
  let raw: any = block.tasks
  if (!raw && block.content != null) {
    if (typeof block.content === 'string') {
      try {
        const parsed = JSON.parse(block.content)
        raw = parsed?.tasks ?? parsed
      } catch {
        raw = null
      }
    } else if (typeof block.content === 'object') {
      raw = block.content.tasks ?? block.content
    }
  }
  if (!Array.isArray(raw)) return []
  return raw
    .map((t: any): PlanTask | null => {
      if (t == null) return null
      if (typeof t === 'string') return { label: t, state: 'todo' }
      const label = asStr(t.label || t.title || t.text || t.name || t.task)
      if (!label) return null
      const s = asStr(t.state || t.status).toLowerCase()
      let state: PlanTask['state'] = 'todo'
      if (/done|complete|success|finished|ok/.test(s)) state = 'done'
      else if (/now|progress|active|running|current/.test(s)) state = 'now'
      return { label, state }
    })
    .filter((t): t is PlanTask => !!t)
}

// concrete label / icon / skill from a tool.started event.
export function describeStep(
  toolName: any,
  args: any,
): { icon: string; label: string; skill?: string; node: NodeColor } {
  const name = asStr(toolName).toLowerCase()
  const a = args && typeof args === 'object' ? args : {}
  switch (name) {
    case 'create_data':
      return { icon: 'i-heroicons-table-cells', label: 'Built dataset', node: 'green' }
    case 'create_artifact': {
      const mode = asStr(a.mode).toLowerCase()
      if (mode === 'slides' || mode === 'deck') return { icon: 'i-heroicons-presentation-chart-bar', label: 'Built deck', node: 'terra' }
      return { icon: 'i-heroicons-squares-2x2', label: 'Built dashboard', node: 'terra' }
    }
    case 'create_viz':
    case 'create_visualization':
    case 'update_visualization_view':
      return { icon: 'i-heroicons-chart-bar', label: 'Built chart', node: 'terra' }
    case 'load_skill': {
      const skill = asStr(a.name || a.skill || a.skill_name)
      return { icon: 'i-heroicons-sparkles', label: skill ? `Loaded skill · ${skill}` : 'Loaded skill', skill: skill || undefined, node: 'terra' }
    }
    case 'run_skill_file':
    case 'run_file_skill': {
      const skill = asStr(a.skill || a.name || a.skill_name)
      return { icon: 'i-heroicons-document', label: 'Built file', skill: skill || undefined, node: 'terra' }
    }
    case 'run_team':
    case 'run_team_fanout':
      return { icon: 'i-heroicons-user-group', label: 'Dispatched specialists', node: 'violet' }
    case 'read_resources':
    case 'describe_tables':
    case 'read_files':
    case 'doc_drop':
      return { icon: 'i-heroicons-document-magnifying-glass', label: 'Read files', node: 'terra' }
    case 'resolve_metric':
      return { icon: 'i-heroicons-calculator', label: 'Resolved metric', node: 'terra' }
    case 'create_report':
      return { icon: 'i-heroicons-document-text', label: 'Created report', node: 'terra' }
    default: {
      // humanize: create_data -> "Create data"
      const label = name
        ? name.replace(/[_-]+/g, ' ').replace(/^\w/, (c) => c.toUpperCase())
        : 'Working'
      return { icon: 'i-heroicons-wrench-screwdriver', label, node: 'terra' }
    }
  }
}

// Best-effort inline output from a tool.finished result_json.
function extractOutput(_toolName: any, resultJson: any): WorkOutput | undefined {
  const r = resultJson
  if (!r || typeof r !== 'object') return undefined

  // table: {columns:[], rows:[[]]} or {columns, data}
  const cols = r.columns || r.headers
  const rows = r.rows || r.data
  if (Array.isArray(cols) && Array.isArray(rows) && rows.length && Array.isArray(rows[0])) {
    return {
      type: 'table',
      title: asStr(r.title || r.name) || undefined,
      columns: cols.map((c: any) => asStr(c?.name ?? c)),
      rows: rows.slice(0, 12),
    }
  }

  // chart: {bars:[{label,value}]} or {chart:{...}} or {series:[{label,value}]}
  const barsSrc = r.bars || r.series || (r.chart && (r.chart.bars || r.chart.series))
  if (Array.isArray(barsSrc) && barsSrc.length) {
    const bars = barsSrc
      .map((b: any) => {
        const label = asStr(b?.label ?? b?.name ?? b?.x)
        const value = Number(b?.value ?? b?.y ?? b?.count)
        if (!label || !isFinite(value)) return null
        return { label, value, display: asStr(b?.display ?? b?.value ?? value) }
      })
      .filter((b: any): b is ChartOutput['bars'][number] => !!b)
    if (bars.length) return { type: 'chart', title: asStr(r.title || r.name) || undefined, bars }
  }

  // file: {file:{name,size,id}} or {filename,...}
  const f = r.file || (r.filename ? r : null)
  if (f && (f.name || f.filename)) {
    return {
      type: 'file',
      name: asStr(f.name || f.filename),
      meta: asStr(f.meta || f.summary || (f.size ? `${f.size}` : '')) || undefined,
      fileId: asStr(f.id || f.file_id) || undefined,
    }
  }

  // decision: {level, text}
  const lvl = asStr(r.level || r.decision).toLowerCase()
  if (/act|watch|hold/.test(lvl) && (r.text || r.summary)) {
    const level = (/act/.test(lvl) ? 'act' : /watch/.test(lvl) ? 'watch' : 'hold') as DecisionOutput['level']
    return { type: 'decision', level, text: asStr(r.text || r.summary) }
  }

  return undefined
}

// Upsert a subagent lane onto a run_team step from a tool.progress payload.
function upsertSubagent(step: WorkStep, data: any) {
  if (!step.subagents) step.subagents = []
  const role = asStr(data.role || data.subagent || data.subagent_key || data.who)
  if (!role) return
  const key = asStr(data.subagent_key || data.subagent || role)
  const dept = asStr(data.department)
  const status = asStr(data.status || 'running')
  const running = /run|spawn|progress|active|start/i.test(status)
  const lane: SubAgent = {
    key,
    initials: role.slice(0, 2).toUpperCase(),
    who: role.replace(/^\w/, (c) => c.toUpperCase()),
    desc: asStr(data.task || data.desc || dept),
    skill: asStr(data.skill) || undefined,
    status: running ? status : status || 'done',
    running,
  }
  const idx = step.subagents.findIndex((s) => s.key === key)
  if (idx >= 0) step.subagents[idx] = lane
  else step.subagents.push(lane)
}

// ── main ────────────────────────────────────────────────────────────────────

export function eventsToTrace(events: any[]): TraceModel {
  const model: TraceModel = {
    understood: { summary: '', planTasks: [], skills: [] },
    steps: [],
    answer: null,
    error: null,
    gate: null,
    contextChips: [],
  }
  if (!Array.isArray(events)) return model

  // open tool steps keyed by execution id (fallback: last-opened)
  const openByExec = new Map<string, WorkStep>()
  let lastRunTeamStep: WorkStep | null = null
  let seqCounter = 0

  const nextId = (e: any) => asStr(e?.seq ?? `s${seqCounter++}`)

  for (const e of events) {
    if (!e || typeof e !== 'object') continue
    const type = asStr(e.type)
    const data = e.data && typeof e.data === 'object' ? e.data : {}

    switch (type) {
      case 'block.upsert': {
        const block = data.block && typeof data.block === 'object' ? data.block : data
        const st = asStr(block.source_type).toLowerCase()
        if (st === 'plan') {
          const tasks = extractPlanTasks(block)
          if (tasks.length) model.understood.planTasks = tasks
        } else if (st === 'decision') {
          const lvlRaw = asStr(block.level || block.decision).toLowerCase()
          const level = (/act/.test(lvlRaw) ? 'act' : /watch/.test(lvlRaw) ? 'watch' : 'hold') as DecisionOutput['level']
          const text = asStr(block.content || block.text || block.summary)
          if (text) {
            model.steps.push({
              id: nextId(e),
              icon: 'i-heroicons-light-bulb',
              label: 'Decision',
              tag: 'decision',
              node: 'terra',
              live: false,
              output: { type: 'decision', level, text },
            })
          }
        }
        break
      }

      case 'tool.started': {
        const d = describeStep(data.tool_name, data.arguments)
        const step: WorkStep = {
          id: nextId(e),
          icon: d.icon,
          label: d.label,
          skill: d.skill,
          tag: asStr(data.tool_name) || undefined,
          node: d.node,
          live: true, // pulse until matched finish
        }
        model.steps.push(step)
        const exec = asStr(data.tool_execution_id || data.execution_id)
        if (exec) openByExec.set(exec, step)
        else openByExec.set(`__last`, step)
        if (/run_team/i.test(asStr(data.tool_name))) lastRunTeamStep = step
        break
      }

      case 'tool.finished': {
        const exec = asStr(data.tool_execution_id || data.execution_id)
        let step = exec ? openByExec.get(exec) : undefined
        if (!step) step = openByExec.get('__last')
        // fall back to the last still-live step
        if (!step) {
          for (let i = model.steps.length - 1; i >= 0; i--) {
            if (model.steps[i].live) { step = model.steps[i]; break }
          }
        }
        if (!step) break
        step.live = false
        const status = asStr(data.status).toLowerCase() || 'success'
        step.status = status
        const dur = fmtDuration(data.duration_ms)
        const summary = asStr(data.result_summary)
        const rowMeta = fmtRows(data.result_json?.row_count ?? data.result_json?.rows_count ?? data.rows)
        step.meta = joinMeta(rowMeta || undefined, dur || undefined) || undefined
        step.metaTone = status === 'success' ? 'green' : status === 'error' ? '' : ''
        if (summary) step.detail = summary
        const out = extractOutput(data.tool_name, data.result_json)
        if (out) step.output = out
        if (status === 'error') step.node = 'terra'
        if (exec) openByExec.delete(exec)
        else openByExec.delete('__last')
        break
      }

      case 'tool.progress': {
        if (data.subagent || data.role || data.subagent_key) {
          const step = lastRunTeamStep
          if (step) upsertSubagent(step, data)
        }
        break
      }

      case 'skills.used': {
        const skills = Array.isArray(data.skills) ? data.skills : []
        for (const s of skills) {
          const name = asStr(s?.name ?? s)
          if (name && !model.understood.skills.includes(name)) model.understood.skills.push(name)
        }
        break
      }

      case 'cowork.approval_request': {
        model.gate = {
          confirmationId: asStr(data.confirmation_id || data.cid),
          title: asStr(data.title) || 'Approve outward action',
          question: asStr(data.question || data.message || data.summary) || 'The workforce is waiting for your approval to continue.',
          resolved: false,
        }
        break
      }

      case 'cowork.approval_resolved': {
        if (model.gate) {
          model.gate.resolved = true
          model.gate.approved = data.approved === true || asStr(data.approved) === 'true'
        }
        break
      }

      case 'answer': {
        model.answer = asStr(data.content)
        break
      }

      case 'error': {
        model.error = asStr(data.message || data.error) || 'The task failed.'
        break
      }

      // ── understood-summary sources ──
      case 'runtime.autoplan': {
        if (data.summary && !model.understood.summary) model.understood.summary = asStr(data.summary)
        if (!model.understood.planTasks.length) {
          const tasks = extractPlanTasks(data)
          if (tasks.length) model.understood.planTasks = tasks
        }
        break
      }

      // ── lightweight context chips (never crash on unknown) ──
      case 'auto_model':
        if (data.chosen || data.model) model.contextChips.push(`Auto → ${asStr(data.chosen || data.model)}`)
        break
      case 'sources.autopicked': {
        const n = Array.isArray(data.sources) ? data.sources.length : Number(data.count)
        if (isFinite(n) && n > 0) model.contextChips.push(`${n} source${n === 1 ? '' : 's'} auto-picked`)
        break
      }
      case 'sources.scoped': {
        const n = Array.isArray(data.tables) ? data.tables.length : Number(data.count)
        if (isFinite(n) && n > 0) model.contextChips.push(`scoped to ${n} table${n === 1 ? '' : 's'}`)
        break
      }
      case 'runtime.autonomy':
        if (data.autonomy || data.mode) model.contextChips.push(`autonomy · ${asStr(data.autonomy || data.mode)}`)
        break
      case 'lead.dispatched':
        model.contextChips.push('Lead agent dispatched')
        break
      case 'memory.written':
        model.contextChips.push('saved to project memory')
        break
      // report.created / status / plan(legacy) / sources.scoped etc → ignore gracefully
      default:
        break
    }
  }

  return model
}
