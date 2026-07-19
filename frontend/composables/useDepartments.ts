// Shared department catalog — the 14 canonical departments, their icons, slugs,
// taglines, descriptions and starter prompts. Used by the Plugins "Departments"
// hub tab, the department profile page (/departments/[slug]) and the org-chart
// page (/departments). One source so copy + slug logic never drift.

// Canonical order (also the allow-list). Sort-by-count breaks ties on this order.
export const DEPT_ORDER = [
  'Finance', 'Documents', 'Analytics', 'Operations', 'Marketing', 'HR', 'Sales',
  'IT', 'Project & Facilities', 'ESG & Comms', 'Legal', 'Digital', 'Customer Service', 'Product',
] as const

export type DeptName = typeof DEPT_ORDER[number]

// heroicons: form (matches the <Icon name="heroicons:..."> used on the Plugins pages).
export const DEPT_ICON: Record<string, string> = {
  'Finance': 'heroicons:banknotes',
  'Documents': 'heroicons:document-text',
  'Analytics': 'heroicons:chart-bar',
  'Operations': 'heroicons:cog-6-tooth',
  'Marketing': 'heroicons:megaphone',
  'HR': 'heroicons:users',
  'Sales': 'heroicons:currency-dollar',
  'IT': 'heroicons:server-stack',
  'Project & Facilities': 'heroicons:building-office-2',
  'ESG & Comms': 'heroicons:globe-alt',
  'Legal': 'heroicons:scale',
  'Digital': 'heroicons:rocket-launch',
  'Customer Service': 'heroicons:lifebuoy',
  'Product': 'heroicons:cube',
}

export interface DeptMeta {
  tagline: string
  description: string
  starters: string[]
}

export const DEPT_META: Record<string, DeptMeta> = {
  'Finance': {
    tagline: 'Budgets, cash flow, close and financial performance.',
    description: 'The Finance team turns your ledgers, budgets and forecasts into decisions. Ask it to explain a variance, model cash, or check a number against source data — it drafts the answer and shows the working.',
    starters: [
      'What are the biggest drivers of our budget variance this quarter?',
      'Build a 13-week cash flow forecast from our latest actuals.',
      'Reconcile our accounts and flag anything that looks off.',
    ],
  },
  'Documents': {
    tagline: 'Summarize, extract and organize business documents.',
    description: 'The Documents team reads long files so you don\'t have to. Ask it to summarize a contract, pull key terms, or compare versions — it works from the document itself and cites what it found.',
    starters: [
      'Summarize this document into the five things that matter.',
      'Extract the key terms, dates and obligations from this contract.',
      'Compare these two versions and list what changed.',
    ],
  },
  'Analytics': {
    tagline: 'Diagnose metrics, audit data and forecast trends.',
    description: 'The Analytics team is your data analyst on call. Ask it why a metric moved, whether a dataset is trustworthy, or where the numbers are heading — it investigates and turns findings into charts and reports.',
    starters: [
      'Why did this metric change and what were the biggest drivers?',
      'Audit this dataset for quality issues and gaps.',
      'Forecast next quarter based on the trend so far.',
    ],
  },
  'Operations': {
    tagline: 'Supply, inventory, throughput and process health.',
    description: 'The Operations team keeps the engine running. Ask it about inventory risk, process bottlenecks, or supplier performance — it grounds the answer in your operational data and recommends where to act.',
    starters: [
      'Which items are at risk of stocking out in the next month?',
      'Where are the bottlenecks slowing our process down?',
      'How is our supplier on-time delivery trending?',
    ],
  },
  'Marketing': {
    tagline: 'Campaigns, funnels, channels and spend ROI.',
    description: 'The Marketing team connects spend to results. Ask it which channel is working, where the funnel leaks, or what a campaign returned — it reads your channel data and shows where the budget earns its keep.',
    starters: [
      'Which channel is performing best on cost per acquisition?',
      'Where is the biggest drop-off in our funnel?',
      'What was the ROI of our last campaign?',
    ],
  },
  'HR': {
    tagline: 'Headcount, attrition, hiring and compensation.',
    description: 'The HR team helps you understand your people data. Ask it about attrition, hiring pipeline, or pay — it works from your headcount and comp data and keeps the evidence visible.',
    starters: [
      'What is our attrition rate by team over the last year?',
      'Which open roles have been sitting unfilled the longest?',
      'Check for pay equity gaps across comparable roles.',
    ],
  },
  'Sales': {
    tagline: 'Pipeline, forecast, win rates and deal health.',
    description: 'The Sales team reads your pipeline. Ask it about coverage, at-risk deals, or win rates — it grounds the answer in your CRM data and highlights where the forecast is soft.',
    starters: [
      'Do we have enough pipeline coverage to hit the quarter?',
      'Which deals are at risk of slipping and why?',
      'What is our win rate by segment?',
    ],
  },
  'IT': {
    tagline: 'Tickets, assets, uptime and system health.',
    description: 'The IT team turns your service data into answers. Ask it about the ticket backlog, ageing assets, or recurring incidents — it reads your tickets and asset records and points to what needs attention.',
    starters: [
      'How is our ticket backlog trending over time?',
      'Which assets are nearing end of life?',
      'What are the most common recurring incidents?',
    ],
  },
  'Project & Facilities': {
    tagline: 'Projects, timelines, resources and the workplace.',
    description: 'The Project & Facilities team tracks delivery and the physical estate. Ask it which projects are off track, how resources are used, or where facility load is high — it grounds the answer in your project and facility data.',
    starters: [
      'Which projects are off track and what is driving the delay?',
      'How is our resource utilization across active projects?',
      'Where is maintenance or space demand highest right now?',
    ],
  },
  'ESG & Comms': {
    tagline: 'Sustainability, disclosures and communications.',
    description: 'The ESG & Comms team helps you measure and tell your impact story. Ask it about emissions, disclosure readiness, or stakeholder sentiment — it works from your sustainability data and supporting documents.',
    starters: [
      'How are our emissions trending against last year?',
      'Are we ready for our next disclosure, and what is missing?',
      'What is stakeholder sentiment saying in our recent comms?',
    ],
  },
  'Legal': {
    tagline: 'Contracts, compliance, risk and obligations.',
    description: 'The Legal team keeps obligations in view. Ask it about renewals, compliance gaps, or contractual commitments — it reads your contracts and records and surfaces the risks worth watching.',
    starters: [
      'Which contracts are coming up for renewal soon?',
      'Where do we have compliance gaps against our policies?',
      'Build me an obligation tracker from our active contracts.',
    ],
  },
  'Digital': {
    tagline: 'Product usage, adoption and digital experience.',
    description: 'The Digital team reads how people use your product. Ask it about feature adoption, journey drop-off, or active users — it grounds the answer in your usage data and shows where the experience holds or breaks.',
    starters: [
      'Which features are being adopted, and which are ignored?',
      'Where do users drop off in the key journey?',
      'How is our active user count trending?',
    ],
  },
  'Customer Service': {
    tagline: 'Tickets, response times, CSAT and resolution.',
    description: 'The Customer Service team turns support data into insight. Ask it about response times, complaint drivers, or satisfaction — it reads your tickets and CSAT data and points to what to fix first.',
    starters: [
      'How are our response and resolution times trending?',
      'What are the top drivers of customer complaints?',
      'What is our CSAT by channel?',
    ],
  },
  'Product': {
    tagline: 'Usage, roadmap signals and feature impact.',
    description: 'The Product team connects data to the roadmap. Ask it about feature impact, cohort usage, or where to focus next — it grounds the answer in your product data and turns it into a shareable view.',
    starters: [
      'What impact did our last feature launch have on usage?',
      'How does usage differ across our key cohorts?',
      'What do the data say we should prioritize next?',
    ],
  },
}

const ALLOWED = new Set<string>(DEPT_ORDER)
export function isDept(name: string): boolean { return ALLOWED.has(name) }

// name → slug: lowercase, spaces/& collapse to single dash.
// "Project & Facilities" → "project-facilities", "ESG & Comms" → "esg-comms".
export function deptSlug(name: string): string {
  return String(name).toLowerCase().replace(/[\s&]+/g, '-').replace(/^-+|-+$/g, '')
}

const SLUG_TO_NAME: Record<string, string> = Object.fromEntries(
  DEPT_ORDER.map((n) => [deptSlug(n), n]),
)
export function deptFromSlug(slug: string): string | null {
  return SLUG_TO_NAME[String(slug).toLowerCase()] || null
}
