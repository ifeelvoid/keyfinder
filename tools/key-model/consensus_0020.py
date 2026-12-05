#!/usr/bin/env python3
"""#0020: reference-consensus labels for unlabelled songs (no KeyFinder output is read).

A song is labelled when Essentia bgate and madmom CNN give the same exact key. A producer label in the
song's file or folder name wins over consensus. Everything else is left out.
Usage: consensus_0020.py <songs.csv> <essentia dir> <madmom.jsonl> <out labels.csv>
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
FLAT = {"Db": "C#", "Eb": "D#", "Gb": "F#", "Ab": "G#", "Bb": "A#"}


def norm(key: str | None) -> str | None:
    if not key:
        return None
    note, mode = key.split()
    note = FLAT.get(note, note)
    return f"{note} {'Minor' if mode.lower().startswith('min') else 'Major'}" if note in NOTES else None


def main(songs: Path, essentia: Path, madmom: Path, out: Path) -> None:
    if out.exists():
        raise SystemExit("Labels already frozen")
    bgate = {r["id"]: norm(r["key"]) for r in json.loads((essentia / "bgate/results.json").read_text())}
    cnn = {r["id"]: norm(r.get("key")) for r in map(json.loads, madmom.read_text().splitlines())}
    kept, reasons = [], Counter()
    for row in csv.DictReader(songs.open(newline="")):
        b, m = bgate.get(row["id"]), cnn.get(row["id"])
        if row["verifiedKey"]:
            kept.append({**row, "labelSource": "producer"})
            reasons["producer"] += 1
        elif b and b == m:
            kept.append({**row, "verifiedKey": b, "labelSource": "consensus"})
            reasons["consensus"] += 1
        else:
            reasons["references disagree or missing"] += 1
    with out.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["id", "relativePath", "verifiedKey", "family", "labelSource"],
                                extrasaction="ignore")
        writer.writeheader()
        writer.writerows(kept)
    modes = Counter(r["verifiedKey"].split()[1] for r in kept)
    print(json.dumps({"kept": len(kept), "byReason": reasons, "modes": modes}))


if __name__ == "__main__":
    if len(sys.argv) != 5:
        raise SystemExit(__doc__)
    main(*(Path(a) for a in sys.argv[1:]))
