#!/usr/bin/env python3
"""#0018: freeze a hip-hop song test set from producer-labelled beats (read-only; test only, never training).

Labels come from filenames only (explicit tonic and mode). Files shorter than 60 s, duplicate audio and
duplicate titles are excluded. Nothing here runs KeyFinder. Outputs must be outside the audio root.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from packs_split import file_sha, loop_name, parse_key, write_labels, write_manifest  # noqa: E402

AUDIO = {".mp3", ".wav", ".m4a", ".aif", ".aiff", ".flac"}
MIN_SECONDS = 60.0


def duration(path: Path) -> float | None:
    out = subprocess.run(["afinfo", str(path)], capture_output=True, text=True).stdout
    for line in out.splitlines():
        if "estimated duration:" in line:
            return float(line.split(":")[1].split()[0])
    return None


def excluded_shas(paths: list[Path]) -> set[str]:
    """SHA-256 of every training/prior-evaluation file listed in the given labels CSVs."""
    import csv
    shas = set()
    for path in paths:
        with path.open() as handle:
            for row in csv.DictReader(handle):
                shas.add(row.get("sha256") or row.get("audioSHA256") or "")
    return shas - {""}


def build(root: Path, output: Path, prior: list[Path]) -> None:
    root = root.resolve()
    if output.exists() or output.resolve().is_relative_to(root):
        raise SystemExit("Use a fresh output outside the audio root")
    seen_sha, seen_title, prior_shas = set(), set(), excluded_shas(prior)
    rows, excluded = [], []
    for path in sorted(p for p in root.rglob("*") if p.suffix.lower() in AUDIO and not p.name.startswith("._")):
        relative = str(path.relative_to(root))
        label, reason = parse_key(path.name)
        seconds = duration(path) if label else None
        sha = file_sha(path) if label else None
        title = loop_name(path.name)
        if not reason and (seconds is None or seconds < MIN_SECONDS):
            reason = "shorter than 60 s or unreadable"
        if not reason and sha in prior_shas:
            reason = "already used in training or prior evaluation"
        if not reason and (sha in seen_sha or title in seen_title):
            reason = "duplicate audio or title"
        if reason:
            excluded.append({"relativePath": relative, "reason": reason})
            continue
        seen_sha.add(sha)
        seen_title.add(title)
        rows.append({"id": hashlib.sha256(relative.encode()).hexdigest()[:16], "relativePath": relative,
                     "verifiedKey": label, "family": title, "pack": str(Path(relative).parent),
                     "split": "test", "midiCheck": "none", "sha256": sha, "audioSHA256": sha,
                     "seconds": seconds})
    output.mkdir(parents=True)
    hashes = {"labels.csv": write_labels(output / "labels.csv", rows),
              "test-manifest.json": write_manifest(output / "test-manifest.json", root, rows, "#0018 hip-hop test")}
    (output / "excluded.json").write_text(json.dumps(excluded, indent=1, ensure_ascii=False))
    reasons: dict[str, int] = {}
    for item in excluded:
        reasons[item["reason"]] = reasons.get(item["reason"], 0) + 1
    summary = {"tracks": len(rows), "minor": sum(r["verifiedKey"].endswith("Minor") for r in rows),
               "major": sum(r["verifiedKey"].endswith("Major") for r in rows), "excludedByReason": reasons}
    (output / "freeze.json").write_text(json.dumps({
        "frozenAt": dt.datetime.now(dt.timezone.utc).isoformat(), "toolSHA256": file_sha(Path(__file__)),
        "files": hashes, "summary": summary, "keyFinderPredictionsExist": False}, indent=1))
    print(json.dumps(summary, indent=1))


def main(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--prior", type=Path, action="append", default=[], help="labels CSV with sha256/audioSHA256")
    args = parser.parse_args(argv)
    build(args.root, args.output, args.prior)


if __name__ == "__main__":
    main(sys.argv[1:])
