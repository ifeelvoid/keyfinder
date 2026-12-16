# #0026 ledger

- 2026-12-13 — Brief filed and started (Alexander: "Yes, full scope"). Code check: `ranked()` (KeyModel.swift) already finds the runner-up key and uses the probability margin (best − second) as confidence; it returns only the best key.
- 2026-12-13 — Threshold set on exposed sets only (`tools/key-model/notsure_0026.py`, PyTorch T144cQ ×5 from `dist/key-0024/runs`; MTG test 493, beats 259, fresh-catalog 126 = 878). The 20% quantile of the margin is 0.078; **frozen at 0.08** before any locked set is scored. At 0.08:

| Set | Sure, exact | Not sure, exact | Not sure, right key among the two shown |
|---|---|---|---|
| All 878 | 501/696 (72.0%) | 71/182 (39.0%) | 130/182 (71.4%) |
| MTG test 493 | 285/394 (72.3%) | 40/99 (40.4%) | 73/99 (73.7%) |
| Beats 259 | 120/190 (63.2%) | 25/69 (36.2%) | 45/69 (65.2%) |
| Catalog 126 | 96/112 (85.7%) | 6/14 (42.9%) | 12/14 |

  Output `dist/key-0026/exposed-margins.json`. The "either key" share is close to the proposed 70% bar.
- 2026-12-13 — Engine: `KeyAmbiguity.swift` (runner-up key, margin, threshold 0.08, deciding notes from a pitch-class profile of the frame-model spectrum, one-line summary); `KeyDetector.detectKeyReading()` and `AnalysisResult.keyAmbiguity` carry it; frame model only (fallback paths give nil). `detectKeyWithChanges` is unchanged for existing callers. 8 new tests written first (red: compile failure), then green; engine `swift test` 27/27. KeyFinderBenchmark records `runnerUpKey`, `notSure`, `ambiguitySummary`.
  Check on the exposed fresh 246 (Swift path): main key unchanged on 246/246 against the 3.3.2 run; 45 marked not sure.
- 2026-12-13 — **Locked GTZAN set, use 1 of 3** (labels SHA-256 62dbb542… unchanged; benchmark copy `dist/key-0026/gtzan-bench-manifest.json` differs only in the `excluded` field's format). Deviation: the first launch failed on that format before analysing any file. Scored once with `tools/key-model/notsure_locked_0026.py`:

| GTZAN | Sure, exact | Not sure, exact | Gap | Fisher p | Not sure, right key among the two |
|---|---|---|---|---|---|
| All 823 | 443/625 (70.9%) | 74/198 (37.4%) | 33.5 pts | 7e-17 | 133/198 (67.2%) |
| Hip-hop 79 | 23/42 (54.8%) | 10/37 (27.0%) | 27.7 pts | 0.022 | 19/37 (51.4%) |

  Overall exact 517/823 (62.8%; first key result on GTZAN). Pass rule: the sure/not-sure gap **passes**; "right key among the two shown ≥ 70%" **fails** (67.2%; hip-hop 51.4%). The bar is not moved after the fact. Of the 65 not-sure misses outside the pair: 37 other, 16 fifth, 9 parallel, 3 relative.
  Consequence: the flag is backed on GTZAN; a display that implies "it is one of these two" is not. The 80-song by-ear set is still to come.
- 2026-12-13 — Wording changed from the default "C minor or G minor" to "Not sure: C minor (maybe G minor)" (Alexander's option 2 in the brief), because GTZAN showed the right key is among the two only 67.2% of the time. Decision by the assistant on that evidence; Alexander can reverse it.
- 2026-12-13 — Plug-in: `KeyDetector::rankedPair`, `KeyResult.runnerUpFullName/runnerUpShortName/notSure`, `notSureThreshold = 0.08`; FILE and LIVE tabs show "NOT SURE · maybe Gm" under the key (no deciding-note text: no room; the pitch-energy bars already show the notes). Deviation from scope item 3 for the plug-in only. Regression adds runner-up and flag checks: PASS; VST3 host smoke PASS. Parity on the fresh 246 against the Swift run: key 246/246, runner-up 246/246, not-sure flag 246/246. Snapshot `dist/key-0026/snapshots/plugin-file.png` checked: the line sits under "Dm" and clears the pitch-energy header.
- 2026-12-13 — App: `TrackAnalysis.keyNotSure` (stored), detail panel shows the summary sentence in orange under the key name; LIVE screen shows "Not sure · maybe Gm" under the key (fixed-height line); AI server `TrackSummary.keyNotSure` (nil when sure) and the analyze-track tool text tells assistants to pass it on. AI cache folder moves to `analysis-v3`, so cached tracks re-analyse once. Tests: engine 29/29 (2 summary tests added), MCP 21/21. `build-app.sh` builds. **Not checked on screen in the app** (would need the user's library re-analysed).
- Open: the 80-song by-ear set (needs Alexander's sheet); then the brief's final pass decision. Nothing committed, no version bump, no release.
- 2026-12-15 — Final test basis: GTZAN only (the #0025 by-ear set was dropped). Verdict against the brief's pass rule: the sure/not-sure gap passes (33.5 points, p = 7e-17; hip-hop 27.7 points, p = 0.022); "right key among the two shown ≥ 70%" fails (67.2%; hip-hop 51.4%). The flag ships with the "maybe" wording; nothing may say the right key is one of the two.
  Proposed public claim (assistant draft, needs Alexander's OK, valid only once the mode is released): "When KeyFinder isn't sure of a key, it says so and shows its next guess. On 823 public clips whose keys were checked by people (GTZAN, nine genres), keys it was sure of were right 71% of the time; keys it flagged were right 37% of the time (hip-hop clips: 55% vs 27%, 79 clips). When it flags a key, the right one is among its two guesses about two times in three."
- 2026-12-15 — Release 3.4.0 (Alexander: "you can ship and install it"). Version 3.3.2 → 3.4.0 in the same eight places. README "What's new in 3.4" and ACCURACY.md (GTZAN rows: 517/823 = 62.8%, hip-hop 33/79 = 41.8%; "Not sure" flag section) use the GTZAN numbers from this ledger. Built with `build-all.sh` and `distribute.sh --skip-build`; zips from the signed bundles in the DMG. App, VST3, AU report 3.4.0, codesign verifies, plug-ins universal. Artifacts: DMG b5ad3d57…, VST3 zip aa8dc030…, AU zip 90b8e183…. Checks on the release build: plug-in regression PASS, VST3 host smoke PASS, engine 29/29, MCP 21/21.
  Review gate: Approve with suggestions. Couldn't verify: the app's detail-panel and LIVE-screen "not sure" lines have no automated test and were not seen on screen; the SwiftUI layout is unchecked.
