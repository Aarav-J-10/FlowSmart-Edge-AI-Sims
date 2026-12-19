"""Offline 30 s external arrival forecasts. No signal policy reads these files."""

from __future__ import annotations

import csv
import math
import random
import sys
from collections import defaultdict
from pathlib import Path
from statistics import fmean

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from flowsmart.model import CFG, NET, WINDOW, demand

OUT = ROOT / "evidence" / "forecast"
STEP = 30
METHODS = ("persistence", "profile", "ewma")
LABELS = ("Persistence", "Time profile", "EWMA")
REGIMES = CFG["regimes"]


def manifest():
    """Partition entire demand tapes. The calibration mix is sampled independently."""
    mix = random.Random(319981)
    rows = []
    for i, network in enumerate(sorted(NET)):
        for j, regime in enumerate(REGIMES):
            for k in range(10):
                rows.append(("train", network, regime, 310000 + 1000 * i + 10 * j + k))
        for k in range(100):
            rows.append(("calibration", network, mix.choice(REGIMES), 320000 + 1000 * i + k))
        for j, regime in enumerate(REGIMES):
            for k in range(20):
                rows.append(("test", network, regime, 325000 + 1000 * i + 20 * j + k))
    seeds = [row[-1] for row in rows]
    if len(set(seeds)) != len(seeds) or not all(310000 <= s < 330000 for s in seeds):
        raise ValueError("Invalid or overlapping forecast split")
    return rows


def external_counts(network, vehicles):
    """Count scheduled entries, preserving empty arms and bins."""
    if WINDOW % STEP:
        raise ValueError("A complete final bin is required")
    edges = NET[network]["next"]
    streams = {
        (i, p): [0] * (WINDOW // STEP)
        for i, row in enumerate(edges) for p in range(len(row))
        if not any(other[p] == i for other in edges)
    }
    for start, _, _, path, _ in vehicles:
        if not 0 <= start < WINDOW:
            raise ValueError("An entry is outside the forecast window")
        streams[path[0]][start // STEP] += 1
    return streams


def forecast(values, profile):
    """Predict bin b using only values up to b-1 and the training profile."""
    smooth = values[0]
    for b in range(1, len(values)):
        yield b * STEP, (values[b - 1], profile[b], smooth), values[b]
        smooth = 0.5 * values[b] + 0.5 * smooth


def quantile(scores):
    """90% split conformal rank, one score per independent calibration tape."""
    rank = math.ceil(9 * (len(scores) + 1) / 10)
    if rank > len(scores):
        raise ValueError("Too few independent tapes for a finite 90% band")
    return sorted(scores)[rank - 1]


def save(name, header, rows):
    with (OUT / name).open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def evaluate_network(network, split, raw, calibration, bands, predictions, results):
    train = []
    scores = {m: [] for m in METHODS}
    widths = {}
    for stage, name, regime, seed in split:
        if name != network:
            continue
        vehicles, _ = demand(name, regime, seed)
        counts = external_counts(name, vehicles)
        for (node, phase), values in counts.items():
            raw.append((stage, name, regime, seed, node, phase, *values))
        if stage == "train":
            train.append(counts)
            continue
        if stage == "calibration" and not scores[METHODS[0]]:
            profile = {
                arm: list(map(fmean, zip(*(tape[arm] for tape in train))))
                for arm in train[0]
            }
        if stage == "test" and not widths:
            for method in METHODS:
                point, joint = map(quantile, zip(*scores[method]))
                widths[method] = point, joint
                bands.append((name, method, len(scores[method]), point, joint))

        targets = [
            (node, phase, t, predicted, actual)
            for (node, phase), values in counts.items()
            for t, predicted, actual in forecast(values, profile[(node, phase)])
        ]
        if stage == "test":
            for node, phase, t, predicted, actual in targets:
                predictions.append((name, regime, seed, node, phase, t, actual, *predicted))
        # Select independently of the counts. All methods see the same target.
        selected = random.Random(seed + 55000000).randrange(len(targets))
        for index, method in enumerate(METHODS):
            errors = [abs(predicted[index] - y) for _, _, _, predicted, y in targets]
            worst = max(errors)
            if stage == "calibration":
                scores[method].append((errors[selected], worst))
                node, phase, t, _, _ = targets[selected]
                calibration.append((name, regime, seed, node, phase, t, method, errors[selected], worst))
                continue
            point, joint = widths[method]
            hits = sum(e <= point + 1e-12 for e in errors)
            width = sum(point + min(pred[index], point) for _, _, _, pred, _ in targets)
            joint_ok = int(worst <= joint + 1e-12)
            for key in [("regime", regime), ("network", name), ("overall", "all")]:
                results[key + (method,)].append((len(errors), sum(errors), hits, width, joint_ok))


def summarize(results):
    rows = []
    for (group, key, method), metrics in results.items():
        n, error, hits, width, joint_hits = map(sum, zip(*metrics))
        rows.append((group, key, method, len(metrics), n, error / n,
                     hits, hits / n, width / n, joint_hits, joint_hits / len(metrics)))
    return rows


def plot():
    """Draw the coverage panel from the released table, using the same axes."""
    with (OUT / "summary.csv").open(encoding="utf-8") as source:
        data = {(r["subset"], r["method"]): r for r in csv.DictReader(source)
                if r["group"] == "regime"}
    colors = ["#2d537f", "#007d6c", "#b85922"]
    fields = [("point_coverage", "Single arrival count"), ("whole_tape_coverage", "Entire tape")]
    lower = min(float(r[field]) for r in data.values() for field, _ in fields)
    base = max(0, 10 * math.floor((100 * lower - 5) / 10))
    ticks = list(range(base, 101, 10))
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="540" viewBox="0 0 1120 540">',
        '<title>Empirical forecast coverage for synthetic external arrivals</title>',
        '<rect width="1120" height="540" rx="15" fill="#f5f8f9"/>',
        '<g font-family="Arial, sans-serif" fill="#193347">',
    ]

    def label(x, y, value, size=16, weight=400, align="start"):
        svg.append(f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}" '
                   f'font-weight="{weight}">{value}</text>')

    label(34, 44, "How often did a 30-second count fall inside the band?", 27, 700)
    label(34, 76, "Synthetic demand · different bands for a single prediction and for all predictions in a tape", 17)
    for i, title in enumerate(LABELS):
        x = 41 + 186 * i
        svg.append(f'<circle cx="{x}" cy="111" r="6" fill="{colors[i]}"/>')
        label(x + 14, 117, title)
    label(1080, 117, "Dashed line = 90% target", 16, 400, "end")
    for j, regime in enumerate(REGIMES):
        label(34, 208 + 61 * j, regime.capitalize(), 17, 600)
    for index, (field, heading) in enumerate(fields):
        left = 150 + 480 * index

        def position(p):
            return round(left + (p - base) * 426 / (100 - base), 2)

        label(left, 159, heading, 19, 700)
        for tick in ticks:
            x = position(tick)
            stroke = 'stroke="#223d51" stroke-width="2" stroke-dasharray="5 4"' if tick == 90 else 'stroke="#d2dce2"'
            svg.append(f'<path d="M{x} 175V478" {stroke}/>')
            label(x, 508, f"{tick}%", 14, align="middle")
        for j, regime in enumerate(REGIMES):
            for k, method in enumerate(METHODS):
                coverage = float(data[regime, method][field]) * 100
                x, y = position(coverage), 191 + 61 * j + 12 * k
                svg.append(f'<circle cx="{x}" cy="{y}" r="5.3" fill="{colors[k]}">'
                           f'<title>{regime} · {LABELS[k]} · {coverage:.1f}%</title></circle>')
    svg.append("</g></svg>")
    (OUT / "coverage.svg").write_text("\n".join(svg) + "\n", encoding="utf-8", newline="\n")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    raw, calibration, bands, predictions = [], [], [], []
    results = defaultdict(list)
    split = manifest()
    for network in sorted(NET):
        evaluate_network(network, split, raw, calibration, bands, predictions, results)
    rows = summarize(results)
    save("counts.csv", ["split", "network", "regime", "seed", "node", "phase",
                        *(f"bin_{t}_s" for t in range(0, WINDOW, STEP))], raw)
    save("calibration.csv", ["network", "regime", "seed", "node", "phase", "start_s",
                             "method", "selected_error", "maximum_error"], calibration)
    save("bands.csv", ["network", "method", "tapes", "point_radius", "whole_tape_radius"], bands)
    save("forecasts.csv", ["network", "regime", "seed", "node", "phase", "start_s",
                           "actual", *METHODS], predictions)
    save("summary.csv", ["group", "subset", "method", "tapes", "targets", "mae_vehicles",
                         "point_hits", "point_coverage", "mean_point_width", "joint_hits",
                         "whole_tape_coverage"], rows)
    plot()
    for row in rows:
        if row[0] != "network":
            print(row)


if __name__ == "__main__":
    main()
