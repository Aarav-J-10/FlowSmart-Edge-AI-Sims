"""Block randomisation, equal-budget development and append-only checkpoints."""
from __future__ import annotations

import csv
import hashlib
import itertools
import json
import os
import platform
import random
import sys
import time
import tracemalloc
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import fmean

from .model import CFG, NET, ROOT, demand, digest, read
from .simulate import run

OUT = ROOT / "evidence"
SOURCES = ["flowsmart/" + name + ".py" for name in ("model", "simulate", "policies", "study")]
SOURCES += ["configs/" + name + ".json" for name in ("factors", "networks", "scenarios")]
SOURCES.append("docs/preregistration.md")
CELLS = list(itertools.product(NET, CFG["regimes"], CFG["sensors"]))
SPLITS = {"smoke": (710000, 1), "standard": (410000, 5), "full": (510000, 30)}
PREDICTIVE = {"mpc", "eco", "coordinated", "local", "v8", "noeco", "selector", "persistence"}


def source_id():
    return digest({s: hashlib.sha256((ROOT / s).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                   for s in SOURCES})


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    tmp.replace(path)


def table(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf8") as f:
        out = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
        out.writeheader()
        out.writerows(rows)


def settings(name, method, choice):
    net = NET[name]
    if method == "recorded":
        return {"greens": net["template"]}
    plan = net["plans"][choice["fixed"]]
    opts = {"greens": plan[:-1], "offset": plan[-1] if method == "fixed" else 0}
    if method == "actuated":
        opts["gap"] = choice["actuated"]
    if method in ("pressure", "split"):
        opts["gain"] = choice[method]
    if method in PREDICTIVE:
        opts.update(gain=choice["mpc"], risk=choice["v8"])
    return opts


def dev_cells():
    return list(itertools.product(["junction", "four_way", "corridor"],
                                  ["steady", "surge", "reverse", "wave"], ["ideal", "noisy"]))


def pilot():
    folder = OUT / "development"
    rows = []
    for i, name in enumerate(NET):
        seed = 860010 + i
        tape = demand(name, "surge", seed)
        for method in CFG["methods"]:
            r = run(name, "surge", "noisy", seed, method, {"greens": NET[name]["template"]}, tape)
            rows.append(dict(network=name, seed=seed, demand=digest(tape), **r))
    table(folder / "pilot.csv", rows)
    tracemalloc.start()
    run("grid", "surge", "noisy", seed, "v8", {"greens": NET["grid"]["template"]}, tape)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    mean = fmean(r["duration_ms"] for r in rows)
    estimates = {k: {"runs": n * 60 * 13, "two_worker_minutes": n * 60 * 13 * mean / 120000,
                     "raw_MB": n * 60 * 13 * 2100 / 1e6}
                 for k, (_, n) in SPLITS.items() if k != "smoke"}
    result = dict(code=source_id(), estimates=estimates, grid_v8_python_peak_bytes=peak,
                  invalid=sum(r["status"] != "ok" for r in rows), mean_ms=mean,
                  python=sys.version, platform=platform.platform(), cpu=platform.processor(),
                  logical_cpus=os.cpu_count(), workers=2)
    save(folder / "budget.json", result)
    print(result)


def tune():
    folder = OUT / "development"
    opts = {"fixed": 1, "actuated": 4, "pressure": 1, "split": 1, "mpc": 1, "v8": 0.5}
    records, summary = [], []
    workloads = []
    for i, (net, regime, sensor) in enumerate(dev_cells()):
        seed = 200000 + i
        tape = demand(net, regime, seed)
        args = (net, regime, sensor, seed)
        ref = run(*args, "recorded", settings(net, "recorded", opts), tape)
        assert ref["status"] == "ok"
        workloads.append((args, tape, ref))
        records.append(dict(network=net, regime=regime, sensor=sensor, seed=seed,
                            demand=digest(tape), candidate="reference", cost=1, **ref))
    for method, levels in {"fixed": [0, 1, 2], **CFG["tuning"]}.items():
        scores = []
        for level in levels:
            costs = []
            for args, tape, ref in workloads:
                net, regime, sensor, seed = args
                params = settings(net, method, {**opts, method: level})
                r = run(*args, method, params, tape)
                cost = 0.6 * r["co2_kg"] / ref["co2_kg"] + 0.4 * r["person_s"] / ref["person_s"]
                if r["status"] != "ok":
                    cost = 1e6
                records.append(dict(network=net, regime=regime, sensor=sensor, seed=seed,
                                    demand=digest(tape), candidate=level, cost=cost, **r))
                costs.append(cost)
            scores.append((fmean(costs), level))
            summary.append(dict(method=method, candidate=level, mean_cost=fmean(costs)))
        opts[method] = min(scores)[1]
        print(method, scores, flush=True)
    table(folder / "search.csv", records)
    table(folder / "scores.csv", summary)
    validation = []
    for i, (name, regime, sensor) in enumerate(dev_cells()):
        seed = 210000 + i
        tape = demand(name, regime, seed)
        for method in CFG["methods"]:
            r = run(name, regime, sensor, seed, method, settings(name, method, opts), tape)
            validation.append(dict(network=name, regime=regime, sensor=sensor, seed=seed,
                                   demand=digest(tape), **r))
    table(folder / "validation.csv", validation)
    freeze = dict(version=CFG["version"], choice=opts, source=source_id(),
                  dev=list(range(200000, 200000 + len(workloads))),
                  validation=list(range(210000, 210000 + len(dev_cells()))))
    path = folder / "freeze.json"
    if path.exists() and read(path) != freeze:
        raise RuntimeError("Frozen study differs. Use a fresh protocol directory.")
    save(path, freeze)
    print("Selected", opts, "Invalid validation", sum(x["status"] != "ok" for x in validation))


def manifest(mode):
    base, n = SPLITS[mode]
    folder = (ROOT / ".build" if mode == "smoke" else OUT) / mode
    path = folder / "manifest.json"
    if mode == "smoke":
        choice = dict(fixed=1, pressure=1, split=1, actuated=4, mpc=1, v8=0.5)
        frozen = dict(source=source_id(), choice=choice, dev=[], validation=[])
        cells = [("junction", "steady", "ideal"), ("corridor", "blocked", "outage")]
    else:
        frozen = read("evidence/development/freeze.json")
        cells = CELLS
    if frozen["source"] != source_id():
        raise RuntimeError("Source differs from the frozen protocol")
    if path.exists() and mode != "smoke":
        record = read(path)
        if record["frozen"] != frozen:
            raise ValueError("Stale manifest")
    else:
        # Generate final IDs only after checking frozen source and parameters.
        ids = random.SystemRandom().sample(range(base, base + 90000), n * len(cells))
        if mode == "smoke":
            ids = [710001, 710002]
        blocks = [dict(network=a, regime=b, sensor=c, seed=seed)
                  for (a, b, c), seed in zip((cell for cell in cells for _ in range(n)), ids)]
        record = dict(mode=mode, frozen=frozen, blocks=blocks, methods=CFG["methods"])
        save(path, record)
    ids = [b["seed"] for b in record["blocks"]]
    if (len(ids) != len(set(ids)) or len(ids) != n * len(cells) or
            set(ids).intersection(frozen["dev"] + frozen["validation"]) or
            not all(base <= x < base + 90000 for x in ids)):
        raise ValueError("Invalid seed split")
    if [(b["network"], b["regime"], b["sensor"]) for b in record["blocks"]] != [
            c for c in cells for _ in range(n)] or record["methods"] != CFG["methods"]:
        raise ValueError("Design changed")
    return folder, record


def one(block, frozen, methods, trace=False, fleet="base", extra=None):
    name, regime, sensor, seed = (block[k] for k in ("network", "regime", "sensor", "seed"))
    tape = demand(name, regime, seed, fleet)
    demand_id = digest(tape)
    results = []
    for method in methods:
        opts = settings(name, method, frozen["choice"])
        if extra and method == "v8":
            opts.update(extra)
        try:
            row = run(name, regime, sensor, seed, method, opts, tape, trace)
        except Exception as exc:
            row = dict(status="error", method=method, error=repr(exc))
        results.append(dict(id=f"fs8-{seed}-{method}", **block, demand=demand_id,
                            code=frozen["source"], config=digest(opts), **row))
    return results


def worker(args):
    return one(*args)


def evaluate(mode="smoke", workers=2, fresh=False):
    folder, rec = manifest(mode)
    if fresh:
        folder = ROOT / ".build" / ("repeat-" + mode)
        folder.mkdir(exist_ok=True, parents=True)
        save(folder / "manifest.json", rec)
    tick = time.perf_counter()
    path = folder / "runs.jsonl"
    cached = {}
    if path.exists() and mode != "smoke" and not fresh:
        with path.open("r", encoding="utf8") as f:
            for line in f:
                group = json.loads(line)
                if (len(group) != len(rec["methods"]) or
                        [r["method"] for r in group] != rec["methods"] or
                        any(r["code"] != rec["frozen"]["source"] for r in group)):
                    raise ValueError("Checkpoint mismatch")
                seed = group[0]["seed"]
                if seed in cached:
                    raise ValueError("Duplicate block")
                cached[seed] = group
    jobs = [(b, rec["frozen"], rec["methods"]) for b in rec["blocks"] if b["seed"] not in cached]
    if not set(cached).issubset({b["seed"] for b in rec["blocks"]}):
        raise ValueError("Foreign checkpoint")
    print(mode, "cached blocks", len(cached), "new blocks", len(jobs), flush=True)
    bad = sum(r["status"] != "ok" for group in cached.values() for r in group)
    with path.open("a" if cached else "w", encoding="utf8") as dest, ProcessPoolExecutor(workers) as pool:
        for i, group in enumerate(pool.map(worker, jobs), 1):
            dest.write(json.dumps(group, separators=(",", ":"), allow_nan=False) + "\n")
            dest.flush()
            bad += sum(r["status"] != "ok" for r in group)
            if i % 100 == 0:
                print(i, "new blocks", bad, "invalid", round(time.perf_counter() - tick, 1), "s", flush=True)
    if jobs:
        save(folder / "execution.json", dict(workers=workers, cached_blocks=len(cached),
             new_blocks=len(jobs), elapsed_s=time.perf_counter() - tick, invalid=bad,
             python=sys.version, platform=platform.platform(), cpu=platform.processor()))
    print("Invalid runs:", bad)
    if bad and mode == "smoke":
        raise RuntimeError("Smoke failed")


def replay(mode):
    _, record = manifest(mode)
    selected = {}
    for block in record["blocks"]:
        selected.setdefault((block["network"], block["regime"], block["sensor"]), block)
    traces = []
    samples = []
    for b in selected.values():
        if not (b["network"] == "corridor" and b["regime"] in ("steady", "blocked", "surge")
                or b["regime"] == "steady" and b["sensor"] == "ideal"
                or b["regime"] == "wave" and b["sensor"] == "noisy"
                or b["regime"] == "reverse" and b["sensor"] == "outage"):
            continue
        for row in one(b, record["frozen"], ["fixed", "pressure", "actuated", "mpc", "v8"], True):
            log = row.pop("decisions")
            samples.append(dict(id=row["id"], decisions=log))
            traces.append(row)
    save(ROOT / "evidence" / mode / "decisions.json", samples)
    output = ROOT / "dashboard/traces.js"
    output.write_text("window.FLOWSMART=" + json.dumps({"runs": traces}, separators=(",", ":")) +
                      ";\n", encoding="utf8")
    print(len(traces), "replays")
