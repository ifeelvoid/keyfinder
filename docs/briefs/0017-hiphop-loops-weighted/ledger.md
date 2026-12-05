# Key model v4 execution
blc/2 #0017 done a:done b:done c:done (M4 rejected, M stays) branch:feat/mcp-easy-connect (not switched; nothing committed)

Brief: brief.md. Local only.

## Prespecification (frozen before M4 is trained)

### Candidate M4 (only candidate)

- Data: identical to M3 (#0016 frozen split; 946 song tracks + 4,455 pack-train loops).
- Sample weights: every song track weight 1. Every loop weight w so that loops carry **20%** of the total sample weight (w = 0.25 × 946 / 4,455).
- Mode class weights: computed from the sample-weighted major and minor totals (same formula as M).
- Loss: per-sample cross-entropy × class weight × sample weight, divided by the sum of class weight × sample weight. Internal validation uses the same weighting.
- Everything else identical to M: feature, architecture, hyperparameters, seed, internal 15% family hold-out and epoch selection.
- Without `--pack-share`, the trainer must still reproduce M bit-exactly.

### Acceptance (single run of the frozen M4 binary; M results reused from #0016, same binary SHA 48dcdfbbf163…)

Adopt only if all hold:
1. Pack test loops: M4 beats M, two-sided sign test p < 0.05. (Exposed once in #0016, to M3 only.)
2. Catalog held-out explicit (hip-hop songs, agreement): gains ≥ losses.
3. Non-regression, gains ≥ losses against M on each: MTG test half, GS+ validation, catalog held-out trusted.

No other share values, no grid search.

## Evidence

### Phase b — model

- Trainer: `--pack-share` (sample-weighted loss). Without it the trainer still reproduces M bit-exactly.
- `model-M4.json` eab30876e238…: same 5,401 tracks as M3; loop weight 0.0531 (loops = 20% of weight). 204 epochs; internal validation 57.0% of 816.
- `KeyFinderBenchmark-M4` 82eab2bee2fa…. Source weights restored to M afterwards (`git diff` empty).
- Parity: Swift M4 matches the float64 reference on 551/551 pack test loops.

### Phase c — acceptance (single run of the frozen M4 binary)

| Set | M | M4 | M4 vs M | Rule |
|---|---:|---:|---|---|
| Pack test loops | 175/552 31.7% | 217/552 39.3% (35.3–43.4) | +62/−20, p=4e-6 | pass |
| Catalog held-out explicit (hip-hop songs) | 46/66 69.7% | 48/66 72.7% | +2/−0, p=0.5 | pass |
| MTG test half | 281/493 57.0% | 267/493 54.2% | +15/−29, p=0.049 | **fail** |
| GS+ validation | 61/85 71.8% | 58/85 68.2% | +1/−4, p=0.38 | **fail** |
| Catalog held-out trusted | 40/44 90.9% | 40/44 90.9% | +0/−0 | pass |

**Decision: M4 rejected** under rule 3 (MTG and GS+ regress). M stays; shipped weights unchanged.

### Observations (not acceptance evidence)

- Down-weighting worked as intended against M3: loop gain grew (+62/−20 vs +81/−55), hip-hop songs moved from −3 net to +2 net, catalog trusted no longer regresses.
- The remaining cost is on EDM (MTG and GS+ are both EDM), mostly extra parallel-mode errors (MTG 75 → 90).
- The engine already routes by `KEYFINDER_KEY_STYLE` (edm | trapHipHop). A possible next brief: use a loop-trained model only under trapHipHop style, keeping M for EDM. Its hip-hop song evidence is thin (66 producer-labelled songs, +2/−0); it would need a larger fresh hip-hop song set first.
