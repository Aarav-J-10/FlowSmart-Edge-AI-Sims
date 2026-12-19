"""Build paired summaries without importing or running SUMO."""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics as st
from pathlib import Path


BASE = Path(__file__).resolve().parents[1] / "evidence"
METHODS = ("fixed", "pressure", "mpc", "v8")
METRICS = ("co2_kg", "person_delay_s", "idle_veh_s", "idle_co2_kg", "fuel_kg",
           "nox_g", "pmx_g", "departure_delay_s", "time_loss_s")
T_29 = 2.045229642132703  # Student t 97.5th percentile, 29 degrees of freedom


def load(folder):
    config = json.loads((folder / "config.json").read_bytes())
    seeds = config["seeds"]
    if len(set(seeds)) != len(seeds):
        raise ValueError("Repeated seed")
    with (folder / "results.csv").open(encoding="utf-8", newline="") as stream:
        data = list(csv.DictReader(stream))
    if [int(r["seed"]) for r in data] != [s for s in seeds for _ in METHODS]:
        raise ValueError("The seed manifest and run order differ")
    if [r["method"] for r in data] != list(METHODS) * len(seeds):
        raise ValueError("A method is missing or duplicated")
    for row in data:
        if (row["status"] != "ok" or row["scheduled"] != row["completed"]
                or row["identity_match"] != "True" or any(int(row[k]) for k in
                    ("remaining", "teleports", "colliding_vehicles", "pending", "on_network"))):
            raise ValueError(f"Invalid run. Inspect seed {row['seed']}, method {row['method']}")
    by_method = {m: [r for r in data if r["method"] == m] for m in METHODS}
    for group in zip(*by_method.values(), strict=True):
        if len({r["tape_sha256"] for r in group}) != 1:
            raise ValueError("Controllers used different demand tapes")
    return by_method


def paired(data):
    for method in ("mpc", "fixed", "pressure"):
        for metric in METRICS:
            for a, b in zip(data["v8"], data[method], strict=True):
                x, y = float(a[metric]), float(b[metric])
                if y <= 0 or not math.isfinite(y) or not math.isfinite(x):
                    raise ValueError(f"Invalid pair for {method}, {metric}")
                yield dict(reference=method, metric=metric, seed=a["seed"], v8=x,
                           comparator=y, difference=x - y, pct=100 * (x - y) / y)


def render(data, pairs, method_path="../../docs/vijay-check.md"):
    n = len(data["fixed"])
    lines = [
        "# Microscopic comparison" if n == 30 else "# Two-seed microscopic pilot", "",
        f"All {n * len(METHODS)} runs completed. Each method served the same "
        f"{sum(int(r['completed']) for r in data['fixed']):,} scheduled trips across {n} tapes. "
        "Totals below are means per tape, including the drain period. "
        "See the [run ledger](results.csv), [paired differences](paired.csv) "
        f"and [method]({method_path}).", "",
        "| Policy | CO₂ (kg) | Person delay (s) | Idle (veh·s) | Fuel (kg) | NOₓ (g) | PMx (g) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for method, subset in data.items():
        means = [st.mean(float(r[k]) for r in subset) for k in
                 ("co2_kg", "person_delay_s", "idle_veh_s", "fuel_kg", "nox_g", "pmx_g")]
        lines.append(f"| {method} | " + " | ".join(f"{m:,.2f}" for m in means) + " |")
    lines += ["", "## V8 compared with each alternative", "",
              "Negative changes favour V8. The worst change is the largest signed percentage. "
              "The first two rows are the planned CO₂ and person-delay contrasts for the follow-up. "
              "The pilot informed that choice. Other rows are exploratory.", ""]
    if n == 30:
        lines += ["Intervals are paired 95% t intervals across seeds, without multiplicity adjustment.", ""]
    else:
        lines += ["With two tapes, the individual differences are more informative than an interval.", ""]
    lines += ["| Reference | Metric | Mean change | Median | Worst (seed) | V8 lower |",
              "|---|---|---:|---:|---:|---:|"]
    for method in ("mpc", "fixed", "pressure"):
        for metric in METRICS:
            group = [p for p in pairs if p["reference"] == method and p["metric"] == metric]
            d = [p["pct"] for p in group]
            worst = max(group, key=lambda p: p["pct"])
            avg = st.mean(d)
            change = f"{avg:+.2f}%"
            if n == 30:
                half = T_29 * st.stdev(d) / math.sqrt(n)
                change += f" [{avg-half:+.2f}, {avg+half:+.2f}]"
            lines.append(f"| {method} | {metric} | {change} | {st.median(d):+.2f}% | "
                         f"{worst['pct']:+.2f}% ({worst['seed']}) | {sum(v < 0 for v in d)}/{n} |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="Summarise a fresh run directory instead of both release tables")
    args = parser.parse_args()
    folders = [args.input.resolve()] if args.input else [BASE / name for name in ("vijay", "vijay30")]
    for folder in folders:
        data = load(folder)
        pairs = list(paired(data))
        with (folder / "paired.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=pairs[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(pairs)
        method = BASE.parent / "docs" / "vijay-check.md"
        url = method.relative_to(folder, walk_up=True).as_posix() if method.drive == folder.drive else method.as_uri()
        (folder / "summary.md").write_text(render(data, pairs, url), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
