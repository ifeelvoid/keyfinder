# KeyFinder 3.0

Key, tempo and DJ-prep analysis for macOS — a desktop app plus a VST3 / Audio Unit
effect plug-in. Free, open source, and fully local: your audio is only read, never
modified and never uploaded.

**[Download KeyFinder 3.0](https://github.com/ifeelvoid/keyfinder/releases/latest)** ·
macOS 12 or later · Intel and Apple Silicon

https://github.com/user-attachments/assets/392c76a8-d702-43f6-81ab-cc60a1e6103c

![KeyFinder library: key, Camelot code, tempo and waveform for each track, with the Camelot wheel and mix suggestions for the selected track](docs/screenshots/app-library.png)

<p align="center">
  <img src="docs/screenshots/plugin-file.png" width="380" alt="KeyFinder plug-in FILE tab showing key, Camelot code, tempo and pitch energy">
</p>

<p align="center"><sub>The desktop app (top) and the VST3 / AU plug-in (bottom), shown with synthetic demo tracks.</sub></p>

## What's new in 3.4

- **KeyFinder tells you when it isn't sure.** When the top two keys are close, the app, the
  LIVE screen, the VST3 / AU plug-in and the AI-assistant answers mark the key "not sure" and
  show the next guess, for example "Not sure: C minor (maybe G minor)". The app also names the
  notes that would decide between the two and how clearly they are heard.
- Tested once on 823 public clips whose keys were checked by people (GTZAN, nine genres): keys
  it was sure of were right 71% of the time, keys it flagged 37% (hip-hop clips: 55% vs 27%,
  79 clips). When it flags a key, the right one is among its two guesses about two times in
  three, so treat the second guess as a hint, not an answer.
- The main key is unchanged from 3.3.2. Tracks already in your library get the note when you
  analyze them again.

## What's new in 3.3

- **Better key detection for hip-hop and trap.** The app, the AI-assistant tools and (since
  3.3.1) the VST3 / AU plug-in use a new, larger key model trained partly on producer
  sample-pack loops. It is about twice as fast. Measured with 3.3.2 on songs it was not
  trained on:
  - 65.9% exact keys on 493 EDM tracks whose keys were checked by people (GiantSteps-MTG
    test half; previous model 57.0%).
  - Hip-hop has no human-checked test yet. On 126 catalog songs where two other detectors
    agreed, it matches 81.0% (previous 69.8%). On 259 type beats it matches the file-name
    key 56.0% (previous 46.3%); those keys came from the samples used or from another key
    detector. Both are agreement, not accuracy.
- **3.3.2** trains the model again without loops from Splice packs, because Splice's terms
  do not allow its sounds as AI training material.
- Full results and limits: [ACCURACY.md](ACCURACY.md).
- Tracks already in your library keep their old key until you analyze them again.

## What's new in 3.0

- **New key model.** KeyFinder now detects keys with its own small trained model
  instead of fixed templates. On 493 human-labelled EDM test recordings (GiantSteps-MTG)
  it scored 57% exact keys, up from 41% for the previous detector.
- **New tempo detector.** Reads bar-level rhythm rather than single beats, which fixes
  most half-time and 2/3 errors on hip-hop and trap. The other octave is always shown
  as a Half-time / Double-time alternative.
- **Redesigned app.** One consistent layout across analysis, cues, mix planning and
  export, with seven themes.
- **Plug-in is now an audio effect.** Put it on any audio track or the master. It
  listens continuously, and HOLD freezes the current read. (2.0 registered it as an
  instrument.)
- **DJ preparation.** Cue suggestions you approve before export, a harmonic mix
  planner, and a persistent crate with manual key corrections.
- **MP3 fix.** Some MP3s that previously failed to load now analyze correctly.

**3.0.1** hardens the exports: CSV cells that a spreadsheet would run as formulas are
neutralized, Virtual DJ and iTunes XML drop characters XML forbids, and a failed save
is reported instead of looking successful.

**3.0.2** fixes LIVE mode with external audio interfaces: it now opens the chosen input
directly at that input's own format, starts and stops without blocking the window, and
says so when an interface is disconnected.

**3.1.0** lets AI assistants use KeyFinder as a DJ tool. A local MCP server ships inside
the app, so ChatGPT desktop, Claude Desktop, Codex or Cursor can analyze tracks and folders,
find harmonically compatible tracks, build a set and check whether a sample fits. Audio
never leaves the Mac, assistants only see folders you allow in Settings → AI Assistant,
and the server never changes or deletes files. Setup: [docs/AI-ASSISTANT.md](docs/AI-ASSISTANT.md).

**3.2.0** makes that one click: **KeyFinder → Connect AI Assistants…** lists Claude,
ChatGPT and Codex, Claude Code, Cursor and VS Code with a Connect button for each. Select
tracks in Finder and ask your assistant "what key is this?" to get key and BPM without
typing a path.

**3.2.1** tidies that list: one **Claude** row now connects both the Claude app and Claude
Code, and **Grok Build** replaces Cursor.

Measured results and their limits are in [ACCURACY.md](ACCURACY.md). KeyFinder makes
no accuracy-parity claim against any commercial product.

## Features

**Desktop app**
- Drop files or folders to get key, Camelot code, BPM and an energy estimate.
- Suggested intro, outro and energy-change cues, snapped to detected downbeats.
  Audition, rename, adjust and approve them; only approved cues are exported.
- Mix planner ranks harmonically compatible tracks within 8% tempo distance, with
  Hold, Lift or Ease energy direction and the reasons for each suggestion.
- Crate that remembers results, manual corrections, cue approvals and beat grids.
- Live input analysis from any audio device.
- Export: Rekordbox XML (playlist, tempo markers, approved cues), CSV, and
  experimental Traktor NML.
- Themes: Dark, Light, System, Midnight, Ember, Forest and Paper.

**Plug-in (VST3 and AU)**
- LIVE: continuous key and tempo read of whatever passes through the track.
- FILE: drop a WAV, AIFF, MP3, M4A or FLAC onto the plug-in to analyze it.
- Audio passes through untouched.
- Uses a C++ port of the same engine as the app.

## Install

1. Download `KeyFinder-v3.2.1.dmg` from the
   [releases page](https://github.com/ifeelvoid/keyfinder/releases/latest) and open it.
2. Drag **KeyFinder.app** onto **Applications**.
3. For the plug-in, copy the two bundles in the DMG's `Plug-Ins` folder into
   `~/Library/Audio/Plug-Ins/VST3` and `~/Library/Audio/Plug-Ins/Components`, then
   rescan plug-ins in your DAW.

KeyFinder is an independent release and is not notarized by Apple, so macOS asks you
to confirm it the first time you open it. The DMG's `INSTALL.txt`
([same text here](packaging/INSTALL.txt)) has the exact clicks for each macOS version.

Upgrading from 2.0: re-add the plug-in to your tracks as an effect. Your crate is kept
in `~/Library/Application Support/KeyFinder/`.

## Limits

- Key detection can confuse relative major/minor and struggles with key changes and
  ambiguous harmony. Confidence is an algorithm score, not a measured success rate.
- Tempo covers 60–180 BPM with one fixed grid per track. Very fast material
  (drum & bass at 170+) is usually reported at half time, with the full tempo as the
  alternative. The detector is built for 4/4 loop-based music (hip-hop, trap, EDM);
  expect more tempo errors on rock, jazz, swing and anything in 3/4.
- Energy is a loudness estimate, not a danceability rating.
- CSV exports are reference files, not native tags or Serato integration. Check a
  Rekordbox or Traktor import in a spare library before relying on it at a gig.

## Build from source

Requires macOS 12+, Xcode with Swift 5.9+, CMake, and a
[JUCE 8](https://github.com/juce-framework/JUCE) checkout for the plug-in.

```sh
bash build-app.sh                                        # dist/KeyFinder.app (universal)
bash install-vst.sh --build-only --juce-dir /path/to/JUCE  # VST3 + AU
bash make-dmg.sh                                         # dist/KeyFinder-v3.2.1.dmg
```

Nothing is installed or published by these scripts unless you pass `--install`
(plug-ins) or `--notarize` (`distribute.sh`). Set `SIGNING_IDENTITY` to sign with a
Developer ID; otherwise the build is ad-hoc signed. `KEYFINDER_SDK`,
`KEYFINDER_SWIFT_BUILD_DIR` and `KEYFINDER_PLUGIN_BUILD_DIR` select a specific SDK or
build directory.

## Test

```sh
swift test --package-path Sources/KeyFinderEngine
swift run --package-path Sources/KeyFinderEngine KeyFinderRegression
bash tools/test-crate.sh
bash tools/test-app-workflows.sh
bash tools/test-live-analysis.sh
bash tools/test-release-scripts.sh
python3 -m unittest discover -s tools/free-key-benchmark -v
python3 -m unittest discover -s tools/key-challenge -v
python3 -m unittest discover -s tools -p 'test_catalog_agreement.py' -v
```

The tests use generated audio and temporary libraries. They never touch your crate,
your microphone or your installed plug-ins. `tools/test-engine-xctest.sh` runs the
XCTest files on machines that only have the Command Line Tools.

## Repository layout

| Path | Contents |
|---|---|
| `Sources/KeyFinder` | macOS app (SwiftUI) |
| `Sources/KeyFinderEngine` | Analysis engine, regression runner, benchmarks |
| `KeyFinderVST` | VST3 / AU plug-in (JUCE, C++ port of the engine) |
| `tools` | Tests, benchmark and evaluation scripts |
| `docs/briefs` | Design briefs and evidence ledgers for each change |

## Credits and licence

Code: MIT ([LICENSE](LICENSE)). The key-model weights derive from CC BY-SA 4.0
annotations (GiantSteps+ and GiantSteps-MTG) and are offered under the same terms;
see [packaging/CREDITS.txt](packaging/CREDITS.txt).

Made by [IFEELVOID](https://github.com/ifeelvoid).
