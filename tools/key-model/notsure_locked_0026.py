#!/usr/bin/env python3
"""#0026: score the "not sure" flag once on a locked set (KeyFinderBenchmark results + frozen labels.csv).

Pass rule (brief #0026): sure exact rate >= not-sure exact rate + 15 points; not-sure calls hold the right key
among the two shown in >= 70%. Fisher exact test (two-sided) on sure/not-sure x right/wrong.
Usage: notsure_locked_0026.py <results.json> <labels.csv> <out.json> [genre]
"""
from __future__ import annotations

import csv
import json
import sys
from math import comb
from pathlib import Path


def norm(key: str) -> str:
    note, mode = key.split()
    return f"{note} {mode.capitalize()}"


def fisher_two_sided(a: int, b: int, c: int, d: int) -> float:
    """2x2 table [[a, b], [c, d]]; sum of probabilities no larger than the observed one."""
    row1, col1, n = a + b, a + c, a + b + c + d
    prob = lambda x: comb(col1, x) * comb(n - col1, row1 - x) / comb(n, row1)
    observed = prob(a)
    lo, hi = max(0, row1 + col1 - n), min(row1, col1)
    return min(1.0, sum(prob(x) for x in range(lo, hi + 1) if prob(x) <= observed * (1 + 1e-9)))


def main(results: Path, labels: Path, out: Path, genre: str | None = None) -> None:
    truth = {r["id"]: r for r in csv.DictReader(labels.open(newline=""))}
    rows = []
    for r in json.loads(results.read_text()):
        label = truth.get(r["id"])
        if not label or (genre and label.get("genre") != genre):
            continue
        rows.append({"id": r["id"], "truth": norm(label["verifiedKey"]), "key": r.get("key"),
                     "runnerUp": r.get("runnerUpKey"), "notSure": r.get("notSure"), "error": r.get("error")})
    scored = [r for r in rows if r["key"] and r["notSure"] is not None]
    sure = [r for r in scored if not r["notSure"]]
    unsure = [r for r in scored if r["notSure"]]
    right = lambda rs: sum(r["key"] == r["truth"] for r in rs)
    either = sum(r["truth"] in (r["key"], r["runnerUp"]) for r in unsure)
    a, c = right(sure), right(unsure)
    sure_rate, unsure_rate = a / max(1, len(sure)), c / max(1, len(unsure))
    report = {"n": len(rows), "unscored": len(rows) - len(scored), "sure": [a, len(sure)],
              "notSure": [c, len(unsure)], "notSureEitherKey": [either, len(unsure)],
              "gapPoints": round(100 * (sure_rate - unsure_rate), 1),
              "fisherP": fisher_two_sided(a, len(sure) - a, c, len(unsure) - c),
              "passGap": sure_rate - unsure_rate >= 0.15,
              "passEither": either >= 0.7 * len(unsure)}
    out.write_text(json.dumps({**report, "rows": rows}, indent=1))
    print(json.dumps(report))


if __name__ == "__main__":
    if len(sys.argv) not in (4, 5):
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4] if len(sys.argv) == 5 else None)
