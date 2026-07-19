---
name: risk-register
when: on_intent
description: Maintain City Holdings' enterprise/legal risk register — each risk scored likelihood × impact, with owner, mitigation and status — and surface the top residual risks and the ones without adequate mitigation. Pick this for "our top risks", "risk heatmap", "which risks aren't mitigated", or "risk register review".
version: 1
scope: org
category: Legal
when_to_use: >
  ON INTENT when the user asks about the risk register, top risks, risk scoring, a heatmap, or mitigation
  coverage across legal/compliance/operational risks. Needs a risk log (risk, category, owner, likelihood,
  impact, mitigation, residual score, status). Produces a scored register with a heatmap and a
  gap/mitigation read — a risk-management view, NOT legal advice or an assurance opinion.
---

# risk-register

A risk register is only useful if it's scored consistently and the scores drive attention. The failure
mode is a spreadsheet of 200 risks all coloured amber, owned by no one, mitigations "in progress" for two
years. This skill scores City Holdings' risks on a single likelihood × impact scale, separates inherent
from residual, and surfaces the ones whose mitigation doesn't cover their exposure, so "here's our risk
list" becomes "top 8 residual risks, 3 with no effective mitigation, 2 un-owned".

## The method
1. **Normalise each risk** — a clear risk statement (cause → event → consequence), category (legal,
   compliance, financial, operational, reputational), and a named owner. Merge duplicates.
2. **Score likelihood × impact** — each on a fixed scale (default 1–5). **Risk score = likelihood ×
   impact** (1–25). Score **inherent** (before controls) and **residual** (after mitigation) separately —
   residual is what drives action.
3. **Band the residual score** — **Low 1–6 / Medium 8–12 / High 15–25** (bands stated, applied
   consistently to every risk — no eyeballing colours).
4. **Assess mitigation** — for each risk, is the mitigation adequate, partial, or absent, and is it done vs
   planned? A High residual risk with absent/planned-only mitigation is the top-signal finding.
5. **Rank and heatmap** — order by residual score; plot the L×I heatmap; flag the top residuals, the
   un-mitigated, the un-owned, and any inherent-vs-residual gap that's suspiciously large (over-claimed
   mitigation).

## Interpretation rules (guardrails)
- Real, consistently-scored risks only; **never fabricate a score, an owner, or a mitigation**. If a risk
  isn't scored, it's "unscored" (a finding), not Low.
- **State the as-of date** and the scale used — a 4/5 means nothing without the scale definition.
- Score **residual, act on residual** — don't let a strong-sounding mitigation drop a risk to Low unless the
  mitigation is *done and evidenced*; planned mitigation doesn't reduce residual risk yet.
- This is **risk management, NOT legal advice or assurance** — likelihood/impact are informed judgements to
  be validated with owners; the skill structures and surfaces them, it doesn't certify them.
- Rank by residual score × velocity — a fast-emerging Medium can outrank a static High; note movement since
  last review.

## Output shape
- **Scored register:** each risk → category, owner, likelihood, impact, inherent score, residual score,
  band, mitigation status.
- **Heatmap:** L×I grid with risk counts/ids per cell.
- **Gap list:** High/Medium residuals with absent or partial mitigation; un-owned and unscored risks.
- **So-what:** the top residual risks and the un-mitigated ones needing an owner decision.
- Hand off to `pdf-report` (board risk memo) / `excel-workbook` (the register) / `dashboard-pro` (heatmap).

## Worked example
> **"Show our top risks and where mitigation is weak."** 84 risks scored. Top residual: **"Trading-licence
> suspension at flagship retail entity"** — likelihood 3 × impact 5 = **15 (High)**, mitigation *planned
> only* (**gap**); **"Supplier breach litigation"** residual 16 (High), partially mitigated; a data-privacy
> risk scored 12 (Medium) but **un-owned**. Inherent-vs-residual gap on one operational risk looks
> over-claimed (5×5→4 with no evidenced control). **Finding + action:** assign owners and firm up mitigation
> on the licence and data-privacy risks before the next board review; validate the over-claimed control.
> Risk-management view — judgements to confirm with owners, not an assurance opinion.

## Related
- `regulatory-compliance` / `litigation-tracking` — sources of legal and compliance risks in the register.
- `policy-management` — control weaknesses that surface as risks here.
- `data-privacy` — privacy-specific risks that also live in this register.
