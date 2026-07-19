---
name: csat-nps
when: on_intent
description: Computes CSAT and NPS from customer service survey responses, tracks the trend, and surfaces the drivers behind the score — the loyalty pulse for City Holdings customer service across City Mart, City Care, call center, and online.
version: 1
scope: org
category: Customer Service
when_to_use: >
  ON INTENT when the user asks about satisfaction, CSAT, NPS, promoter/detractor split,
  "how happy are our customers", score trend, or what's pulling the score up/down.
  Needs a survey table (rating or 0–10 recommend score, channel/store, date, optional
  comment); produces the headline score, its trend, and the top drivers.
---

# csat-nps

CSAT and NPS are the two numbers leadership reads first — they proxy loyalty and reputation for every City Holdings touchpoint. A slipping NPS at City Care pharmacies or the call center is an early warning that churn and bad word-of-mouth are coming. This skill turns raw survey rows into an honest, trended score with the drivers that explain it, so the business acts on cause, not just the number.

## The method

1. **Scope the survey.** Confirm the rating scale (CSAT often 1–5 or a 0–100 %; NPS is a 0–10 "how likely to recommend"). State the period and channel/store filter before computing anything.
2. **CSAT** = satisfied responses ÷ total responses × 100. "Satisfied" = top-2-box (4–5 on a 1–5 scale). Report the denominator.
3. **NPS** = %promoters − %detractors, where promoters score 9–10, detractors 0–6, passives 7–8 (excluded from the difference but kept in the base). Range −100…+100.
4. **Trend** — compute the score per month (or week) over the window; report direction and the delta vs the prior period.
5. **Drivers** — segment the score by channel, store, product category, or agent; rank the segments by gap-to-average and by volume. Where comments exist, hand the text to `voice-of-customer` for theme drivers.

## Interpretation rules (guardrails)

- **Real numbers only.** Compute from the actual survey rows; never invent a plausible-looking score. State the period and the response count.
- **Minimum sample.** Do not report a segment score below ~30 responses — label it "low sample, indicative only". A store with 4 surveys is noise.
- **NPS is a difference, not an average.** Never average the 0–10 scores and call it NPS; use the promoter/detractor split.
- **Response bias.** Note the response rate — a 3% response skewed to the angry or the delighted is not the customer base. Flag it, don't hide it.
- **PII care on comments.** Never surface names, phone numbers, or membership IDs from free-text; aggregate to themes.

## Output shape

- **Headline:** one line — CSAT %, NPS value, period, response count, and the trend arrow vs prior period.
- **Trend chart:** score by month with the promoter/passive/detractor mix.
- **Driver table:** segments ranked by gap-to-average (worst and best), each with its own sample count.
- Hand off to `dashboard-pro` for the CX board, `pdf-report` for the monthly review, `excel-workbook` for the raw segment table.

## Worked example

> **Q2 City Care pharmacy NPS, 1,284 responses.**
>
> **NPS +34 (CSAT 82%), down 6 pts vs Q1.**
> - Trend: steady at +40 Apr–May, dropped to +26 in Jun.
> - Drivers: waiting time at 3 high-traffic branches drove detractors 12%→21%; prescription-ready SMS promoters held at 48%.
> - **So what:** the June slide is a queue problem at named branches, not a product problem — staff those 3 branches at peak and re-survey in July.

## Related

- `voice-of-customer` (skill) — theme the comment text behind the score.
- `customer-feedback` (skill) — broader survey synthesis and sentiment.
- `retention-analysis` (skill) — does a low NPS segment actually churn?
