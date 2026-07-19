---
name: service-desk
when: on_intent
description: Service desk performance analysis for City Holdings corporate IT — ticket volume and drivers, first-contact resolution, CSAT, and backlog across queues and channels. Shows how well the front line serves stores, warehouses, and offices.
version: 1
scope: org
category: IT
when_to_use: >
  ON INTENT when the user asks about service desk performance, ticket volume/trend, first-contact resolution
  (FCR), CSAT/satisfaction, backlog, or reopen rate by queue or channel. Data needed: a ticket log (ticket id,
  created/resolved datetime, channel, queue, category, resolved-at-first-contact flag, reopened flag, CSAT score,
  requester site). Output: volume and drivers, FCR %, CSAT, and backlog ranked by queue.
---

# service-desk

The service desk is City Holdings IT's front line — every blocked store cashier, warehouse scanner, or office
user starts here. A desk that resolves on first contact, keeps people satisfied, and holds its backlog keeps the
business moving; one that bounces tickets and grows a queue quietly costs productivity everywhere. This skill
reads the ticket log to show the volume and its drivers, how much is fixed first-touch, how satisfied users are,
and where the backlog builds — so the desk invests in the categories and queues that actually strain it.

## The method

1. **Volume + drivers.** Count tickets per period, split by category and channel (phone/email/portal/chat). The
   top categories are the demand drivers — often a few (password, POS, access) carry most volume.
2. **First-contact resolution.** `FCR_% = resolved_at_first_contact / total_tickets × 100`. High FCR = cheap,
   fast service; low FCR = tickets bouncing between tiers. Report by category — some genuinely can't be first-touch.
3. **CSAT.** `CSAT_% = satisfied_responses / total_responses × 100` (or mean score). Pair with response volume —
   a great CSAT on a 5% response rate isn't representative.
4. **Reopen rate.** `reopen_% = reopened / resolved × 100` — resolutions that didn't stick. High reopens flag
   premature closes and inflate a flattering FCR.
5. **Backlog.** Open tickets by age and queue (0-1d / 1-3d / 3d+); rank queues by backlog contribution. Name the
   queues carrying the aged backlog and the categories feeding them.

## Interpretation rules (guardrails)

- **Real numbers only.** Don't impute a CSAT or a resolution to complete a record; unscored tickets are excluded
  from CSAT with the exclusion stated — never assume satisfaction.
- **FCR needs a clear definition.** State exactly what "first contact" means (one interaction, no reassignment) so
  the % is reproducible; a loose definition inflates it.
- **State the period + response rate.** CSAT on a thin response sample isn't representative — always report the
  response rate alongside.
- **Reopens deflate FCR.** Cross-check FCR against reopen rate — a high FCR with high reopens is a premature-close
  problem, not good service.
- **Findings, not blame.** Attribute to queues, categories, and channels, never to named agents. A NULL
  queue/category never ranks — flag the capture gap.

## Output shape

- **KPIs:** ticket volume (trend), FCR %, CSAT %, reopen %, open backlog (aged).
- **Tables:** volume by category × channel · FCR by category · backlog by queue and age.
- **So-what:** the category to deflect/automate and the queue to staff, with the volume each removes.
- Hand off to `dashboard-pro` for the volume + FCR view, `pdf-report` for a desk performance review.

## Worked example

> **Service desk — performance, monthly.**
> 9,240 tickets, up 6% MoM. Drivers: **password resets (24%)** and **POS access (17%)** carry 41% of volume. FCR
> is **68%** overall but only 40% on POS access (bounces to a specialist queue); CSAT **91%** on a healthy 38%
> response rate. Reopen rate 5% (resolutions hold). Backlog: 74 aged tickets, mostly the POS-access queue.
> **Decision:** deploy self-service password reset (deflects the top driver) and give the desk direct POS-access
> rights (lifts the worst FCR) — together they remove ~30% of volume from the front line and clear the aged POS
> backlog.

## Related

- `ticket-sla` (skill) — the SLA attainment on these tickets.
- `incident-analysis` (skill) — major incidents that spike desk volume.
- `dashboard-pro` (skill) — renders the volume + FCR view.
