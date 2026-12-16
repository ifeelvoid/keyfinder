#!/usr/bin/env python3
"""#0025: freeze the GTZAN key test set (test only, never training). Runs no detector.

Labels: alexanderlerch/gtzan_key (MIT), one integer per clip: 0-11 major from A, 12-23 minor, -1 none.
Usage: gtzan_key_set.py <labels genres dir> <audio genres dir> <out dir>
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import subprocess
import sys
from pathlib import Path

TONICS = ("A", "A#", "B", "C", "C#", "D", "D#", "E", "F", "F#", "G", "G#")


def key_name(code: int) -> str:
    return f"{TONICS[code % 12]} {'Major' if code < 12 else 'Minor'}"


def decodes(path: Path) -> bool:
    return subprocess.run(["afinfo", str(path)], capture_output=True).returncode == 0


def main(labels: Path, audio: Path, out: Path) -> None:
    rows, excluded, first = [], [], {}
    for label in sorted(labels.glob("*/*.lerch.txt")):
        genre, clip = label.parent.name, label.name.removesuffix(".lerch.txt")
        wav = audio / genre / f"{clip}.wav"
        code = int(label.read_text().split()[0])
        reason = ("no key label" if code < 0 else "no audio" if not wav.exists()
                  else "does not decode" if not decodes(wav) else None)
        if reason:
            excluded.append({"clip": clip, "reason": reason})
            continue
        sha = hashlib.sha256(wav.read_bytes()).hexdigest()
        if sha in first:  # GTZAN repeats some recordings; score each recording once
            kept = first[sha]
            same = kept["verifiedKey"] == key_name(code)
            excluded.append({"clip": clip, "reason": f"duplicate audio of {kept['family']}"
                             + ("" if same else f" (labels differ: {key_name(code)})")})
            continue
        first[sha] = {"family": clip, "verifiedKey": key_name(code)}
        rows.append({"id": sha[:16], "relativePath": f"{genre}/{clip}.wav", "verifiedKey": key_name(code),
                     "family": clip, "genre": genre, "sha256": sha})
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "labels.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    manifest = {"schemaVersion": 1, "root": str(audio.resolve()),
                "createdAt": dt.datetime.now(dt.timezone.utc).isoformat(), "audioFileCount": len(rows),
                "excluded": excluded,
                "candidates": [{"id": r["id"], "relativePath": r["relativePath"], "alternatives": [],
                                "provisionalKey": None, "provisionalBPM": None, "labelNote": "#0025 GTZAN key"}
                               for r in rows]}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(f"{len(rows)} clips kept, {len(excluded)} excluded")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
