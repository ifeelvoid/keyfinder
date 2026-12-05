# Key model front end execution
blc/2 #0020 active a:in-progress branch:feat/mcp-easy-connect (not switched; nothing committed)

Brief: brief.md. Local only.

## Phase a — diagnosis

- 2026-12-03 — Filed after Alexander's "Yes, start #0020". Context: three side threads folded into the main thread (status note 2026-12-03). The #0016–#0019 briefs and `tools/key-model/{train.py,packs_split.py,typebeats_set.py}` are still uncommitted, and are left as they are.
- Training audio on disk: GiantSteps+ v2 (600 files), GiantSteps-MTG (1,115, train and test halves). Feature extraction for F1–F3 needs new frame-level outputs from the engine benchmark; the existing feature files hold only time-averaged segments.
- 2026-12-03 — Deviation: the 31 trusted catalog development rows are left out (their files have moved). Training uses GS+ development and test (293) and the MTG train half (622).
- Front end: `tools/key-model/frontend_0020.py`. It decodes 22.05 kHz audio (first 180 s), uses an 8192-sample frame with a 2048 hop, and produces a quarter-tone log spectrum of 144 bins from MIDI 33. The semitone version is derived from it. 0 decode errors across 2,219 files. Trainer: `tools/key-model/train_0020.py`.
- Results, seed 10 (exact key; development only, because every set here is already exposed):

| Variant | Weights | MTG test 493 | Hip-hop beats 259 | Pack loops 552 |
|---|---:|---:|---:|---:|
| M (shipped, reference) | 3,602 | 281 (57.0%) | 120 (46.3%) | 175 (31.7%) |
| A72, time-averaged semitone | 3,602 | 167 (33.9%) | 61 (23.6%) | 160 (29.0%) |
| A144, time-averaged quarter-tone | 7,058 | 277 (56.2%) | 85 (32.8%) | 206 (37.3%) |
| **T72, frame-level semitone** | 3,602 | **314 (63.7%)** | **139 (53.7%)** | 220 (39.9%) |
| T72c, 5-frame context | 17,426 | 311 (63.1%) | 126 (48.6%) | 205 (37.1%) |
| T144c, quarter-tone + context | 34,706 | 319 (64.7%) | 135 (52.1%) | 225 (40.8%) |

- Reading: time is what matters. Scoring each frame and then averaging the scores beats averaging the spectrum first, on every set. T72 has the same size and network as M and gains about 7 points on both hip-hop beats and EDM. That puts it level with madmom (54.1%) on the 259 beats. Quarter-tone resolution helps the averaged input but adds little once frames are scored one by one. This front end's own averaged input (A72) is much worse than the engine's tuned evidence, so the engine's tuning correction matters.
- Pending: a check with seeds 11–13 for T72 and T144c is running (`dist/key-0020/runs-a-seeds.log`), plus paired sign tests against M. A single seed is not yet evidence. The phase b gate is not yet evaluated.
- 2026-12-03 — Seed check (11–13). T72 on the beats: 48.6% / 38.2% / 50.2% (seed 10 was 53.7%). On MTG test: 66.1% / 41.0% / 65.3%. T144c on the beats: 50.6% / 46.7% / 53.7%. On MTG test: 65.3% / 48.5% / 65.5%. Seed 12 collapses for both variants, so training is unstable. Three of four seeds beat M on both sets, and the EDM gain is consistent (about 65%). The hip-hop gain is +2 to +7 points, below the +4 gate for most seeds. Next: stabilize training (learning-rate schedule, validation-based checkpoint, averaging seeds), then paired tests. Phase b gate not met yet.
- 2026-12-04 — Stable training (`tools/key-model/stable_0020.py`): 15% of training families held out for validation (784 train / 131 validation), cosine learning-rate schedule, best-validation checkpoint, 5 seeds (10–14) summed as an ensemble. Paired sign tests against M, per track. Logs: `dist/key-0020/stable-T72.log`, `stable-T144c.log`. The first T144c run died when the X6 SSD disconnected; the rerun completed.

| Ensemble (5 seeds) | MTG test 493 | Hip-hop beats 259 | Pack loops 552 |
|---|---:|---:|---:|
| M (shipped) | 281 (57.0%) | 120 (46.3%) | 175 (31.7%) |
| T72 | 317 (64.3%), +78/−42, p = 0.0013 | 129 (49.8%), +28/−19, p = 0.24 | 211 (38.2%), +78/−42, p = 0.0013 |
| **T144c** | **326 (66.1%)**, +84/−39, p = 6.1e-05 | **136 (52.5%)**, +33/−17, p = 0.033 | **224 (40.6%)**, +82/−33, p = 5.6e-06 |

- Single-seed spread on the beats: T72 110–133, T144c 131–141. The seed-12 collapse is gone with validation checkpointing. T144c is both better and more stable.
- Phase b gate (≥ +4 points on the 259 beats, ≤ 1 point lost on MTG test): **T144c passes** (+6.2 beats, +9.1 MTG test). T72 fails (+3.5 beats).
- Caveat: these sets are all exposed during development (they chose the variant), so this is not acceptance evidence. Phase c needs a fresh held-out hip-hop set.
- Next for the candidate: freeze T144c ×5. Size: 5 × 34,706 = 173,530 weights (about 0.69 MB as float32, under the 1 MB limit). Intel speed vs today (≤ 2×) is not yet measured. Open decision: source of the fresh acceptance set.

## Phase b — candidate frozen, acceptance rules (written before any fresh-set run)

- 2026-12-04 — Candidate **T144c ×5** frozen: `dist/key-0020/runs-stable/T144c-s{10..14}.pt`, SHA-256 f226410d…, aa3857fa…, 24a8a5eb…, 4cfe524d…, 5c24b47d…. Prediction = sum of the five log-softmax outputs, averaged over all frames of the first 180 s.
- Open decision resolved (Alexander, 2026-12-04, "Yes, do that"): primary fresh set = a new batch of type beats (same rules as #0018); backup = pack loops never used in #0016/#0017.
- Fresh pack loops: `packs_split.py` re-run over the current sample-pack root (`dist/key-0020/fresh-packs/full`). Kept only families with no #0016 pack and no #0016 audio SHA: **224 loops from 5 packs added after 2026-11-23** (149 minor, 75 major). The ~7,000 "untouched loops" estimate given to Alexander earlier was wrong: all 5,052 keyed loops from the older packs were used in #0016 train or test.
- Type beats: `<type-beats>` still holds only the 309 files #0018 already used. A new batch needs new audio (pending).
- **Acceptance rules** (one run per frozen candidate; producer and pack labels are agreement, not accuracy):
  1. Primary — fresh type beats (≥ 200 songs, #0018 rules, 0 overlap with any prior set): ensemble exact agreement ≥ M + 3 points **and** paired two-sided sign test p < 0.05 in its favour.
  2. Backup — 224 fresh pack loops: no significant loss (gains ≥ losses). Cannot pass the candidate alone.
  3. If 1 passes, phase d (ports) may start. If it fails, M stays and the result is recorded.

## Phase c — fresh-set runs

- 2026-12-04 — Backup set, 224 fresh pack loops (`dist/key-0020/fresh-packs/`, manifest SHA-256 c956bada…). Scorer: `tools/key-model/score_fresh_0020.py`. M via `KeyFinderBenchmark-M analyze-features` (KEYFINDER_KEY_METHOD=model).
  - **T144c 95/224 (42.4%) vs M 95/224 (42.4%), +20/−20, p = 1.** Rule 2 met (no loss). This set is now exposed.
  - Reading: the clear +9-point loop gain on the 552 exposed loops did not repeat on new packs. Three of the five packs are guitar / R&B / melody stems, so this is a small, narrow set. It does not decide anything alone.
- Speed (this Mac, arm64, one thread, 20 loops): T144c front end 0.086 s + ensemble 0.008 s per loop, vs M's whole analysis 0.099 s. Added on top of today's pipeline that is about 1.9×, at the 2× limit. Intel not measured. A Swift port can reuse the engine's existing spectrum, which should lower this.
- Primary set (fresh type beats): not run. `<type-beats>` has no new audio. Waiting on Alexander for new beats.
- 2026-12-04 — **Primary set changed** (Alexander: use the catalog, key it with Tunebat, which is built on Essentia). Written before any score on it:
  - Source: `<catalog>` songs never used in any earlier set (not in `catalog-trust/trust.json` by family or SHA, not in `catalog-paths.txt`): 246 songs (`dist/key-0020/fresh-catalog/songs.csv`, manifest SHA-256 30c550c3…). Only 5 carry an explicit producer key. 5 more with a capital-M token (`G#M`) are treated as ambiguous.
  - Labels: Essentia bgate run locally (same engine family as Tunebat, no upload) plus madmom CNN. A song is labelled only when both give the same exact key; a producer label wins. Rule in `tools/key-model/consensus_0020.py`. Labels are frozen before any M or T144c score is read.
  - Caveat: consensus labels are agreement with two reference detectors, not truth. They favour songs that are easy for detectors and may favour detectors that resemble them. madmom and Essentia stay reference-only; nothing is trained on these labels.
  - Acceptance rule 1 applies unchanged to the labelled songs (≥ +3 points and sign test p < 0.05), provided ≥ 100 songs are labelled.
- 2026-12-04 — Labels frozen (`dist/key-0020/fresh-catalog/labels.csv`, SHA-256 64a3385c…): **126 songs** (5 producer, 121 consensus; 112 minor, 14 major). 120 left out (references disagree). 0 decode errors in Essentia, madmom, M or the front end.
- **Primary result: T144c 96/126 (76.2%) vs M 88/126 (69.8%), +17/−9, sign test p = 0.17.**
  - Rule 1 needs ≥ +3 points **and** p < 0.05. The gain (+6.3) meets the size bar; significance does not. **Rule 1 not met. M stays** (rule 3). The set is now exposed.
  - Context only (not part of the rule): on the 120 songs the references disagree on, T144c matches at least one reference on 87, M on 84.
  - Reading: every hip-hop result points the same way (+6.2 on the 259 exposed beats, p = 0.033; +6.3 here), but 126 labelled songs are too few to prove a 6-point gain. Loops tie on new packs. Not proven is not disproven.
