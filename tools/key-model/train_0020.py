#!/usr/bin/env python3
"""#0020 phase a: train front-end variants on identical data and score them on the exposed sets.

Variants (all key-equivariant: one shared network scores every tonic by shifting the pitch axis):
  A72   time-averaged semitone spectrum (F0 on this front end)
  A144  time-averaged quarter-tone spectrum (F1: pitch resolution)
  T72   frame-level semitone network, logits averaged over time (F2: time)
  T72c  as T72 with a 5-frame context window (F2: local sequence)
  T144c as T72c at quarter-tone resolution (F3: both)
Training data: GiantSteps+ development/test and the MTG train half (as M, minus 31 catalog rows
whose files moved). Development only: every scored set is already exposed.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
import torch
from torch import nn

NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
FLAT = {"Db": "C#", "Eb": "D#", "Gb": "F#", "Ab": "G#", "Bb": "A#"}
HIDDEN, DROPOUT, LR, WEIGHT_DECAY, SEED = 48, 0.3, 3e-3, 1e-3, 10
CROP = 256


def key_index(key: str) -> int:
    note, mode = key.split()
    return NOTES.index(FLAT.get(note, note)) + (12 if mode.lower().startswith("min") else 0)


def load(path: Path, resolution: int) -> tuple[list[str], list[np.ndarray], np.ndarray]:
    raw = np.load(path)
    linear = np.expm1(raw["data"].astype(np.float32)) / 1000.0
    if resolution == 1:  # semitone: centre quarter tone plus half of each neighbour, in linear power
        padded = np.pad(linear, ((0, 0), (1, 1)))
        linear = padded[:, 1:-1:2] + 0.5 * (padded[:, 0:-2:2] + padded[:, 2::2])
    spectra = np.log1p(1000.0 * linear)
    splits = np.cumsum(raw["lengths"])[:-1]
    y = np.array([key_index(k) for k in raw["keys"]])
    return list(raw["ids"]), np.split(spectra, splits), y


class Equivariant(nn.Module):
    def __init__(self, bins: int, per_semitone: int, context: int) -> None:
        super().__init__()
        self.step, self.context = per_semitone, context
        self.g = nn.Sequential(nn.Conv1d(bins, HIDDEN, context, padding=context // 2), nn.ReLU(),
                               nn.Dropout(DROPOUT), nn.Conv1d(HIDDEN, 2, 1))

    def forward(self, x: torch.Tensor) -> torch.Tensor:  # x: batch x frames x bins
        logits = []
        for tonic in range(12):
            s = tonic * self.step
            shifted = torch.cat([x[:, :, s:], torch.zeros_like(x[:, :, :s])], dim=2)
            logits.append(self.g(shifted.transpose(1, 2)).mean(dim=2))  # batch x 2, averaged over time
        scores = torch.stack(logits, dim=1)
        return torch.cat([scores[:, :, 0], scores[:, :, 1]], dim=1)


def families(features: Path) -> dict[str, str]:
    """Family per training id, so validation never shares a song family with training."""
    import csv
    root = features.parents[3]
    sources = [(root / "dist/key-0020/labels/gsplus-train.csv", "gs"),
               (root / "dist/giantsteps-mtg/prepared-0010/train-labels.csv", "mtg")]
    return {r["id"]: f"{tag}:{r['family']}" for path, tag in sources for r in csv.DictReader(path.open(newline=""))}


def averaged(spectra: list[np.ndarray]) -> list[np.ndarray]:
    return [np.log1p(np.expm1(s).mean(axis=0, keepdims=True)) for s in spectra]


def batches(spectra, y, frame_level, rng, size=32, draw=None):
    # draw = (probabilities, count): weighted sampling with replacement instead of one pass
    order = rng.choice(len(spectra), size=draw[1], p=draw[0]) if draw else rng.permutation(len(spectra))
    for start in range(0, len(order), size):
        chosen = order[start:start + size]
        if frame_level:
            crops = []
            for i in chosen:
                s = spectra[i]
                offset = rng.integers(0, max(1, len(s) - CROP + 1))
                crop = s[offset:offset + CROP]
                crops.append(np.pad(crop, ((0, CROP - len(crop)), (0, 0)), mode="edge"))
            x = np.stack(crops)
        else:
            x = np.stack([spectra[i] for i in chosen])
        yield torch.tensor(x, dtype=torch.float32), torch.tensor(y[chosen], dtype=torch.long)


def train(spectra, y, bins, per_semitone, context, frame_level, epochs, seed, validation=None, draw=None):
    """AdamW with a cosine schedule; keeps the epoch with the best validation accuracy if given."""
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    model = Equivariant(bins, per_semitone, context)
    best, best_state = -1.0, None
    counts = np.bincount(y, minlength=24).astype(np.float32)
    if draw:  # balance classes as they are actually sampled
        counts = (np.bincount(y, weights=draw[0], minlength=24) * len(y)).astype(np.float32)
    weights = torch.tensor(len(y) / (24 * np.maximum(counts, 1)), dtype=torch.float32)
    loss_fn = nn.CrossEntropyLoss(weight=weights)
    optimizer = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)
    schedule = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)
    for epoch in range(epochs):
        model.train()
        for x, target in batches(spectra, y, frame_level, rng, draw=draw):
            optimizer.zero_grad()
            loss_fn(model(x), target).backward()
            optimizer.step()
        schedule.step()
        if validation is not None and (epoch + 1) % 5 == 0:
            model.eval()
            accuracy = float((predict(model, validation[0]) == validation[1]).mean())
            if accuracy >= best:
                best, best_state = accuracy, {k: v.clone() for k, v in model.state_dict().items()}
    if best_state is not None:
        model.load_state_dict(best_state)
    return model.eval()


@torch.no_grad()
def predict(model, spectra) -> np.ndarray:
    return np.array([int(model(torch.tensor(s[None], dtype=torch.float32)).argmax()) for s in spectra])


@torch.no_grad()
def ensemble_predict(models, spectra) -> np.ndarray:
    out = []
    for s_ in spectra:
        x = torch.tensor(s_[None], dtype=torch.float32)
        out.append(int(sum(m(x).log_softmax(-1) for m in models).argmax()))
    return np.array(out)


def relation(p: int, t: int) -> str:
    (pm, pp), (tm, tp) = divmod(p, 12), divmod(t, 12)
    if p == t:
        return "exact"
    if pm == tm and (pp - tp) % 12 in (5, 7):
        return "fifth"
    if pm != tm and (pp - tp) % 12 == (9 if tm == 0 else 3):
        return "relative"
    if pm != tm and pp == tp:
        return "parallel"
    return "other"


VARIANTS = {  # name: (resolution, context, frame_level, epochs)
    "A72": (1, 1, False, 400), "A144": (2, 1, False, 400),
    "T72": (1, 1, True, 60), "T72c": (1, 5, True, 60), "T144c": (2, 5, True, 60),
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--features", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--variants", nargs="*", default=list(VARIANTS))
    parser.add_argument("--seeds", type=int, nargs="*", default=[SEED])
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    summary = {}
    for name in args.variants:
        resolution, context, frame_level, epochs = VARIANTS[name]
        train_sets = [load(args.features / f"{s}.npz", resolution) for s in ("gsplus", "mtg-train")]
        spectra = [x for _, xs, _ in train_sets for x in xs]
        y = np.concatenate([ys for _, _, ys in train_sets])
        if not frame_level:
            spectra = averaged(spectra)
        bins = 72 * resolution
        for seed in args.seeds:
            model = train(spectra, y, bins, resolution, context, frame_level, epochs, seed)
            torch.save(model.state_dict(), args.out / f"{name}-s{seed}.pt")
            for test in ("mtg-test", "beats259", "loops552"):
                ids, test_spectra, truth = load(args.features / f"{test}.npz", resolution)
                if not frame_level:
                    test_spectra = averaged(test_spectra)
                predicted = predict(model, test_spectra)
                rows = [{"id": i, "pred": int(p), "truth": int(t), "relation": relation(int(p), int(t))}
                        for i, p, t in zip(ids, predicted, truth)]
                (args.out / f"{name}-s{seed}-{test}.json").write_text(json.dumps(rows))
                exact = sum(r["relation"] == "exact" for r in rows)
                summary[f"{name}-s{seed}-{test}"] = [exact, len(rows)]
                print(f"{name} seed {seed} {test}: {exact}/{len(rows)} ({exact / len(rows):.1%})", flush=True)
            params = sum(p.numel() for p in model.parameters())
            summary[f"{name}-s{seed}-params"] = params
    (args.out / "summary.json").write_text(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
