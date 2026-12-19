"""Recalculate the published comparisons from the supplied run records.

This module never imports the historical simulator. Some of its modules
rebuild networks at import time. Use scripts/legacy.py for fresh runs.
"""

from __future__ import annotations

import ast
import csv
import json
import math
import random
import statistics as st
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "archive" / "flowsmart-sim"
OUTPUT = ROOT / "evidence" / "legacy"
# Student t, 97.5th percentile with n-1 degrees of freedom, for the three
# prespecified archive sample sizes. An absent seed must fail, never shrink n.
T975 = {10: 2.2621571628540993, 20: 2.093024054408263, 30: 2.045229642132703}
CORE = ("idle_veh_s", "co2_kg")
LABELS = {"idle_veh_s": "Idling (veh·s)", "co2_kg": "CO₂ (kg)",
          "amb_min": "Ambulance (min)", "mean_timeloss": "Mean time loss (s)",
          "idle_co2_kg": "Idling CO₂ (kg)", "fuel_kg": "Fuel (kg)"}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def raw_files(root=ARCHIVE):
    return sorted((root / "results" / "raw").glob("raw_*.json")) + sorted(
        (root / "vijay" / "results").glob("raw_vijay_*.json")
    )


def index_runs(root=ARCHIVE):
    """Key by file AND label. The same labels can occur in different files."""
    groups = defaultdict(dict)
    audit = []
    for path in raw_files(root):
        key = path.stem.removeprefix("raw_")
        for row in read_json(path):
            label, seed = row["label"], row["seed"]
            group = groups[key, label]
            if type(seed) is not int or seed in group:
                raise ValueError(f"Duplicate or invalid seed in {key}/{label}: {seed}")
            for field in (*CORE, "trips_done", "end_t", "teleports", "collisions",
                          "mean_timeloss", "depart_delay_s"):
                if not math.isfinite(row[field]) or row[field] < 0:
                    raise ValueError(f"Invalid {field} in {key}/{label} on seed {seed}")
            group[seed] = row
            limit = 7200 if key.startswith("vijay_") else 6000
            audit.append(dict(
                source=path.relative_to(root).as_posix(), label=label, seed=seed,
                trips=row["trips_done"], arrivals=row.get("n_veh", ""),
                arrivals_match=row["n_veh"] == row["trips_done"] if "n_veh" in row else "",
                teleports=row["teleports"], colliding_vehicles=row["collisions"],
                end_s=row["end_t"], hit_time_limit=row["end_t"] >= limit,
                pending_at_3600=row.get("resid", {}).get("pending", row.get("resid_pending")),
                on_network_at_3600=row.get("resid", {}).get("net", row.get("resid_net")),
                entry_delay_s=row["depart_delay_s"], fallbacks=row["fallbacks"],
            ))
    return groups, audit


@dataclass(frozen=True)
class Comparison:
    network: str
    key: str
    candidate: tuple[str, str]
    reference: tuple[str, str]
    n: int
    metrics: tuple[str, ...] = CORE
    reference_n: int | None = None


def design():
    """Map the two latest summary files to raw input files without using their values."""
    vijay = {"split_ad": "final_ad0", "existing": "test1", "split": "final1",
             "fixed2s_opt": "final2", "flowsmart2_2s": "match2"}
    for left, right in (("split_ad", "existing"), ("split_ad", "fixed2s_opt"),
                        ("split", "fixed2s_opt"), ("fixed2s_opt", "existing"),
                        ("flowsmart2_2s", "existing")):
        yield Comparison("Vijay", f"{left} vs {right}", ("vijay_" + vijay[left], left),
                         ("vijay_" + vijay[right], right), 20, CORE + ("mean_timeloss",))
    for tag, reference in (("X0.7", "sens1"), ("X0.95", "sens1"),
                           ("patternsurge_C", "sens2"), ("scale1.15", "sens2")):
        for right, source in (("fixed2s_opt", "final2"), ("existing", reference)):
            yield Comparison("Vijay", f"{tag} split_ad vs {right}",
                             ("vijay_final_ad1", "split_ad_" + tag),
                             ("vijay_" + source, right + "_" + tag), 10)

    fixed = ("A_optfixed", "fixed_optimised")
    for version, source, label in (("v2", "A_v2", "flowsmart2"), ("v1", "A_main", "flowsmart")):
        yield Comparison("Junction", f"A {version} vs optimised", (source, label),
                         fixed, 30, CORE + ("mean_timeloss",))
    for name, tag, source in (("cross_surge", "cross_surge", "pattern"),
                              ("reverse_peak", "reverse_peak", "pattern"),
                              ("demand x0.75", "x0.75", "demand_opt"),
                              ("demand x1.25", "x1.25", "demand_opt"),
                              ("autos as 2W class", "autoMC", "emis_opt"),
                              ("fleet 60% 2W", "2w60", "mix")):
        yield Comparison("Junction", "rob " + name, ("A_v2_rob", "flowsmart2_" + tag),
                         ("A_" + source, "fixed_optimised_" + tag), 10)
    for miss in (10, 20):
        yield Comparison("Junction", f"rob camera miss {miss}%",
                         ("A_v2_miss", f"flowsmart2_miss{miss}"), fixed, 10, reference_n=30)

    coord = ("B_coord", "flowsmart_coord")
    yield Comparison("Corridor", "B coord vs greenwave", coord,
                     ("B_optfixed", "fixed_optimised"), 30, ("amb_min",) + CORE)
    yield Comparison("Corridor", "B siren cost", coord, ("B_coord", "flowsmart_coord_nosiren"), 30)
    yield Comparison("Corridor", "B surge coord vs greenwave", ("B_surge", "flowsmart_coord_surge"),
                     ("B_surge", "fixed_optimised_surge"), 10, ("amb_min",) + CORE)


def pair_rows(groups, spec, metric):
    left, right = groups[spec.candidate], groups[spec.reference]
    seeds = range(1, spec.n + 1)
    if set(left) != set(seeds) or set(right) != set(range(1, (spec.reference_n or spec.n) + 1)):
        raise ValueError(f"Unexpected seed set for {spec.key}")
    for seed in seeds:
        a, b = left[seed], right[seed]
        if any(a.get(k) != b.get(k) for k in ("scenario", "X", "scale", "pattern")):
            raise ValueError(f"Demand settings differ in {spec.key} on seed {seed}")
        if not (math.isfinite(a[metric]) and math.isfinite(b[metric]) and b[metric] > 0):
            raise ValueError(f"Invalid pair in {spec.key} on seed {seed}")
        yield dict(
            network=spec.network, comparison=spec.key, metric=metric, seed=seed,
            candidate=a[metric], reference=b[metric], difference=a[metric] - b[metric],
            pct=100 * (a[metric] - b[metric]) / b[metric],
            trips_match=a["trips_done"] == b["trips_done"],
            candidate_teleports=a["teleports"], reference_teleports=b["teleports"],
            colliding_vehicles=a["collisions"] + b["collisions"],
        )


def supplementary():
    """Additional raw comparisons behind Supporting Document A, sections 5–6."""
    for name, source, label in (("optimised", "A_optfixed", "fixed_optimised"),
                                ("equal", "A_main", "fixed_equal")):
        yield Comparison("Junction", f"A v2 vs {name}", ("A_v2", "flowsmart2"),
                         (source, label), 30, ("idle_co2_kg", "fuel_kg"))
    yield Comparison("Corridor", "B priority vs greenwave", ("B_main", "flowsmart_priority"),
                     ("B_optfixed", "fixed_optimised"), 30, ("amb_min",) + CORE)


def effect(spec, metric, pairs):
    changes = [p["pct"] for p in pairs]
    mean = st.mean(changes)
    half = T975[len(changes)] * st.stdev(changes) / math.sqrt(len(changes))
    rng = random.Random(1)
    medians = sorted(st.median(rng.choices(changes, k=spec.n)) for _ in range(10_000))
    return dict(
        network=spec.network, comparison=spec.key, metric=metric, n=spec.n,
        candidate_file=f"raw_{spec.candidate[0]}.json", candidate_label=spec.candidate[1],
        reference_file=f"raw_{spec.reference[0]}.json", reference_label=spec.reference[1],
        candidate_mean=st.mean(p["candidate"] for p in pairs),
        reference_mean=st.mean(p["reference"] for p in pairs),
        difference=st.mean(p["difference"] for p in pairs),
        mean_pct=mean, low_pct=mean - half, high_pct=mean + half,
        median_pct=st.median(changes), median_low_pct=medians[250], median_high_pct=medians[9749],
        lower=sum(d < 0 for d in changes), worst_pct=max(changes),
        unequal_trip_counts=sum(not p["trips_match"] for p in pairs),
        pairs_with_teleports=sum(bool(p["candidate_teleports"] or p["reference_teleports"]) for p in pairs),
        pairs_with_collisions=sum(bool(p["colliding_vehicles"]) for p in pairs),
    )


def check_summaries(effects, root=ARCHIVE):
    """Check coverage as well as numbers so a missing comparison fails the audit."""
    latest = read_json(root / "results" / "summary_v3.json")
    latest.update({key: value for key, value in read_json(
        root / "vijay" / "results" / "summary_vijay.json"
    ).items() if not key.startswith("desc ")})
    for row in effects:
        key = f"{row['comparison']} {row['metric']}"
        target = latest.pop(key)
        numbers = (row["mean_pct"], row["low_pct"], row["high_pct"], row["median_pct"],
                   row["median_low_pct"], row["median_high_pct"], row["worst_pct"], row["lower"], row["n"])
        expected = (target["mean"], *target["ci"], target["median"], *target["mci"],
                    target["worst"], target["better"], target["n"])
        if not all(math.isclose(a, b, rel_tol=0, abs_tol=1e-7) for a, b in zip(numbers, expected, strict=True)):
            raise ValueError(f"Recalculation differs from archive for {key}")
    if latest:
        raise ValueError(f"Unchecked summary keys: {list(latest)}")


def describe(groups, root=ARCHIVE):
    """Retain the original input units. Check the five published Vijay means tables."""
    fields = (*CORE, "idle_co2_kg", "fuel_kg", "amb_min", "mean_timeloss", "trips_done",
              "depart_delay_s", "teleports", "collisions", "fallbacks", "end_t")
    summary = read_json(root / "vijay" / "results" / "summary_vijay.json")
    expected = {k[5:]: v for k, v in summary.items() if k.startswith("desc ")}
    rows = []
    for (file, label), runs in sorted(groups.items()):
        published = expected.pop(label, {}) if file.startswith("vijay_") else {}
        for field in fields:
            if field not in runs[1]:
                continue
            values = [r[field] for r in runs.values()]
            avg = st.mean(values)
            if field in published and not math.isclose(avg, published.pop(field), abs_tol=1e-7):
                raise ValueError(f"Descriptive mean mismatch for {file}/{label}/{field}")
            rows.append(dict(source=f"raw_{file}.json", label=label, metric=field,
                             n=len(values), mean=avg, sd=st.stdev(values),
                             minimum=min(values), maximum=max(values)))
        if published:
            raise ValueError(f"Unchecked descriptive fields: {list(published)}")
    if expected:
        raise ValueError(f"Unchecked descriptive labels: {list(expected)}")
    return rows


def calibration(root=ARCHIVE):
    # Read the literal target safely. Importing build_vijay would start netconvert.
    tree = ast.parse((root / "vijay" / "build_vijay.py").read_text(encoding="utf-8"))
    targets = next(ast.literal_eval(node.value) for node in tree.body
                   if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "SAT_PCU")
    saved = read_json(root / "vijay" / "satflow_best.json")
    rows = []
    for split, source in (("calibration", "best"), ("validation", "validation")):
        for (arm, target), lanes in zip(targets.items(), saved["best"]["lanes"], strict=True):
            sim = saved[source]["sim"][arm]
            rows.append(dict(split=split, approach=arm, effective_lanes=lanes,
                             target_pcu_h=target, simulated_pcu_h=sim, error_pct=100 * (sim - target) / target))
        mape = st.mean(abs(r["error_pct"]) for r in rows if r["split"] == split)
        if not math.isclose(mape, saved[source]["mape"], abs_tol=1e-7):
            raise ValueError(f"Unexpected {split} error")
    return rows


def markdown(effects, audit, capacity):
    lines = [
        "# Recalculating the archived experiments", "",
        f"Across {len(audit):,} simulation records, {sum(r['hit_time_limit'] for r in audit)} reached "
        f"the time cap and {sum(bool(r['teleports']) for r in audit)} reported at least one teleport. "
        "These include earlier experiments and repeated settings. The paired results below retain "
        "every scheduled seed, including affected runs.", "",
        "A negative change means the candidate had a smaller value. Brackets give the paired "
        "95% t interval across simulation seeds. Counts in the last column identify pairs where "
        "either run teleported a vehicle. They qualify the evidence even if both trip counts match.", "",
        "See the [audit notes](../../docs/archive.md), [run checks](audit.csv), "
        "[raw group means](descriptive.csv), [file and label mapping](effects.csv) "
        "and [seed differences](pairs.csv).", "",
    ]
    for name in ("Vijay", "Junction", "Corridor"):
        lines += [f"## {name}", "", "| Comparison | Measure | Candidate | Reference | Mean change [95% CI] | Lower | Pairs with teleports |",
                  "|---|---|---:|---:|---:|---:|---:|"]
        for row in effects:
            if row["network"] != name:
                continue
            lines.append(
                f"| {row['comparison']} | {LABELS[row['metric']]} | {row['candidate_mean']:,.2f} | "
                f"{row['reference_mean']:,.2f} | {row['mean_pct']:+.1f}% "
                f"[{row['low_pct']:+.1f}, {row['high_pct']:+.1f}] | {row['lower']}/{row['n']} | "
                f"{row['pairs_with_teleports']} |"
            )
        lines.append("")
    lines += ["## Historical capacity check", "",
              "Each cell is the signed difference from the historical saturation flow. "
              "MAPE averages absolute errors across four approaches. [Values in PCU/h](calibration.csv).", "",
              "| Split | University | Darpan | Gurukul | Commerce College | MAPE |",
              "|---|---:|---:|---:|---:|---:|"]
    for split in ("calibration", "validation"):
        errors = [r["error_pct"] for r in capacity if r["split"] == split]
        cells = " | ".join(f"{e:+.2f}%" for e in errors)
        lines.append(f"| {split.capitalize()} | {cells} | {st.mean(map(abs, errors)):.2f}% |")
    return "\n".join(lines) + "\n"


def main():
    groups, audit = index_runs()
    pairs, effects = [], []
    for spec in (*design(), *supplementary()):
        for metric in spec.metrics:
            subset = list(pair_rows(groups, spec, metric))
            pairs.extend(subset)
            effects.append(effect(spec, metric, subset))
    checked = {(s.key, k) for s in design() for k in s.metrics}
    check_summaries([r for r in effects if (r["comparison"], r["metric"]) in checked])
    capacity = calibration()
    descriptive = describe(groups)
    OUTPUT.mkdir(exist_ok=True, parents=True)
    for name, rows in (("audit", audit), ("effects", effects), ("pairs", pairs),
                       ("calibration", capacity), ("descriptive", descriptive)):
        write_csv(OUTPUT / (name + ".csv"), rows)
    (OUTPUT / "summary.md").write_text(markdown(effects, audit, capacity), encoding="utf-8", newline="\n")
    print(f"Checked {len(audit)} archived records, matched {len(checked)} paired summaries "
          f"and recalculated {len(effects) - len(checked)} additional effects.")


if __name__ == "__main__":
    main()
