#!/usr/bin/env python3
"""#0016: key-labelled loops from Alexander's licensed sample packs (read-only).

Builds labels from filenames only (no detector output), cross-checks against paired MIDI notes,
groups packs and duplicate loops into families, and freezes a deterministic family split before
any KeyFinder or reference prediction. Outputs must be outside the sample-pack root.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import csv
import datetime as dt
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

SEED = "keyfinder-0016-pack-family-v1"
TEST_MODULUS = 5  # family hash % 5 == 0 -> test (about 20%)
NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
FLATS = {"Db": "C#", "Eb": "D#", "Gb": "F#", "Ab": "G#", "Bb": "A#", "Cb": "B", "Fb": "E", "E#": "F", "B#": "C"}
AUDIO = {".wav", ".mp3", ".aif", ".aiff", ".flac", ".m4a"}
MIDI = {".mid", ".midi"}
# Uppercase tonic, optional accidental, then an explicit mode. A bare 'm' must be lowercase so "AM" never reads as A minor.
KEY = re.compile(r"(?<![A-Za-z0-9])([A-G])(#|b|♯|♭)?[ _-]?(m|(?i:minor|major|min|maj))(?![A-Za-z0-9])")
EXCLUDE = {
    "drums": re.compile(r"drum|perc|hi.?hat|\bhats?\b|kick|snare|clap|cymbal|\b808s?\b|\brims?\b|shaker|\btoms?\b|groove", re.I),
    "one-shot": re.compile(r"one.?shot|oneshot|\bshots?\b|\bstab", re.I),
    "fx": re.compile(r"\bfx\b|riser|impact|sweep|noise|texture|ambience|\bsfx\b|transition|downlifter|uplifter", re.I),
    "vocals": re.compile(r"vocal|\bvox\b|acapell|acappell|adlib|chant", re.I),
}


def canonical_key(match: re.Match) -> str:
    tonic = match.group(1) + {"♯": "#", "♭": "b"}.get(match.group(2) or "", match.group(2) or "")
    tonic = FLATS.get(tonic, tonic)
    mode = "Minor" if match.group(3).lower().startswith("m") and not match.group(3).lower().startswith("maj") else "Major"
    return f"{tonic} {mode}"


def parse_key(name: str) -> tuple[str | None, str]:
    keys = {canonical_key(m) for m in KEY.finditer(unicodedata.normalize("NFC", Path(name).stem))}
    if not keys:
        return None, "no explicit key and mode"
    if len(keys) > 1:
        return None, "conflicting key tokens"
    return keys.pop(), ""


def exclusion(relative: str) -> str:
    for reason, pattern in EXCLUDE.items():
        if pattern.search(relative):
            return reason
    return ""


def pack_of(relative: str) -> str:
    parts = Path(relative).parts
    if len(parts) == 1:
        return parts[0]
    if (parts[0].startswith("_") or parts[0] in ("Top Kits", "1. MIDI", "Looperman", "Other")) and len(parts) > 2:
        return "/".join(parts[:2])
    return parts[0]


def loop_name(relative: str) -> str:
    """Normalized stem for duplicate detection across packs and formats."""
    stem = unicodedata.normalize("NFKC", Path(relative).stem).casefold()
    stem = re.sub(r"[\(\[].*?[\)\]]", " ", stem)
    stem = re.sub(r"\b(wav|midi?|mp3|wet|dry|loop|stem|full|mix)\b", " ", stem)
    return " ".join(re.sub(r"[^\w#]+", " ", stem).split())


def file_sha(path: Path) -> str:
    sha = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            sha.update(chunk)
    return sha.hexdigest()


# Krumhansl-Kessler profiles, used only for the MIDI label cross-check.
KS_MAJOR = [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
KS_MINOR = [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]


def midi_histogram(path: Path) -> list[float] | None:
    import mido
    try:
        song = mido.MidiFile(str(path))
    except Exception:
        return None
    histogram, active, now = [0.0] * 12, {}, 0.0
    for message in song:  # iteration yields delta times in seconds
        now += message.time
        if message.type not in ("note_on", "note_off") or getattr(message, "channel", 0) == 9:
            continue
        slot = (message.channel, message.note)
        if message.type == "note_on" and message.velocity > 0:
            active.setdefault(slot, now)
        elif slot in active:
            histogram[message.note % 12] += max(now - active.pop(slot), 0.01)
    return histogram if sum(histogram) > 0 else None


def correlate(x: list[float], y: list[float]) -> float:
    mx, my = sum(x) / 12, sum(y) / 12
    num = sum((a - mx) * (b - my) for a, b in zip(x, y))
    den = (sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y)) ** 0.5
    return num / den if den else 0.0


def midi_key(histogram: list[float]) -> str:
    scores = {}
    for tonic in range(12):
        rotated = histogram[tonic:] + histogram[:tonic]
        scores[f"{NOTES[tonic]} Major"] = correlate(rotated, KS_MAJOR)
        scores[f"{NOTES[tonic]} Minor"] = correlate(rotated, KS_MINOR)
    return max(scores, key=scores.get)


def relative_of(key: str) -> str:
    note, mode = key.split()
    index = NOTES.index(note)
    return f"{NOTES[(index + 9) % 12]} Minor" if mode == "Major" else f"{NOTES[(index + 3) % 12]} Major"


def midi_check(label: str, midi_path: Path | None) -> str:
    if midi_path is None:
        return "none"
    histogram = midi_histogram(midi_path)
    if histogram is None:
        return "unreadable"
    best = midi_key(histogram)
    return "agrees" if best in (label, relative_of(label)) else f"conflict:{best}"


class Families:
    def __init__(self) -> None:
        self.parent: dict[str, str] = {}

    def find(self, item: str) -> str:
        self.parent.setdefault(item, item)
        while self.parent[item] != item:
            self.parent[item] = self.parent[self.parent[item]]
            item = self.parent[item]
        return item

    def union(self, a: str, b: str) -> None:
        self.parent[self.find(a)] = self.find(b)


def split_of(members: list[str]) -> str:
    digest = hashlib.sha256((SEED + "\0" + "\0".join(sorted(members))).encode()).hexdigest()
    return "test" if int(digest, 16) % TEST_MODULUS == 0 else "train"


def write_manifest(path: Path, root: Path, rows: list[dict], note: str) -> str:
    manifest = {"schemaVersion": 1, "root": str(root), "createdAt": dt.datetime.now(dt.timezone.utc).isoformat(),
                "audioFileCount": len(rows), "excluded": [],
                "candidates": [{"id": r["id"], "relativePath": r["relativePath"], "alternatives": [],
                                "provisionalKey": None, "provisionalBPM": None, "labelNote": note} for r in rows]}
    data = json.dumps(manifest, indent=1, ensure_ascii=False).encode()
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def write_labels(path: Path, rows: list[dict]) -> str:
    fields = ["id", "relativePath", "verifiedKey", "family", "pack", "split", "midiCheck", "sha256"]
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    return file_sha(path)


def build(root: Path, output: Path, workers: int) -> None:
    root = root.resolve()
    if output.exists():
        raise SystemExit("Output exists; use a fresh path")
    if output.resolve().is_relative_to(root):
        raise SystemExit("Output must be outside the sample-pack root")
    files = sorted(p for p in root.rglob("*") if p.is_file() and not p.name.startswith("._"))
    audio = [p for p in files if p.suffix.lower() in AUDIO]
    midis: dict[tuple[str, str], Path] = {}
    for p in files:
        if p.suffix.lower() in MIDI:
            midis.setdefault((pack_of(str(p.relative_to(root))), loop_name(p.name)), p)
    rows, excluded = [], []
    for path in audio:
        relative = str(path.relative_to(root))
        label, reason = parse_key(path.name)
        reason = reason or exclusion(relative)
        if reason:
            excluded.append({"relativePath": relative, "reason": reason})
            continue
        pack = pack_of(relative)
        rows.append({"id": hashlib.sha256(relative.encode()).hexdigest()[:16], "relativePath": relative,
                     "verifiedKey": label, "pack": pack, "loop": loop_name(path.name),
                     "midi": midis.get((pack, loop_name(path.name)))})
    with cf.ThreadPoolExecutor(max_workers=workers) as pool:
        hashes = list(pool.map(file_sha, (root / r["relativePath"] for r in rows)))
    with cf.ProcessPoolExecutor(max_workers=workers) as pool:
        checks = list(pool.map(midi_check, (r["verifiedKey"] for r in rows), (r["midi"] for r in rows)))
    seen: dict[str, dict] = {}
    kept = []
    for row, sha, check in zip(rows, hashes, checks):
        row["sha256"], row["midiCheck"] = sha, check
        if check.startswith("conflict"):
            excluded.append({"relativePath": row["relativePath"], "reason": f"MIDI {check}"})
        elif sha in seen:
            excluded.append({"relativePath": row["relativePath"], "reason": "duplicate audio"})
            seen[sha]["duplicates"].append(row)
        else:
            row["duplicates"] = []
            seen[sha] = row
            kept.append(row)
    families = Families()
    for row in kept:  # packs, exact duplicates and same-named loops join one family
        families.union(f"pack:{row['pack']}", f"loop:{row['loop']}")
        for duplicate in row["duplicates"]:
            families.union(f"pack:{row['pack']}", f"pack:{duplicate['pack']}")
    members: dict[str, list[str]] = {}
    for row in kept:
        members.setdefault(families.find(f"pack:{row['pack']}"), []).append(row["relativePath"])
    for row in kept:
        component = families.find(f"pack:{row['pack']}")
        row["family"] = hashlib.sha256(component.encode()).hexdigest()[:12]
        row["split"] = split_of(members[component])
    output.mkdir(parents=True)
    train = [r for r in kept if r["split"] == "train"]
    test = [r for r in kept if r["split"] == "test"]
    hashes_out = {
        "labels.csv": write_labels(output / "labels.csv", kept),
        "train-manifest.json": write_manifest(output / "train-manifest.json", root, train, "#0016 pack train"),
        "test-manifest.json": write_manifest(output / "test-manifest.json", root, test, "#0016 pack test"),
    }
    (output / "excluded.json").write_text(json.dumps(excluded, indent=1, ensure_ascii=False))
    reasons: dict[str, int] = {}
    for item in excluded:
        key = item["reason"].split(":")[0]
        reasons[key] = reasons.get(key, 0) + 1
    count = lambda rs: {"tracks": len(rs), "minor": sum(r["verifiedKey"].endswith("Minor") for r in rs),
                        "families": len({r["family"] for r in rs}), "packs": len({r["pack"] for r in rs}),
                        "midiAgrees": sum(r["midiCheck"] == "agrees" for r in rs)}
    summary = {"audioFiles": len(audio), "excludedByReason": reasons, "train": count(train), "test": count(test)}
    freeze = {"frozenAt": dt.datetime.now(dt.timezone.utc).isoformat(), "seed": SEED, "testModulus": TEST_MODULUS,
              "toolSHA256": file_sha(Path(__file__)), "files": hashes_out, "summary": summary,
              "predictionsExist": False}
    (output / "freeze.json").write_text(json.dumps(freeze, indent=1))
    print(json.dumps(summary, indent=1))


def main(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args(argv)
    build(args.root, args.output, args.workers)


if __name__ == "__main__":
    main(sys.argv[1:])
