---
name: regulatory-compliance
when: on_intent
description: Map City Holdings' regulatory obligations against their current compliance status, per entity and jurisdiction, and surface the gaps, overdue filings and upcoming deadlines. Pick this for "are we compliant", "regulatory gaps", "filings due", or "which obligations aren't met".
version: 1
scope: org
category: Legal
when_to_use: >
  ON INTENT when the user asks whether the group is meeting its regulatory/statutory obligations, wants a
  compliance-gap read, or asks about filings and deadlines across entities/jurisdictions. Needs an
  obligations-vs-status register (obligation, regulator, entity, requirement, owner, due date, status,
  evidence). Produces an obligation→status matrix with a gap list and deadline calendar — a compliance
  read, NOT legal advice on how any regulation applies.
---

# regulatory-compliance

Compliance is a matching problem: a list of obligations the regulators impose against a list of things
City Holdings has actually done. The risk is in the unmatched rows — an obligation with no evidence, a
filing past due, a licence condition no one owns. This skill lays the two lists side by side per entity
and jurisdiction and surfaces the gaps, so "we're compliant" becomes "94% of obligations evidenced, 5
overdue filings, 2 obligations with no owner".

## The method
1. **Build the obligation inventory** — each statutory/regulatory requirement that applies, by regulator,
   entity, and jurisdiction (a Myanmar conglomerate spans company law, tax, sector licences, labour,
   environment, data). State the source requirement.
2. **Attach current status to each** — met (with evidence) / in-progress / **overdue** / not-started /
   not-applicable. Status without evidence is *unverified*, not *met*.
3. **Compute the gaps** — every obligation not `met`; classify each as a **lapse** (met before, slipped) or
   a **gap** (never evidenced / no owner / can't be met from current process — the worse finding).
4. **Deadline calendar** — for periodic filings, days-to-due and overdue days; bucket **overdue / ≤30 /
   31–90 / >90 days**. Renewal lead time default 60–90 days per filing type.
5. **Score severity** — by penalty/enforcement consequence × how overdue × entity materiality; a licence
   condition with suspension risk outranks a late routine return.

## Interpretation rules (guardrails)
- Real obligations, dates and evidence only; **never fabricate a filing date, a requirement, or a
  compliant status**. If an obligation can't be evidenced from the data, mark it "not evidenced" and flag it.
- **State the as-of date** and the entities/jurisdictions covered (and any excluded) — a group read that
  silently drops a subsidiary is misleading.
- Distinguish a **lapse from a gap**: a filing that slipped once vs an obligation the group can't even
  evidence a process for. The gap is the more serious finding.
- This is a **compliance-status read, NOT legal advice** — whether a regulation applies, or how, is legal's
  determination. Report obligation vs status; flag interpretation questions for legal, don't resolve them.
- Severity = consequence × exposure, not row count; one suspension-risk licence gap ≫ 20 minor late returns.

## Output shape
- **Obligation → status matrix:** per entity/jurisdiction, each obligation → status + evidence + owner.
- **Gap list:** unmet obligations → lapse vs gap, severity, penalty/enforcement consequence, owner.
- **Deadline calendar:** overdue + upcoming filings bucketed by lead time.
- **So-what:** the highest-consequence gaps to close first.
- Hand off to `audit-prep-pack` / `pdf-report` (compliance memo) / `excel-workbook` / `dashboard-pro`.

## Worked example
> **"Are our operating entities compliant this quarter?"** 128 obligations across 6 entities: **94% met**,
> **5 overdue**, **2 gaps**. Overdue: a **retail trading-licence renewal 18 days past due** on the flagship
> outlet company (**HIGH — suspension risk**); a labour return late. Gaps: no evidenced process for annual
> environmental reporting at the logistics entity (a *gap*, worse than a lapse). **Finding + action:** file
> the licence renewal immediately and escalate the environmental-reporting gap to legal/EHS to stand up a
> process before year-end. Status read only — legal to confirm how the environmental rule applies.

## Related
- `licensing-permits` — the licence/permit renewals that feed this obligation inventory.
- `obligation-tracking` — the contractual-obligation cousin of statutory obligations.
- `policy-management` / `risk-register` — internal policy and enterprise-risk siblings.
