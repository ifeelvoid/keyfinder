#!/usr/bin/env python3
"""#0020: stable training for frame-level variants, then paired comparison with the shipped model M.

15% of training families are held out for checkpoint selection (never scored). Each seed keeps its
best validation epoch; the ensemble averages log-probabilities over seeds. Development only.
Usage: stable_0020.py --variant T72 --seeds 10 11 12 13 14 --epochs 80
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import torch

from train_0020 import VARIANTS, ensemble_predict, families, load, predict, relation, train

ROOT = Path(__file__).resolve().parents[2]
FEATURES = ROOT / "dist/key-0020/features"
M_RESULTS = {  # shipped model M per-track keys on the same sets
    "mtg-test": ROOT / "dist/key-model-0010/accept-mtg-test-model/results.json",
    "beats259": ROOT / "dist/key-model-0018/runs/M/results.json",
    "loops552": ROOT / "dist/key-model-0016/merged/features/results.json",
}
NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
FLAT = {"Db": "C#", "Eb": "D#", "Gb": "F#", "Ab": "G#", "Bb": "A#"}


def key_index(key: str) -> int:
    note, mode = key.split()
    return NOTES.index(FLAT.get(note, note)) + (12 if mode.lower().startswith("min") else 0)


def m_predictions(test: str, labels_ids: list[str]) -> dict[str, int]:
    rows = json.loads(M_RESULTS[test].read_text())
    if test == "loops552":  # results carry ids matching the labels file
        return {r["id"]: key_index(r["key"]) for r in rows if r.get("key")}
    return {r["id"]: key_index(r["key"]) for r in rows if r.get("key")}


def sign_p(gains: int, losses: int) -> float:
    n, k = gains + losses, min(gains, losses)
    return 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2**n)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--variant", default="T72")
    parser.add_argument("--seeds", type=int, nargs="*", default=[10, 11, 12, 13, 14])
    parser.add_argument("--epochs", type=int, default=80)
    parser.add_argument("--out", type=Path, default=ROOT / "dist/key-0020/runs-stable")
    args = parser.parse_args()
    resolution, context, frame_level, _ = VARIANTS[args.variant]
    family_of = families(FEATURES / "x")
    sets = [load(FEATURES / f"{s}.npz", resolution) for s in ("gsplus", "mtg-train")]
    ids = [i for set_ids, _, _ in sets for i in set_ids]
    spectra = [x for _, xs, _ in sets for x in xs]
    y = np.concatenate([ys for _, _, ys in sets])
    held = [int(hashlib.sha256(f"0020-val:{family_of[i]}".encode()).hexdigest(), 16) % 100 < 15 for i in ids]
    train_idx = [k for k, h in enumerate(held) if not h]
    val_idx = [k for k, h in enumerate(held) if h]
    validation = ([spectra[k] for k in val_idx], y[val_idx])
    print(f"train {len(train_idx)}, validation {len(val_idx)}", flush=True)

    args.out.mkdir(parents=True, exist_ok=True)
    models = []
    for seed in args.seeds:
        model = train([spectra[k] for k in train_idx], y[train_idx], 72 * resolution, resolution, context,
                      frame_level, args.epochs, seed, validation)
        torch.save(model.state_dict(), args.out / f"{args.variant}-s{seed}.pt")
        val_acc = float((predict(model, validation[0]) == validation[1]).mean())
        print(f"seed {seed}: validation {val_acc:.1%}", flush=True)
        models.append(model)

    report = {}
    for test in ("mtg-test", "beats259", "loops552"):
        test_ids, test_spectra, truth = load(FEATURES / f"{test}.npz", resolution)
        per_seed = [int((predict(m, test_spectra) == truth).sum()) for m in models]
        ensemble = ensemble_predict(models, test_spectra)
        m = m_predictions(test, test_ids)
        paired = [(i, int(e), int(t), m.get(i)) for i, e, t in zip(test_ids, ensemble, truth)]
        gains = sum(e == t and mm != t for _, e, t, mm in paired)
        losses = sum(e != t and mm == t for _, e, t, mm in paired)
        ens_exact = sum(e == t for _, e, t, _ in paired)
        m_exact = sum(mm == t for _, _, t, mm in paired)
        relations = {}
        for _, e, t, _ in paired:
            r = relation(e, t)
            relations[r] = relations.get(r, 0) + 1
        report[test] = {"n": len(paired), "perSeedExact": per_seed, "ensembleExact": ens_exact,
                        "mExact": m_exact, "gains": gains, "losses": losses, "signP": sign_p(gains, losses),
                        "ensembleRelations": relations}
        (args.out / f"{args.variant}-ensemble-{test}.json").write_text(json.dumps(
            [{"id": i, "pred": e, "truth": t, "m": mm} for i, e, t, mm in paired]))
        n = len(paired)
        print(f"{test}: ensemble {ens_exact}/{n} ({ens_exact / n:.1%}) vs M {m_exact}/{n} ({m_exact / n:.1%}); "
              f"+{gains}/-{losses} p={sign_p(gains, losses):.2g}; seeds {per_seed}", flush=True)
    (args.out / f"{args.variant}-report.json").write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
