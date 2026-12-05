# Hip-hop routed model execution
blc/2 #0019 done a:done b:done (M4 rejected for Trap / Hip-Hop, M stays) branch:feat/mcp-easy-connect (not switched; nothing committed)

## Prespecification (frozen before any KeyFinder run on the #0018 set)

- Set: #0018 `dist/key-model-0018/set` (freeze 44aaf52b13f2…), 259 songs, full tracks.
- Runs: `KeyFinderBenchmark-M` (48dcdfbbf163…) and `KeyFinderBenchmark-M4` (82eab2bee2fa…), each once, `KEYFINDER_KEY_STYLE=trapHipHop KEYFINDER_KEY_METHOD=model` (the shipped hip-hop configuration).
- Adopt M4 for Trap / Hip-Hop only if all hold:
  1. M4 beats M on all 259, two-sided sign test p < 0.05.
  2. Major labels: M4 exact count ≥ M exact count (guards against more minor bias).
  3. Catalog held-out explicit (66, exposed): gains ≥ losses — already known from #0017 (+2/−0).
- Reported: Wilson 95% intervals, major and minor, the 145-song Essentia-agreeing subset (context), Essentia bgate/edma as reference rows.
- If adopted: style-specific weights (M for EDM, M4 for Trap / Hip-Hop) in Swift and C++, plugin parity, regressions, ACCURACY.md. That port is a separate step after the decision.

## Evidence

Single run of each frozen binary (shipped hip-hop configuration), 259/259 results each. Scores in `dist/key-model-0018/score-*.json`.

| Subset | M | M4 | M4 vs M | Essentia bgate (reference, #0018 audit) |
|---|---:|---:|---|---:|
| All 259 | 120 46.3% (40.4–52.4) | 114 44.0% (38.1–50.1) | +6/−12, p=0.24 | 136 52.5% |
| Major 65 | 22 33.8% | 21 32.3% | +2/−3 | 25 38% |
| Minor 194 | 98 50.5% | 93 47.9% | +4/−9 | 111 57% |
| Essentia-agree 145 (context) | 105 72.4% | 102 70.3% | +5/−8 | — |

- Rule 1 fails (M4 does not beat M; it loses net 6). Rule 2 fails (major 21 < 22).
- **Decision: M4 rejected for Trap / Hip-Hop.** Both styles keep M. Shipped weights unchanged.
- The #0018 set is now exposed to M and M4.

### Reading

- Loop training does not transfer to full hip-hop beats. The +2/−0 on 66 catalog songs (#0017) did not hold on a 4× larger fresh set.
- Essentia beats M on these beats by about 6 points (52.5% vs 46.3%), matching #0013's FMAK hip-hop gap (53.6% vs 46.4%). The gap is real and stable across two independent hip-hop sets.
- M's errors on this set: 65 "other", 34 relative, 28 fifth, 12 parallel. "Other" dominates, unlike EDM.

## Reference check — madmom CNN key (2026-12-03, after the decision)

- Comparison only (models CC BY-NC-SA 4.0). On the #0018 259 beats: madmom 140 (54.1%) vs M 120
  (46.3%), +41/−21, p = 0.015. Essentia bgate 136 (52.5%). Two independent references now beat M on
  full hip-hop beats by 6–8 points. On #0016 pack loops: madmom 191 vs M 175 (p = 0.25).
- madmom reads a log-filtered spectrogram through a CNN; this supports the #0019 reading that M's
  hip-hop gap comes from its input features rather than its training data. Not yet tested directly.
- Details and EDM/tempo figures: `dist/mir-ref/RESULT.md`.
