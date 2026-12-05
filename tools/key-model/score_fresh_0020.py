#!/usr/bin/env python3
"""#0020 phase c: score the frozen T144c x5 ensemble and M on a fresh set, once.

Usage: score_fresh_0020.py <features-name> <M results.json> <out.json> [labels.csv]
Features come from frontend_0020.py; M results from KeyFinderBenchmark analyze-features.
"""
from __future__ import annotations

import csv
import json
import os
import sys
from pathlib import Path

import numpy as np
import torch

from stable_0020 import key_index, sign_p
from train_0020 import VARIANTS, Equivariant, ensemble_predict, load, relation

ROOT = Path(__file__).resolve().parents[2]
RUNS = Path(os.environ.get("KEY_RUNS", ROOT / "dist/key-0020/runs-stable"))
PREFIX = os.environ.get("KEY_PREFIX", "T144c")  # #0021 reuses this scorer for T144cP
FEATURES = ROOT / "dist/key-0020/features"
SEEDS = (10, 11, 12, 13, 14)


def frozen_models() -> list[Equivariant]:
    resolution, context, _, _ = VARIANTS["T144c"]
    models = []
    for seed in SEEDS:
        model = Equivariant(72 * resolution, resolution, context)
        model.load_state_dict(torch.load(RUNS / f"{PREFIX}-s{seed}.pt", map_location="cpu"))
        model.eval()
        models.append(model)
    return models


def main(name: str, m_results: Path, out: Path, labels: Path | None = None) -> None:
    resolution = VARIANTS["T144c"][0]
    ids, spectra, truth = load(FEATURES / f"{name}.npz", resolution)
    if labels:  # truth from a frozen labels file; tracks without a label are dropped
        keys = {r["id"]: key_index(r["verifiedKey"]) for r in csv.DictReader(labels.open(newline=""))}
        keep = [k for k, i in enumerate(ids) if i in keys]
        ids, spectra = [ids[k] for k in keep], [spectra[k] for k in keep]
        truth = np.array([keys[i] for i in ids])
    ensemble = ensemble_predict(frozen_models(), spectra)
    m = {r["id"]: key_index(r["key"]) for r in json.loads(m_results.read_text()) if r.get("key")}
    rows = [{"id": i, "truth": int(t), "candidate": int(e), "M": m.get(i)} for i, e, t in zip(ids, ensemble, truth)]
    n = len(rows)
    cand = sum(r["candidate"] == r["truth"] for r in rows)
    base = sum(r["M"] == r["truth"] for r in rows)
    gains = sum(r["candidate"] == r["truth"] != r["M"] for r in rows)
    losses = sum(r["M"] == r["truth"] != r["candidate"] for r in rows)
    relations: dict[str, int] = {}
    for r in rows:
        k = relation(r["candidate"], r["truth"])
        relations[k] = relations.get(k, 0) + 1
    report = {"set": name, "n": n, "candidateExact": cand, "MExact": base, "gains": gains, "losses": losses,
              "signP": sign_p(gains, losses), "missingM": sum(r["M"] is None for r in rows),
              "candidateRelations": relations, "rows": rows}
    out.write_text(json.dumps(report, indent=1))
    print(f"{name}: {PREFIX} {cand}/{n} ({cand / n:.1%}) vs M {base}/{n} ({base / n:.1%}); "
          f"+{gains}/-{losses} p={report['signP']:.3g}; missing M {report['missingM']}")


if __name__ == "__main__":
    if len(sys.argv) not in (4, 5):
        raise SystemExit(__doc__)
    main(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]) if len(sys.argv) == 5 else None)
