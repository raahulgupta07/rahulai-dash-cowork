---
name: cold-chain
when: on_intent
description: Cold-chain / temperature-excursion monitoring — breaches by location, affected stock, and spoilage risk for City Care pharmacy (vaccines, insulin, cold-store meds) and Seasons bakery (chilled/frozen goods).
version: 1
scope: org
category: Operations
when_to_use: >
  ON INTENT when the user asks about temperature excursions/breaches, fridge or freezer alarms,
  which locations went out of range, what stock was affected, spoilage or cold-chain risk, or
  whether a batch is still safe to sell/dispense. Needs temperature-log readings (sensor/location,
  timestamp, temp) + the storage spec range + what stock sits in each unit. Produces a breach list
  by location, affected-stock value, and a quarantine/dispose/monitor action list.
---

# cold-chain

For City Care, vaccines, insulin and many biologics lose potency — silently — once they leave their
2–8°C (or frozen) window; dispensing a heat-damaged vaccine is a patient-safety failure that the
printed expiry date will never reveal. For Seasons, a chiller that drifts warm overnight spoils cream
fillings and chilled dough into a food-safety and write-off event. This skill reads the temperature
logs, finds every out-of-range excursion, ties it to the stock that was in that unit at that time, and
quantifies what must be quarantined — so nobody sells or serves compromised product.

## The method

1. **Define the safe window per unit** — each storage unit has a spec (pharmacy fridge 2–8°C; vaccine
   freezer −25 to −15°C; bakery chiller 0–5°C; blast freezer ≤ −18°C). Never assume a single range for
   all units; join each sensor to its declared spec.
2. **Detect excursions** — an excursion = a run of readings where `temp` is outside `[min, max]`.
   Record start, end, `duration_minutes`, peak deviation, and `mean_kinetic_temperature` over the run.
3. **Apply the tolerance rule** — a brief door-open spike ≠ a spoilage event. Use the product's allowed
   excursion (e.g. vaccine: cumulative time-out-of-range budget; chilled food: >2h above 5°C = discard).
   Classify each excursion `WITHIN-TOLERANCE · REVIEW · BREACH`.
4. **Tie to affected stock** — for each BREACH, list the batches stored in that unit during the window
   → `qty × unit_cost` = value exposed. Pharmacy: also list SKU + batch for recall/quarantine records.
5. **Coverage check** — flag sensors with GAPS in the log (dead sensor, missed reading interval). A
   silent fridge is a risk, not a pass — an un-monitored window can hide a breach.

## Interpretation rules (guardrails)

- **Temperature is safety-critical — never guess or interpolate across gaps.** A logging gap is
  reported as UNMONITORED, never assumed in-range. State the monitored period explicitly.
- **Regulatory note (pharmacy).** A confirmed cold-chain BREACH on vaccines/biologics triggers
  quarantine-and-assess per FDA Myanmar / GDP rules — the affected batches are held, not sold, pending
  a stability call. Surface breaches with SKU + batch + window so the pharmacist can act and document.
- **Duration and severity both matter.** 8.5°C for 5 minutes ≠ 14°C for 6 hours — always report
  duration and peak, not just "went out of range".
- **Right spec per unit.** Applying a chiller range to a freezer (or vice-versa) manufactures false
  breaches — confirm each sensor's declared spec before scoring.
- **A breach is a location+time event, not a product defect.** Frame it around the unit and the window,
  then the stock that happened to be inside.

## Output shape

- **KPIs:** #BREACH excursions · #locations affected · MMK stock value exposed · #sensors with log gaps.
- **Tables:** excursion log (unit, spec, start, end, duration, peak, class); affected-stock per breach
  (SKU/batch, qty, MMK); unmonitored-window list.
- **Charts:** temperature trace vs safe band for the flagged unit (line with shaded range); breaches by
  location (bar).
- Hand off a cold-chain incident record to `pdf-report` / `docx-report` (compliance/QA sign-off), or
  `dashboard-pro` for a live fridge-monitor board.

## Worked example

> **City Care — central cold-store, breach review week of 2026-07-06:**
> Fridge CS-03 (spec 2–8°C) read 11–13°C from 22:10 to 04:45 (6h35m, peak 13.2°C) after a compressor
> fault — a BREACH well past the vaccine excursion budget. Stock in CS-03 during the window: 320 doses
> across 3 vaccine batches + 40 insulin pens, **MMK 6.4M at cost**. Two other units showed brief
> door-open spikes to 9°C for < 4 minutes → WITHIN-TOLERANCE. Sensor CS-07 had no readings 01:00–07:00
> (UNMONITORED — battery flagged).
> **Action:** quarantine all CS-03 batches now, raise a stability-assessment record per FDA Myanmar,
> do NOT dispense pending the call; replace the CS-07 sensor battery and back-verify that unit.

## Related

- `batch-expiry` (skill) — a cold-chain breach shortens usable life ahead of the printed expiry date.
- `wastage-analysis` (skill) — spoilage confirmed as write-off after a breach.
- `data-quality-audit` (skill) — check temperature-log completeness/sensor coverage before trusting a "clean" week.
