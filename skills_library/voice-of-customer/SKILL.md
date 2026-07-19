---
name: voice-of-customer
when: on_intent
description: Extracts themes and sentiment from unstructured customer feedback text — survey comments, reviews, chat transcripts, complaint notes — turning free-text into ranked, actionable themes for City Holdings customer service across stores, pharmacy, call center, and online.
version: 1
scope: org
category: Customer Service
when_to_use: >
  ON INTENT when the user asks "what are customers saying", themes in comments/reviews,
  common topics, sentiment of feedback, or wants free-text turned into categories. Needs a
  table of text feedback (comment, channel/store, date, optional rating); produces ranked
  themes with volume, sentiment, and representative (anonymized) quotes.
---

# voice-of-customer

Most of what City Holdings customers tell it arrives as free text — a survey comment, a City Mart review, a chat line, a pharmacy note. A number tells you the score moved; the text tells you why. This skill turns that unstructured voice into a ranked set of themes with sentiment, so leadership hears the customer in their own words and acts on the specific thing being praised or broken — protecting loyalty and reputation at the source.

## The method

1. **Scope and clean.** State the period, channel/store, and text source. Drop empty/near-empty comments, deduplicate, and note the text language mix (Myanmar/English) so nothing is silently dropped.
2. **Theme extraction** — cluster the comments into recurring topics (staff friendliness, price, stock availability, wait time, app usability, delivery…). Assign each comment to one or more themes; keep an "other" bucket small and honest.
3. **Theme volume** = comments in theme ÷ total comments. Rank descending — this is the Pareto of what customers talk about.
4. **Sentiment per theme** — score each comment negative/neutral/positive; report net sentiment (%positive − %negative) per theme, not just overall. A high-volume theme can be praise or pain.
5. **Representative quotes** — pull 1–2 short, anonymized quotes per top theme so the finding is grounded in real language.
6. **Cross-cut** — where a rating exists, split theme sentiment by channel/store to locate where a theme is worst.

## Interpretation rules (guardrails)

- **Ground themes in the actual text.** Every theme and quote must come from real comments in the data — never invent a theme or paraphrase a quote into something not said.
- **Volume and sentiment are two axes.** Report both; the priority is a theme that is both high-volume and negative, not the loudest single rant.
- **Minimum sample.** Don't report a theme or a per-store sentiment built from a handful of comments — label low-volume themes indicative.
- **Language and bias.** State the language mix and the response rate; a comment set skewed to the very angry/very happy is not the whole customer base.
- **PII care.** Strip names, phone numbers, membership/prescription IDs from every quote; report themes in aggregate.

## Output shape

- **Theme table:** ranked themes with volume %, net sentiment, and trend vs prior period.
- **Quote strip:** 1–2 anonymized representative quotes per top theme.
- **So-what:** the high-volume negative theme to act on, and where it concentrates.
- Hand off to `complaint-analysis` to Pareto the negative themes, `csat-nps` / `customer-feedback` for the score they explain, `dashboard-pro` / `pdf-report` for the review.

## Worked example

> **City Care pharmacy app reviews + survey comments, Q2, 2,650 comments.**
>
> **Top themes: prescription-ready SMS (28%, +71 net — praised), app checkout (19%, −38 net — pain), stock of chronic meds (14%, −22 net).**
> - Checkout pain concentrates on payment step; quote: "app freezes after I choose the wallet".
> - **So what:** the SMS feature is a loyalty asset — keep it; the checkout payment step is the highest-volume negative — fix the wallet handoff before it drags the app NPS.

## Related

- `complaint-analysis` (skill) — Pareto and root-cause the negative themes.
- `customer-feedback` (skill) — combine these themes with the survey scores.
- `csat-nps` (skill) — the score these themes explain.
