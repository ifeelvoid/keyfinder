# Port the T144cP key model to the VST3 / AU plug-in
**Serial:** #0023 · **Created:** 2026-12-05 · **Author:** ifeelvoid@proton.me · **Depends on:** #0022

## Outcome

Since 3.3.0 the app and the assistant tools use T144cP, but the plug-in still uses M, so the two can show different keys for the same file. Alexander said "Yes, port it here" on 2026-12-05. This brief ports the #0022 Swift front end and network to the plug-in's C++ so that the plug-in and the app agree.

## Scope

- C++ copy of `FrameKeyModel.swift`: same front end (22.05 kHz, numpy Hann 8192, hop 2048, 144 triangular quarter-tone bins from MIDI 33, per-track max normalization, log1p(1000·x), first 180 s) and same 5-seed network, summed log-softmax, `rankedModel` confidence. Uses Accelerate (vDSP FFT and `vDSP_mmul`) as the Swift code does; the plug-in is macOS-only.
- Weights: `export_0022.py` also writes a C++ header from the same frozen `.pt` files. The float blob SHA-256 must stay 48ce98a3….
- `KeyDetector::Method::frame` becomes the adopted method for both styles. Fallbacks as in the app: M when the rate is not 22,050 Hz or the audio is shorter than 8,192 samples, then templates. The pitch-energy display keeps its current source (the chroma pass).
- The plug-in shows no key changes, so the five-window change pass is not ported.
- Not in scope: retraining, a version bump, a commit, push, release or install without Alexander's OK, any Mixed In Key parity claim.

## Acceptance

- Parity: the plug-in's C++ detector (`KeyFinderPluginParity … frame`) gives the same key as the Swift app path (`analyze-key`) on the 246 fresh-catalog songs used in #0022, allowing at most 2 disagreements. Same decoder on both sides (AVAudioConverter), so the expected result is full agreement.
- `KeyFinderPluginRegression` passes, with a new check that the 24 tonic triads read correctly through the frame method and that 44.1 kHz input falls back.
- The VST3 and AU build universally (arm64 and x86_64). The host smoke test passes.
