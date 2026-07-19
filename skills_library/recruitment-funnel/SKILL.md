---
name: recruitment-funnel
when: on_intent
description: Recruitment funnel analysis for City Holdings HR (~8,000 staff) — applicant→screen→interview→offer→hire conversion by stage, plus source quality (which channels deliver hires, not just applications). Shows where candidates fall out and which sources are worth the spend.
version: 1
scope: org
category: HR
when_to_use: >
  ON INTENT when the user asks about the recruitment funnel, applicant-to-hire conversion, drop-off between
  stages, offer acceptance, or which sourcing channel/agency works. Data needed: an applicant/requisition table
  (candidate id, requisition, source, stage, stage dates, outcome). Output: stage conversion %, source-quality
  ranking, and the leaking stage — PII-safe, aggregate only.
---

# recruitment-funnel

City Holdings hires across City Mart/Ocean stores, City Care pharmacies, Seasons kitchens and Pahtama/Premium
distribution — thousands of applications a year through job boards, walk-ins, referrals and agencies. A flat
"we hired 300 people" number hides the expensive truth: which stage rejects the most candidates and which source
delivers hires versus noise. This skill reads the applicant record to show real stage-by-stage conversion and
which channels are worth the recruiter time and agency fee.

## The method

1. **Build the funnel.** Count distinct candidates reaching each stage: Applied → Screened → Interviewed →
   Offered → Hired. A candidate counts at a stage if they reached it OR any later stage (monotonic funnel).
2. **Stage conversion.** `stage_conv_% = reached_next / reached_this × 100` for each step, plus overall
   `applied→hire = hires / applicants × 100`. Report both the per-stage rate and the cumulative pass-through.
3. **Offer acceptance.** `offer_accept_% = hires / offers × 100` — a low rate here is a comp/candidate-experience
   problem, not a sourcing one; keep it separate from earlier drop-off.
4. **Source quality.** Per source: applicants, hires, `applied→hire %`, and offer-accept %. Rank by hire yield,
   not application volume — a board that floods 500 applicants for 2 hires is worse than a referral at 20→6.
5. **Leaking stage.** Flag the stage with the lowest conversion vs the funnel's own median; name it with the
   candidate count lost, so HR fixes the screen or interview step that is actually bleeding candidates.

## Interpretation rules (guardrails)

- **Aggregate only — PII care.** Never surface a named candidate or a cut so small it identifies one. Suppress
  any source/requisition group with fewer than 5 candidates before ranking, and say so.
- **Real numbers only; state the period + requisition scope.** A funnel for one month of retail-cashier reqs is
  not the group hiring rate — label the window and roles.
- **Volume ≠ quality.** Rank sources by hire yield and offer-accept, never by raw application count.
- **Separate the acceptance leak.** Declined offers mean something different from failed screens — don't blend.
- **In-flight candidates aren't rejections.** Exclude still-open applications from conversion denominators or
  the later stages look artificially leaky.
- **NULL source/stage never wins.** Unmapped rows are a data gap, excluded from source ranking, not a "top channel".

## Output shape

- **KPIs:** total applicants, hires, applied→hire %, offer-accept %.
- **Tables:** stage funnel (count + conversion) · source-quality ranking (applicants/hires/yield/accept).
- **Charts:** funnel bar, source-yield ranked bar. Hand off to `dashboard-pro` for the funnel view,
  `excel-workbook` for the source table.
- **So-what:** the one leaking stage and the one under-performing source, each with the candidate count.

## Worked example

> **City Holdings HR — Q2 retail hiring, City Mart + Ocean stores.**
> 4,120 applicants → 1,850 screened → 610 interviewed → 340 offered → **298 hired** (applied→hire **7.2%**,
> offer-accept **87.6%**). The leak is **screen→interview at 33%** (610 of 1,850) — recruiters are over-screening
> retail applicants against head-office criteria. By source: employee **referrals 210→64 (30.5% yield)** beat
> **Agency-B 900→41 (4.6%)** at a fraction of the cost. **Decision:** loosen the retail screen rubric and shift
> Agency-B spend into a referral bonus; lifting screen→interview to 45% adds ~70 interviews/quarter. (Sources < 5
> candidates suppressed.)

## Related

- `time-to-hire` (skill) — how long each of these stages takes; pairs with the drop-off view.
- `headcount-planning` (skill) — the demand that sets how many hires the funnel must deliver.
- `dashboard-pro` (skill) — renders the funnel + source-quality board.
