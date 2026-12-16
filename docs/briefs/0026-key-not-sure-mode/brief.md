# Key: a tested "not sure" mode
**Serial:** #0026 · **Created:** 2026-12-13 · **Author:** ifeelvoid@proton.me · **Depends on:** #0024, #0025

Approved by Alexander 2026-12-13 ("Yes, full scope"). The proposal text was written by the assistant.

## Outcome

When KeyFinder cannot tell two keys apart, it says so: it shows both keys and names the note that would decide between them. "Sure" calls must be measurably more often right than "not sure" calls before any public copy says KeyFinder "tells you when it isn't sure".

## Why now

- Alexander's post (2026-12-11) already says he is building a detector "that tells you when it isn't sure". Today KeyFinder shows one key plus a confidence colour that the app itself calls "an algorithm score, not measured accuracy".
- Community replies: one user reads the detector's notes and finds the root herself; another points out that the audio may not contain the note that separates two keys. Both describe this feature.

## What exists (checked 2026-12-13)

- The model gives a probability for each of the 24 keys. `ranked()` in `KeyModel.swift` finds the best and second-best key, returns only the best, and uses (best − second) as confidence. The runner-up key is computed and thrown away.
- Key-change windows (30 s) get the same treatment. The plug-in and the LIVE screen already show "pitch energy" (the three strongest notes).

## Scope

1. **Engine:** return the runner-up key and its probability next to the main key. The same in the C++ plug-in copy (parity must stay 246/246).
2. **"Not sure" rule:** one threshold on the margin. Below it, the result is "X or Y". Fixed before any locked test is scored.
3. **Deciding note:** for the two keys, list the notes in one scale and not the other (for C minor vs G minor: A♭ vs A). Report how strong each is in the audio, from the spectrum the model already computes. Wording such as "A♭ / A barely heard — can't separate C minor and G minor".
4. **Display:** app track detail, LIVE screen, plug-in, AI-assistant answers, and the DJ exports (main key only in exports, so DJ software is unaffected).
5. **Copy:** only after the test passes.

Out of scope: retraining the model, a new confidence model, Mixed In Key or Tunebat comparisons.

## Test

- **Threshold set on exposed data only:** MTG test half (493), the 259 type beats and the 126 catalog songs. Target: about 1 in 5 calls marked "not sure"; final value written in the ledger before step 2 below.
- **Checked once on the locked sets** (#0025): GTZAN 823 (hip-hop 79 reported alone) and Alexander's 80 by-ear songs, after his sheet is frozen.
- **Pass rule** (proposed):
  - "Sure" calls are exactly right more often than "not sure" calls, by at least 15 points, on both locked sets (Fisher exact test p < 0.05 on GTZAN; the 80-song set is reported, too small to require significance).
  - For "not sure" calls, the right key is one of the two shown in at least 70% of cases.
  - The main key is unchanged in every case, so existing accuracy figures stay valid.
- Reported as counts with denominators; major and minor separately.
- **Note:** using the locked sets here counts as their first use under #0025's rule (three uses, then retired).

## Decisions

Scope 1 (full scope): approved. Items 2–4 were not answered; the assistant defaults below apply until Alexander changes them.

### Original questions

1. Approve the scope, or start smaller (engine + app only, plug-in later).
2. Isolated vocals: none of the test sets is an a cappella vocal, which is the case in the post. Add 10–20 of your own vocal stems keyed by ear as a separate check?
3. Wording on screen: "C minor or G minor" vs "C minor (maybe G minor)".
4. Release: ship as 3.4.0 after the test passes.

## Risks

- The margin may barely separate right from wrong calls; then the pass rule fails, and the honest result is "the model cannot tell when it is unsure yet". That result is recorded, and the post's claim stays unbacked.
- Fifth-related pairs (C minor / G minor) and relative pairs (C minor / E♭ major) share most notes; the "deciding note" may often be weak in real mixes. That is the point of showing it, but it can make many results "not sure".

### Defaults in force

- Vocal stems: not part of this brief's test; the a cappella case stays unmeasured and no copy may claim it.
- Wording: "C minor or G minor".
- Release: none without Alexander's explicit OK.
