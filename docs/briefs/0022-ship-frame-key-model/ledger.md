# Ledger — #0022 Ship the T144cP key model

## 2026-12-05 — Start
- Authorized by Alexander ("Yes") after the #0021 result. Local work only; no commit, push or release.
- The app already decodes to 22,050 Hz mono (`AudioProcessor.readAnalysisAudio`), so the front end needs no resampler on the app path.

## 2026-12-05 — Implementation and checks
- `tools/key-model/export_0022.py` writes `FrameKeyModelWeights.swift` (173,530 float32, base64; blob SHA-256 48ce98a3…). `FrameKeyModel.swift` ports the front end and network (vDSP FFT, one `vDSP_mmul` per seed over all 12 shifted kernels).
- `KeyMethod.frame` added and adopted for both styles. It falls back to M when the rate is not 22,050 Hz or the audio is shorter than 8,192 samples; templates after that.
- End-to-end parity (Swift app decode, `analyze-key`, 246 fresh-catalog songs): agrees with the PyTorch ensemble on 234/246. On the 126 labelled songs: 104/126, identical to the Python score. The 12 disagreements come from the decoder (AVAudioConverter vs ffmpeg) and float16 feature storage in Python. This is a parity check, not a new accuracy claim.
- Speed, arm64, same 246 songs, decode included: frame 0.167 s median per song vs M 0.346 s. Intel (x86_64) compiles; speed not measured.
- Regression runner: 26 groups pass, including the new group (24/24 tonic triads; short and 44.1 kHz audio fall back to M). `swift test`: all pass. App, engine and MCP release builds complete.
- MCP analysis cache moved from `analysis-v1` to `analysis-v2`, so the assistant tools do not serve M keys from the old cache.
- Deviation, open: the app's library (`library-v2.1.json`) keeps keys from earlier analyses until a track is re-analysed. Left unchanged; dropping it would discard Alexander's library.
- Not committed, not installed, not released.
