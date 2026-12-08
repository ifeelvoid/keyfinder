# #0024 ledger

- 2026-12-06 — Brief filed and started (Alexander: "Yes, retrain"). Licence check: 21 licence files in 16 of the 91 training-pack folders mention no AI or training. Splice terms prohibit AI training (2.3.1.4 (h)). Cymatics terms pages (2020) do not mention AI; the Cymatics sample licence page was not found (404).
- 2026-12-06/07 — Seeds 10–12 trained (validation 70.9, 69.5, 68.8%); the process was killed at 4 h 09 min when the session ended. 281 Splice loops removed (the other 21 of 302 listed were never in the #0021 feature set). Seeds 13–14 restarted detached with KEY_SEEDS=13,14 (train() seeds itself per seed).
- 2026-12-07 — Seeds 13–14 done (validation 68.8, 69.5%). T144cQ ×5 scored once:

| Set | T144cQ | M | vs M | T144cP (3.3) | vs T144cP |
|---|---:|---:|---|---:|---|
| Fresh catalog (primary, 126) | 102 (81.0%) | 88 (69.8%) | +20/−6, p = 0.0094 | 104 | +0/−2; 124/126 same |
| 259 beats (guard) | 145 (56.0%) | 120 (46.3%) | +40/−15, p = 0.0010 | 144 | +5/−4; 245/259 same |
| MTG test (guard, 493) | 325 (65.9%) | 281 (57.0%) | +84/−40, p < 0.001 | 321 | +9/−5; 473/493 same |

  Verdict: primary passes (+11.1 points, p < 0.05); beats guard passes (145 ≥ 134); MTG guard passes. Third use of the fresh-catalog labels.
- 2026-12-07 — Exported T144cQ to `FrameKeyModelWeights.swift` and `KeyFinderVST/Source/FrameKeyModelWeights.h` (blob SHA-256 41d1e194…; `export_0022.py` now takes KEY_PREFIX / KEY_SOURCE). Checks: engine `swift test` 19/19; MCP `swift test` 21/21; plug-in regression PASS (incl. 24 triads, fallbacks); Swift app path (`KEYFINDER_KEY_STYLE=trapHipHop KEYFINDER_KEY_METHOD=frame analyze-key`, 246 songs, 0 errors) agrees with PyTorch on 228/246 (decoder differences, as #0022's 234/246) and scores 102/126, identical to Python; plug-in parity tool = Swift on 246/246.
  Deviation: the first Swift run omitted KEYFINDER_KEY_METHOD and used templates (105/246); discarded and re-run.
- 2026-12-07 — README and ACCURACY.md updated for T144cQ (3.3.2 note). Exporter regression: default settings still reproduce the 3.3.1 Swift file and C++ header byte for byte. Not committed; no version bump, release or install yet (needs Alexander's OK).
- 2026-12-08 — Release 3.3.2 (Alexander: "Ship"). Version 3.3.1 → 3.3.2 in the same eight places. Built with `build-all.sh` (JUCE from `void-lyric-transcriber-plugin/libs/juce`) and `distribute.sh --skip-build`; plug-in zips made from the signed bundles in the DMG. App, VST3 and AU report 3.3.2, codesign verifies, VST3 is universal.
  Artifacts: DMG 999a0687…, VST3 zip 34ba89a4…, AU zip 02f5d6c1….
  Checks on the release build: plug-in regression PASS, VST3 host smoke PASS (48 and 96 kHz bit-exact), engine `swift test` 19/19, MCP `swift test` 21/21.
  Review gate: Approve with suggestions. Open: the app–plug-in parity run is a manual check, not an automated test; the weights are generated data checked by the regression suite and the recorded scoring runs.
- 2026-12-08 — Pushed a0dc23f to `main` (the push waited on a macOS prompt, then completed). Published https://github.com/ifeelvoid/keyfinder/releases/tag/v3.3.2 (tag at a0dc23f). Installed on this Mac: app and both plug-ins report 3.3.2, codesign verifies; the 3.3.1 copies were moved to the Trash and backed up in `dist/installed-backup-3.3.1-2026-12-08/`. The app was running during the install and needs a relaunch.
