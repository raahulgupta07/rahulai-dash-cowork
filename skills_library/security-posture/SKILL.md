---
name: security-posture
when: on_intent
description: Security posture analysis for City Holdings corporate IT — open vulnerabilities by severity, exposure and remediation aging, and a weighted risk score across stores POS, ERP, network, and cloud. Shows where the real risk sits, not just the raw finding count.
version: 1
scope: org
category: IT
when_to_use: >
  ON INTENT when the user asks about vulnerabilities, security exposure, risk score/posture, remediation aging,
  or critical/high findings by system. Data needed: a vulnerability/finding log (finding id, CVSS/severity,
  asset/system/site, discovered date, status open/remediated, remediated date, exposure internet-facing flag).
  Output: open findings by severity, remediation aging vs SLA, and a weighted risk score ranked by system.
---

# security-posture

City Holdings' attack surface spans internet-facing store systems, ERP holding financial data, and cloud
services. A raw count of findings tells you nothing — one critical on an internet-facing POS server outweighs a
hundred lows on an internal test box. This skill weights findings by severity and exposure to show where real
risk concentrates, how long criticals stay open, and which systems drive the score — so remediation effort goes
to the exposure that actually matters.

## The method

1. **Open findings by severity.** Count OPEN findings split Critical/High/Medium/Low (by CVSS band). Track open,
   not total — a remediated critical is closed risk.
2. **Exposure weighting.** Multiply severity weight by exposure (internet-facing > internal > isolated). A
   critical on an exposed store system scores far above the same critical on an air-gapped host.
3. **Remediation aging.** `age = today − discovered_date` for open findings; compare against the remediation SLA
   per severity (e.g. critical 7d, high 30d). Count and age SLA breaches — an old critical is the headline risk.
4. **Weighted risk score.** `risk_score = Σ (severity_weight × exposure_factor × age_factor)` per system, rolled
   to a group score. One comparable number over time, driven by real findings — not a vanity count.
5. **Rank + attribute.** Name the systems with the highest weighted score and the oldest open criticals; that pair
   is the remediation priority list.

## Interpretation rules (guardrails)

- **Real numbers only.** Never assume a finding is remediated without a remediated date/rescan; unverified closes
  stay open in the score — don't inflate posture with unconfirmed fixes.
- **Severity × exposure, never raw count.** A count of findings misleads; always weight by severity and internet-
  facing exposure and state the weighting scheme so the score is reproducible.
- **State the period + scan coverage.** A low score on a partial scan is false comfort — state what was in scope;
  unscanned systems are "unknown", not "clean".
- **Age is risk.** An open critical past SLA is worse than a fresh one — weight by age and headline the oldest.
- **Findings, not blame.** Attribute to systems and exposure, never to admins. A NULL system/severity never ranks
  — flag the data gap. Report findings; do not include exploit detail.

## Output shape

- **KPIs:** open criticals, criticals past SLA, weighted risk score (vs last period), internet-facing exposure count.
- **Tables:** open findings by severity × system · remediation aging vs SLA · risk score ranked by system.
- **So-what:** the system to remediate first, its oldest open critical, and the score reduction it delivers.
- Hand off to `dashboard-pro` for the risk view, `pdf-report` for a security review.

## Worked example

> **Corporate IT — security posture, monthly.**
> **31 open criticals**, of which **9 are past the 7-day SLA** — 6 sit on internet-facing store POS gateways, so
> they dominate the weighted risk score even though internal systems have more findings by count. Group risk score
> rose 12% on the exposed criticals aging. **Decision:** emergency-patch the 6 exposed POS-gateway criticals this
> week (highest severity × exposure × age), then the remaining SLA breaches — this cuts the weighted score more
> than clearing all the internal lows combined.

## Related

- `patch-compliance` (skill) — the patching that remediates most of these findings.
- `incident-analysis` (skill) — security incidents when exposure is exploited.
- `change-management` (skill) — the emergency changes remediation requires.
