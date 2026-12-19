"""Paired descriptive statistics with a stratified bootstrap of the two primary contrasts."""
from __future__ import annotations

import csv
import json
import math
import random
from collections import defaultdict
from statistics import fmean, median, stdev

from .model import ROOT, CFG, demand, digest, percentile
from .study import manifest, table, save, settings, one

METRICS = ["co2_kg", "idle_co2_kg", "stopped_s", "person_s", "nox_g", "pmx_g",
           "fuel_kg", "entry_s", "mean_travel_s", "wait95_s", "ambulance_s", "bus_wait_s",
           "ped_wait_s", "cycle_wait_s", "worst_phase_s", "wait_over_180", "denied_s",
           "recovery_s", "fallbacks", "switches", "sensor_mae", "p95_ms", "duration_ms"]
TIMING = {"p95_ms", "max_ms", "duration_ms"}


def load(mode, fresh=False):
    folder, design = manifest(mode)
    if fresh:
        folder = ROOT / ".build" / ("repeat-" + mode)
    groups = []
    with (folder / "runs.jsonl").open(encoding="utf8") as file:
        for line in file:
            groups.append(json.loads(line))
    if len(groups) != len(design["blocks"]):
        raise ValueError(f"Incomplete matrix: {len(groups)} of {len(design['blocks'])} blocks")
    index = {g[0]["seed"]: g for g in groups}
    result = []
    for b in design["blocks"]:
        rows = index[b["seed"]]
        if [x["method"] for x in rows] != design["methods"]:
            raise ValueError("Missing, reordered or repeated method")
        if len({x["demand"] for x in rows}) != 1:
            raise ValueError("Unpaired demand")
        for row in rows:
            params = settings(b["network"], row["method"], design["frozen"]["choice"])
            if (row["code"] != design["frozen"]["source"] or digest(params) != row["config"]
                    or any(row[k] != v for k, v in b.items())):
                raise ValueError("Study inputs changed")
            if row["status"] == "ok":
                if (row["trips"] != row["vehicles"] or row["residual"] or row["missed_crossings"]
                        or row["safety_violations"] or row["stopped_s"] < row["entry_s"]
                        or not row["co2_kg"] >= row["idle_co2_kg"] >= 0):
                    raise ValueError("Invalid conservation or accounting")
        result.append({r["method"]: r for r in rows})
    return folder, result


def verify(mode, fresh=False):
    folder, groups = load(mode, fresh)
    n = 0
    for g in groups:
        b = g["v8"]
        tape = demand(b["network"], b["regime"], b["seed"])
        if digest(tape) != b["demand"] or any(r["status"] == "ok" and
                r["vehicles"] != len(tape[0]) for r in g.values()):
            raise ValueError(b["id"])
        n += len(g)
    if fresh:
        _, original = load(mode)
        for a, b in zip(original, groups):
            for m in a:
                for key, value in a[m].items():
                    other = b[m][key]
                    if key in TIMING or value == other:
                        continue
                    if isinstance(value, float) and math.isclose(value, other, abs_tol=1e-8, rel_tol=1e-9):
                        continue
                    raise ValueError(f"{a[m]['id']} {key}: {value} vs {other}")
    print(f"Verified {n} rows, {len(groups)} regenerated demand digests and all frozen inputs.")


def bootstrap(strata, draws=2000):
    rng = random.Random(80580)
    samples = [fmean(fmean(rng.choices(values, k=len(values))) for values in strata.values())
               for _ in range(draws)]
    return percentile(samples, 0.025), percentile(samples, 0.975)


def pct(a, b):
    return 100 * (a - b) / b


def contrast(groups, a, b, metric="co2_kg", ci=False):
    strata = defaultdict(list)
    diff, changes, cases = [], [], []
    for group in groups:
        x, y = group[a], group[b]
        if x["status"] != "ok" or y["status"] != "ok":
            continue
        if x[metric] is None or y[metric] is None:
            continue
        diff.append(x[metric] - y[metric])
        if y[metric] == 0:
            continue
        change = pct(x[metric], y[metric])
        changes.append(change)
        cases.append(x["id"])
        strata[(x["network"], x["regime"], x["sensor"])].append(change)
    low, high = bootstrap(strata) if ci and strata else (None, None)
    return dict(method=a, reference=b, metric=metric, scheduled=len(groups), absolute_n=len(diff),
                mean_change=fmean(diff) if diff else None, n=len(changes),
                mean_pct=fmean(map(fmean, strata.values())) if changes else None,
                median_pct=median(changes) if changes else None, low=low, high=high,
                sd_pct=stdev(changes) if len(changes) > 1 else None, p95_pct=percentile(changes),
                worst_pct=max(changes, default=None),
                worst_id=cases[changes.index(max(changes))] if changes else None,
                wins=sum(x < 0 for x in changes), ties=changes.count(0))


def means(rows):
    result = {}
    for metric in METRICS:
        values = [r[metric] for r in rows if r[metric] is not None]
        result[metric] = fmean(values) if values else None
        if len(values) < len(rows):
            result[metric + "_n"] = len(values)
    return result


def pareto(rows, axes):
    return [r["method"] for r in rows if not any(
        all(other[k] <= r[k] for k in axes) and any(other[k] < r[k] for k in axes)
        for other in rows)]


def sensitivity(mode):
    folder, rec = manifest(mode)
    results, summary = [], []
    # One independently seeded tape per cell. Fixed alternatives, no search.
    designs = [("base", "base", {}), ("ev20", "ev", {}), ("bus14", "transit", {}),
               ("risk0", "base", {"risk": 0}), ("risk1", "base", {"risk": 1}),
               ("eco_half", "base", {"emissions": 0.5}), ("eco_double", "base", {"emissions": 2})]
    for label, fleet, weights in designs:
        groups = []
        for i, block in enumerate(rec["blocks"][::len(rec["blocks"]) // 60]):
            b = {**block, "seed": 620000 + i}
            rows = one(b, rec["frozen"], ["pressure", "v8"], fleet=fleet, extra=weights)
            results.extend(dict(variant=label, **row) for row in rows)
            groups.append({r["method"]: r for r in rows})
        for key in ("co2_kg", "person_s", "nox_g", "pmx_g", "fuel_kg"):
            summary.append(dict(variant=label, **contrast(groups, "v8", "pressure", key)))
    table(folder / "sensitivity-runs.csv", results)
    table(folder / "sensitivity.csv", summary)


def analyse(mode):
    folder, groups = load(mode)
    rows = [r for g in groups for r in g.values()]
    table(folder / "metrics.csv", rows)
    totals, risk, comparisons, subgroups, regret = [], [], [], [], []
    for m in CFG["methods"]:
        valid = [g[m] for g in groups if g[m]["status"] == "ok"]
        totals.append(dict(method=m, valid=len(valid), **means(valid)))
        risk.append(contrast(groups, m, "pressure"))
        if m != "v8":
            for key in METRICS:
                comparisons.append(contrast(groups, "v8", m, key,
                                  key == "co2_kg" and m in ("fixed", "pressure")))
    for key in ("network", "regime", "sensor"):
        for value in sorted({g["v8"][key] for g in groups}):
            subset = [g for g in groups if g["v8"][key] == value]
            for ref in ("fixed", "pressure", "actuated", "coordinated", "local"):
                for metric in ("co2_kg", "person_s", "ambulance_s", "ped_wait_s", "cycle_wait_s",
                               "bus_wait_s", "worst_phase_s"):
                    subgroups.append(dict(dimension=key, value=value,
                                          **contrast(subset, "v8", ref, metric)))
    connected = [g for g in groups if g["v8"]["network"] in ("grid", "corridor")]
    table(folder / "coordination.csv", [contrast(connected, "v8", "local", m) for m in METRICS])
    for g in groups:
        if all(g[m]["status"] == "ok" for m in ("fixed", "pressure", "v8", "selector")):
            oracle = min(g[m]["co2_kg"] for m in ("fixed", "pressure", "v8"))
            regret.append(dict(seed=g["v8"]["seed"], oracle_kg=oracle,
                               **{m: pct(g[m]["co2_kg"], oracle)
                                  for m in ("fixed", "pressure", "v8", "selector")}))
    table(folder / "means.csv", totals)
    table(folder / "tail.csv", risk)
    table(folder / "comparisons.csv", comparisons)
    table(folder / "subgroups.csv", subgroups)
    table(folder / "regret.csv", regret)
    fronts = {key: pareto(totals, ["co2_kg", key]) for key in
              ("person_s", "ambulance_s", "worst_phase_s")}
    invalid = [r["id"] for r in rows if r["status"] != "ok"]
    primary = [x for x in comparisons if x["reference"] in ("fixed", "pressure")
               and x["metric"] in ("person_s", "co2_kg")]
    passed = not invalid and all(x["high"] < -5 if x["metric"] == "co2_kg"
                                 else x["mean_pct"] <= 5 for x in primary)
    summary = dict(mode=mode, count=len(rows), blocks=len(groups), invalid=invalid,
                   primary=primary, passed=passed, pareto=fronts)
    save(folder / "outcome.json", summary)
    print(summary)
    from .figures import render
    render(folder, totals, comparisons, risk, subgroups, summary, regret)
