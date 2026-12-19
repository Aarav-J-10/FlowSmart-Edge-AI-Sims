"""Pair post hoc actuated results with the frozen SUMO V8 runs."""

import argparse
import csv
import math
import statistics as st
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def read(folder, method):
    with (folder / "results.csv").open(encoding="utf-8", newline="") as stream:
        rows = [r for r in csv.DictReader(stream) if r["method"] == method]
    if [int(r["seed"]) for r in rows] != list(range(807201, 807231)):
        raise ValueError("Incomplete seed list")
    if any(r["status"] != "ok" for r in rows):
        raise ValueError("Invalid runs in ledger")
    return rows


def analyse(out):
    v8 = read(ROOT / "evidence" / "vijay30", "v8")
    actuated = read(out, "actuated")
    pairs, table = [], []
    for field in ("co2_kg", "person_delay_s", "idle_veh_s", "idle_co2_kg", "nox_g", "pmx_g",
                  "fuel_kg", "departure_delay_s", "time_loss_s"):
        group = []
        for a, b in zip(v8, actuated, strict=True):
            if a["tape_sha256"] != b["tape_sha256"] or a["completed"] != b["completed"]:
                raise ValueError("Unmatched demand")
            x, y = float(a[field]), float(b[field])
            group.append(dict(seed=a["seed"], metric=field, v8=x, actuated=y,
                              difference=x - y, pct=100 * (x - y) / y))
        pairs.extend(group)
        d = [r["pct"] for r in group]
        avg = st.mean(d)
        h = 2.045229642132703 * st.stdev(d) / math.sqrt(30)
        worst = max(group, key=lambda r: r["pct"])
        table.append(f"| {field} | {st.mean(r['v8'] for r in group):,.2f} | "
                     f"{st.mean(r['actuated'] for r in group):,.2f} | "
                     f"{avg:+.2f}% [{avg-h:+.2f}, {avg+h:+.2f}] | "
                     f"{sum(v < 0 for v in d)}/30 | {worst['pct']:+.2f}% ({worst['seed']}) |")
    with (out / "paired.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=pairs[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(pairs)
    return table


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "evidence" / "vijay-actuated")
    print("\n".join(analyse(parser.parse_args().input)))
