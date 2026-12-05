# Hip-hop song test set execution
blc/2 #0018 done a:done b:done branch:feat/mcp-easy-connect (not switched; nothing committed)

Brief: brief.md. Local only.

## Phase a — set (frozen before any KeyFinder prediction)

- Tool: `tools/key-model/typebeats_set.py` (reuses #0016 label parser). Read-only on `<type-beats>`.
- Rules: explicit tonic and mode in the filename; at least 60 s; dedupe by audio SHA-256 and normalized title; exclude any SHA in the #0016 pack labels or the catalog trust rows.
- Result: 259 songs (194 minor, 65 major). Excluded: 48 without an explicit key, 2 duplicates. 0 overlap with prior sets.
- `dist/key-model-0018/set/freeze.json` SHA-256 44aaf52b13f2…. No KeyFinder prediction exists on this set.
- Composition: mostly one producer collective's beat pack (DAW-style names `Title_BPM_Keymode`). Families are per title; producer overlap means results generalize to that producer group first.

## Phase b — label audit (Essentia reference only)

- Essentia 2.1-beta6-dev KeyExtractor, full tracks, each file in its own process (a shared process pool crashed once; rerun had 0 errors). Output `dist/key-model-0018/essentia-audit.json`.
- Exact agreement with producer labels: edma 131/259 (50.6%), bgate 136/259 (52.5%); either 145.
- By mode (bgate): major 25/65 (38%), minor 111/194 (57%).
- bgate disagreements: major — 14 other, 12 relative, 8 fifth, 6 parallel; minor — 38 other, 20 fifth, 20 relative, 5 parallel.
- Reading: agreement is below Essentia's ~60–65% on human-labelled sets (FMAK, MTG). About 20% "other" disagreements suggests some labels are wrong or the beats modulate or use pitched samples. Major labels are least reliable.

## Use in a later brief (proposal, not adopted)

- Primary metric: exact agreement on all 259 producer labels, paired sign test against M.
- Report separately: the 145-song subset where a label matches edma or bgate (biased toward Essentia-like detectors; context only), and major and minor.
- The set is single-use for acceptance: one run per frozen candidate, then it counts as exposed.
