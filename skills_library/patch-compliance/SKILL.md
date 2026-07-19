---
name: patch-compliance
when: on_intent
description: Patch compliance analysis for City Holdings corporate IT — patched % against the applicable estate, missing critical patches, and patch aging across stores POS, servers, and endpoints. Shows which systems are exposed because a fix exists but isn't applied.
version: 1
scope: org
category: IT
when_to_use: >
  ON INTENT when the user asks about patch compliance, patched %, missing/outstanding patches, critical patch
  backlog, or patch aging by system or site. Data needed: a patch state log (asset/system, patch id, severity,
  released date, applicable flag, status installed/missing/failed, installed date, site). Output: patched % of the
  applicable estate, missing-critical count, and patch aging ranked by system with the worst-covered named.
---

# patch-compliance

A patch is a fix City Holdings already owns — the exposure only exists because it isn't applied. An unpatched
critical on a store POS server or an ERP host is a self-inflicted risk with a known remedy. This skill reads the
patch state against the applicable estate to show what's covered, what critical fixes are still missing, and how
long systems sit unpatched — so the patch effort closes the widest, oldest, highest-severity gaps first.

## The method

1. **Patched %.** `patched_% = patched_assets / applicable_assets × 100` per patch or per system. The denominator
   is APPLICABLE assets only (a patch for a product not installed doesn't count) — using total assets understates
   compliance and misleads.
2. **Missing criticals.** Count assets MISSING a critical/security patch that has been released past its target
   window. This is the exposure headline — a known fix, not applied.
3. **Patch aging.** `age = today − patch_released_date` for missing patches; bucket against the patch SLA per
   severity (critical 7d, high 30d). An old missing critical outranks a fresh one.
4. **Failed patches.** Separate MISSING (never attempted) from FAILED (attempted, errored) — failures need a
   different fix (compatibility, reboot) than a scheduling gap.
5. **By system + site.** Patched % per system and site; rank ascending by exposure contribution (missing-critical
   count × exposure) so a big low-covered estate outranks a tiny perfect one. Name the worst.

## Interpretation rules (guardrails)

- **Real numbers only.** Never assume an asset is patched without a confirmed installed state/scan; unreported
  assets are "unknown", excluded from the numerator with the exclusion stated — don't inflate the %.
- **Denominator = applicable only.** Patched % against the whole estate (including non-applicable assets) is
  wrong — scope to assets the patch applies to and state it.
- **State the period + patch window.** Compliance depends on the target window per severity — state it so the %
  is reproducible.
- **Missing vs failed, separated.** They have different remedies; blending them hides the compatibility problem.
- **Findings, not blame.** Attribute to systems and sites, never to admins. A NULL system/site never ranks — flag
  the reporting gap.

## Output shape

- **KPIs:** overall patched %, missing-critical count, criticals past SLA, failed-patch count.
- **Tables:** patched % by system · missing criticals by site · patch aging buckets · failures by cause.
- **So-what:** the system/site to patch first, its oldest missing critical, and the exposure it closes.
- Hand off to `dashboard-pro` for the coverage view, `excel-workbook` for the missing-patch line-list.

## Worked example

> **Corporate IT — patch compliance, monthly.**
> Overall patched **91.3%** of applicable assets, but the store POS estate sits at **78%** with **62 assets
> missing a critical released 21 days ago** (past the 7-day SLA) — the exposure headline, concentrated in two
> regions whose maintenance window keeps slipping. Separately, 40 servers show FAILED (not missing) patches from a
> reboot dependency. **Decision:** force the overdue POS-region maintenance window to clear the aged missing
> criticals, and schedule the reboot to clear the failed-server patches — closes the widest and oldest exposure
> first.

## Related

- `security-posture` (skill) — the vulnerabilities these patches remediate.
- `change-management` (skill) — the maintenance windows patching runs in.
- `asset-inventory` (skill) — the applicable-asset base for the denominator.
