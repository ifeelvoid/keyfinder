# Key model v4: sample-pack loops at a fixed training share
**Serial:** #0017 · **Created:** 2026-11-24T14:00:00Z · **Author:** ifeelvoid@proton.me · **Depends on:** #0016

## Outcome

#0016's M3 gained on held-out pack loops (+81/−55) but regressed on every song set. The 4,455 loops outweighed the 946 songs 4.7 to 1 and are 89% minor.

This brief keeps the same data and caps the loops at a fixed share of the training loss. It keeps the result only if the loop gain survives and no song set regresses.

## Scope and boundaries

- Same as #0016: local only; no commit, push, install or memory write; no Essentia or madmom code embedded; no MIK parity claim; catalog labels are agreement.
- Alexander chose this approach on 2026-11-24 ("Down-weight loops").

## Phases

- a — prespecification (this ledger), before any M4 training.
- b — one candidate M4, trained, frozen and parity-checked.
- c — single acceptance run; adopt or reject; port if adopted.
