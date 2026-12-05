# Fresh hip-hop song test set
**Serial:** #0018 · **Created:** 2026-12-02T15:00:00Z · **Author:** ifeelvoid@proton.me · **Depends on:** #0016, #0017

## Outcome

#0017 showed that loop training helps hip-hop and hurts EDM. A hip-hop-only model (engine style `trapHipHop`) could keep the gain without the EDM cost. The only hip-hop song evidence so far is 66 catalog songs, already exposed several times.

This brief builds a fresh hip-hop song test set and freezes it before any KeyFinder prediction on it.

## Evidence

- `<type-beats>` on X6 holds 309 full hip-hop and trap beats. 261 carry an explicit key and mode in the filename, mostly from one producer beat pack with DAW-style names (`Title_120_Gminor.mp3`). About 25% are major.
- No model has scored these files. They are not in the sample packs, the catalog or any training set (checked by SHA-256).

## Scope and boundaries

- Test only. These files never enter training. Audio stays local and read-only.
- Producer filename labels are agreement, not accuracy.
- No commit, push, install or memory write. No Essentia or madmom code embedded. No MIK parity claim.

## Phases

- a — set: labels, exclusions, dedupe, family grouping, freeze (no KeyFinder prediction).
- b — label audit with Essentia (reference only, not KeyFinder).
- Using the set to accept a candidate is a later brief with its own prespecification.
