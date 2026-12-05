#!/usr/bin/env python3
"""#0021: T144c (as #0020) trained on GS+, MTG train, keyed pack loops and catalog songs, once.

Loops carry 30% of the sampling weight; songs 70%. Validation: 15% of song families (GS+, MTG,
catalog), never loops. Seeds 10-14, best-validation checkpoint, ensemble of log-softmax sums.
Run from tools/key-model.
"""
from __future__ import annotations

import csv
import hashlib
from pathlib import Path

import numpy as np
import torch

from train_0020 import VARIANTS, families, load, predict, train

ROOT = Path(__file__).resolve().parents[2]
FEATURES = ROOT / "dist/key-0020/features"
OUT = ROOT / "dist/key-0021/runs"
LOOP_SHARE = 0.30
DRAWS_PER_EPOCH = 2000
SEEDS = (10, 11, 12, 13, 14)


def labelled_families() -> dict[str, str]:
    family_of = families(FEATURES / "x")
    for path in (ROOT / "dist/key-0021/catalog-train.csv", ROOT / "dist/key-0021/packs-train.csv"):
        family_of.update({r["id"]: r["family"] for r in csv.DictReader(path.open(newline=""))})
    return family_of


def main() -> None:
    resolution, context, frame_level, _ = VARIANTS["T144c"]
    family_of = labelled_families()
    parts = {name: load(FEATURES / f"{name}.npz", resolution) for name in ("gsplus", "mtg-train", "catalog76", "packs5276")}
    ids = [i for name in parts for i in parts[name][0]]
    spectra = [x for name in parts for x in parts[name][1]]
    y = np.concatenate([parts[name][2] for name in parts])
    is_loop = np.array([name == "packs5276" for name in parts for _ in parts[name][0]])
    held = np.array([not loop and int(hashlib.sha256(f"0020-val:{family_of[i]}".encode()).hexdigest(), 16) % 100 < 15
                     for i, loop in zip(ids, is_loop)])
    train_idx = np.flatnonzero(~held)
    val_idx = np.flatnonzero(held)
    loops = is_loop[train_idx]
    probs = np.where(loops, LOOP_SHARE / loops.sum(), (1 - LOOP_SHARE) / (~loops).sum())
    print(f"train {len(train_idx)} ({loops.sum()} loops), validation {len(val_idx)} songs", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    validation = ([spectra[k] for k in val_idx], y[val_idx])
    for seed in SEEDS:
        model = train([spectra[k] for k in train_idx], y[train_idx], 72 * resolution, resolution, context,
                      frame_level, 80, seed, validation, draw=(probs / probs.sum(), DRAWS_PER_EPOCH))
        torch.save(model.state_dict(), OUT / f"T144cP-s{seed}.pt")
        print(f"seed {seed}: validation {float((predict(model, validation[0]) == validation[1]).mean()):.1%}", flush=True)


if __name__ == "__main__":
    main()
