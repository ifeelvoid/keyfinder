# Key model: retrain T144cP without Splice loops
**Serial:** #0024 · **Created:** 2026-12-06 · **Author:** ifeelvoid@proton.me · **Depends on:** #0021, #0022, #0023

## Outcome

Splice's Terms of Use (https://splice.com/terms, last updated 2026-11-02, section 2.3.1.4 (h)) do not permit Splice Sounds "as source or training material for generative or other types of artificial intelligence models". #0021 trained T144cP on 302 loops from folders with "Splice" in the path. This brief trains the same model again without them. Alexander asked for this on 2026-12-06 ("Yes, retrain").

## Scope

- Same network, front end, seeds (10–14), schedule, loop share (30%) and validation rule as #0021. Only change: remove every pack loop whose relative path contains "splice" (case-insensitive) from training.
- Identification is by folder name only. Splice WAVs carry no Splice metadata (checked: only `fmt ` and `data` chunks), so a Splice pack in a folder without "Splice" in its name is not found. Alexander can name more packs to exclude.
- Not in scope: other changes to data or model, tuning, a release, a commit or push without Alexander's OK, any Mixed In Key parity claim.

## Acceptance (written before training)

- Primary: 126 fresh-catalog songs. New model vs M: ≥ +3 points and sign test p < 0.05 (the #0021 rule). Also reported against T144cP (104/126).
- Guards: 259 beats not below T144c (136) by more than 2 points; MTG test not below M (281/493).
- Caveat: this is the third use of the fresh-catalog labels. The result is a check that the removal did not break the model, not a new accuracy claim.
- If it passes: export the weights to the app (Swift) and the plug-in (C++), and run the existing parity and regression checks.
