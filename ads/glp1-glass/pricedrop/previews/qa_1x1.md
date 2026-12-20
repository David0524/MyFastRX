# QA: Video 2 animatic 1x1

21/21 checks pass.

| check | status | detail |
|---|---|---|
| frame count | PASS | 540 frames (want 540) |
| duration | PASS | 18.000 s container, 18.000 s video |
| frame rate | PASS | 30/1 |
| resolution | PASS | 1080x1080 |
| pixel format / colour | PASS | yuv420p bt709 |
| audio track | PASS | temp click track |
| no black frames | PASS | min mean luma 27.0 |
| no one-frame flashes | PASS | [] |
| no static run > 3 frames | PASS | longest identical-looking run: 2 frames from f339 |
| metadata for every frame | PASS | 540 records |
| settled text inside the safe zone | PASS | safe box x 100-980, y 100-980 |
| minimum type sizes (phone scale) | PASS | benefit 60px = 21.7pt, cta 36px = 13.0pt, fine 30px = 10.8pt, headline 170px = 61.4pt, label 30px = 10.8pt, logo 56px = 20.2pt, price 106px = 38.3pt, price-part 38px = 13.8pt, qualifier 42px = 15.2pt |
| text contrast (WCAG, pixels under each run) | PASS | fine print, qualifiers and labels >= 4.5:1; large type >= 3:1 / minimum by role: benefit 3.8, cta 4.4, fine 6.5, headline 14.4, label 5.5, logo 15.4, price 3.8, qualifier 14.3 |
| exact disclaimer on every frame | PASS | "MyFastRx does not manufacture medications. Product appearance and labeling may vary. Compounded medications are not FDA-approved. Prescription required. Results may vary." |
| price always with "Starting at" + "Select multi-month plans" adjacent | PASS | checked on every frame a price is visible |
| first price readable by f45 (1.5 s) | PASS | $58/mo settled at f45 (1.50 s) |
| end card complete hold >= 3 s | PASS | 120 frames = 4.00 s from f420 |
| both vials shown more than once | PASS | {"sema": ["S1", "S2", "S4", "S5"], "tirz": ["S3", "S4", "S5"]} |
| banned copy absent (on-screen + VO + labels) | PASS | 51 strings scanned |
| hits on the 120 BPM grid (beat or 8th) | PASS | 11 hits checked |
| determinism (same frame twice -> identical hash) | PASS | {"0": ["dfcb9aff5eeb719d", "dfcb9aff5eeb719d"], "200": ["4689fc108d75db0c", "4689fc108d75db0c"], "450": ["5a9195d0b33fe8ad", "5a9195d0b33fe8ad"]} |
