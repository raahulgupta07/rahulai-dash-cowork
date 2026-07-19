---
name: insight-synthesis
description: Turn raw analytical output (tables, numbers, charts) into a clear business insight — the so-what, not just the what. Structures findings as: the finding, why it matters, the driver, and the recommended next step. The rung that separates a data dump from an insight.
version: 1
scope: org
category: Analytics
when_to_use: >
  Apply to the FINAL step of most analytical answers — after computing a result, before
  presenting it. Trigger words: "so what / what does this mean / give me the insight / bottom
  line". Especially when the raw output is a table the user would otherwise have to interpret.
---

# insight-synthesis

A table is not an insight. "Success rate is 63.3%, Digital 68%, Phone 55%" is data;
"we're leaving conversions on the table by under-investing in Digital" is an insight. This
skill makes that leap on every answer, so users get meaning, not homework.

## The method

Structure every finding as four moves:

1. **Finding** — the single most important thing the data says, in one sentence, with the
   number.
2. **Why it matters** — the business consequence. Tie it to a goal, a risk, or money.
3. **Driver** — what's behind it (from `diagnostic-why` if needed) — the cause, not just
   the correlation.
4. **So-what / next** — the recommended action or the next question to ask.

Rank multiple findings by impact; lead with the one that most changes a decision.

## Interpretation rules (guardrails)

- **One headline, not ten.** Surface the finding that matters most; don't list every cut.
- **Quantify the stakes.** "Digital converts 13pts higher" → "shifting 1,000 calls there
  ≈ +130 successes." Make the so-what concrete.
- **Insight ≠ recommendation without cause.** Ground the so-what in the driver; hand off to
  `recommend-actions` for a full plan.
- **Honest uncertainty.** If the finding is tentative (small n, noisy), say so — an
  overconfident insight is worse than a hedged one.

## Output shape

- **Headline insight:** finding + why it matters, one or two lines.
- **Because:** the driver.
- **So what:** the next step or decision, concrete.

## Worked example

> **Raw:** success by channel — Digital 68%, Email 61%, Phone 55%.
>
> **Insight:** **Digital converts 13 points higher than Phone, yet gets the least volume —
> our channel mix is working against us.**
> Because: Digital's shorter, self-served flow closes better (per driver analysis).
> **So what:** shifting ~1,000 Phone calls to Digital ≈ +130 successes/month. Want the plan?

## Related

- `diagnostic-why` (skill) — supplies the driver in step 3.
- `recommend-actions` (skill) — turns the so-what into a committed plan.
- `executive-summary-generator` (skill) — packages multiple insights for leadership.
