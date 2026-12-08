#!/usr/bin/env python3
"""#0024: #0021's T144cP trained again without loops from Splice folders (Splice terms 2.3.1.4 (h)).

Everything else is #0021: data, 30% loop share, validation families, seeds 10-14. Run from tools/key-model.
"""
from __future__ import annotations

import csv
import hashlib
import os

import numpy as np
import torch

from stable_0021 import DRAWS_PER_EPOCH, FEATURES, LOOP_SHARE, ROOT, SEEDS, labelled_families
from train_0020 import VARIANTS, load, predict, train

OUT = ROOT / "dist/key-0024/runs"
PACKS = ROOT / "dist/key-0021/packs-train.csv"


def excluded_loops() -> set[str]:
    return {r["id"] for r in csv.DictReader(PACKS.open(newline="")) if "splice" in r["relativePath"].lower()}


def main() -> None:
    resolution, context, frame_level, _ = VARIANTS["T144c"]
    family_of = labelled_families()
    parts = {name: load(FEATURES / f"{name}.npz", resolution) for name in ("gsplus", "mtg-train", "catalog76", "packs5276")}
    excluded = excluded_loops()
    ids_p, spectra_p, y_p = parts["packs5276"]
    keep = [k for k, i in enumerate(ids_p) if i not in excluded]
    dropped = len(ids_p) - len(keep)
    if dropped != len(excluded & set(ids_p)) or dropped == 0:
        raise SystemExit(f"Splice exclusion mismatch: dropped {dropped}, listed {len(excluded)}")
    parts["packs5276"] = ([ids_p[k] for k in keep], [spectra_p[k] for k in keep], np.asarray(y_p)[keep])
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
    print(f"excluded {dropped} Splice loops; train {len(train_idx)} ({loops.sum()} loops), "
          f"validation {len(val_idx)} songs", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    validation = ([spectra[k] for k in val_idx], y[val_idx])
    seeds = tuple(int(s) for s in os.environ["KEY_SEEDS"].split(",")) if os.environ.get("KEY_SEEDS") else SEEDS
    for seed in seeds:  # KEY_SEEDS resumes an interrupted run; seeds are independent
        model = train([spectra[k] for k in train_idx], y[train_idx], 72 * resolution, resolution, context,
                      frame_level, 80, seed, validation, draw=(probs / probs.sum(), DRAWS_PER_EPOCH))
        torch.save(model.state_dict(), OUT / f"T144cQ-s{seed}.pt")
        print(f"seed {seed}: validation {float((predict(model, validation[0]) == validation[1]).mean()):.1%}", flush=True)


if __name__ == "__main__":
    main()
