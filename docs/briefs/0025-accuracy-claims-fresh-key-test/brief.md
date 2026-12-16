# Accuracy claims cleanup and a fresh key test set
**Serial:** #0025 · **Created:** 2026-12-09 · **Author:** ifeelvoid@proton.me · **Depends on:** #0013, #0014, #0020, #0024

Approved by Alexander 2026-12-12 ("Approve all"): wording A1–A4, GTZAN key labels as a test set, 80 own songs keyed by ear, and the ACCURACY.md type-beat correction. Wording marked "Proposed" was written by the assistant.

## Part A: claim wording

The public claims already cite held-out tests (Phase 1 audit). The "~90–95%" claim was withdrawn in ACCURACY.md and 32/63 is a pre-3.0 figure, so it is not used. Three places need changes.

### A1. README "What's new in 3.3" (README.md lines 21–30)

Current: "On 126 catalog songs it had never seen, it scored 82.5% exact keys … Most of those labels are agreement between two other detectors".

Problem: true when written, but that set has now been scored three times, so "never seen" no longer holds for 3.3.2, and the agreement-label caveat is the most important fact.

Correction (Alexander, 2026-12-09): the type-beat keys in the file names came from the key of the sample used or from a Tunebat scan, not from listening. So the 259-beat result is agreement with sample-pack labels and Tunebat, not accuracy against confirmed keys. Only the MTG set has keys checked by people.

Proposed:

> - **Better key detection for hip-hop and trap.** The app, the AI-assistant tools and the VST3 / AU plug-in use a larger trained key model. Measured on songs it was not trained on:
>   - 65.9% exact keys on 493 EDM tracks whose keys were checked by people (GiantSteps-MTG test half; previous model 57.0%).
>   - Hip-hop has no human-checked test yet. On 126 catalog songs where two other detectors agreed, it matches 81.0% (previous 69.8%). On 259 type beats it matches the file-name key 56.0% (previous 46.3%); those keys came from the samples used or from another key detector. Both are agreement, not accuracy.
> - **3.3.2** retrains the model without Splice loops, because Splice's terms do not allow its sounds as AI training material. Results above are for 3.3.2.
> - Full results and limits: [ACCURACY.md](ACCURACY.md).

### A2. README "What's new in 3.0" (lines 33–36)

Current: "On fresh EDM test recordings it scores 57% exact keys, up from 41%".

Proposed (adds the set and size, no number change): "On 493 human-labelled EDM test recordings (GiantSteps-MTG) it scored 57% exact keys, up from 41% for the previous detector."

### A3. App Help screen (Sources/KeyFinder/Views/HelpView.swift lines 63 and 68)

- Line 63 says "Advanced Krumhansl-Schmuckler algorithm with chord progression analysis". That is out of date: the key engine is a trained model. Proposed: "Trained key model; results and limits in ACCURACY.md".
- Line 68 says "Accurate tempo detection for DJ mixing" with no test behind it. Proposed: "Tempo detection built for 4/4 hip-hop, trap and EDM".

A3 changes the app, so it ships only with the next release.

### A4. ACCURACY.md top

Proposed: a short "Current results (3.3.2)" box at the top with the three numbers from A1, how each set was labelled, and how often each set has been used. The withdrawal note for 90–95% stays.

## Part B: fresh held-out key test set

### Why

Every current key test is exposed: the 126 catalog songs (3 uses, agreement labels), the 259 beats (used in development), the MTG test half (guard on many runs), FMAK test half (scored, and used to reject a candidate). A new set gives one clean number for the next release.

### Contents

1. **Public, human-labelled: GTZAN key annotations** (candidate, to verify). GTZAN audio (999 thirty-second clips, 10 genres, 100 hip-hop) is already on this drive from the tempo work and has never been used for keys. Key labels by people are published separately; licence, label source and coverage must be checked before use. GTZAN was excluded from *training* by decision (#0010); test use is separate and needs Alexander's OK.
2. **Alexander's own confirmed tracks: 60–100 catalog songs.**
   - Chosen at random by a script from catalog songs never used in any earlier test (not the 126, not the 420-beat agreement set where avoidable).
   - Audio is read in place. Nothing is copied, moved or uploaded. Only the file path, a fingerprint (SHA-256) and the confirmed key are recorded, in `dist/` (not committed, because file names are private).
   - Labels must not come from a key detector (Tunebat, Mixed In Key, KeyFinder), or the test only measures agreement with that detector. Decided (Alexander, 2026-12-10): **by ear**. The project route below is kept only as a record of the option not taken.
     - Project route (not chosen): beats whose Ableton project shows the melodic sample, its pack key and any transposition. The key is the pack key moved by the transposition. A reviewer listens once to confirm nothing else changes the key.
     - **By-ear route (chosen):** listen in the DAW against a reference keyboard and type the key, with no detector key shown.
   - A song with no clear key, or a key change, is marked "skip", not guessed.
3. Optional later: a remaining MTG slice. Not proposed now, because MTG is the same EDM source the model already trains on.

### Locking rules

- The list, fingerprints and labels are frozen (one checksum recorded in the ledger) **before** any detector runs on the set.
- Nothing from the set is ever used for training, tuning or picking between candidates.
- It is scored once per release candidate, and every use is counted in ACCURACY.md. After three uses it is retired and called "exposed".
- Results are reported as counts with the set size, major and minor separately, and no comparison with Mixed In Key.

### Cost

No money. GTZAN audio is already local; the label file is a small free download (needs OK). The main cost is Alexander's listening time.

## Decisions (all approved 2026-12-12)

1. Approve, edit or reject wording A1–A4.
2. Approve using GTZAN key labels as a test set (download of a small label file).
3. 80 own songs, keyed by ear.
4. Whether to correct ACCURACY.md's "type beats with producer keys" rows to say the keys came from samples or Tunebat.
