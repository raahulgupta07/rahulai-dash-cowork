---
name: comparable-companies
when: on_intent
description: Trading-comps valuation for an M&A target — apply peer multiples (EV/EBITDA, EV/Revenue, P/E) from a public-company peer set to the target's metrics to derive an implied value range. Produces a multiples table and an implied EV / equity / per-share range.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks "what are comparable companies worth / value this on trading multiples /
  what EV/EBITDA should we pay / how does it compare to peers". Needs a peer set with market data
  (price, shares, debt, cash) and financials (revenue, EBITDA, net income), plus the target's own
  metrics. Produces peer multiples (min/25th/median/75th/max), applied ranges, and implied per-share.
---

# comparable-companies

Value the target the way the market values its peers, right now. You build a set of comparable public companies, compute each one's trading multiples (EV/EBITDA, EV/Revenue, P/E), take the central tendency (usually median), and apply that to the target's own EBITDA / revenue / earnings to get an implied value range. This is a market-based, present-tense cross-check on the DCF — "peers trade at 8× EBITDA, so this should too."

## The method

1. **Enterprise value per peer:** `EV = market cap + total debt + preferred + minority interest − cash & equivalents`, where `market cap = price × diluted shares`.
2. **Compute each peer's multiples:**
   - `EV/EBITDA = EV / EBITDA`
   - `EV/Revenue = EV / Revenue`
   - `P/E = price / EPS` (or `market cap / net income`)
   Use the same period basis (LTM or forward) for every peer — never mix.
3. **Summary stats per multiple:** min, 25th percentile, **median**, 75th percentile, max. Prefer median over mean (outlier-robust). Discard non-meaningful multiples (negative EBITDA → NM, drop it).
4. **Apply to the target:** `implied EV = target EBITDA × peer EV/EBITDA` (and the revenue-multiple version). For P/E: `implied equity = target net income × peer P/E`.
5. **EV→equity bridge** (for EV multiples): `equity = implied EV − net debt − minority interest − preferred`. P/E already yields equity directly.
6. **Per share & range:** `price = equity / diluted shares`. Report a range from the 25th–75th percentile band (interquartile), with the median as the point estimate.

## Interpretation rules (guardrails)

- **Apples to apples.** EBITDA multiple → apply to EBITDA; P/E → apply to net income. Never cross a metric with the wrong multiple.
- **One period basis.** All LTM or all forward, all same currency. State it.
- **Median, not mean**, and drop NM multiples (negative/near-zero denominators) — they distort.
- **Comparability matters more than count** — 5 tight peers beat 15 loose ones; defer to `comparables-selector` for who's in and why.
- **Trading comps carry NO control premium** — they're minority stakes at market. For a whole-company acquisition, that premium comes from `precedent-transactions`, not here.
- **Cite the source and as-of date** of every peer's market data and financials; flag any stale or estimated input.

## Output shape

- Hand off to `excel-workbook` — the peer multiples table (one row per peer, stats block, applied ranges).
- Hand off to `deck-pro` — the football-field slide placing this range beside DCF and precedents.

## Worked example

> **Peers' EV/EBITDA:** 7.0, 7.8, 8.2, 9.1, 10.4 → median **8.2×**, 25th ≈ 7.8×, 75th ≈ 9.1×.
> **Target LTM EBITDA = 150**, net debt = 200, shares = 100.
> Implied EV at median = 150 × 8.2 = **1,230**. Equity = 1,230 − 200 = **1,030** → **10.30/share**.
> Range: 25th 7.8× → EV 1,170 → equity 970 → 9.70; 75th 9.1× → EV 1,365 → equity 1,165 → 11.65.
> So the comps range is **9.70–11.65/share, midpoint ~10.30** — reported as a band, shown next to the DCF's 8.80.

## Related

- `comparables-selector` (skill) — picks and defends the peer group that feeds this.
- `precedent-transactions` (skill) — the control-premium cousin.
- `dcf-valuation` (skill) — the intrinsic cross-check.
