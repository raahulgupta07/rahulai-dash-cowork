---
name: ifrs-adjustments
when: on_intent
description: Build the IFRS / local-GAAP adjustment bridge for the City Holdings group statutory reporting/board cycle — IFRS16 leases, IFRS9 ECL, IFRS15 revenue and the rest — converting the local books to the group IFRS basis. Real ledger numbers only, MMK, each adjustment traceable.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to "convert local books to IFRS / IFRS16 lease adjustment / ECL provision /
  IFRS15 revenue adjustment / GAAP-to-IFRS bridge / group reporting adjustments". Data needed: local
  trial balance, lease register, receivables ageing, contract terms. Output: an adjustment schedule
  bridging local GAAP to IFRS with per-entry MMK impact, feeding statutory-reporting.
---

# ifrs-adjustments

The operating companies keep local (Myanmar GAAP) books; the group reports on IFRS. This skill builds the
bridge — the schedule of adjustments that converts each entity's local numbers to the IFRS basis before
consolidation. It matters because the board, lenders and any investor read IFRS results, and every
adjustment must be auditable back to a source (a lease, an ageing, a contract), not a manual plug.

## The method

1. **IFRS16 leases.** Capitalise operating leases: recognise right-of-use asset and lease liability = PV of
   future lease payments (discount at the incremental borrowing rate). Replace rent expense with
   depreciation + interest. Net P&L effect and the balance-sheet gross-up per entity.
2. **IFRS9 ECL.** Expected credit loss on receivables: ECL = exposure × probability of default × loss given
   default, by ageing bucket. Compare to the local specific provision; book the top-up as the adjustment.
3. **IFRS15 revenue.** Re-test recognition against the 5-step model — performance obligations, timing
   (point-in-time vs over-time), variable consideration. Adjust cut-off and deferred revenue.
4. **Other adjustments.** Deferred tax on each adjustment (temporary difference × tax rate), FX translation
   basis, fair-value / revaluation entries as applicable.
5. **Bridge & post.** Present local → adjustments → IFRS per line, each adjustment cross-referenced to its
   source schedule; total the P&L and equity impact.

## Interpretation rules (guardrails)

- **Real ledger numbers only, MMK, period stated** — each adjustment traces to a source document.
- **Every adjustment carries its deferred-tax effect** — don't book a pre-tax entry and forget the DTA/DTL.
- **State the assumptions** (discount rate, PD/LGD, useful lives) — these are judgements; flag them as estimates.
- **Never fabricate an adjustment amount** to hit a target; if data is missing, mark it open.
- **The bridge must foot** — local + Σ adjustments = IFRS on every line.

## Output shape

- **Adjustment schedule**: local → each IFRS adjustment (MMK, with source ref) → IFRS, per line and per entity.
- **P&L and equity impact summary** with deferred-tax effect.
- **Assumptions register** (rates, PD/LGD, judgements) flagged as estimates.
- Hand off to `statutory-reporting` (IFRS statements) and `disclosure-notes` (lease/ECL/revenue notes);
  schedules via `excel-workbook`.

## Worked example

> **City Holdings — GAAP-to-IFRS bridge (extract), FY26, MMK:**
> **IFRS16:** capitalised 41 property leases → ROU asset **22.4bn**, lease liability **23.1bn**; local rent
> expense 5.6bn replaced by depreciation 5.1bn + interest 1.6bn → **PBT −1.1bn**, plus DTL 0.3bn.
> **IFRS9 ECL:** receivables 176.3bn, modelled ECL 4.2bn vs local provision 2.9bn → top-up **−1.3bn PBT**,
> DTA +0.3bn. **Net effect:** group PBT −2.4bn, equity −1.8bn after tax. Every entry ties to the lease
> register / ageing schedule. Discount rate 11.5% (IBR) — flagged as a key estimate.

## Related

- `statutory-reporting` (skill) — consumes this bridge to produce IFRS statements.
- `disclosure-notes` (skill) — the lease, ECL and revenue notes built on these adjustments.
- `account-reconciliation` (skill) — ties the local starting balances before adjustment.
