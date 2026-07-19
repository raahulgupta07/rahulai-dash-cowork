---
name: indirect-tax
when: on_intent
description: Analyse City Holdings' Myanmar commercial tax (CT) and specific goods tax (SGT) — output tax on sales vs input/offsettable tax on purchases, net payable or credit by company and period. Myanmar-tax tool. Pick this when someone asks "what's our commercial tax payable", "output vs input tax", "SGT", "net CT position", or "indirect tax by company".
version: 1
scope: org
category: Finance
when_to_use: >
  ON INTENT when the user asks about Myanmar commercial tax / CT / specific goods tax / SGT / output vs
  input tax / net indirect-tax payable or credit, for a company and period. Needs taxable sales with CT
  charged (output), purchases with offsettable CT (input), SGT-liable goods, and the applicable rates
  (MMK). Produces output tax, creditable input tax, and net CT/SGT payable per company.
---

# indirect-tax

Myanmar levies commercial tax (CT) on the sale of goods and services and specific goods tax (SGT) on
selected goods; for a retail/distribution group like City Holdings, CT flows through every sale and
purchase. The net a company remits is output tax charged on sales minus creditable input tax on purchases —
get the offset wrong and the group either overpays or under-declares. This skill nets the position per
company and period and flags where input credit is being lost.

## The method
1. **Output tax.** `Output CT = Σ taxable sales × CT rate` (state the rate; Myanmar's general CT rate has
   commonly been 5%, with different treatment for exempt/zero-rated and certain services). Segregate exempt
   and zero-rated sales — they carry no output tax.
2. **Input tax.** `Creditable input CT = Σ eligible purchases × CT rate`, counting only purchases where the
   credit is allowed (proper invoice, business use, not blocked/exempt). Blocked input is a cost, not a credit.
3. **Net CT.** `Net CT payable = Output CT − creditable input CT` per company/period; a negative = a credit
   carried forward, not a refund (unless refundable under the rule applied).
4. **SGT.** For specific-goods lines, `SGT = SGT-liable value × SGT rate` at the point the law taxes them;
   SGT generally sits outside the CT credit chain — treat it separately, don't net it against CT input.
5. **By company + reconcile** — CT is filed per entity; compare declared output/input to the ledger and to
   `tax-reconciliation`, and check the effective CT rate (output/sales) is sensible vs the exempt mix.

## Interpretation rules (guardrails)
- Real numbers only; state the period and the CT/SGT rates assumed (flag as an assumption — Myanmar rates,
  exemptions and creditability rules change; this is analysis, not tax advice — confirm current rules).
- **Only eligible input is creditable** — don't credit CT on exempt-use, blocked, or invoice-deficient
  purchases; over-crediting under-declares tax.
- Keep **exempt / zero-rated / standard** sales separate; applying the standard rate to exempt sales
  overstates output tax.
- **SGT is not CT** — don't fold SGT into the CT output/input netting; report it on its own line.
- Currency = MMK; net per legal entity per period (CT is filed by company), then a group summary.
- Never fabricate a sale, purchase, or credit to balance the return; an input-credit gap is the finding.

## Output shape
- A CT table: company × period × (taxable sales, output CT, eligible purchases, input CT, net CT payable).
- An SGT table where applicable (goods, SGT-liable value, rate, SGT due) shown separately.
- KPI tiles: group output CT, creditable input CT, net CT payable, input-credit utilisation %, SGT due.
- For a file, hand off to `excel-workbook` (CT/SGT working) or `pdf-report`.

## Worked example
> **"What's City Care's net commercial tax for the quarter?"** Standard-rated sales 6.0bn → output CT @5% =
> 300m; exempt sales 0.8bn carry none. Eligible purchases 4.2bn → input CT @5% = 210m, but 20m of that sits
> on exempt-use purchases and is blocked → creditable input 190m. Net CT payable = 300 − 190 = 110m MMK.
> **Decision:** the 20m blocked credit is a real cost — check whether those purchases can be re-attributed to
> taxable activity; otherwise it stays a cost. SGT on the group's SGT-liable lines is reported separately.
> Rates assumed CT 5% (confirm the current rate and exemption list).

## Related
- `tax-reconciliation` — reconciles CT/SGT filed vs booked vs paid.
- `pnl-consolidation` — the sales base that output tax is charged on.
- `effective-tax-rate` — indirect tax is separate from income-tax ETR; keep the two distinct.
