---
name: web-analytics
when: on_intent
description: Digital / e-commerce web traffic analysis for City Holdings' online store and marketplace — sessions, traffic sources, bounce, and engagement by channel and device. Pick it for "web traffic", "sessions", "where does our traffic come from", "bounce rate", "engagement", "which channel sends the best visitors".
version: 1
scope: org
category: Digital
when_to_use: >
  ON INTENT when the user asks about website/marketplace traffic, sessions, traffic sources
  (organic/paid/social/direct/referral), bounce rate, or engagement/time-on-site. Needs a
  web sessions/events table (session id, timestamp, source/medium, device, landing page, pages
  viewed, session duration). Produces a traffic + engagement read by source and device with a
  quality verdict — which channels send visitors that actually stay and convert.
---

# web-analytics

Traffic is the top of every digital funnel — but a session is only worth something if the visitor engages. For City Mart's online store and the marketplace, this skill separates raw volume from quality: how many sessions, where they came from, and whether they bounced or engaged. It tells the team whether a soft sales week was a traffic problem (fewer sessions) or a quality problem (traffic held but engagement fell), and which acquisition channel deserves more budget.

## The method
1. **Dedupe sessions.** Count DISTINCT session ids, not events or page hits. One visitor across two visits = two sessions; one visit with 8 page views = one session. State the window.
2. **Sessions by source/medium.** Group by channel — organic search, paid search, social, direct, referral, email. Share of sessions = channel sessions ÷ total sessions.
3. **Bounce rate** = single-page (or non-engaged) sessions ÷ total sessions, per channel. A bounce = arrived and left without a second interaction.
4. **Engagement.** Avg pages per session = page views ÷ sessions; avg session duration = total engaged seconds ÷ sessions. Optionally engagement rate = 1 − bounce rate.
5. **Quality read.** Cross traffic volume with engagement + downstream conversion: a channel can be high-volume/high-bounce (cheap junk traffic) or low-volume/high-engagement (a channel to scale). Segment by device (mobile vs desktop vs app-web) — mobile bounce is usually higher.

## Interpretation rules (guardrails)
- **Real numbers only; dedupe sessions.** Never quote traffic off raw event rows; state the date range and timezone (Myanmar MMT). Bot/internal traffic must be filtered or flagged.
- **Attribute correctly.** Use the recorded source/medium; do not re-attribute after the fact. "Direct" often hides untagged campaigns — call it out rather than crediting it.
- **Volume ≠ value.** A channel's session share means nothing without its bounce/engagement and its conversion downstream. Rank channels on quality, not just count.
- **Minimum sample.** Need ≥ ~500 sessions in a channel-device cell before quoting a bounce rate; thin cells are noisy — aggregate.
- **Currency is MMK.** When you tie a channel to revenue, state amounts in MMK for the stated period.

## Output shape
- **Traffic KPIs:** total sessions, users, bounce %, avg pages/session, avg duration — plus period-over-period change.
- **Source table:** source/medium · sessions · share % · bounce % · pages/session · conversion % (if available).
- **Device split:** mobile / desktop / app-web sessions and bounce.
- **So-what:** which channels to scale vs fix. Hand off to `dashboard-pro` for an interactive traffic view, or `excel-workbook` / `pdf-report` for the pack.

## Worked example
> **City Mart online store, last 30 days.** 420,000 sessions: organic 38%, paid social 24%, direct 20%, email 10%, referral 8%. Overall bounce 46%. Paid social bounces at **63%** with 1.6 pages/session, while email bounces at **28%** with 4.1 pages/session and the highest checkout rate.
> **Decision:** paid-social volume is real but low-quality — the landing page and audience are mismatched; fix the landing experience before adding spend. Email is small but the best-engaging channel — grow the list and cadence. The traffic isn't the problem this month; paid-social quality is.

## Related
- `ecommerce-funnel` — follow these sessions down to view → cart → checkout → purchase.
- `digital-campaign` — tie paid traffic back to spend and ROAS.
- `conversion-rate-optimization` — turn engaged sessions into orders.
