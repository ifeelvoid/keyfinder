# KeyFinder 2.0 — macOS installer, manual, and support

**Serial:** #0001 · **Created:** 2026-11-07 · **Author:** ifeelvoid@proton.me · **Depends on:** —

## Why

The Raytown Productions "Vibe Coded Plugins" checklist flags plugins that ship with no
installer, an unsigned installer, no manual, or no support. KeyFinder 2.0 ships a DMG that
asks the user to copy `KeyFinderVST.vst3` / `.component` into Library folders by hand, has
no manual, and no support contact anywhere. KeyFinder is free; the goal is to look and
behave like a serious product.

## Scope

1. **Branded macOS `.pkg` installer** (`productbuild` distribution):
   - IFEELVOID-styled welcome, license (MIT), conclusion pages and background.
   - Components the user can toggle: KeyFinder.app → `/Applications`,
     VST3 → `/Library/Audio/Plug-Ins/VST3`, AU → `/Library/Audio/Plug-Ins/Components`,
     manual PDF → `/Applications/KeyFinder Manual.pdf`... (final location decided in build).
   - Signs with `Developer ID Installer` and notarizes when the cert and notary profile
     exist; otherwise builds unsigned and says so loudly.
   - DMG wraps the `.pkg` + manual instead of loose plugin folders.
2. **User manual** (Markdown source in repo → PDF): install, first launch, File/Live/Export
   modes, plugin usage in a DAW, Camelot notation, troubleshooting, uninstall, support.
3. **Support contact** `alexander@ifeelvoid.net` in: manual, installer conclusion page,
   README, and the app's Help menu ("Contact Support…", "KeyFinder Manual").
4. Fix stale version string in `HelpView.swift` (says v1.4).

## Out of scope

- Windows installer (no way to test on Windows from this Mac — explicit user decision).
- AAX (needs Avid developer account + PACE signing).
- Buying the Apple Developer Program membership (user action).
- Changing detection logic.

## Acceptance

- `./make-pkg.sh` (or equivalent) produces a `.pkg` that `pkgutil --check-signature` and
  `installer -pkg … -target CurrentUserHomeDirectory`/`-dominfo` accept, and whose payload
  lists the app, VST3, AU at the right paths (`pkgutil --payload-files`).
- Installer UI resources render (welcome/license/conclusion present in the distribution).
- Manual PDF generated from source, contains support email.
- `swift build` passes with the Help-menu changes.
- No public claim of "signed/notarized" until a Developer ID build actually verifies.
