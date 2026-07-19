---
name: fx-exposure
when: on_intent
description: Measure City Holdings' foreign-currency exposure — MMK vs USD/THB/other net position by currency across assets, liabilities and forecast flows, plus sensitivity of profit/cash to a rate move. Treasury/cash tool. Pick this when someone asks "what's our FX exposure", "net USD position", "how much does a kyat move cost us", or "currency risk".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks about foreign-currency / FX exposure / net position by currency /
  MMK-vs-USD or THB risk / sensitivity to a rate move / hedging need, for an entity or the group. Needs
  FC-denominated cash, receivables, payables, debt, and expected FC flows by currency, plus current and
  booked rates. Produces a net open position per currency and a P&L/cash sensitivity to a stated rate shift.
---

# fx-exposure

A depreciating kyat quietly rewrites City Holdings' economics: USD-priced imports and USD loans cost more
MMK, while MMK revenue buys less hard currency. Exposure is the *net* mismatch — foreign-currency things the
group owns minus what it owes and must pay — because natural offsets (a USD receivable against a USD payable)
cancel. This skill nets each currency, then quantifies how much profit and cash move when the rate moves.

## The method
1. **Bucket by currency.** For each foreign currency (USD, THB, …) list monetary assets (FC cash, AR,
   deposits) and monetary liabilities (FC AP, FC debt), plus committed future FC flows (imports, LC, loan
   service).
2. **Net open position.** `Net position(ccy) = FC monetary assets − FC monetary liabilities (+ net forecast
   flows)`. Positive = long the currency (gain if it strengthens vs MMK); negative = short (the usual
   importer case — hurt when MMK weakens).
3. **MMK-equivalent.** Translate each net position at the current rate to size it: `MMK exposure = net
   position × spot`.
4. **Sensitivity.** For a stated move (e.g. MMK −10% vs USD): `P&L/cash impact = net position(ccy) × Δrate`.
   Show the impact of a plausible band (±5%, ±10%), not one point.
5. **Hedge coverage.** `Unhedged = net position − forwards/hedges in place`; the unhedged FC amount is the
   real risk. Compare to a policy tolerance if one exists.

## Interpretation rules (guardrails)
- Real numbers only; state the as-of date AND the spot rate(s) used (rates move intraday — a stale rate
  misstates everything).
- **Net, not gross** — offset same-currency assets and liabilities before sizing risk; report gross legs
  only to show the offset.
- Base currency = MMK; state every FC amount in original currency AND MMK-equivalent.
- **Monetary items only** for transaction FX risk — inventory and fixed assets aren't remeasured to spot;
  don't mix translation of non-monetary items into the open position.
- Sensitivity is a scenario, not a forecast — label the assumed rate move as an assumption, never a prediction.
- Never fabricate a rate or a position to flatten the exposure; a large unhedged short is the finding.

## Output shape
- A net-position table: currency × (FC assets, FC liabilities, net position, MMK-equivalent, hedged, unhedged).
- KPI tiles: largest net exposure, total unhedged MMK-equivalent, P&L impact of a −10% MMK move.
- A tornado/bar of P&L impact across ±5%/±10% rate scenarios per currency.
- For a file, hand off to `excel-workbook` (exposure + sensitivity model) or `pdf-report` / `dashboard-pro`.

## Worked example
> **"What's our USD exposure if the kyat weakens 10%?"** The group is net short USD 4.2m: USD cash 0.8m +
> USD AR 1.0m − USD AP 2.4m − a USD 3.6m import loan = −4.2m. At 3,300 MMK/USD that's ~13.9bn MMK of short
> exposure, only USD 1.5m of it hedged by forwards → USD 2.7m unhedged. A 10% MMK depreciation costs
> ~USD 0.42m ≈ 1.4bn MMK on the unhedged leg. **Decision:** the group is exposed to a weakening kyat through
> imports and the USD loan; hedge or pre-buy USD for the near-term import and loan-service flows, or match
> more USD revenue against them. State the spot rate used. Feed the loan leg from `debt-schedule`.

## Related
- `debt-schedule` — foreign-currency facilities are a large part of the short position.
- `cash-position` — the FC cash balances that net into the exposure.
- `what-if-scenario` — stress the rate move through P&L and covenants.
