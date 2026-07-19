---
name: balance-sheet-review
when: on_intent
description: Review balance-sheet accounts for the controllership close at City Holdings — period-over-period movements, aged sub-ledger items, provision adequacy, and sanity checks that each balance is supported. The "is every balance-sheet line real and supported" skill.
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks to review the balance sheet, explain a balance movement, check
  aged receivables/payables/inventory, test provision adequacy (bad debt, obsolescence, accruals),
  or sanity-check that BS balances are supported. Needs the current + prior balance sheet, the
  aging/sub-ledger detail, and the reconciliation status; produces a reviewed BS with flagged
  movements, aged items, and provision gaps.
---

# balance-sheet-review

The balance sheet is a stock of balances that must each be *real and supported* at the close — a
reconciliation ties it to source, but review asks the next question: does the movement make sense,
are the sub-ledger items collectible/payable/usable, and are the provisions adequate? An
overstated receivable, an understated bad-debt provision, or a suspense balance that never clears
misstates net assets. For City Holdings this runs per entity before the balances roll into
consolidation. Accuracy matters because the balance sheet carries forward — an error here becomes
next period's opening problem.

## The method

1. **Movement scan.** For each BS line: `Δ = current − prior`, `%Δ = Δ / prior`. Flag unexpected
   moves — a big swing, a wrong-direction move, or a control/suspense account that should be ~0 but
   isn't. Explain each material movement with a driver.
2. **Aging test.** For receivables, payables, inventory, and other sub-ledger balances, bucket
   0–30 / 31–60 / 61–90 / 90+. Aged items (AR > 90d, stock > 180d, GRNI/accruals carried > 60d) are
   review findings.
3. **Provision adequacy.** Compare each provision to its exposure: bad-debt provision vs aged AR,
   obsolescence provision vs slow/expired stock, accruals vs known unbilled costs.
   `coverage = provision / exposure` — under-provision is a P&L understatement waiting to hit.
4. **Support / sanity checks.** Every material balance should be backed by a cleared reconciliation.
   Suspense and clearing accounts should net to (near) zero at close; deferred/prepaid balances
   should amortise on schedule; PP&E should move only by additions − disposals − depreciation.
5. **Rank the findings** by potential misstatement (MMK), not by line size.

## Interpretation rules (guardrails)

- Real numbers only — read balances, aging, and prior period from actuals; state period, entity,
  currency (MMK). Never estimate a provision the ledger doesn't support without labelling it an
  estimate.
- A balance is only "reviewed" if it's supported: an unreconciled or non-zero suspense account is a
  finding regardless of how small the movement looks.
- Aging is a finding, not a footnote: AR > 90 days is a collectibility/provision issue even if total
  AR moved little.
- Don't confuse a reconciliation (ties to source) with a review (balance is *right*) — a balance can
  reconcile and still be uncollectible.
- Flag data gaps (no aging report, prior period missing) and never fabricate a driver or a balance.

## Output shape

- **Review header:** period · entity · # lines reviewed · # flagged movements · # under-provisioned.
- **Movement table:** line · current · prior · Δ · %Δ · driver / flag.
- **Aging + provision panel:** aged buckets per sub-ledger, provision vs exposure with coverage %.
- **So-what:** the balances most likely misstated, with the MMK exposure, called out first.
- Hand off to `account-reconciliation` for any unsupported line, `excel-workbook` for the review
  pack, `pdf-report` for the BS review memo; feed sign-off to `month-end-close`.

## Worked example

> **User:** "Review CH Retail's June balance sheet."
>
> **12 lines reviewed · 3 flagged · 1 under-provisioned.**
> - Trade receivables 1,480,000,000 (+18% vs May) — driver: slower collections; **210,000,000 MMK is
>   90+ days** yet bad-debt provision is only 60,000,000 → coverage 29% of aged AR, **under-provisioned
>   by ~150,000,000**.
> - Suspense account holds 4,200,000 at close (should be 0) — unsupported, clear before lock.
> - Inventory +9% with 120,000,000 aged > 180 days → obsolescence provision to test.
> - **Action:** top up the bad-debt provision, clear suspense; all amounts MMK.

## Related

- `account-reconciliation` (skill) — ties each reviewed balance to its source.
- `financial-statement-prep` (skill) — produces the balance sheet this reviews.
- `diagnostic-why` (skill) — drills into the driver behind a flagged movement.
