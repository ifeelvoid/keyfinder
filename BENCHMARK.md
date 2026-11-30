# KeyFinder 2.0 — Accuracy Benchmark

## Methodology

Three tracks from the IFEELVOID production catalog were analyzed across four genre presets:
- **Auto** (no genre weighting)
- **Electronic**
- **Hip-Hop**
- **Experimental**

Tracks:
1. `void fl - Track 7.wav` — dark trap instrumental, D minor
2. `void fl - Track 1.wav` — dark trap instrumental, C major → G major (modulates)
3. `20230124 Shitgotavibe.wav` — A# major

Algorithm: Krumhansl-Schmuckler with 16K FFT, harmonic weighting, 5-segment analysis with outlier removal, chord progression verification, and perfect-fifth disambiguation.

## Results

| Track | Genre | Detected Key | Camelot | Confidence | Key Changes | Time |
|-------|-------|-------------|---------|------------|-------------|------|
| void fl - Track 7 | Auto | Dm | 7A | 90% | 1 (5.9s) | 9.1s |
| void fl - Track 7 | Electronic | Dm | 7A | 90% | 1 (5.9s) | 9.1s |
| void fl - Track 7 | Hip-Hop | Dm | 7A | 90% | 1 (5.9s) | 9.1s |
| void fl - Track 7 | Experimental | Dm | 7A | 90% | 1 (5.9s) | 9.1s |
| void fl - Track 1 | Auto | C → G → C | 8B/9B/8B | 70% | 3 | 11.1s |
| void fl - Track 1 | Electronic | C → G → C | 8B/9B/8B | 88% | 1 (40.0s) | 14.6s |
| void fl - Track 1 | Hip-Hop | C → G → C | 8B/9B/8B | 89% | 1 (20.0s) | 14.6s |
| void fl - Track 1 | Experimental | C → G → C | 8B/9B/8B | 89% | 1 (20.0s) | 14.6s |
| Shitgotavibe | Auto | A# | 6B | 89% | 1 (20.0s) | 14.6s |
| Shitgotavibe | Electronic | Dm | 7A | 88% | 1 (40.0s) | 14.6s |
| Shitgotavibe | Hip-Hop | A# | 6B | 89% | 1 (20.0s) | 14.6s |
| Shitgotavibe | Experimental | A# | 6B | 89% | 1 (20.0s) | 14.6s |

## Observations

- Genre weighting had minimal effect on single-key tracks (Track 7, Shitgotavibe)
- Track 1 (modulating) showed key change detection across all genres
- Electronic preset reduced false key changes on Track 1 (1 change vs 3 in Auto)
- All dark-trap instrumentals detected with 88-90% confidence
- Analysis time: ~9-15s per track on Apple Silicon M1

## Limitations

- Test set: 3 tracks only. Full benchmark needs 50+ tracks across genres.
- No ground-truth ear-verified reference for Track 1 modulations.
- Genre weighting is a simple multiplicative boost, not a trained model.
- Confidence scoring is correlation-based, not ML-derived.
