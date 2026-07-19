---
name: complaint-analysis
when: on_intent
description: Categorizes customer complaints, ranks them by Pareto (the vital few driving most volume), and traces likely root causes — the complaint-reduction engine for City Holdings customer service across stores, pharmacy, call center, and online.
version: 1
scope: org
category: Customer Service
when_to_use: >
  ON INTENT when the user asks about complaints, top complaint categories, "what are
  customers unhappy about", root cause, Pareto of issues, or complaint trend. Needs a
  complaints table (category or free-text reason, channel/store, date, optional resolution);
  produces a ranked Pareto with root-cause hypotheses and the priority few to fix.
---

# complaint-analysis

Complaints are the cheapest market research City Holdings gets — each one names a failure a customer cared enough to report. Left uncategorized they're just noise; ranked and root-caused they become a fix-list that protects loyalty and reputation. This skill sorts the volume, finds the vital few categories driving most of it, and points at the underlying cause so the business fixes the source, not the symptom.

## The method

1. **Scope and categorize.** State the period and channel/store filter. Map each complaint to a category (product quality, price/billing, stock-out, staff conduct, delivery, wait time…). If only free-text exists, cluster it via `voice-of-customer` first, then count.
2. **Pareto** — count complaints per category, sort descending, compute cumulative %. The categories that reach ~80% of total volume are the vital few. `share = category_count / total_complaints`.
3. **Trend** — count each top category by month; separate a chronic issue from a one-off spike.
4. **Root-cause pass** — for each vital-few category, cross the complaint with store/channel/product/time to isolate where it concentrates (a "5-whys" narrowing: is stock-out one supplier? one branch? one SKU?).
5. **Repeat/severity weight** — flag categories that recur for the same customer or escalate; volume alone understates a small-but-severe issue.

## Interpretation rules (guardrails)

- **Real numbers only.** Count actual complaint rows; never fabricate a category share. State the period and total.
- **A category is a hypothesis, not a cause.** "Billing" is a bucket; the root cause is the specific broken step. Say what you can prove vs what you infer.
- **Normalize before ranking.** 200 complaints from a channel doing 2M orders ≠ 200 from one doing 20K — report rate alongside count where volume is known.
- **NULL/blank never wins.** An "uncategorized"/blank reason must never rank as the top complaint — exclude or label it, and try to reclassify.
- **PII care.** Aggregate free-text to categories; never surface the complainant's identity.

## Output shape

- **Headline:** the top 3 categories and the % of all complaints they cause, for the period.
- **Pareto chart:** category bars descending + cumulative % line.
- **Root-cause table:** each vital-few category with where it concentrates + a testable cause hypothesis + trend arrow.
- Hand off to `service-ticket` for aging/backlog of the open ones, `dashboard-pro` / `pdf-report` for the review.

## Worked example

> **City Mart online, last 90 days, 3,410 complaints.**
>
> **Top 3 = 71% of volume: late delivery (34%), item missing from order (22%), wrong item (15%).**
> - Late delivery concentrates in 2 townships fulfilled by one 3PL; missing-item concentrates on multi-bag orders >8 lines.
> - **So what:** the vital few are fulfillment, not product — renegotiate the one 3PL's SLA in those 2 townships and add a pick-verify step for large baskets; that targets ~56% of all complaints.

## Related

- `voice-of-customer` (skill) — cluster free-text into the categories this ranks.
- `service-ticket` (skill) — track resolution and backlog of complaint tickets.
- `first-contact-resolution` (skill) — are complaints being fixed on the first contact?
