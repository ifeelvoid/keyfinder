# Key model front end: time and pitch resolution
**Serial:** #0020 · **Created:** 2026-12-03T18:00:00Z · **Author:** ifeelvoid@proton.me · **Depends on:** #0010, #0018, #0019

## Outcome

On fresh hip-hop beats two independent references beat the shipped model M: madmom CNN 54.1% and Essentia bgate 52.5%, against M's 46.3% (#0018 set, 259). The gap matches FMAK hip-hop (#0013). Loop training (#0016, #0017) did not close it, so the training data is probably not the cause.

M sees one 72-semitone vector, averaged over the whole track, and then a small key-equivariant network decides. madmom reads quarter-tone spectrogram frames over time with a CNN. This brief tests which difference matters and builds a front end that closes the gap. The resulting model must still be small, local, Intel-capable and sellable. Alexander asked for this on 2026-12-03 ("Yes, start #0020").

## Evidence

- `dist/mir-ref/RESULT.md`: madmom vs M on the 259 beats is +41/−21 (p = 0.015). On the 552 pack loops it is +94/−78 (p = 0.25). On 21 catalog beats it is 15 vs 15.
- M's input is `log1p(1000 · mean semitone evidence)`, 72 bins from MIDI 33, with tuning correction (`KeyDetector.swift`). The time order and chord co-occurrence are averaged away.
- M's hip-hop errors are mostly "other" (65 of 139), not the relative or fifth confusions seen on EDM.

## Scope and boundaries

- Same training data as M (GiantSteps+ development and test, MTG train half, trusted catalog development rows), same splits and same internal validation. Only the input and the network change. No new training data in this brief.
- madmom and Essentia stay reference-only. Their code and model files are never embedded, copied or used for training targets.
- Shippable limits for any candidate: weights ≤ 1 MB, Swift and C++ (plug-in) ports with file-for-file parity, analysis time on an Intel Mac no worse than 2× today's.
- No commit, push, install, release or memory write without Alexander's OK. No Mixed In Key parity claim. Producer filename labels are agreement, not accuracy.

## Phases

- **a — diagnosis (development only).** Train variants with identical data and seeds:
  - F0: M's input (reproduction check).
  - F1: quarter-tone (24 bins per octave) log spectrum, time-averaged.
  - F2: M's 72 bins, but summarized over time (frame-level statistics or a small temporal network before pooling).
  - F3: F1 and F2 together.

  Score on the exposed sets only: #0018 259 beats, #0016 552 loops and MTG test 493. Two questions: does time help, and does pitch resolution help? No adoption decision.
- **b — candidate.** Freeze the best variant only if it gains at least 4 points on the 259 beats and loses no more than 1 point on MTG test. Check size and Intel speed. Write its acceptance rules before any fresh-set run.
- **c — acceptance on a fresh hip-hop set.** The #0018 set is exposed. The source of a new set is an open decision (below).
- **d — port.** Swift and C++ ports, plug-in parity, regressions and ACCURACY.md. Only if c passes.

## Open decisions

- **Fresh acceptance set source:** more labelled type beats, Alexander's own sessions keyed from their MIDI clips, or a public set with hip-hop. Must be fixed before phase c.
- **Style routing:** whether a winning front end replaces M for both styles or only for Trap / Hip-Hop. Decide from the phase b EDM numbers.
