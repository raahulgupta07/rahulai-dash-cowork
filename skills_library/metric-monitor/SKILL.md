---
name: metric-monitor
description: Set up proactive watching — "alert me if X drops", "watch churn", "tell me when we cross target", "keep an eye on Y". Define a metric + a threshold/anomaly condition so the platform can surface a movement BEFORE the user asks. Turns the agent from reactive (answers when asked) to proactive (tells you when it matters). Pairs the scheduling + anomaly primitives already in the platform.
version: 1
scope: org
category: Analytics
when_to_use: >
  Trigger on monitoring intent: "alert me / notify / watch / keep an eye on / tell me when /
  let me know if / flag when X crosses/drops/spikes". Also offer proactively after a
  diagnostic or recommend-actions turn ("want me to watch this so you don't have to check").
---

# metric-monitor

Descriptive/diagnostic answer only when asked. This skill makes an insight **come to you** —
"success rate crossed below 60%, driven by Digital" arrives without anyone opening the app.
The rung that shifts the agent from reactive to proactive.

## The method

1. **Define the watch precisely:** the metric (governed definition via `resolve_metric`),
   the condition (threshold crossed, % change beyond a bound, or statistical anomaly), the
   cadence (daily / weekly / on-refresh), and the audience (who gets the alert).

2. **Choose the trigger type:**
   - **Threshold** — fires when the metric crosses a fixed line ("success rate < 60%").
   - **Delta** — fires on a move beyond a band ("week-over-week change > ±10%").
   - **Anomaly** — fires when a point breaks the expected range (reuse the
     `anomaly-detection` method: z-score / IQR on the recent series).

3. **Register it** using the platform's scheduling + delivery primitives (scheduled tasks +
   the insight daemon / notifier). Persist the watch as a decision (see `decision-memory`).

4. **When it fires, don't just alert — explain.** A good alert already includes the WHY:
   run `diagnostic-why` at fire time so the notification says "crossed 60%, driven by
   Digital −12 pts", not just "crossed 60%". Ship the insight, not the raw event.

## Interpretation rules (guardrails)

- **Threshold with hysteresis.** Don't fire on every wobble across the line — require the
  condition to hold (e.g. 2 consecutive periods) to avoid alert spam.
- **Anomaly needs a baseline.** Enough history for the expected range to be meaningful;
  otherwise everything looks anomalous.
- **One alert, with cause.** Bundle the number + the top driver; never fire a bare number.
- **Respect scope + cadence.** Governed metric, per-user/org audience, and a sane frequency —
  a daily alert on a monthly metric is noise.
- **Let it be turned off.** Every watch is cancellable; state how.

## Output shape (on setup)

- **Confirmation:** the metric · condition · cadence · who's alerted, in one line.
- **What fires:** an example of the alert they'll receive (with the WHY).
- **Manage:** how to change or cancel it.

## Worked example

> **User:** "Alert me if the success rate drops below 60%."
>
> **Answer:**
> **Watching: success rate < 60%, checked on each data refresh, alerting you.**
> With hysteresis (must hold 2 periods) so a single dip won't spam you.
> You'll get, e.g.: *"⚠ Success rate crossed to 58.4% (from 63.3%) — driven by Digital
> −12 pts. [see analysis]"* — the number AND the cause.
> Say "stop watching success rate" any time to cancel.

## Related

- `anomaly-detection` (skill) — the z-score/IQR method for the anomaly trigger type.
- `diagnostic-why` (skill) — run at fire time so the alert carries the cause.
- `decision-memory` (skill) — a watch IS a remembered decision.
- scheduled tasks + insight daemon + notifier — the platform delivery primitives.
