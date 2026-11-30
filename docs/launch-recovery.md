# Launch integrity

Audio tag writing is explicitly unavailable in this checkout. The model returns no success report, shows an explanation, and does not modify selected audio. Use the existing text/playlist exports for analysis. Do not advertise metadata editing until real writes and readback tests exist.

`make-dmg.sh` now packages an existing signed `build/KeyFinder.app`. It refuses a missing app, a binary lacking either arm64 or x86_64, or a failed codesign verification. It copies the full bundle with ditto and preserves Info.plist/resources. Build the app with build-app.sh before packaging.

Fixture tests exercise all three refusal gates and metadata/resource preservation. They do not certify a real signature, notarization, plugin architecture or DAW compatibility. Inspect and test the final real app and optional AU/VST3 packages on their target hosts before distribution. Other worktrees contain different pending work and were preserved.
