---
name: customer-churn
when: on_intent
description: Measure sales/CRM customer churn — lost ÷ total accounts — and surface at-risk accounts before they leave, so City Holdings' distribution and trade-sales teams (Pahtama, Premium) protect the outlet and key-account base that revenue depends on.
version: 1
scope: org
category: Sales
when_to_use: >
  ON INTENT when the user asks "what's our churn rate", "which customers are we losing / at risk", "retention
  by segment", "accounts that stopped ordering", "revenue churn vs logo churn", "why do outlets drop off".
  Needs: per-account order/purchase history with dates and value (MMK), segment/channel/territory, and a
  defined active window. Produces: churn rate (count and revenue), an at-risk account list with reasons, a
  retention view by segment, and the save/win-back action.
---

# customer-churn

For a distribution and trade-sales business, the outlet and key-account base IS the revenue engine — an outlet that quietly stops reordering is lost margin that no new-logo push fully replaces. This skill measures how fast City Holdings is losing accounts (and revenue), and — more useful — flags the accounts drifting toward churn while there's still time to save them, so the field team intervenes before the relationship is gone rather than after.

## The method
1. **Define churn.** Pick an activity window (e.g. no order in 90/120 days = churned) or contract lapse; `churn rate = churned accounts ÷ active accounts at start of period`. State the window — it defines everything.
2. **Count vs revenue churn.** Report BOTH logo churn (accounts) and revenue churn (MMK lost); losing many tiny outlets ≠ losing one big distributor — the revenue view catches the second.
3. **Retention by segment.** `retention = 1 − churn`; slice by channel, region, tier, product; new vs tenured accounts churn differently.
4. **At-risk scoring.** For still-active accounts, flag early signals: falling order frequency/value vs their own baseline, lengthening gaps, dropped SKUs, unresolved complaints/returns. Rank by revenue-at-risk (MMK).
5. **Diagnose & act.** Per at-risk account, name the signal and the save move (visit, credit fix, stock/lead-time fix, re-price); per churned cohort, the systemic reason to fix.

## Interpretation rules (guardrails)
- Real numbers only, MMK; state the **period** and the exact churn window/definition — different windows give different rates, so be explicit.
- **Exclude duplicates and seasonal/dormant-by-design accounts** (an outlet that only buys pre-festival isn't churned in the off-season); never fabricate an order gap.
- Count churn and revenue churn can diverge sharply — always show both and lead with the one that answers the question.
- At-risk must be relative to the account's OWN baseline — a low-frequency account isn't at risk just for being low-frequency; a normally-weekly account gone quiet 3 weeks is.
- New-account churn (never repeated) is an onboarding problem, not retention — separate it.
- Don't call an account churned on one missed cycle; require a sustained gap.

## Output shape
- **Headline:** churn rate (logo and revenue, MMK) + count of at-risk accounts and their revenue-at-risk.
- **Table:** at-risk accounts — last order, baseline vs recent order value/frequency, revenue-at-risk (MMK), signal.
- **Chart:** churn/retention trend; at-risk revenue by segment (hand to `visualization-builder`).
- **So-what:** the save list ranked by MMK-at-risk and the fix per account; win-back offers → `cross-sell-upsell`, coverage gaps → `territory-analysis`, exec brief → `pdf-report`, tracker → `excel-workbook`.

## Worked example
> **User:** "What's our outlet churn this quarter and who's about to drop off?"
>
> Logo churn **7.4%** (118 of 1,590 outlets), but revenue churn only **3.1%** — mostly small outlets. However **22 mid-tier outlets** are at-risk: ordering fortnightly historically, now silent 5–6 weeks, **MMK 96M** combined revenue-at-risk; common signal = they dropped the Premium detergent SKU after a stock-out.
>
> **So what:** the headline logo churn is low-value noise, but MMK 96M of mid-tier revenue is quietly walking over a stock-out — send reps to those 22 outlets this week with the SKU back in stock and a make-good, before the 90-day line makes them churned. Feed the stock-out cause to the supply team.

## Related
- `cross-sell-upsell` (skill) — win-back and re-expansion offers for at-risk accounts.
- `rfm-segmentation` (skill) — recency/frequency scoring that underpins the at-risk flag.
- `territory-analysis` (skill) — whether churn clusters in an under-covered territory.
