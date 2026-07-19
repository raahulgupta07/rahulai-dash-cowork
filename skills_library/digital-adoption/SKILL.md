---
name: digital-adoption
when: on_intent
description: Digital adoption tracking for City Holdings — the share of orders and customers that are digital, and the adoption curve over time by segment and store catchment. Pick it for "digital adoption", "% digital orders", "share of digital", "adoption curve", "how fast is digital growing", "digital penetration", "digitally active customers".
version: 1
scope: org
category: Digital
when_to_use: >
  ON INTENT when the user asks about digital adoption/penetration, the % of orders or customers
  that are digital, the adoption curve/trend, or which segments/catchments adopt fastest. Needs
  orders/customers tagged digital vs store over time (with segment/catchment/customer id).
  Produces a digital-penetration KPI, an adoption curve, and a segment/catchment adoption ranking
  with the laggard and leader flagged.
---

# digital-adoption

Digital adoption is City Holdings' strategic scoreboard — the share of the business that has moved to online and app, and how fast that share is climbing. This skill measures penetration (of orders, revenue, and customers), plots the adoption curve, and shows which customer segments and store catchments are ahead or behind. It turns "digital is growing" into a rate and a trajectory, so leadership can tell an S-curve taking off from one that's stalling, and target the segments where adoption is stuck.

## The method
1. **Penetration ratios.** Digital order share = digital orders ÷ total orders; digital revenue share = digital MMK ÷ total MMK; digitally-active share = customers with ≥1 digital order ÷ all active customers. Report all three — order-share and revenue-share differ when digital baskets differ.
2. **Adoption curve.** Plot digital share by month/quarter. Read the shape: accelerating (early S-curve), linear, or plateauing. Compute the growth rate (pts/quarter), not just the latest level.
3. **First-time digital.** New digitally-active customers per period = the adoption inflow; net of any reverting-to-store-only = the real curve driver.
4. **Segment & catchment ranking.** Digital share by customer segment (age band, City Rewards tier, urban/rural) and by store catchment. Rank leaders and laggards; the gap is the addressable headroom.
5. **Project cautiously.** If a trajectory is needed, fit a simple trend/S-curve to the actual points and state it's an estimate with a range — never a single confident number.

## Interpretation rules (guardrails)
- **Real numbers only; state period; dedupe customers.** Penetration off actual tagged orders/customers only; a customer counts once as digitally-active regardless of order count. State the window (MMT).
- **Order share vs revenue share.** Don't quote one as the other — digital baskets often differ from store; report both and note the gap.
- **Curve shape over point level.** A single "X% digital" is nearly useless without the trend and rate; always show the trajectory.
- **Adoption ≠ loyalty.** A first digital order is adoption, not retention — pair with `app-usage`/`cohort-retention` before claiming customers "went digital for good".
- **Projections are estimates.** Any forward number carries a range and assumptions; don't fabricate a precise future share.

## Output shape
- **Penetration KPIs:** digital order %, digital revenue %, digitally-active customer %, plus pts change vs prior period.
- **Adoption curve:** digital share by period with the growth rate and shape read (accelerating/linear/plateau).
- **Segment/catchment ranking:** segment · digital share % · growth · headroom — leader and laggard flagged.
- **So-what:** the segment/catchment to target for adoption and whether the curve needs a new push. Hand off to `dashboard-pro`, `online-vs-offline` for the value question, or `pdf-report`.

## Worked example
> **City Holdings, trailing 8 quarters.** Digital order share rose 7% → **16%** (≈ +1.1 pts/quarter, still accelerating); digital revenue share **19%** (digital baskets run larger). Digitally-active customers **23%** of the base. Leaders: Yangon urban, City Rewards Gold (31% digital). Laggard: rural catchments (6%) and 55+ segment (5%).
> **Decision:** the curve is climbing, not plateauing — keep investing, but the headroom is concentrated in rural catchments and older customers where adoption is 5–6%. A blanket digital push wastes budget on already-digital urban Gold members; target laggard segments with assisted onboarding and BOPIS in rural catchments. Report the revenue-share (19%) alongside order-share (16%) so the larger digital basket isn't lost.

## Related
- `online-vs-offline` — whether that digital share is additive or substitutive.
- `app-usage` — whether adopters stick (DAU/MAU, retention).
- `omnichannel` — how adopters combine digital with store.
