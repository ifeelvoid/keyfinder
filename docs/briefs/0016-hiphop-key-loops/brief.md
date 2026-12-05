# Key model v3: hip-hop loops from licensed sample packs
**Serial:** #0016 · **Created:** 2026-11-23T17:20:00Z · **Author:** ifeelvoid@proton.me · **Depends on:** #0010, #0013

## Outcome

#0010's key model M is shipped. #0013 found no gain from FMAK, and its licence filter left no hip-hop training audio. M's hip-hop result on FMAK was 46.4% against Essentia's 53.6%.

This brief adds key-labelled melodic loops from Alexander's licensed sample packs (`<sample-packs>` on X6). Most are trap and hip-hop. It retrains the same model, then keeps the result only if fresh pack-disjoint loops show a gain with no regression on the #0010 sets.

## Evidence and anchor constraint

- About 12,400 pack audio files carry a key token in the filename. Pack makers write these labels, and many loops have a paired MIDI file.
- Alexander authorized training the shipped model on these packs (2026-11-23, "Yes, start the brief"). Pack audio and features stay local; only model weights ship.
- Anchor constraint: **label quality and leakage**. Filename labels are maker labels, not verified truth. Packs repost the same loops, so the split must keep packs and duplicate loops together.

## Scope and boundaries

- Local, free CPU/MPS only. No commit, push, install or memory write.
- No Essentia or madmom code or models embedded. No Mixed In Key parity claim.
- GTZAN audio stays out of training. Catalog labels are agreement, not accuracy.
- Freesound Loop Dataset and S-KEY self-supervision are later phases; any download needs Alexander's explicit permission.
- FMAK audio was deleted and is not available as a check.

## Phases

- a — data: filename labels, MIDI cross-check, exclusions, pack-family split frozen before any prediction.
- b — model: one prespecified candidate M3, trained, frozen and parity-checked.
- c — acceptance: a single run of the frozen binary; adopt or reject; port weights, tests and docs.
