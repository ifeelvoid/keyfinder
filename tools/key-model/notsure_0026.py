#!/usr/bin/env python3
"""#0026: how well does the probability margin (best - second) separate right from wrong calls?

Runs the frozen T144cQ x5 ensemble (as shipped in 3.3.2) on exposed sets only, and reports accuracy of
"sure" and "not sure" calls for candidate thresholds. Usage: notsure_0026.py <out.json>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import torch

from score_fresh_0020 import FEATURES, frozen_models
from stable_0020 import key_index
from train_0020 import VARIANTS, load

ROOT = Path(__file__).resolve().parents[2]
FRESH_LABELS = ROOT / "dist/key-0020/fresh-catalog/labels.csv"
EXPOSED = ("mtg-test", "beats259", "fresh-catalog246")


@torch.no_grad()
def ranked(models, spectrum: np.ndarray) -> tuple[int, int, float]:
    """Best key, runner-up key and margin, as KeyModel.ranked() on the geometric-mean ensemble."""
    x = torch.tensor(spectrum[None], dtype=torch.float32)
    mean = sum(m(x).log_softmax(-1) for m in models)[0] / len(models)
    p = mean.softmax(-1).numpy()
    order = np.argsort(-p)
    return int(order[0]), int(order[1]), float(p[order[0]] - p[order[1]])


def rows_for(name: str, models) -> list[dict]:
    ids, spectra, truth = load(FEATURES / f"{name}.npz", VARIANTS["T144c"][0])
    if name == "fresh-catalog246":  # only the 126 with frozen labels
        import csv
        keys = {r["id"]: key_index(r["verifiedKey"]) for r in csv.DictReader(FRESH_LABELS.open())}
        keep = [k for k, i in enumerate(ids) if i in keys]
        ids, spectra, truth = [ids[k] for k in keep], [spectra[k] for k in keep], [keys[ids[k]] for k in keep]
    out = []
    for i, s, t in zip(ids, spectra, truth):
        best, second, margin = ranked(models, s)
        out.append({"set": name, "id": i, "truth": int(t), "best": best, "second": second, "margin": margin})
    return out


def summary(rows: list[dict], threshold: float) -> dict:
    sure = [r for r in rows if r["margin"] >= threshold]
    unsure = [r for r in rows if r["margin"] < threshold]
    hit = lambda rs: sum(r["best"] == r["truth"] for r in rs)
    pair = sum(r["truth"] in (r["best"], r["second"]) for r in unsure)
    return {"n": len(rows), "sure": [hit(sure), len(sure)], "notSure": [hit(unsure), len(unsure)],
            "notSureEitherKey": [pair, len(unsure)]}


def main(out: Path) -> None:
    models = frozen_models()
    rows = [r for name in EXPOSED for r in rows_for(name, models)]
    margins = np.array([r["margin"] for r in rows])
    report = {"rows": rows, "thresholds": {}}
    for share in (0.1, 0.15, 0.2, 0.25, 0.3):
        threshold = float(np.quantile(margins, share))
        report["thresholds"][f"{share:.2f}"] = {"threshold": threshold, "all": summary(rows, threshold),
                                                **{n: summary([r for r in rows if r["set"] == n], threshold)
                                                   for n in EXPOSED}}
    out.write_text(json.dumps(report, indent=1))
    for share, t in report["thresholds"].items():
        a = t["all"]
        print(f"share {share} threshold {t['threshold']:.3f}: sure {a['sure'][0]}/{a['sure'][1]} "
              f"({a['sure'][0] / a['sure'][1]:.1%}), not sure {a['notSure'][0]}/{a['notSure'][1]} "
              f"({a['notSure'][0] / max(1, a['notSure'][1]):.1%}), not-sure either key "
              f"{a['notSureEitherKey'][0]}/{a['notSureEitherKey'][1]}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
