# Key model v3 execution
blc/2 #0016 done a:done b:done c:done (M3 rejected, M stays) branch:feat/mcp-easy-connect (not switched; nothing committed)

Brief: brief.md. Local only, inherited checkout preserved.

## Prespecification (frozen before any KeyFinder prediction on pack audio)

### Data

- **Tool:** `tools/key-model/packs_split.py`, read-only on `<sample-packs>`, outputs in `dist/key-model-0016/packs/`.
- **Labels:** the filename must state tonic and mode explicitly (`Am`, `C#min`, `Eb minor`, `F maj`). Bare tonics, conflicting tokens and uppercase `M` are excluded.
- **Exclusions (path match):** drums and percussion (incl. 808s), one-shots and stabs, FX and textures, vocals.
- **MIDI cross-check:** when the same pack has a MIDI file with the same normalized name, its Krumhansl best key must equal the label or its relative. Otherwise the loop is excluded as a label conflict.
- **Dedupe:** by audio SHA-256; the first path is kept.
- **Families:** union-find over pack, normalized loop name and exact-duplicate packs.
- **Split:** SHA-256(`keyfinder-0016-pack-family-v1` ‖ sorted members) mod 5 == 0 → test, else train.

### Candidate M3 (only candidate)

- Identical to M: same feature, architecture, hyperparameters, internal-validation epoch selection and seed.
- Training set = M's 946 tracks + all pack-train loops. Internal validation = 15% of families by the same hash rule, now including pack families.

### Acceptance (single run of each frozen binary)

- **Primary:** pack test loops (fresh, pack-disjoint). M3 must beat M with a two-sided sign test p < 0.05.
- **Hip-hop full songs (secondary):** catalog held-out explicit-mode labels (producer labels, agreement only, exposed before). Gains ≥ losses.
- **Non-regression:** gains ≥ losses against M on MTG test half and GS+ validation.
- **Reported:** major and minor separately, Wilson 95% intervals, MIDI-agreeing subset of the pack test.
- **If adopted:** regenerate Swift/C++ weights, re-verify KeyFinderPluginParity, update regressions, ACCURACY.md and provenance. Otherwise M stays and the result is reported.

No other candidates, no grid search, constants fixed above.

## Evidence

### Phase a — data (frozen before any pack prediction)

- `dist/key-model-0016/packs/freeze.json` SHA-256 e64caefcbda7…. 67,168 audio files scanned.
- Excluded: 55,170 no explicit key and mode, 4,247 vocals, 1,001 drums, 998 one-shots, 557 FX, 84 MIDI conflicts, 46 duplicate audio, 13 conflicting tokens.
- Train: 4,500 loops (4,015 minor), 73 packs, 70 families. Test: 552 loops (452 minor), 18 packs, 18 families.
- **MIDI cross-check:** of 210 loops with a same-name MIDI file, 126 agree and 84 conflict (40%). Maker filename labels are noisy.

### Phase b — model

- Trainer change: `--with-packs`. Without it the trainer still reproduces M bit-exactly (129 epochs, identical weights).
- Benchmark binary `KeyFinderBenchmark-M` 48dcdfbbf163… rebuilt from current source (includes the decoder fix).
- Features: train 4,455 / 4,500 usable, test 551 / 552.
- `model-M3.json` 0429da9d9fbf…: 5,401 tracks (GS+ 293, MTG 622, catalog 31, packs 4,455). 350 epochs; internal validation 62.3% of 816.
- `KeyFinderBenchmark-M3` 496d9fb0adf9…. Source weights were restored to M afterwards (`git diff` empty; M export byte-identical to source).
- Parity: Swift M3 matches the float64 reference on 551/551 pack test loops.

### Phase c — acceptance (single run of each frozen binary)

| Set | M | M3 | M3 vs M |
|---|---:|---:|---|
| Pack test loops (primary, fresh) | 175/552 31.7% (28.0–35.7) | 201/552 36.4% (32.5–40.5) | +81/−55, p=0.032 |
| Catalog held-out explicit (hip-hop songs, agreement) | 46/66 69.7% | 43/66 65.2% | +2/−5, p=0.45 |
| MTG test half | 281/493 57.0% | 217/493 44.0% | +29/−93, p=5e-9 |
| GS+ validation | 61/85 71.8% | 52/85 61.2% | +4/−13, p=0.049 |
| Catalog held-out trusted | 40/44 90.9% | 35/44 79.5% | +0/−5, p=0.06 |

- Deviation: the #0010/#0013 MTG and GS+ manifests on record no longer hash-match; this run uses the frozen `prepared-0010/test-manifest.json` and `prepared-v2/manifests/validation.json`, with M and M3 run fresh on the same files.
- M3 adds parallel-mode errors on MTG (75 → 118) and relative errors on the catalog: the loop data is 89% minor and outweighs the song data 4.7 to 1.

**Decision: M3 rejected.** Primary passed, but every non-regression set regressed, including the hip-hop songs it targeted. M stays; shipped weights unchanged.

### Unresolved risks and next options

- Loops are short and single-instrument; their key evidence is unlike mixed songs. Loop-only gains do not transfer.
- Possible next candidates (each a new brief): down-weight loops to a fixed share; train only on MIDI-agreeing loops; Freesound Loop Dataset (download needs permission); S-KEY self-supervision on unlabelled hip-hop audio.
