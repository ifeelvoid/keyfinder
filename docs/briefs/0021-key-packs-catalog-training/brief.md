# Key model: T144c trained on pack loops and catalog songs
**Serial:** #0021 · **Created:** 2026-12-04 · **Author:** ifeelvoid@proton.me · **Depends on:** #0016, #0020

## Outcome

#0020's frame-level model T144c beat M by about 6 points on hip-hop (259 beats, p = 0.033, exposed; 126 fresh catalog songs, p = 0.17), but it learned only from public, mostly EDM sets. This brief trains the same network on that data plus Alexander's keyed pack loops and producer-keyed catalog songs, and tests it once. Alexander asked for this on 2026-12-04 ("Yes, do both").

## Scope

- Network, front end, seeds (10–14), schedule and validation rule exactly as #0020 T144c. Only the data changes. One candidate, no tuning on test sets.
- Training data: GS+ (293), MTG train (622), all 5,276 keyed pack loops (#0016 train and test, #0020 fresh 224), 76 catalog songs with an explicit producer key (`dist/key-0021/catalog-train.csv`). Loops carry 30% of the total sample weight (fixed in advance; #0017 used 20% for M).
- Excluded from training: every song in `dist/key-0020/fresh-catalog/songs.csv` (246), the #0018 259 beats, MTG test.
- Ableton projects were checked as a key source: 135 unique projects, of which only a few match a finished song on disk. Too few for a test set (recorded in the ledger).

## Acceptance (written before training)

- Primary: the 126 fresh-catalog songs (#0020 labels, frozen). Candidate vs M: ≥ +3 points and sign test p < 0.05. Also reported against T144c.
- Guards: 259 beats not below T144c by more than 2 points; MTG test not below M.
- Caveat: the primary labels come from Essentia + madmom consensus and were used once for T144c. This is a second use of that set, for a different, pre-specified candidate.
- No commit, push, install or release without Alexander's OK. No Mixed In Key parity claim.
