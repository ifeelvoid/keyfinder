#!/usr/bin/env python3
"""#0020 phase a: frame-level log-frequency spectra for front-end diagnosis.

Reads audio only (ffmpeg decode to 22.05 kHz mono, first 180 s). Writes one compressed .npz per
set: ids, keys, and per track a [frames, 144] float16 quarter-tone log spectrum (MIDI 33–104.5,
24 bins per octave, ~10.8 frames per second). Semitone (72-bin) views are derived by summing
bin pairs, so both resolutions come from one decode.

Usage: frontend_0020.py <set-name> <labels.csv> <audio-root> <out-dir> [--workers N]
labels.csv needs id, relativePath, verifiedKey (other columns ignored).
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import csv
import subprocess
from pathlib import Path

import numpy as np

SR, FRAME, HOP, SECONDS = 22050, 8192, 2048, 180
LOWEST_MIDI, BINS_PER_SEMITONE, SEMITONES = 33.0, 2, 72


def filterbank() -> np.ndarray:
    """Triangular filters centred on quarter tones, each spanning one neighbouring centre either side."""
    freqs = np.fft.rfftfreq(FRAME, 1 / SR)
    midi = 69 + 12 * np.log2(np.maximum(freqs, 1e-6) / 440.0)
    step = 1.0 / BINS_PER_SEMITONE
    centres = LOWEST_MIDI + step * np.arange(SEMITONES * BINS_PER_SEMITONE)
    bank = np.maximum(0.0, 1.0 - np.abs(midi[None, :] - centres[:, None]) / step)
    bank /= np.maximum(bank.sum(axis=1, keepdims=True), 1e-9)
    return bank.astype(np.float32)


BANK = filterbank()
WINDOW = np.hanning(FRAME).astype(np.float32)


def decode(path: str) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-t", str(SECONDS), "-i", path,
                          "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def spectrum(path: str) -> np.ndarray:
    audio = decode(path)
    if len(audio) < FRAME:
        raise ValueError("audio shorter than one frame")
    count = 1 + (len(audio) - FRAME) // HOP
    frames = np.lib.stride_tricks.sliding_window_view(audio, FRAME)[::HOP][:count] * WINDOW
    magnitude = np.abs(np.fft.rfft(frames, axis=1)).astype(np.float32)
    bands = magnitude @ BANK.T
    bands /= max(float(bands.max()), 1e-9)  # per-track normalization; loudness carries no key information
    return np.log1p(1000.0 * bands).astype(np.float16)


def work(task: tuple[str, str, str]) -> tuple[str, str, np.ndarray | None, str | None]:
    track_id, key, path = task
    try:
        return track_id, key, spectrum(path), None
    except Exception as error:  # Reported and skipped.
        return track_id, key, None, f"{type(error).__name__}: {error}"[:200]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("labels", type=Path)
    parser.add_argument("root", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    rows = list(csv.DictReader(args.labels.open(newline="")))
    tasks = [(r["id"], r["verifiedKey"], str(args.root / r["relativePath"])) for r in rows if r.get("verifiedKey")]
    ids, keys, spectra, errors = [], [], [], []
    with cf.ProcessPoolExecutor(max_workers=args.workers) as pool:
        for track_id, key, value, error in pool.map(work, tasks, chunksize=4):
            if value is None:
                errors.append((track_id, error))
                continue
            ids.append(track_id)
            keys.append(key)
            spectra.append(value)
    args.out.mkdir(parents=True, exist_ok=True)
    lengths = np.array([len(s) for s in spectra])
    np.savez_compressed(args.out / f"{args.name}.npz", ids=np.array(ids), keys=np.array(keys),
                        lengths=lengths, data=np.concatenate(spectra))
    print(f"{args.name}: {len(ids)} tracks, {len(errors)} errors {errors[:3]}")


if __name__ == "__main__":
    main()
