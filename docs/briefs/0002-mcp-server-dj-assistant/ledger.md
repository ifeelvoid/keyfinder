# Ledger — #0002 KeyFinder MCP server and AI DJ assistant

`blc/2 #0002 in-progress a:in-progress(brief/0002-a-engine-dj-tools) b:in-progress(brief/0002-a-engine-dj-tools) c:in-progress(brief/0002-a-engine-dj-tools) d:in-progress(brief/0002-a-engine-dj-tools) e:deferred`

**Brief:** `docs/briefs/0002-mcp-server-dj-assistant/brief.md`
**Started:** 2026-11-12
**Branch:** `brief/0002-a-engine-dj-tools` (local only, nothing committed — see Decisions)

## Phases

| id | label | status | files | depends on |
|---|---|---|---|---|
| a | engine dj tools | in-progress (`brief/0002-a-engine-dj-tools`) — built and tested, uncommitted | new files in `Sources/KeyFinderEngine/Sources/KeyFinderEngine/` (Camelot, HarmonicMixer, SampleFit, AnalysisCache) + engine tests | — |
| b | mcp server | in-progress (`brief/0002-a-engine-dj-tools`) — built and tested, uncommitted | new package `Sources/KeyFinderMCP/` (stdio JSON-RPC, tools, path guard) + tests, scripted session | a |
| c | packaging | in-progress (`brief/0002-a-engine-dj-tools`) — built, uncommitted; manual PDF not regenerated | `make-mcp.sh`, `build-app.sh`, `docs/manual/KeyFinder-Manual.md`, `plugin/keyfinder/`, `.gitignore` | b |
| d | live checks | in-progress (`brief/0002-a-engine-dj-tools`) — Claude client and ChatGPT engine (`codex exec`) both passed; ChatGPT desktop GUI not driven; directory submission pending | — (Claude Desktop, ChatGPT desktop; submission prep) | c |
| e | app migration | deferred — the app's `AudioAnalysisModel.swift` has uncommitted #0001/CNN work; moving Smart DJ onto the engine's `HarmonicMixer` waits until that is committed | `Sources/KeyFinder/Models/AudioAnalysisModel.swift` | a, #0001 work committed |

## Dependency structure

Strict chain a → b → c → d. Phase e can run in parallel with b–d once its blocker clears.

## Decisions

- **MCP implementation: a minimal stdio JSON-RPC layer written by hand, no SDK.**
  The official `modelcontextprotocol/swift-sdk` (0.12.1) needs macOS 13 and Swift tools
  6.1. It pulls in swift-nio, swift-system, swift-log and eventsource, and depends on
  `swift-docc-plugin` from `branch: "main"`, which is unpinned. KeyFinder targets macOS 12. Five
  tools over stdio need `initialize`, `tools/list`, `tools/call`, `ping` and notifications;
  writing that by hand is small and adds no dependency to sign or bundle.
- **MCP server is its own package** (`Sources/KeyFinderMCP/Package.swift`, like the engine),
  not a target in the root `Package.swift`. The root manifest has uncommitted #0001 work.
- **Brief 0001 work is not touched.** `brief/0001-a-manual` and `main` both point at
  `affc280`; all of #0001's work is uncommitted in the working tree. `brief/0002-a-…` was
  cut from the same commit with the tree carried along. This brief edits only new files
  until phase c.
- **No commits or pushes yet.** Alexander authorized starting the work, not git writes.
  The BLC "push ledger to main" step is not done.

## Complications found

- **Engine writes to stdout.** `KeyDetector.swift` on `main` prints `DEBUG:` lines
  (the working tree removes some). On a stdio MCP server, stdout carries the protocol. The
  server must send any other stdout output to stderr before starting the engine.
- App analysis cache (`FileHasher`, app target) is not reachable from the engine; phase a
  adds an engine-level cache in its own directory rather than sharing the app's.
- `build-app.sh` and the manual have uncommitted #0001 edits; phase c touches them.
- Unsigned bundled binary: Gatekeeper risk on other Macs (see #0001 ledger; no Developer ID).

## Open decisions

- Directory listing (blocks the end of d): OpenAI allowlisting for local-MCP submission is
  Alexander's request to make; submitting needs his explicit go-ahead.

## Log

- 2026-11-12 — Filed #0002, wrote ledger, cut `brief/0002-a-engine-dj-tools`.
- 2026-11-12 — Phase a: `Camelot.swift`, `SampleFit.swift`, `TrackSummary.swift` (summary +
  `AnalysisCache`), `HarmonicMixer.swift`, `Tests/HarmonicToolsTests.swift` (Swift Testing).
  `swift test` (engine): 15 tests pass. Root `swift build` passes; app files untouched.
  Bug found by test: `URL.resourceValues` caches per URL value, so a re-exported file kept
  its stale cache entry. Now reads attributes from disk.
- 2026-11-12 — Phase b: package `Sources/KeyFinderMCP` (`JSONValue`, `PathGuard`,
  `Arguments`, `ToolDefinitions`, `ToolBox`, `MCPServer`, `keyfinder-mcp/main.swift`).
  `swift test`: 17 tests pass (protocol, tools, path guard, folder listing, out-of-order
  parallel analysis). main.swift keeps a dup of the real stdout for the protocol and points
  fd 1 at stderr, so engine prints cannot corrupt the stream.
  Bugs found and fixed: (1) a folder listing followed symlinks out of the allowed roots, and
  `/var` vs `/private/var` spellings broke path matching. Listed files are now resolved and
  re-checked against the roots. (2) The parallel `analyzeMany` misfiled results under real
  analysis (1 of 4 files returned); rewritten around an index iterator and `group.next()`,
  with a regression test.
- 2026-11-12 — Scripted stdio session (`/tmp/kf-mcp-session/drive.py`, release binary,
  4 synthesized WAVs with known keys): every stdout line is valid JSON-RPC; initialize,
  tools/list, all 5 tools, outside-root refusal and ping all correct. Detected keys match all 4
  fixtures (A minor 8A, C major 8B, E minor 9A, F# major 2B). Tempo: 123 / 123 / 63 / 99.4
  against true 124 / 124 / 126 / 100. The 63 is a half-tempo reading from the existing
  engine BPM detector. Out of scope here; half/double-time matching absorbs it.
- 2026-11-12 — Phase c: `make-mcp.sh` builds a universal (arm64 + x86_64) binary in one
  `swift build --arch arm64 --arch x86_64` (per-arch builds share one output path on this
  toolchain and overwrote each other). It signs ad-hoc when no Developer ID is found, and
  writes `build/KeyFinder-plugin.zip` (plugin.json with `requires_local_executor`, stdio
  `mcp.json` using `${PLUGIN_ROOT}/bin/keyfinder-mcp`, `skills/dj-assistant/SKILL.md`,
  icon 64×64 3.4 KB, logo). `build-app.sh` calls it and copies the binary into
  `Contents/MacOS/` (syntax-checked; full app build not run because it `rm -rf build`s and
  remakes the DMG). The manual has a new "Use KeyFinder with an AI assistant" section. Its
  PDF was **not** regenerated: `make-manual.sh` needs Google Chrome, which is no longer in
  /Applications. Privacy/terms URLs (`ifeelvoid.net/privacy`, `/terms`) return 200; their
  coverage of KeyFinder was not reviewed.
- 2026-11-12 — Phase d: live check with a real MCP client. Headless Claude Code with a temp
  `--mcp-config` (no user config changed) connected, called `build_set` and `fit_sample`
  on its own, and answered correctly. It reasoned that 9A already mixes into 8A, which
  `fit_sample` did not say; added `compatibleWithoutShift` plus a note, with a test.
  The ChatGPT desktop check needs the plugin installed in `~/.codex/plugins` and
  `~/.agents/plugins/marketplace.json`, plus an app restart. That is Alexander's config and app; waiting on
  his go-ahead.
- 2026-11-12 — ChatGPT desktop install (Alexander approved). The package was copied to
  `~/.codex/plugins/keyfinder`, with a marketplace at `~/.agents/plugins/marketplace.json`
  (`ifeelvoid-local`). The bundled engine (`ChatGPT.app/.../codex-cli/bin/codex`
  0.163.0-alpha.11.2) lists it. `codex plugin add` first failed with "missing or invalid
  plugin.json". Findings: (1) this engine reads `.codex-plugin/plugin.json` (with
  `"mcpServers": "./.mcp.json"` and `"skills"`) plus `.mcp.json`. (2) When the root
  `plugin.json` has `$schema`, the engine validates it and requires `author` to be an object.
  Fixed: the package now ships both layouts and `author` is an object. The unmodified
  `build/KeyFinder-plugin.zip` installs as `installed, enabled`. The only change to
  `~/.codex/config.toml` is `[plugins."keyfinder@ifeelvoid-local"] enabled = true`. Probe
  plugins were removed afterwards.
- 2026-11-12 — ChatGPT live prompt **not completed**. Screen control of ChatGPT was denied
  twice, immediately (com.openai.codex, user_denied). `codex exec` through the bundled
  engine returned 401: that CLI reports "Not logged in" (the desktop app's session is not
  shared with it). Signing in is Alexander's action. The same run warned "Exceeded skills
  context budget … 246 additional skills were not included", so the `dj-assistant` skill may
  not be shown to the model on this machine. MCP tools are unaffected.

- 2026-11-12 — Alexander signed the bundled Codex CLI in himself. First `codex exec` run: the model
  reported no KeyFinder tools. `codex mcp list` showed servers from other plugins but not
  KeyFinder. Probes: when a root `plugin.json` exists, this engine loads no MCP server from
  the plugin (neither `"mcpServers": "./mcp.json"` nor `"./.mcp.json"` helped); with only
  `.codex-plugin/plugin.json` plus `.mcp.json`, `keyfinder` is listed as enabled. **Decision:**
  the package ships the legacy layout only (`.codex-plugin/plugin.json`, `.mcp.json`, `bin/`,
  `skills/`, `assets/`). The docs say the portal accepts legacy packages. The portable
  `plugin.json` and `mcp.json` are kept at `/tmp/kf-mcp-session/portable-backup/` and are not in
  the repo; restore them when the desktop engine loads MCP from the portable layout.
- 2026-11-12 — Second run: the engine called `build_set` and `fit_sample`, and both were
  correctly refused as outside `~/Music`. The engine does not pass the parent environment to
  plugin servers. Added `"env_vars": ["KEYFINDER_MCP_ROOTS"]` to `.mcp.json` (the passthrough
  mechanism OpenAI's bundled plugins use).
- 2026-11-12 — **ChatGPT engine live check passed.** `codex exec` (bundled engine 0.163.0-alpha.11.2,
  signed in) with `KEYFINDER_MCP_ROOTS=/tmp/kf-mcp-session/music` called `analyze_folder`,
  `fit_sample` and `build_set` (all `completed`) and answered: set 9A→8A→8B→2B with the
  clash flagged; sample already compatible 9A→8A, half-time, 0.9841 stretch, optional +5.
  One run hung on "Reading additional input from stdin" because stdin was not closed; rerun with
  `< /dev/null`.
- Open: for the GUI app, `KEYFINDER_MCP_ROOTS` must be in the ChatGPT app's environment, which
  is awkward for users. Better UX is a roots setting the server reads from a file (e.g.
  `~/Library/Application Support/KeyFinder/mcp-roots`) that KeyFinder.app can write. Not built.

- 2026-11-13/14 — Folder access in the app (Alexander: "Yes, build it"). Engine
  `AIFolderAccess.swift` stores the list at
  `~/Library/Application Support/KeyFinder/ai-folders.json`. Default is `~/Music`; an empty list
  means no access; relative paths are rejected (a test caught them resolving against the current folder). The server's
  `PathGuard.current()` re-reads the list on every request; `KEYFINDER_MCP_ROOTS` now only adds
  extra folders. The refusal message points to the app's Settings. App: new
  `Views/AIAssistantSettingsView.swift`, plus a `Settings` scene in `KeyFinderApp.swift` (⌘,) with
  Add Folder…, Remove, Reset to Music Folder, and Copy ChatGPT/Claude Setup. Skill and manual
  updated. Tests: engine 19, server 18, all pass (including a live-reload test). App `swift build`
  passes.
- Verification: the Settings UI was **not** clicked through. Screen control of KeyFinder was
  granted, then blocked by a permission rule. The data path was verified: with no env var, a
  ChatGPT-engine (`codex exec`) `analyze_track` on the test folder **completed** through
  the saved list. The run then stopped at the ChatGPT account's Codex usage limit (resets
  2026-11-22). The engine config's `model_provider` is now `freellmapi` (not changed by me),
  so the run used a one-off `-c model_provider=openai -c model=gpt-5.6-terra`. A direct server check confirmed
  allowed → result, removed → refusal pointing to Settings. The test list file was deleted afterwards.

## Deviations

- All phases ran on one local branch with no commits, because commits were not authorized.
  Phase rows stay `in-progress` until they are committed and merged.
- `build-app.sh` and the manual carried uncommitted #0001 edits. #0002 added only the
  hunks described above.

## Unresolved risks

- Ad-hoc signed binary: Gatekeeper may block it on other Macs, and a public directory listing
  likely needs a Developer ID and notarization.
- Engine BPM detector can read half tempo (63 vs 126).
- Requests run concurrently, but there are no progress notifications or cancellation, so a
  500-file first analysis can take minutes.
