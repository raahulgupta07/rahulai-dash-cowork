---
name: credit-risk-scoring
when: on_intent
description: Score City Holdings' wholesale credit customers on risk — payment history, current exposure, limit-vs-balance utilisation and concentration — and build a watchlist for limit review and shipment holds. Pick this when someone asks "how risky is this customer", "who's over their limit", "score our credit book", or "who belongs on the watchlist".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to score credit risk / rate a customer / who's over limit / credit exposure /
  watchlist / limit review, for a customer, segment or the whole credit book. Needs per-customer credit limit,
  current balance/exposure, payment history (days-late, broken promises), aging, and tenure (MMK). Produces a
  0–100 risk score (or bands), a limit-utilisation view, and a ranked watchlist with actions.
---

# credit-risk-scoring

Every MMK of trade credit City Holdings extends to a wholesale customer is an unsecured loan. Credit-risk scoring
turns the scattered signals — how late they pay, how much they owe, how close their balance is to their limit,
how concentrated the group's exposure is on them — into one comparable score, so credit decisions (raise a limit,
hold a shipment, demand cash-on-delivery) are made on evidence, not gut. For a distributor, this is the control
that stops a slow-paying customer quietly growing into an uncollectable write-off.

## The method
1. **Exposure vs limit** — `utilisation = current_balance / credit_limit`. Over 1.0 = over-limit (an immediate
   control breach); a persistently high utilisation with slow payment is the classic distress pattern.
2. **Payment history** — weighted-average days-late, count of 90+ episodes, broken promise-to-pay rate (from
   `collections-analysis`). Recent behaviour weighted above old.
3. **Aging severity** — the customer's own 90+ share of balance (from `ar-aging`); heavier tail = higher risk.
4. **Score** — combine into 0–100 (higher = riskier), e.g.
   `score = 0.35·payment_history + 0.30·utilisation + 0.20·aging_severity + 0.15·tenure/concentration`,
   each factor normalised 0–1. Map to bands: Low <30 / Medium 30–60 / High 60–80 / Critical 80+. State the weights.
5. **Concentration** — `customer_exposure / total_AR`; a single large exposure is a portfolio risk even at a good
   score. Flag any customer above a concentration threshold regardless of score.
6. **Watchlist + action** — rank by score × exposure (risk-weighted MMK). Attach an action per band: Low → monitor,
   Medium → tighten terms, High → hold limit / require PTP, Critical → hold shipment / CoD / specific provision.

## Interpretation rules (guardrails)
- Real numbers only; MMK; state the as-of date and the scoring weights/thresholds used (make them explicit, not hidden).
- **Score AND exposure both matter** — a Critical score on a tiny balance is a small loss; a Medium score on the
  largest customer is a big one. Rank by risk-weighted MMK, and always show concentration.
- **Over-limit is a breach, not a score input alone** — surface it as its own hard flag even if the blended score looks fine.
- **Recent behaviour > old** — a customer who paid well for years but broke three recent promises is deteriorating; weight the trend.
- Never fabricate a limit, balance, or score; if a customer has no set limit, flag "no limit on file" as a control gap, don't assume one.
- **PII care:** credit scores and limits are highly confidential — mask/aggregate for broad audiences; never expose one customer's score or limit to another.

## Output shape
- A scored customer table: customer × score × band × utilisation × 90+ share × exposure (MMK) × concentration %.
- KPI tiles: book split by risk band (count and MMK), over-limit count/MMK, top concentration.
- A ranked watchlist (by risk-weighted MMK) with the recommended action per customer.
- For a file, hand off to `excel-workbook` (scorecard + watchlist) or `pdf-report`/`dashboard-pro`.

## Worked example
> **"Score our top wholesale customers and give me the watchlist."** Ayeyar Trading: balance 340m MMK vs 300m
> limit (utilisation 1.13 = over-limit), avg 52 days late, two broken PTP, 90+ share 40% → score 84 (Critical),
> and it's 8% of total AR (concentration flag). Shwe Pyi: score 72 (High), within limit. **Decision:** Ayeyar →
> hold further shipments, freeze the limit, move to cash-on-delivery and raise a specific provision; Shwe Pyi →
> tighten terms and require a PTP before the next order. Feed both to `ar-aging` (provision) and monitor via
> `collections-analysis`. Before approving any limit increase, re-run this score.

## Related
- `ar-aging` — supplies the 90+ severity and receives the watchlist for provisioning.
- `collections-analysis` — supplies broken-PTP and at-risk signals; works the watchlist.
- `dso-analysis` — deteriorating scores explain a rising segment DSO.
