# MyFastRx pricing: source of truth (updated Dec 20, 2026)

This file overrides every older price in the ad docs (HANDOFF, UGC_PLAYBOOK, STORYBOARD_UGC, PLAN_*). Checked against
the live page https://www.myfastrx.com/weight-loss/plans/ on Dec 20, 2026: it matches.

## Compounded Semaglutide

| Plan      | Billed upfront | Per month | Saving vs 1-month |
|-----------|---------------:|----------:|------------------:|
| 1 month   | $89            | $89       | –                 |
| 3 months  | $198           | $66       | $69               |
| 6 months  | $372           | $62       | $162              |
| 12 months | $696           | $58       | $372              |

## Compounded Tirzepatide

| Plan      | Billed upfront | Per month | Saving vs 1-month |
|-----------|---------------:|----------:|------------------:|
| 1 month   | $129           | $129      | –                 |
| 3 months  | $297           | $99       | $90               |
| 6 months  | $534           | $89       | $240              |
| 12 months | $948           | $79       | $600              |

## What every plan includes (approved claims)

- Same price regardless of dosage.
- No membership fees or hidden fees.
- No subscriptions or automatic billing.
- Provider review and shipping included.
- Medication delivered directly to the customer's door.

## Rules for ad copy

- "Starting at $58/mo" (Semaglutide) and "Starting at $79/mo" (Tirzepatide) are 12-month equivalents: always pair them
  with the plan and the upfront total, e.g. "$58/mo with a 12-month plan · $696 billed upfront".
- The month-to-month prices are $89 (Semaglutide) and $129 (Tirzepatide). They are regular prices, **not** an
  introductory or first-month offer: drop "first month" and "Introductory offer" wherever they appear.
- **Retired:** $69 first month, code MY70 / "$70 auto-applied", $139/mo and $199/mo regular prices, and
  "$129 first month" for Tirzepatide. Don't use them in new work.
- "Compounded" stays in the main on-screen product name; disclaimers are unchanged.

## Finished ads that show retired prices

These show "$69 first month" or "$129 first month · Introductory offer" and need a new price card / end card before
they run again (sources: `glp1-glass/tools/vid*-edit.py`, `endcard-v2.py`, `endcard-v3.py`, `car-rant-edit.py`,
`vid7-screens.py`, `src/ugc/static_a/scene.mjs`, `src/v*/`). The NAD+ reels (`nad-reel/`, "$99/mo with a 3-month plan")
are a different product and are not affected.
