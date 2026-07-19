---
name: comparables-selector
when: on_intent
description: Peer-group selection and defense for an M&A valuation — choose the comparable companies (industry, size, geography, growth, margin), score each on comparability, and document the include/exclude rationale. Feeds a defensible peer set into comparable-companies.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks "which peers / pick comparables / who belongs in the comp set / is this
  a good comparable / defend the peer group / who to exclude". Runs BEFORE comparable-companies. Needs
  a candidate universe (sector, financials, geography) and the target's profile. Produces a ranked,
  scored peer set with a one-line include/exclude reason per company.
---

# comparables-selector

The comps analysis is only as good as the peer set, and the peer set is where valuations are won or lost. This skill builds and *defends* the comparable-company group: it screens a candidate universe against the target on the dimensions that drive multiples — industry/business model, size, geography, growth, and margin — scores each candidate's comparability, and writes down why each one is in or out. A tight, well-argued set of 5–8 peers beats a sloppy 20. The output feeds straight into `comparable-companies`.

## The method

1. **Anchor on the target's profile:** sector/business model, revenue & EBITDA size, geography (Myanmar / ASEAN / EM vs. developed), growth rate, EBITDA margin, and capital intensity.
2. **Screen the candidate universe** on hard filters first: same industry (by revenue mix, not just SIC code), then broad size band (rule of thumb: revenue within roughly 0.3×–3× the target), then geography/end-market.
3. **Score each candidate 0–100** on weighted comparability dimensions, e.g. `score = 0.30·business-model + 0.20·size + 0.20·geography + 0.15·growth + 0.15·margin` (each dimension scored by closeness to the target). Rank descending.
4. **Set the cut line:** keep the top cluster (typically 5–10). Prefer fewer, tighter peers over padding the list.
5. **Document exclusions** — for every candidate dropped, a one-line reason: conglomerate/mixed-segment, distressed, different growth stage, illiquid/no float, sub-scale, wrong geography, pending M&A (its price is skewed), or negative EBITDA (NM multiples).
6. **Flag caveats on the survivors** — note any peer that's borderline (e.g. "included but 2× larger; watch its multiple") so `comparable-companies` can sensitize.

## Interpretation rules (guardrails)

- **Comparability > count.** A defensible 6-peer set beats an indiscriminate 20; never pad to look thorough.
- **Business model first, name second** — a "same-industry" firm with a different mix (e.g. a pure retailer vs. a retail+property conglomerate, common in Myanmar groups) is not comparable. Match revenue mix.
- **Exclude, don't silently drop** — every exclusion gets a written reason; that audit trail is the defense.
- **Beware the target's own conglomerate structure** — a diversified City Holdings target may need segment-level peers, not one blended set.
- **Drop companies in play** — a peer with a pending takeover trades on deal price, not fundamentals; note and exclude.
- **State the as-of date and source** for each peer's classification and size; flag estimates.

## Output shape

- Hand off to `comparable-companies` (skill) — the scored, ranked peer set is its direct input.
- Hand off to `excel-workbook` / `pdf-report` — the peer-selection exhibit (candidates, scores, include/exclude reasons) for the memo appendix.

## Worked example

> **Target:** ASEAN consumer-retail arm, revenue ~500, EBITDA margin ~15%, growth ~12%.
> **Candidates scored:** RetailCo-A (business 0.9/size 0.8/geo 1.0/growth 0.9/margin 0.9 → **89**, IN); RetailCo-B (0.9/0.6/0.8/0.7/0.8 → **78**, IN); Grocery-C (0.7/0.9/1.0/0.4/0.5 → **66**, IN, flag: low-growth discounter); MegaConglom-D (0.4/0.2/0.8/… → **41**, OUT: mixed retail+property+finance, not comparable); StartupRetail-E (**OUT**: negative EBITDA → NM). 
> **Final set: A, B, C** (3 tight peers) + a note that C sits at the low-growth end — so `comparable-companies` reports the median with and without C.

## Related

- `comparable-companies` (skill) — the direct consumer of this peer set.
- `precedent-transactions` (skill) — same selection discipline applied to past deals.
- `methodology-checker` (skill) — sanity-checks the set for outliers and mismatched profiles.
