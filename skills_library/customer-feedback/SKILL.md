---
name: customer-feedback
when: on_intent
description: Synthesizes customer feedback surveys into scores and sentiment — combining rating questions and free-text into one coherent read of how customers feel — for City Holdings customer service across stores, pharmacy, call center, and online.
version: 1
scope: org
category: Customer Service
when_to_use: >
  ON INTENT when the user asks to summarize a survey, "what did the feedback say", overall
  sentiment, survey results, question-level scores, or a combined read of ratings + comments.
  Needs a survey table (per-response ratings across questions, optional comment, channel/store,
  date); produces the score summary, sentiment, question drivers, and the headline takeaway.
---

# customer-feedback

A survey is only worth the action it drives. Raw response rows and a wall of comments don't tell City Holdings leadership what to do — a synthesis does. This skill reads a feedback survey end to end, combining the rating questions and the free-text into one honest picture of how customers feel and which question is pulling the experience up or down, so a store manager or the CX lead walks away with a clear next move that protects loyalty and reputation.

## The method

1. **Scope the survey.** State the period, channel/store, response count, and response rate. List the questions and their scales (top-2-box %, 1–5 mean, 0–10 recommend).
2. **Overall score** — the survey's headline metric (mean satisfaction or top-2-box %); if it carries a recommend question, compute NPS via `csat-nps`. Report the base.
3. **Question-level scores** — score each rating question; rank them to find the strongest and weakest drivers of the overall experience.
4. **Sentiment** — score the free-text negative/neutral/positive; report net sentiment overall and, where comments are rich, hand them to `voice-of-customer` for themes.
5. **Combine** — cross the weak questions with the negative themes; agreement between a low rating and a matching complaint is a confident finding.
6. **Segment & trend** — split by channel/store and compare to the prior wave; flag what moved.

## Interpretation rules (guardrails)

- **Real numbers only.** Compute every score from the actual responses; never fabricate a survey result. State the period, response count, and response rate.
- **Minimum sample.** Don't report an overall or per-store score below ~30 responses — label low-sample results indicative only.
- **Report the response rate, mind the bias.** A 3% response skewed to the delighted or the furious is not the customer base; say so rather than presenting it as fact.
- **Don't average different scales.** Keep 1–5, top-2-box %, and 0–10 NPS distinct; never blend them into one meaningless number.
- **Quote, don't invent.** Any comment surfaced must be a real, anonymized response — never a paraphrase into something not said.
- **PII care.** Strip names, phone numbers, and membership/prescription IDs from every quote; report in aggregate.

## Output shape

- **Headline:** overall score + NPS (if present) + net sentiment, period, response count and rate, trend vs prior wave.
- **Question table:** each rating question scored and ranked (strongest / weakest driver).
- **Sentiment + quotes:** net sentiment with 1–2 anonymized representative comments.
- **So-what:** the one weakest question/theme to act on, and where it concentrates.
- Hand off to `csat-nps` for the score deep-dive, `voice-of-customer` for comment themes, `dashboard-pro` / `pdf-report` / `excel-workbook` for delivery.

## Worked example

> **City Care in-store exit survey, June, 940 responses (11% response rate).**
>
> **Overall satisfaction 4.1/5 (top-2-box 79%), net sentiment +31 — flat vs May.**
> - Weakest question: "medicine was in stock" (3.4/5); strongest: "staff were helpful" (4.6/5). Negative comments echo it — theme "stock-out of chronic meds" at 14% of comments.
> - **So what:** the experience is a stock problem, not a service problem — staff scores are excellent. Fix chronic-med availability at the flagged branches; re-survey to confirm the stock question recovers.

## Related

- `csat-nps` (skill) — the CSAT/NPS score behind this survey.
- `voice-of-customer` (skill) — theme the free-text comments.
- `retention-analysis` (skill) — does low feedback predict who churns?
