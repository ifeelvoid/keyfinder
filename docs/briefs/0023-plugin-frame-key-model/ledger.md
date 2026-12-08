# Ledger — #0023 Port the T144cP key model to the plug-in

## 2026-12-05 — Start
- Authorized by Alexander ("Yes, port it here"). Local work only; no commit, push, release or install.
- The plug-in already resamples to 22,050 Hz mono (`AnalysisAudio`), and its parity tool and regression runner exist, so the port reuses both.

## 2026-12-05 — Implementation and checks
- `export_0022.py` takes an optional third argument and writes `KeyFinderVST/Source/FrameKeyModelWeights.h` (173,530 float literals, shortest round-trip form) from the same blob. Blob SHA-256 48ce98a3… unchanged; the regenerated Swift file is byte-identical (no git diff).
- `FrameKeyModel.h/.cpp` port `FrameKeyModel.swift` with the same Accelerate calls (`vDSP_fft_zrip`, `vDSP_mmul`) and the same float/double split. Weights and the filterbank are built once per process (about 8 MB for the shifted kernels, as in the app).
- `KeyDetector::Method::frame` added and adopted for both styles. The frame model decides the key; the chroma pass still runs for the pitch-energy display. Fallbacks as in Swift: M when the rate is not 22,050 Hz or the audio is shorter than 8,192 samples, then templates. The model path now runs for any `method != templates`, as in Swift.
- Key changes are not ported: the plug-in shows none.
- Parity (acceptance): `KeyFinderPluginParity trapHipHop frame` on the 246 fresh-catalog songs from #0022 (read-only, AVAudioConverter decode) gives the same key as the Swift app run on 246/246, 0 errors. Parity check, not a new accuracy claim. Wall time 103 s for 246 songs (0.42 s each, decode, chroma pass and frame model included).
- `KeyFinderPluginRegression`: PASS, including the new frame group (24/24 major and minor triads; 44.1 kHz and sub-frame audio defer to M; short audio still gets a key). VST3 host smoke: PASS (bit-exact pass-through, including 48 and 96 kHz). Universal VST3 grows from 7.5 MB to 8.9 MB. VST3 and AU are universal (x86_64, arm64).
- Docs: README and ACCURACY now say the 3.3.0 plug-in uses M and the next release brings the new model; `KeyFinderVST/README.md` lists the new files.
- Not committed, not version-bumped, not installed, not released.

## 2026-12-05 — Release 3.3.1 (Alexander: "Yea" to shipping 3.3.1: commit, push, publish, install)
- Version 3.3.0 → 3.3.1 in the same eight places as #0022. Built with `build-all.sh` (JUCE from `void-lyric-transcriber-plugin/libs/juce`) and `distribute.sh --skip-build`.
- Artifacts: DMG 10f6c3c6…, VST3 zip fefa977a…, AU zip 65f10ead….
- Checks on the release build: plug-in regression PASS, VST3 host smoke PASS, engine `swift test` 19/19, MCP `swift test` 21/21.
- Review gate: Approve with suggestions. Open: the plug-in–app parity run is not an automated test; sample-pack licence fit for public weights (from #0022).
- Pushed e5e0d36 to `main` (the push waited on a macOS prompt, then completed). Published https://github.com/ifeelvoid/keyfinder/releases/tag/v3.3.1, now the latest release; asset digests match the local SHA-256 values.
- Installed on this Mac: app from the DMG and both plug-ins report 3.3.1, universal, codesign verifies. The 3.3.0 copies were moved to the Trash and backed up in `dist/installed-backup-3.3.0-2026-12-05/`. The KeyFinder app was running during the install and needs a relaunch.
