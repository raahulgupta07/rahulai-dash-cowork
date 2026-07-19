---
name: roadmap-prioritization
when: on_intent
description: Score and rank City Holdings product/R&D initiatives by value versus effort — RICE and a value/effort matrix — so Seasons NPD and own-brand roadmaps back the highest-return ideas first. Pick it for "prioritize the roadmap", "RICE score", "value vs effort", "which initiatives first", "what should we build next".
version: 1
scope: org
category: Product
when_to_use: >
  ON INTENT when the user asks to prioritise initiatives, rank a roadmap/backlog, or decide
  what to do next by value vs effort. Needs a list of initiatives with value and effort inputs
  (initiative, reach, impact, confidence, effort; or value + effort estimates). Produces a
  RICE-ranked (or value/effort-quadrant) roadmap with a do-now / defer / drop call.
---

# roadmap-prioritization

Every product and R&D team has more ideas than capacity. Prioritisation replaces "loudest voice wins" with a transparent score so City Holdings' Seasons NPD and own-brand roadmaps spend scarce development effort on the highest-return initiatives first. This skill scores each initiative by value against effort — using RICE where the inputs exist, a value/effort matrix otherwise — and turns a flat backlog into a ranked, defensible sequence.

## The method
1. **Gather the inputs per initiative.** Reach (how many customers/stores/SKUs affected per period), Impact (effect size when reached — a 0.25–3× scale), Confidence (0–1, evidence strength), Effort (person-months or dev-weeks). State units and keep them consistent.
2. **RICE score.** **RICE = (reach × impact × confidence) ÷ effort** — higher = do first. Rank descending. Where reach/impact aren't quantifiable, fall back to a value (1–5) × strategic-fit and a value/effort quadrant.
3. **Value/effort quadrants.** Plot value vs effort → **Quick wins** (high value / low effort — do now), **Big bets** (high/high — plan), **Fill-ins** (low/low — maybe), **Money pits** (low value / high effort — drop).
4. **Sanity-check with money.** Where value is monetisable, express expected value in MMK (e.g. reach × margin per unit) so the score ties to the P&L, not just points.
5. **Sequence under capacity.** Rank by score, then draw the line at available effort (person-months) — the roadmap is the ranked list that fits capacity, with defers explicit.

## Interpretation rules (guardrails)
- **Real, sourced estimates — in MMK where value is monetised.** Don't fabricate reach/impact/effort; a guessed input must be flagged low-confidence, which the score already penalises.
- **Confidence is the honesty dial.** A high RICE built on confidence 1.0 with no evidence is a red flag — keep confidence honest and show it.
- **Effort must be real capacity.** Person-months from the team that will build it, not optimism; understated effort inflates every score.
- **Score informs, it doesn't decide.** A strategic must-do (compliance, a Seasons flagship) can override rank — say when you override and why.
- **Re-score, don't set-and-forget.** Estimates drift as evidence arrives; a roadmap is re-ranked each planning cycle, not frozen.

## Output shape
- **Ranked table:** initiative · reach · impact · confidence · effort · **RICE** · (expected value MMK) · quadrant.
- **Roadmap cut:** the line where cumulative effort meets capacity — above = do-now, below = defer.
- **Quadrant view:** quick wins / big bets / fill-ins / money pits.
- **So-what:** the sequenced do-now / defer / drop call. Hand off to `dashboard-pro` for an interactive matrix, or `excel-workbook` / `pdf-report` for the planning pack.

## Worked example
> **Seasons NPD roadmap, 6 initiatives, capacity = 14 person-months this cycle.**
> *Resealable snack pack* RICE = (30,000 × 1.5 × 0.8) ÷ 4 = **9,000** (quick win). *New chili-lime line* = (18,000 × 2 × 0.5) ÷ 6 = 3,000. *App re-order shortcut* = (42,000 × 1 × 0.7) ÷ 3 = **9,800**. *Premium gift tin* = (4,000 × 1.2 × 0.6) ÷ 8 = 360 (money pit). Cut line after re-order shortcut + resealable pack + chili-lime = 13 person-months.
> **Decision:** do the app re-order shortcut and resealable pack now (top RICE, low effort), fund chili-lime, defer the gift tin (money-pit rank), and feed the funded ideas into `new-product-pipeline`.

## Related
- `new-product-pipeline` — where prioritised initiatives enter the stage-gate funnel.
- `innovation-metrics` — the revenue payoff the roadmap is optimising for.
- `what-if-scenario` — stress-test value/effort assumptions before committing the sequence.
