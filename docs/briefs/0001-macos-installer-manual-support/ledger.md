# Ledger — #0001 KeyFinder 2.0 macOS installer, manual, and support

blc/2 #0001 in-progress a:done b:done c:done d:deferred

**Brief:** `docs/briefs/0001-macos-installer-manual-support/brief.md`
**Started:** 2026-11-07
**Branch:** `brief/0001-a-manual` (local only)

## Phases

| id | label | status | files | depends on |
|---|---|---|---|---|
| a | manual | done (uncommitted, `brief/0001-a-manual`) | `docs/manual/KeyFinder-Manual.md`, `make-manual.sh` | — |
| b | in-app support | done (uncommitted) | `Sources/KeyFinder/KeyFinderApp.swift`, `Views/HelpView.swift`, `README.md` | — |
| c | pkg installer | done (uncommitted; unsigned until Developer ID) | `installer/` (resources, distribution.xml), `make-pkg.sh` | a (bundles PDF) |
| d | dmg wrap | deferred — script written; blocked by cnn-backend venv signing (see Risks) | `make-dmg.sh` | c |

**Shape:** a and b are parallel tracks; c → d is a strict chain after a.

## Open decisions

- Support email: **resolved** — `alexander@ifeelvoid.net` (Alexander, 2026-11-07).
- Windows: **resolved** — out of scope; cannot be tested from this Mac.
- Signing: Developer ID Installer cert not present (only `Apple Development`). c builds
  unsigned until Alexander buys the Apple Developer Program membership. Blocks only the
  "signed" acceptance item, not the build.

## Complications found

- Working tree on `main` has substantial unrelated uncommitted work (Swift sources, build
  artifacts, DMGs, Windows exes). Preserved untouched; branch carries it as-is.
- `HelpView.swift` header says "v1.4".
- `KeyFinderVST.jucer` declares `pluginIsSynth,pluginWantsMidiIn` — an analysis plugin
  registered as a synth. Not in scope; flagged for Alexander.
- JUCE licensing (checklist item): free tier terms need confirming against the JUCE
  version used. Not in scope; flagged.

## Deviations from BLC

- Ledger not committed/pushed to `main`: no commit/push authorization given.
- No secondary memory file: durable memory only on explicit request.
- One local branch reused across phases since nothing is committed per phase.

## Log

### 2026-11-07

**Built**
- a: `docs/manual/KeyFinder-Manual.md` + `manual.css` + `make-manual.sh` (pandoc → HTML →
  headless Chrome PDF). 10-page PDF with cover, contents, support. Content checked against
  source: live capture = default input device (AVAudioEngine), plugin export formats,
  shortcuts, no folder-drop support.
- b: `Utilities/SupportLinks.swift` (email constant, bundled-manual lookup, prefilled
  mailto). Help menu: "KeyFinder Manual", "Contact Support…". HelpView: version from
  bundle (was hard-coded v1.4), SUPPORT section, Camelot +7 relabelled "energy boost".
  `build-app.sh`: `NSMicrophoneUsageDescription` added, `LSMinimumSystemVersion` 10.15 → 12.0
  (matches `Package.swift` `.macOS(.v12)`), manual bundled into app Resources.
  README: Install, Support, Packaging sections; live-input claim corrected.
- c: `installer/` (distribution.xml, welcome/conclusion HTML, background art source) +
  `make-pkg.sh`. Three components (app+manual, VST3, AU); plug-in choices enabled only on
  Apple Silicon; macOS ≥ 12 volume check; app non-relocatable; light/dark HiDPI
  backgrounds; signs/notarizes when certs/profile exist.
- d: `make-dmg.sh` now ships `Install KeyFinder.pkg` + manual instead of loose plug-ins.

**Tests / verification**
- `swift build` passes.
- `make-manual.sh` → PDF, 10 pages, contains support email (pdftotext).
- `make-pkg.sh` exit 0 → 163 MB `build/Install KeyFinder.pkg`. Expanded with
  `pkgutil --expand-full`: install locations correct, `relocate` count 0, resources present
  incl. inlined CSS, payload app Info.plist has mic string + min 12.0, manual in
  Resources. `pkgutil --check-signature`: no signature (expected).
- Installer UI not captured: Terminal lacks Screen Recording permission. Background art
  rendered and inspected separately (light + dark). Real install (`sudo installer`) not
  run — would overwrite Alexander's installed app/plug-ins.
- `make-dmg.sh` not completed: fails at its pre-existing `codesign --verify --deep
  --strict` because of the bundled venv.

**Deviations**
- `style.css` dropped by productbuild → CSS inlined into the HTML pages.
- `build-app.sh` does `rm -rf build`, which deleted untracked `build/KeyFinder-v2.0.dmg`;
  backed up beforehand to `~/KeyFinder-dmg-backup-20261107/` and restored byte-identical.

**Unresolved risks**
- **cnn-backend bundling (pre-existing WIP, not this brief):** 666 MB venv whose
  `venv/bin/python*` symlink outside the bundle → strict codesign fails, won't run on
  other Macs, blocks notarization and the DMG step.
- No Developer ID certs → installer, app, DMG unsigned. Needs Apple Developer Program.
- Plug-in is arm64-only and ad-hoc signed.
- `KeyFinderVST.jucer` registers the analyzer as a synth with MIDI in.
- `LICENSE` has no copyright holder ("Copyright (c) 2024"); manual says IFEELVOID.
- README OCLP section still references `LSMinimumSystemVersion` 13.0.
- JUCE licence terms unconfirmed.
