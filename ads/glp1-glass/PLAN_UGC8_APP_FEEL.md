# Video 8 plan: "Feels like an app" (Facebook; hybrid UGC + animation). Dec 5, 2026.

Client ask: part Higgsfield UGC, part animation. Pharma-ad human trust plus a modern, easy-signup company: "a SaaS feel with a
human touch". Sources reviewed: myfastrx.com (home, /weight-loss/special/, checkout step 1), CLIENT_BRIEF_GLP1_2026-10.md,
UGC_PLAYBOOK.md, HANDOVER.md, STORYBOARD_UGC.md, footage/gen/README.md (Videos 1-7), V8_10S_BRIEF.md.

## Decisions (client, Dec 5, 2026)
- **No Higgsfield generation for now.** Every UGC shot is a labelled blank slot in the Remotion cut until it's generated.
- **Prices:** keep the current ones (Semaglutide $69 lead). They will change soon, so all price and claim text lives in one
  file: `remotion/src/ugc8/offer.ts`.
- **Formats:** Facebook feed **4:5 leads**, 9:16 for Reels/Stories second; each laid out for its format.
- **"Takes like a minute"** in her mouth: OK.
- **Provider:** UI only (no AI clinician).
- **Hook test:** my call: **A (her, "felt like using an APP") vs B (launch-film type, then her)**. B tests the pure-SaaS
  opener against the human one, which is the real question of this ad. C (screen-first) is held back.
- **3D (client, Dec 5):** shots 2-3 become a real 3D phone with the camera moving on all three axes, rendered in Blender.
  See "3D phone shot" below.

## The idea in one line
**The technology sits in front, and real people stand behind it.** The animation is the product (clean glass UI, a 4-step
signup, taps and checkmarks: the SaaS half). The host is the friend who tried the site and tells you, in plain talk, that there's
a real licensed provider behind the screen (the human half). Each one hands off to the other, so neither runs long.

Why this mix works for this account:
- Meta's Reels research (PLAN_UGC5): slice-of-life people scenes 1.5x purchase intent; product + context 5.3x; brand and message
  in the first 5 s 1.7x. The UGC carries the first two; the UI carries the third.
- The site already speaks SaaS: "Healthcare, Simplified.", "Step 1 of 4", "Takes less than a minute", a clean blue design system
  (DM Sans, #3C83F6). We're showing the real flow, not inventing a tone.
- The client brief's concepts #3 (three steps), #7 (care from home) and #10 ("FAST start online") are the same idea; this
  combines them into one ad.

## Host, voice, look (reuse what's approved: no casting spend)
- **Host:** the Nov 4 host (`footage/ref/host2_v2_B1_4.png`), the one used in Videos 6 and 7. She's a presenter, never a patient.
- **Voice:** her Seedance on-camera voice; voice-overs are Seed Audio cloned from `vo/ugc/host2_voice_ref_oncamera.wav`, with a guard word.
- **Spoken spelling:** "GLP1" (singular), "My Fast R-X" + the "are ex" rule; she says "SIXTY-NINE DOLLARS" once.
- **Wardrobe:** plain, smooth, solid mid-tones; a small accessory change between locations (playbook section 0).
- **Animation style:** one look throughout, the site's own system: white/off-white glass cards, DM Sans, #3C83F6 blue, MyFastRx navy
  #001D45, "Step N of 4" progress. Liquid-glass panels (Glisse) on the brand gradient. **Glass never sits over her face.**

## Script v1 (~20 s at 1.15x + 3 s end card). Prompt spelling; captions use GLP-1 / MyFastRx
| # | She says | Picture | Source |
|---|---|---|---|
| 1 | "Okay, this is the first healthcare thing that actually felt like using an APP." | **AI UGC**, her desk, laptop open, phone in hand (hook, 1.5 s on her, then she glances at her phone). Headline from frame 1 above her head: **Healthcare, simplified.** | A-roll, new, 5 s |
| 2 | VO: "You start online. A few quick questions..." | **Anim** match-cut: her phone screen grows to fill the frame and becomes the glass UI. Step 1 of 4: state "Florida" (sample), name fields, a tap on Continue; the progress bar fills | Remotion |
| 3 | VO: "...pick your plan, and that's it." | **Anim** Choose your treatment: Compounded Semaglutide card, **Starting at $69 / Introductory offer**, a tap, a checkmark | Remotion |
| 4 | "Then a licensed provider actually reviews it. Like, a real person." | **AI UGC** back on her (the human beat). A small glass status card slides in beside her, never over her face: **Licensed provider review · In review** | A-roll, new, 5 s + Remotion overlay |
| 5 | VO: "And if they prescribe it, it ships to your door." | **B-roll** the white insulated mailer set on a doormat (reuse `v7_doorstep_720p`, 0 credits). A glass notification drops in: **Shipped · if prescribed** | Existing + overlay |
| 6 | "Compounded GLP1, starting at SIXTY-NINE DOLLARS. No membership fees." | **AI UGC**, location change: walking out the front door / front steps, phone in hand. Price chip: **Compounded Semaglutide · Starting at $69 · Introductory offer** | A-roll, new, 8 s |
| 7 | "Check if you qualify. Takes like a minute." | Same take; a glass CTA pill **Check if I qualify** pops (cursor tap) | (in #6) |
| — | — | **End card v3** (`tools/endcard-v3.py`): logo, Check if I qualify, MyFastRx.com, BBB badge, intro-offer disclaimer + "Prescription required. Subject to provider approval." 3 s, at 1x | Existing |

Two hook variants for testing (the body is shared, so each costs one 5 s clip, ~35 credits):
- **B, launch film:** 2 s of SaaS-launch kinetic type ("Introducing... a simpler way to start GLP-1 care") that snaps to her:
  "Okay, but what does that actually mean?" Pure-SaaS first frame; the human arrives at 2 s.
- **C, screen-first:** the hook is her thumb on the real site's first screen, with her voice over: "Sign-up took me less time
  than this video." Check with the client: the wording must stay true to the eligibility check, not the whole intake.

## Transitions (where the "hybrid" shows)
- **UGC to Anim:** her phone in shot; `tools/track-phone.py` finds the screen; the glass UI starts exactly on that quad and scales
  up to fill the frame (Screen-Studio-style push). It reads as falling into her phone.
- **Anim to UGC:** the last glass card shrinks into a status chip and docks beside her as she comes back on screen. The UI
  "stays with" the person.
- Cuts land on taps and checkmarks (sound: soft click + glass tick). Shots hold 2 s or more (house rule).

## 3D phone shot (shots 2-3): SUPERSEDED Dec 5 by the rebuild in `ads/ugc8/` (DIRECTION.md, README.md)
- **Model:** a generic modern smartphone built in code (`remotion/blender/phone_shot.py`): rounded aluminium frame,
  frosted back glass, a two-lens camera bump, punch-hole front camera, side buttons. Built ourselves on purpose: free
  phone models are dated or unclearly licensed, and a copied iPhone would carry Apple's trade dress (the brief: no Apple
  references).
- **Screen:** the signup flow itself (`UGC8-phone-screen`, 780x1688, 150 frames), mapped onto the display as an image
  sequence with a glass reflection over it. Sample data only.
- **Camera:** on a rig at the phone's centre, keyframed on X, Y and Z (pitch, yaw, roll) plus a dolly: low and angled on
  entry, square to the screen during the taps (frames ~45-115, so the UI reads), then rolling out the other side.
- **Look:** Cycles, Poly Haven studio HDRI (CC0) + teal and blue rim lights in brand colours, light depth of field,
  motion blur, transparent background. Remotion puts the brand backdrop and step labels behind and around it
  (`Phone3D.tsx`; `UGC8-hookA-3d-*` is the cut with it).
- **Cost:** free (CPU render). ~6 s a frame at half resolution here; full resolution ~4x that.

## References
- 3D device motion: Rotato's mockup video examples (the "Focus on floating" revolve), Screenhance's "same app, three
  motion styles" (back -> side -> screen reveal with a hold on the app), VideoBolt's Neumo Launch (clean SaaS launch).
- Assets: Poly Haven HDRIs (CC0). Alternatives if we ever want real-time 3D in Remotion: `@remotion/three`
  (React Three Fiber) and Remotion's `template-three` phone mockup (MIT), with `useOffthreadVideoTexture` for the screen.

## Build
- **Animation:** Remotion (`/remotion`), 1080x1920 and 1080x1350 versions laid out separately (not cropped). Glisse for the glass
  cards, buttons and progress; coded touch indicators for taps (snapcn components load Google Fonts on import, so they stay out of this cut). Screens use sample
  data only, in the checkout's look (as Video 7's `tools/vid7-screens.py` did).
- **Edit and finish:** the proven, client-approved chain. `tools/finish.py` (1.15x, end card at 1x),
  `tools/captions-social.py` (TikTok Sans word pills), `tools/music-upbeat.py` or `music-pop.py` (original bed), end card v3,
  −16 LUFS. New `tools/vid8-edit.py` modelled on `vid7-edit.py`.
- **Higgsfield:** Seedance 2.5 `omni_reference`, 720p, the locked static-camera prompt (STORYBOARD_UGC.md), her voice reference.
- **Fonts:** snapcn's font loader fetches Google Fonts at render time (fine on your machine, blocked in this sandbox). Point it at
  local DM Sans / Geist before the build.

## Credits (from our logs: Seedance 2.5 720p ≈ 7 cr/s; Nano Banana Pro 2 cr; Seed Audio 0.3 cr)
| Item | Cr |
|---|---|
| 2 new location stills (desk with a phone in hand, front door), 2 options each | 8 |
| A-roll: hook 5 s (35) + provider line 5 s (35) + closing 8 s (56) | 126 |
| VO clones (lines 2, 3, 5), 2 takes each | ~2 |
| Retake buffer (about one retake in two) | ~65 |
| **Total** (+35 for each extra hook variant) | **~135 base, ~200 with retakes** |
Gate A: the client approves the stills before any video spend. Gate B: the hook take, tested once, before the other clips.

## Compliance checklist (brief + site review)
- **"Licensed provider review"**, never "doctor approval": the site's "Get Approved by a Doctor" step can't go in the ad.
- **Leave these out:** "24-hour review" (still flagged for counsel), "Free express shipping" (the brief allows "Cold 2-day
  shipping" only once confirmed), and the site's "Food noise" / "Metabolic restoration" claims (clinical).
- **No testimonials:** none of the site's "DOWN 14 LBS" quotes, no "Verified customer" styling on the UI cards.
- **UI states never imply approval:** "In review" or "Reviewed by a licensed provider", not "Approved ✓". "Shipped" is always
  paired with "if prescribed".
- **Price:** "Starting at $69" + "Introductory offer" beneath every time it shows. No "/month", no MY70.
- **Fine print:** sample data only, no real patient info, AI-content label on in Meta.

## Questions for the client (blocking)
1. Product: **Semaglutide $69** (as written), Tirzepatide $129, or both (a twin costs only the price lines: one 8 s clip, ~56 cr)?
2. Formats: is Facebook feed **4:5** the lead and 9:16 for Reels/Stories second?
3. Is "Takes less than a minute" (the site's eligibility-check line) OK in her mouth as "takes like a minute"? Video 5 used it.
4. Provider on screen: keep the provider as UI only (recommended; no AI clinician), or does the client want an "Actor portrayal"
   provider shot?
5. Hooks: run A plus one test (B or C)?

Side note for the client: the offer page has a typo under the price boxes: "Same price **anyd** dose".
