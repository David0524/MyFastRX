# Brief: "New pricing" Meta video ads (client, Dec 20, 2026)

Two 15-20 s ads, each in 9:16, 4:5 and 1:1 (6 MP4s). Pricing is the hero; price on screen within 2 s, sound off.

- **Video 1 "Wait... $58?!"**: authentic UGC. A new woman, about 40-50, attractive and relatable, in a bright modern home
  with natural light. Surprised, excited, not overacted. Starts on her speaking, no intro logo. Lines:
  "Wait... GLP-1s starting at just $58 a month?!" / "That's for Semaglutide. And Tirzepatide starts at just $79!" /
  "And the best part? Same price at any dose. No membership fees." / "Delivered right to your door." /
  "Tap below to see if you qualify."
- **Video 2 "GLP-1 Prices Just Dropped"**: premium commercial, female VO, bold type, realistic 3D vials, built in code
  (three.js). Lines: "GLP-1 prices just dropped!" / "Semaglutide starting at just $58 a month." / "Tirzepatide
  starting at just $79 a month." / "Same price at any dose. No membership fees. Delivered to your door." /
  "See if you qualify today at MyFastRx."
- **End card (both):** GLP-1 WEIGHT LOSS · Semaglutide Starting at $58/mo · Tirzepatide Starting at $79/mo · Select
  multi-month plans · ✓ Same Price at Any Dose ✓ No Membership Fees ✓ Delivered to Your Door · SEE IF YOU QUALIFY ·
  MyFastRx.com. Held 3 s+.
- **Disclaimer, exact, visible throughout:** "MyFastRx does not manufacture medications. Product appearance and labeling
  may vary. Compounded medications are not FDA-approved. Prescription required. Results may vary."
- **Never:** 12-month plans, upfront amounts, "monthly equivalent", coupon codes, before/after, guarantees, pounds lost,
  "no automatic billing", long intro branding, MyFastRx branding on vials.
- **Vials:** realistic glass, white label with blue accents, drug name + Rx symbol, no dose, no maker, consistent design.

## Decisions (client, Dec 20, 2026)
- **Price wording stays exactly as the brief** ("Starting at $58/mo" / "$79/mo" + "Select multi-month plans"), no
  plan-length or upfront qualifier. (We flagged the FTC/Meta risk; the client chose this.)
- **"Compounded" stays** in the on-screen product names and on the vial labels.
- **A new model (host 3)** for Video 1, cast with the Round 0 method in `CASTING_NEW_HOST_2026-11.md` (real UGC creator
  frames as structure only). Casting runs in its own session.
- **Quality bar (client):** everything built in code gets full effort, no shortcuts; music must be far better than
  past numpy-synthesised beds; every design choice is backed by researched references (`../research/`).

## Decisions after research (Dec 20, 2026; client: "I'll trust your judgment")
- **"GLP-1 PRICES JUST DROPPED!" stays.** Substantiation on file in our notes: Semaglutide was $139/mo month-to-month and
  $79/mo on the 12-month plan (Oct 8, 2026), Tirzepatide $199/mo (Oct 2026); now $89/$58 and $129/$79.
- **Vials:** no MyFastRx mark and no real manufacturer's look (FDA Nov 24, 2026 letters cited platform logos on vials).
- **Never in copy:** brand drug names, "same active ingredient", "generic", "clinically proven", "FDA-approved/registered".
- **Safe zones (9:16, Meta):** text clear of top 14%, bottom 35%, 6% each side; see `../research/01_ad_references.md`.
- **Vials render in Blender Cycles** (three.js for previz); see `../research/02_3d_vials.md`.
- **Higgsfield models:** stills via Nano Banana 3 vs GPT Image 2.6 bake-off; talking head via Seedance 2.6 (1080p) vs
  Higgsfield Intone, driven by a pre-recorded exact-script voice track; Sync Lipsync 3 for word fixes.
- **Video 2 has no on-camera person** (client, Dec 20: "go with your recommendations"): VO + type + 3D vials only, as
  briefed, so the two ads stay distinct (person-led vs product-and-price).
- **Higgsfield access:** via the official CLI (`@higgsfield/cli` 1.2.2, signed in, workspace selected). Seedance 2.6 isn't
  offered to this account by the CLI: use **Seedance 2.5** (480p drafts at 3 cr/s, finalize the chosen take at 1080p,
  16 cr/s). Nano Banana 3 = 0.75 cr, GPT Image 2.6 high 2k = 2 cr. Plan shows "standby": jobs may be refused.
