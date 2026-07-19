"""Deterministic task classifiers.

classify_task_lane: pure keyword heuristic that labels a prompt "openhands"
(code / file-transform / scrape / automation-ish) or "native". v1.333.0: the
OpenHands runtime is REMOVED — nothing executes on that lane any more. The
classifier survives only as the dept-router's coder-prompt SUPPRESSOR (a
codery turn must NOT be routed to a department team). The "openhands" return
value is just a historical label. Never raises.

classify_task_department: OS Step-1 department router (below).
"""
from typing import Optional, List

# Phrases (checked as substrings) and single-word tokens (checked whole-word)
# that indicate a coder/automation task the OpenHands sidecar handles better.
_OPENHANDS_PHRASES = (
    "clean data", "clean the data", "clean up the data", "reshape",
    "transform file", "transform the file", "transform a file",
    "build a file", "build an app", "build a script", "write a script",
    "write a python", "python script", "web scrape", "scrape the",
    "data pipeline", "notebook",
)
_OPENHANDS_TOKENS = frozenset({
    "code", "script", "python", "etl", "parse", "scrape", "scraping",
    "automation", "automate", "wrangle", "dedupe", "deduplicate",
})


def classify_task_lane(
    *,
    prompt: str,
    has_files: bool = False,
    data_source_ids: Optional[List[str]] = None,
) -> str:
    """Return "openhands" or "native" for a task. Deterministic, never raises."""
    try:
        text = (prompt or "").lower()
        if not text:
            return "native"
        for phrase in _OPENHANDS_PHRASES:
            if phrase in text:
                return "openhands"
        tokens = set(
            "".join(c if c.isalnum() else " " for c in text).split()
        )
        if tokens & _OPENHANDS_TOKENS:
            return "openhands"
        return "native"
    except Exception:
        return "native"


# --------------------------------------------------------------------------- #
# OS Step-1 department router (HYBRID_DEPT_ROUTER)                              #
# --------------------------------------------------------------------------- #
# Deterministic keyword classifier that maps a chat turn to ONE of the org's
# canonical departments (= the `skills.category` values). Same style as
# classify_task_lane: per-department phrase list (substring) + whole-word token
# set, additive scoring, never raises. Analytics is INTENTIONALLY in the vocab so
# its strong data/BI signals can win the score and suppress routing — an analytics
# query stays on the native planner (the planner IS the analytics specialist).
#
# The 14 canonical departments are hardcoded as an allow-list (the live DB also
# carries junk categories like library/installed/behavioral that must never be a
# routing target).
CANONICAL_DEPARTMENTS = (
    "Finance", "Documents", "Analytics", "Operations", "Marketing", "HR",
    "Sales", "IT", "Project & Facilities", "ESG & Comms", "Legal", "Digital",
    "Customer Service", "Product",
)

# dept -> (phrases[substring], tokens[whole-word]). Business vocab per function.
_DEPARTMENT_VOCAB = {
    "Finance": (
        ("profit and loss", "p&l", "balance sheet", "cash flow", "accounts payable",
         "accounts receivable", "financial statement", "general ledger",
         "month-end close", "variance analysis", "cost center", "cost control",
         "budget position", "budget variance"),
        frozenset({
            "budget", "budgeting", "invoice", "invoices", "forecast", "forecasting",
            "reconciliation", "reconcile", "expense", "expenses", "ledger", "audit",
            "tax", "taxes", "ebitda", "capex", "opex", "payable", "receivable",
            "accrual", "depreciation", "valuation", "treasury", "margin",
        }),
    ),
    "HR": (
        ("job description", "onboarding checklist", "leave policy",
         "performance review", "employee handbook", "org chart", "exit interview",
         "offer letter", "job posting", "interview questions", "background check"),
        frozenset({
            "onboarding", "offboarding", "recruit", "recruiting", "recruitment",
            "hiring", "hire", "interview", "interviews", "payroll", "employee",
            "employees", "headcount", "appraisal", "benefits", "compensation",
            "attrition", "staffing", "candidate", "resume", "hr",
        }),
    ),
    "Legal": (
        ("non-disclosure", "terms of service", "privacy policy",
         "data processing agreement", "service agreement", "master service",
         "terms and conditions", "engagement letter", "cease and desist"),
        frozenset({
            "contract", "contracts", "nda", "clause", "clauses", "compliance",
            "gdpr", "liability", "indemnity", "litigation", "lawsuit", "regulation",
            "regulatory", "statute", "legal", "counsel", "dispute", "arbitration",
            "trademark", "copyright", "licensing",
        }),
    ),
    "Marketing": (
        ("go to market", "go-to-market", "content calendar", "brand guidelines",
         "press release", "landing page copy", "email campaign", "social media",
         "marketing plan", "value proposition"),
        frozenset({
            "campaign", "campaigns", "seo", "brand", "branding", "copywriting",
            "newsletter", "advertising", "ads", "positioning", "messaging",
            "tagline", "slogan", "creative", "influencer", "outreach",
        }),
    ),
    "Sales": (
        ("sales pitch", "cold email", "deal desk", "pipeline review",
         "quota attainment", "sales playbook", "discovery call"),
        frozenset({
            "sales", "prospect", "prospecting", "quota", "pitch", "upsell", "crm",
            "pipeline", "closing", "negotiation", "deal", "deals", "discount",
            "outbound", "quote", "quotation", "commission",
        }),
    ),
    "IT": (
        ("help desk", "active directory", "access request", "password reset",
         "server outage", "network configuration", "ticket escalation",
         "incident report"),
        frozenset({
            "server", "servers", "network", "firewall", "vpn", "backup",
            "infrastructure", "deployment", "devops", "kubernetes", "docker",
            "provisioning", "sysadmin", "ldap", "sso", "patch", "downtime",
            "incident", "outage", "helpdesk",
        }),
    ),
    "Operations": (
        ("supply chain", "standard operating procedure", "inventory management",
         "process improvement", "vendor management", "logistics plan",
         "process map", "quality control"),
        frozenset({
            "operations", "ops", "logistics", "inventory", "procurement",
            "warehouse", "shipping", "fulfillment", "supplier", "suppliers",
            "throughput", "sop", "capacity", "distribution",
        }),
    ),
    "Product": (
        ("product roadmap", "feature request", "user story", "product requirements",
         "sprint planning", "release notes", "acceptance criteria",
         "product brief", "feature spec"),
        frozenset({
            "roadmap", "feature", "features", "backlog", "sprint", "prd",
            "wireframe", "prototype", "usability", "mvp", "requirements", "epic",
            "epics", "prioritization",
        }),
    ),
    "Documents": (
        ("meeting notes", "meeting minutes", "executive summary", "executive brief",
         "briefing note", "talking points", "white paper", "case study",
         "user manual", "draft a memo", "draft a letter", "draft a report",
         "write a report", "write a memo", "write a letter", "draft a document"),
        frozenset({
            "memo", "letter", "report", "document", "documentation", "minutes",
            "template", "essay", "article", "writeup", "transcript",
        }),
    ),
    "Digital": (
        ("digital transformation", "user experience", "mobile app", "web app",
         "digital strategy", "customer journey", "ui design", "ux design"),
        frozenset({
            "website", "ux", "ui", "digital", "ecommerce", "frontend",
            "responsive", "chatbot", "portal",
        }),
    ),
    "Customer Service": (
        ("customer support", "customer service", "support ticket", "service level",
         "customer complaint", "call center", "return policy", "refund request",
         "escalation policy"),
        frozenset({
            "support", "complaint", "complaints", "refund", "refunds", "ticket",
            "tickets", "csat", "nps", "satisfaction", "churn", "retention",
            "servicing", "helpline",
        }),
    ),
    "ESG & Comms": (
        ("sustainability report", "carbon footprint",
         "corporate social responsibility", "internal communications",
         "stakeholder communication", "diversity and inclusion"),
        frozenset({
            "sustainability", "esg", "carbon", "emissions", "csr", "governance",
            "environmental", "diversity", "inclusion", "communications", "comms",
            "philanthropy", "ethics", "wellbeing",
        }),
    ),
    "Project & Facilities": (
        ("project plan", "project timeline", "gantt chart", "facilities management",
         "office space", "project charter", "resource allocation", "risk register",
         "project status"),
        frozenset({
            "project", "projects", "timeline", "gantt", "milestone", "deliverable",
            "deliverables", "facilities", "maintenance", "workspace", "renovation",
            "pmo",
        }),
    ),
    "Analytics": (
        ("bar chart", "pie chart", "line chart", "pivot table", "top 10", "top ten",
         "group by", "sql query", "data visualization", "trend analysis"),
        frozenset({
            "sql", "query", "chart", "dashboard", "kpi", "metric", "metrics",
            "revenue", "aggregate", "sum", "average", "count", "correlation",
            "segment", "cohort", "analytics", "visualization", "plot", "table",
        }),
    ),
}


def classify_task_department(*, prompt: str) -> Optional[str]:
    """Map a chat turn to ONE canonical department, or None to stay on the native
    planner. Deterministic keyword scoring (phrase hits weighted 2×, token hits
    1×). Returns None when: no keyword hits, a tie for the top score across 2+
    departments, or the top department is Analytics (analytics/BI/SQL stays on the
    planner). Never raises.
    """
    try:
        text = (prompt or "").lower()
        if not text:
            return None
        tokens = set(
            "".join(c if c.isalnum() else " " for c in text).split()
        )
        scores: dict = {}
        for dept, (phrases, tok_set) in _DEPARTMENT_VOCAB.items():
            score = 0
            for phrase in phrases:
                if phrase in text:
                    score += 2
            score += len(tokens & tok_set)
            if score > 0:
                scores[dept] = score
        if not scores:
            return None
        top = max(scores.values())
        leaders = [d for d, s in scores.items() if s == top]
        if len(leaders) != 1:
            return None  # tie -> ambiguous -> planner
        winner = leaders[0]
        if winner == "Analytics":
            return None  # analytics/BI query -> native planner is the specialist
        return winner
    except Exception:
        return None
