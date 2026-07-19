---
name: policy-management
when: on_intent
description: Maintain City Holdings' internal policy inventory — ownership, version, review-due date and attestation coverage — and surface which policies are stale, un-owned or under-attested. Pick this for "policy inventory", "which policies are due for review", "attestation coverage", or "are our policies current".
version: 1
scope: org
category: Legal
when_to_use: >
  ON INTENT when the user asks about the group's internal policies — the inventory, review cycle,
  ownership, or staff attestation/acknowledgement coverage. Needs a policy register (policy, owner,
  version, effective date, review cycle, last review, attestation records) and headcount for coverage.
  Produces a policy inventory with review-due and attestation-coverage reads — a governance-hygiene read,
  NOT legal advice on policy content.
---

# policy-management

A policy only protects the group if it's current, owned, and the people it governs have actually
acknowledged it. The risk is quiet: a code-of-conduct two years past its review date, an anti-bribery
policy 60% of staff never attested, a policy with no named owner. This skill keeps City Holdings' policy
inventory honest — what exists, whether it's in-date, who owns it, and how many people have signed — so
"we have policies" becomes "42 policies, 7 overdue for review, anti-bribery attestation at 61%".

## The method
1. **Inventory the policies** — each policy, its owner, current version, effective date, and review cycle
   (e.g. annual / biennial). Note the category (conduct, finance, HR, data, HSE, procurement).
2. **Compute review-due** — last-review-date + review-cycle vs today → in-date / **due-soon** / **overdue**.
   Review lead time default 60 days; bucket overdue by **≤90 / 91–180 / >180 days** past due.
3. **Measure attestation coverage** — for policies requiring acknowledgement, attested staff / in-scope
   staff = coverage %. Flag below the target threshold (default 95%); a mandatory policy (anti-bribery,
   conduct) below target is a HIGH flag.
4. **Find the orphans** — policies with no owner, no review date, or no attestation record where one is
   required. An un-owned or undated policy is a governance gap in itself.
5. **Rank by risk** — mandatory/high-consequence policies that are overdue or under-attested first.

## Interpretation rules (guardrails)
- Real policies, dates and attestation counts only; **never fabricate a review date, a version, or a
  coverage figure**. Exclude staff genuinely out of scope from the denominator, and say so.
- **State the as-of date**; review-due and coverage move as time passes and staff join/leave.
- Distinguish **overdue-for-review** (content may be stale) from **under-attested** (content is fine, people
  haven't signed) — different fixes (re-review vs re-circulate).
- This is **governance hygiene, NOT legal advice** — whether a policy's *content* is adequate or compliant
  is a legal/subject-matter review, out of scope here; flag "content review needed", don't judge the content.
- Coverage never rounds up past a real gap — 94.9% is "below the 95% target", not "≈compliant".

## Output shape
- **Policy inventory:** each policy → owner, version, effective date, review-due status, attestation %.
- **Action list:** overdue-for-review + under-attested (mandatory first) → owner + recommended step.
- **Orphans:** policies with no owner / no review date / no attestation record.
- **So-what:** the 1–3 high-consequence policies to re-review or re-circulate now.
- Hand off to `pdf-report` (governance memo) / `excel-workbook` (the register) / `dashboard-pro`.

## Worked example
> **"Which policies need attention?"** 42 policies: **7 overdue for review** (incl. the **Anti-Bribery &
> Corruption policy 14 months past its annual review — HIGH**, mandatory) and **anti-bribery attestation at
> 61%** of 1,900 in-scope staff (target 95%, **HIGH**). Data-Privacy policy un-owned since a leaver
> (orphan). **Finding + action:** re-review and re-issue the ABC policy and run an attestation campaign to
> close the 34-point gap; reassign the Data-Privacy policy owner this week. Governance-hygiene read — a
> legal content review of the ABC policy is a separate step.

## Related
- `regulatory-compliance` — the external obligations these internal policies operationalise.
- `risk-register` — where a stale mandatory policy registers as a control weakness.
- `data-privacy` — the privacy-policy and consent cousin of this inventory.
