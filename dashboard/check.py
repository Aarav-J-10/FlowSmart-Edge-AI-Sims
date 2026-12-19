"""Audit recorded samples against the paired runs, without executing JavaScript."""

import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
META = ("id", "network", "regime", "sensor", "method", "seed", "status", "demand", "code", "config")


def load_replay():
    text = (ROOT / "dashboard" / "traces.js").read_text(encoding="utf8").strip()
    label, _, payload = text.partition("=")
    if label.strip() != "window.FLOWSMART":
        raise ValueError("Expected a window.FLOWSMART assignment")
    runs = json.loads(payload.removesuffix(";"))["runs"]
    if not runs or len({row["id"] for row in runs}) != len(runs):
        raise ValueError("Replay is empty or contains duplicate run IDs")
    return {r["id"]: r for r in runs}


def check_samples(run, raw, net):
    rid = run["id"]
    for key in META:
        if raw[key] != run[key]:
            raise ValueError(f"{rid} mismatched {key}")
    frames = run.get("frames", [])
    if not frames:
        if run["status"] == "ok":
            raise ValueError(f"{rid} lacks samples")
        return
    count = len(net["slots"])
    last_t, last_trips, last_co2 = -1, 0, 0
    passed = [[0] * count for _ in net["xy"]]
    for sample in frames:
        t, trips, co2 = sample["t"], sample["trips"], sample["co2"]
        if not (t > last_t and last_trips <= trips <= raw["vehicles"] and last_co2 <= co2):
            raise ValueError(f"{rid} nonmonotone clock, trips or CO2 at {t}")
        if len(sample["nodes"]) != len(net["xy"]):
            raise ValueError(f"{rid} missing junctions at {t}")
        for j, node in enumerate(sample["nodes"]):
            if [node["x"], node["y"]] != net["xy"][j] or node["green"] not in range(-1, count):
                raise ValueError(f"{rid} invalid junction {j} at {t}")
            for field in ("q", "estimate", "confidence", "passed"):
                if len(node[field]) != count:
                    raise ValueError(f"{rid} invalid {field} at {t}")
            for p, cap in enumerate(net["slots"]):
                if not (0 <= node["q"][p] <= cap and 0 <= node["confidence"][p] <= 1
                        and node["estimate"][p] >= 0 and passed[j][p] <= node["passed"][p]):
                    raise ValueError(f"{rid} inconsistent phase {p} at {t}")
            passed[j] = node["passed"]
        last_t, last_trips, last_co2 = t, trips, co2
    last = frames[-1]
    if frames[0]["t"] != 0 or last_t != raw["end_s"] or last_trips != raw["trips"]:
        raise ValueError(f"{rid} inconsistent time or trips at endpoint")
    if not math.isclose(last_co2, raw["co2_kg"], rel_tol=0, abs_tol=0.0000051):
        raise ValueError(f"{rid} endpoint CO2 differs from raw data")
    mean = raw["mean_travel_s"]
    if last["travel"] != (round(mean, 2) if mean is not None else None):
        raise ValueError(f"{rid} endpoint mean trip time differs from raw data")
    if raw["status"] == "ok" and (
        last_trips != raw["vehicles"] or any(sum(node["q"]) for node in last["nodes"])
    ):
        raise ValueError(f"{rid} marked complete with unfinished demand")


def check(mode, rerun=False):
    runs = load_replay()
    folder = ROOT / "evidence" / mode
    nets = json.loads((ROOT / "configs" / "networks.json").read_text(encoding="utf8"))
    by_seed = defaultdict(list)
    seen = set()
    with (folder / "runs.jsonl").open(encoding="utf8") as stream:
        for line in stream:
            for raw in json.loads(line):
                rid = raw["id"]
                if rid not in runs:
                    continue
                if rid in seen:
                    raise ValueError(f"Duplicate evidence for {rid}")
                seen.add(rid)
                check_samples(runs[rid], raw, nets[raw["network"]])
                by_seed[raw["seed"]].append(runs[rid])
    if seen != set(runs):
        raise ValueError(f"{len(set(runs) - seen)} replays missing from {mode} evidence")
    for seed, group in by_seed.items():
        contexts = {(r["network"], r["regime"], r["sensor"], r["demand"]) for r in group}
        if len(contexts) != 1 or len({r["method"] for r in group}) < 2:
            raise ValueError(f"Unmatched demand or missing comparator for seed {seed}")
    print(f"Checked {len(runs)} recorded runs on {len(by_seed)} matched tapes.")
    if rerun:
        sys.path.insert(0, str(ROOT))
        from flowsmart.study import one, source_id

        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf8"))
        if source_id() != manifest["frozen"]["source"]:
            raise ValueError("Protocol has changed since the study")
        blocks = {b["seed"]: b for b in manifest["blocks"]}
        for seed, group in by_seed.items():
            methods = [r["method"] for r in group]
            fresh = one(blocks[seed], manifest["frozen"], methods, trace=True)
            for earlier, current in zip(group, fresh, strict=True):
                if (any(earlier.get(k) != current.get(k) for k in META)
                        or earlier.get("frames") != current.get("frames")):
                    raise ValueError(f"Frame reproduction failed for {earlier['id']}")
        print("All replay samples reproduced exactly.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("standard", "full"))
    parser.add_argument("--rerun", action="store_true", help="Regenerate and compare each frame in memory")
    args = parser.parse_args()
    check(args.mode, args.rerun)
