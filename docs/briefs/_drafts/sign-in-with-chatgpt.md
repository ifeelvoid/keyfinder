# KeyFinder — optional Sign in with ChatGPT (in-app DJ assistant)

**Created:** 2026-11-12 · **Author:** ifeelvoid@proton.me · **Depends on:** #0002 (MCP server /
DJ assistant; shared engine tools)

## Why

The MCP brief puts KeyFinder inside ChatGPT and Claude. This brief does the reverse:
puts the DJ assistant inside KeyFinder, for users who would rather not leave the app.
"Sign in with ChatGPT" lets AI requests run on the user's own ChatGPT plan, so there is
no API key to paste and no token bill for IFEELVOID. It is optional; every existing
feature works signed out.

## Eligibility (OpenAI docs, read 2026-11-12 — re-check before building)

- ChatGPT plan usage is available to open-source projects and personal apps that run
  locally, with no client secret or API key. KeyFinder is MIT-licensed and runs locally.
- Paid or remotely hosted apps must use OpenAI's interest form. If KeyFinder ever becomes
  paid, this changes.
- Identity-only "sign in" (account login) is limited to selected commercial partners.
  It is not the goal here; plan usage is.
- Preview feature: limits and terms may change.

## Scope

1. **Sign-in flow in Swift**: OAuth with PKCE via the system browser, loopback redirect on
   `127.0.0.1` (not `localhost`), first-time dynamic registration
   (`client_id=dynamic_agent_client`, `agent_name_hint=KeyFinder`), then reuse of the
   returned client ID. Scopes: `offline_access resource.invoke chatgpt.tokens.use.direct`.
   Tokens stored in the macOS Keychain only.
2. **Grant check**: confirm `chatgpt.tokens.use.direct` was granted before any request;
   if not, show plain status and keep the assistant disabled.
3. **Assistant panel**: a chat panel beside the Smart DJ panel. The model gets the same
   tool set as `keyfinder-mcp` (analyze, find compatible, build set, fit sample), executed
   locally. Only analysis results and file names are sent, never audio.
4. **Controls**: Settings shows signed-in state, a Sign out action that deletes Keychain
   tokens, and a note that usage counts against the user's ChatGPT plan, with a link to
   ChatGPT Settings → Usage for per-app limits.
5. **Button and copy** follow OpenAI's Sign in with ChatGPT UI/UX guidelines.

## Out of scope

- Identity-only login, KeyFinder accounts, any IFEELVOID server.
- API-key mode and other providers (could be added later behind the same panel).
- Sending audio to any model.
- VST/AU plug-in UI.

## Open decisions

- No official Swift SDK is documented (the cookbook sample is Electron/JS). Hand-roll
  OAuth + inference in Swift, or ship a small helper. Prefer native Swift.
- Which model the inference calls use, and how errors and plan-limit exhaustion surface.

## Acceptance

- Signed out: app behaves exactly as today; no network calls.
- Sign in with a real ChatGPT Plus/Pro account completes; the grant check passes; tokens
  appear only in the Keychain.
- "Build a 30-minute set from this folder" in the panel produces a set from local tool
  calls; the request log shows no audio leaves the machine.
- Sign out removes the tokens; KeyFinder appears in, and can be removed from, ChatGPT
  Settings → Usage.
- Live test needs Alexander's own ChatGPT sign-in (he enters credentials, not the agent).
