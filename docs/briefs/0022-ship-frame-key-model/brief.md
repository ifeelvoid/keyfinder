# Ship the T144cP key model in the app
**Serial:** #0022 · **Created:** 2026-12-05 · **Author:** ifeelvoid@proton.me · **Depends on:** #0020, #0021

## Outcome

#0021's T144cP ×5 passed every acceptance rule (fresh catalog 82.5% vs M 69.8%, p = 0.0025). Alexander said "Yes" on 2026-12-05 to wiring it into the app as the shipped key detector. This brief ports its front end and network to Swift and makes it the adopted method for both styles.

## Scope

- New `KeyMethod.frame`: quarter-tone front end (22.05 kHz, Hann 8192, hop 2048, 144 triangular bins over MIDI 33–104.5, per-track max normalization, log1p(1000·x), first 180 s), then the 5-seed equivariant network, summed log-softmax. Same maths as `frontend_0020.py` and `train_0020.py`.
- Weights: exported from the frozen `dist/key-0021/runs/T144cP-s{10..14}.pt` to a generated Swift file as base64 float32 (one string literal; no bundle resources, so the app, MCP and plug-in builds need no change).
- Fallbacks: M (`.model`) when the sample rate is not 22,050 Hz or the audio is shorter than one frame; templates after that, as today.
- Key changes: the same network over the five 30 s windows the detector already uses.
- Not in scope: retraining, tuning, a release, a commit or push without Alexander's OK, any Mixed In Key parity claim.

## Acceptance

- Python–Swift parity: on a fixed set of feature tracks, the Swift network matches the PyTorch ensemble prediction on every track.
- End to end: the Swift app path (AVAudioConverter decode) on the 126 fresh-catalog songs stays within 2 songs of the Python score (104/126). This is a parity check, not a new accuracy claim.
- Regression runner and the existing tests pass; the 24 tonic triads read correctly with the new method.
- Speed: report key-analysis time per track against M on arm64. Intel stays unmeasured unless a machine is available.
