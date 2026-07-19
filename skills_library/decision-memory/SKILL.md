---
name: decision-memory
description: Give answers continuity across sessions. When the user says "is this better than last time", "what did we decide", "how's the thing I flagged", or when a current metric relates to a past decision — recall the prior number/flag/decision and compare to now. Backs onto the `remember` / `recall` tools. Makes the agent feel like it has a memory, not a goldfish.
version: 1
scope: org
category: Documents
when_to_use: >
  Two triggers. (1) READ: "better than last month / last time / what did we decide / the
  one I flagged / update on X / still an issue?" → recall + compare. (2) WRITE: when the
  user makes a decision, flags a metric, or sets a target/threshold ("watch churn", "target
  70%", "let's revisit Digital next month") → remember it for next time. Fail silently if
  memory is unavailable — never block the answer.
---

# decision-memory

Descriptive tools answer each question cold. This skill remembers what the user flagged and
decided, so "success rate is 63.3%" becomes "**up from the 61.0% you flagged last month —
the Digital reallocation is working.**" Continuity turns answers into a relationship.

## The method

### On READ (compare to the past)
1. **Recall the relevant prior item** via the `recall` tool — the last value, flag, target,
   or decision for this metric/entity. Scope to this user/org.
2. **Compare to now.** Report the delta vs what they last saw or decided, and whether it
   moved toward or away from their intent (target hit? watch resolved? risk worse?).
3. **Close the loop.** If they flagged it "Watch", say whether it still warrants watching.

### On WRITE (capture for next time)
4. **Persist decisions/flags/targets** via the `remember` tool the moment they occur —
   a flagged metric, a set target, a "revisit next month", a chosen action. Store the
   metric, the value/threshold, the decision, and the date. Keep it short and structured.

## Interpretation rules (guardrails)

- **Only surface memory that's relevant.** Don't dump the whole history — recall the ONE
  prior item that relates to the current question.
- **Attribute movement carefully.** "Up from the 61% you flagged" is a comparison, not a
  claim that their action caused it — pair with `diagnostic-why` if they ask why it changed.
- **Respect scope + privacy.** Memory is per-user/org and governed; never leak one user's
  decisions to another.
- **Fail silent.** If nothing is remembered, answer normally — never say "I have no memory".
  A missing recall is a no-op, not an error.
- **Freshness.** Note how old the recalled item is ("last flagged 3 weeks ago") so a stale
  comparison isn't mistaken for current.

## Output shape

- **Then vs now:** the recalled value/decision → the current value → the delta.
- **Status:** target hit / watch resolved / risk worse / on track.
- **So-what:** one line tying it to their prior intent.

## Worked example

> **User:** "Is the success rate better than last month?"
> *(recall: user flagged 2025-05 success = 61.0% as "Watch")*
>
> **Answer:**
> **Yes — 63.3%, up 2.3 pts from the 61.0% you flagged last month.**
> The "Watch" you set on 2025-05 is trending the right way.
> **So what:** the Digital reallocation you discussed is showing up — worth confirming the
> driver, then deciding whether to keep watching or close it out.

## Related

- `remember` / `recall` (tools) — the persist + retrieve primitives this skill wraps.
- `diagnostic-why` (skill) — confirm WHAT changed since last time.
- `metric-monitor` (skill) — turn a "watch" into an automatic alert.
- `sense_maker` — the Watch/Act/Hold decision worth remembering.
