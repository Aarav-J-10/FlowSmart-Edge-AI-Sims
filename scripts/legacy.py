"""Run original FlowSmart code in an isolated work tree and compare with archive."""

from __future__ import annotations

import argparse
import hashlib
import importlib
import importlib.metadata as packages
import json
import math
import os
import platform
import shutil
import statistics as st
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "archive" / "flowsmart-sim"
REQUIRED = ("eclipse-sumo", "libsumo", "sumolib", "traci")
FIELDS = ("idle_veh_s", "co2_kg", "idle_co2_kg", "fuel_kg", "end_t", "teleports",
          "collisions", "trips_done", "mean_timeloss", "depart_delay_s", "amb_min", "fallbacks")


def load(path):
    return path.read_text(encoding="utf-8")


def save(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")


def compare(actual, expected):
    """Integer event counts must match. Allow floating-point noise in other totals."""
    result = {}
    for field in FIELDS:
        if field not in expected:
            continue
        old, new = expected[field], actual[field]
        result[field] = dict(archived=old, rerun=new, match=(
            old == new if isinstance(old, int) or old is None
            else math.isclose(old, new, rel_tol=1e-6, abs_tol=1e-6)
        ))
    return result


def digest(data):
    return hashlib.sha256(data).hexdigest()


def quick(dst):
    """Replay two controllers per network and retain trip identity checks."""
    src, vijay = dst / "src", dst / "vijay"
    sys.path[:0] = [str(src), str(vijay)]
    os.chdir(src)
    import run_sim as junction

    results = []

    def record(path, label, run):
        archive = SOURCE / path
        expected, = (r for r in json.loads(load(archive)) if r["label"] == label and r["seed"] == 1)
        trips = max(Path("out").glob("*.tripinfo.xml"), key=lambda p: p.stat().st_mtime_ns)
        identities = sorted((v.get("id"), v.get("vType")) for v in ET.parse(trips).findall("tripinfo"))
        if len(identities) != run["trips_done"] or len(set(identities)) != len(identities):
            raise ValueError("Trip output does not match run")
        result = dict(source=path, label=label, seed=1, source_sha256=digest(archive.read_bytes()),
                      completed_id_type_sha256=digest(json.dumps(identities).encode()),
                      metrics=compare(run, expected), raw=run)
        results.append(result)
        save(dst / "comparison.json", results)
        print(label, run["trips_done"], "trips", flush=True)

    for network, fixed, offset, mode, name in (
        ("A", (42, 23), 0, "flowsmart2", "v2"),
        ("B", (27, 33), 36, "flowsmart_coord", "coord"),
    ):
        record(f"results/raw/raw_{network}_optfixed.json", "fixed_optimised",
               junction.run(network, "fixed", 1, splits=fixed, offset=offset))
        record(f"results/raw/raw_{network}_{name}.json", mode, junction.run(network, mode, 1))

    os.chdir(vijay)
    import run_vijay as crossroad
    crossroad.V.build()
    greens = {k: round(92 * g / 147) for k, g in crossroad.V.EXIST_G.items()}
    record("vijay/results/raw_vijay_final2.json", "fixed2s_opt",
           crossroad.run("fixed", 1, greens=greens, clear=(2, 0)))
    crossroad.SP.update(adapt=True, Cmin=68, Cmax=180, margin=0.0, alpha=0.5)
    record("vijay/results/raw_vijay_final_ad0.json", "split_ad",
           crossroad.run("flowsmart_split", 1, clear=(2, 0)))
    return (all(metric["match"] for result in results for metric in result["metrics"].values())
            and all(a["completed_id_type_sha256"] == b["completed_id_type_sha256"]
                    for a, b in zip(results[::2], results[1::2])))


def calibrate(dst):
    """Replay the effective-lane search described by satflow_best.json."""
    os.chdir(dst / "vijay")
    sys.path.insert(0, str(dst / "vijay"))
    import build_vijay as net

    target = json.loads(load(SOURCE / "vijay" / "satflow_best.json"))
    groups = [("calibration", grid["lanes"], (1, 3), grid) for grid in target["grid"]]
    groups.append(("validation", target["best"]["lanes"], (7, 9), target["validation"]))
    results = []
    for split, lanes, seeds, expected in groups:
        net.APP = {key: (*value[:2], count) for (key, value), count in zip(net.APP.items(), lanes)}
        net.build()
        if "satflow" in sys.modules:
            module = importlib.reload(sys.modules["satflow"])
        else:
            module = importlib.import_module("satflow")
        runs = []
        for seed in seeds:
            sim = module.measure(1.0, 1.0, seed=seed)
            runs.append(dict(seed=seed, pcu_h=sim, teleports=module.TELE, collisions=module.COLL))
        mean = {arm: st.mean(r["pcu_h"][arm] for r in runs) for arm in net.APP}
        match = all(math.isclose(m, expected["sim"][arm], rel_tol=1e-6) for arm, m in mean.items())
        clean = all(r["collisions"] == r["teleports"] == 0 for r in runs)
        results.append(dict(split=split, lanes=lanes, runs=runs, mean=mean, target=expected["sim"],
                            match=match, clean=clean))
        save(dst / "capacity.json", results)
        print(split, lanes, "match", match, "clean", clean, flush=True)
    return all(r["match"] and r["clean"] for r in results)


def full(dst, tune=False):
    """Rebuild both experiment families, using separate processes for global state."""
    src, vijay = dst / "src", dst / "vijay"

    def call(folder, name, *args):
        with (dst / "commands.log").open("a", encoding="utf-8") as log:
            print(folder.name, name, *args, file=log, flush=True)
            subprocess.run([sys.executable, name, *args], cwd=folder, check=True)

    if tune:
        for spec in ("tune.py", "tune_fixed.py A", "tune_fixed.py B", "tune_fixed_B_local.py 0",
                     "tune_fixed_B_local.py 1", "tune_v2.py", "tune_coord.py"):
            call(src, *spec.split())
    call(src, "experiments.py", *"A B demand miss emis Aopt Bopt mix rob2 pattern v2 coord".split())
    for script in ("analyse.py", "analyse2.py", "analyse3.py"):
        call(src, script)
    call(vijay, "build_vijay.py")
    if tune:
        for part in "tune_fixed tune_fs tune_split0 tune_split1 tune_fair0 tune_fair1 tune_ad0 tune_ad1".split():
            call(vijay, "vijay_experiments.py", part)
    for part in "test1 test2 sens1 sens2 match1 match2 final1 final2 final_ad0 final_ad1".split():
        call(vijay, "vijay_experiments.py", part)
    call(vijay, "analyse_vijay.py")
    checks = []
    for source, folder in ((SOURCE / "results" / "raw", src / "results"), (SOURCE / "vijay" / "results", vijay)):
        for path in sorted(source.glob("raw_*.json")):
            lookup = {(r["label"], r["seed"]): r for r in json.loads(load(folder / path.name))}
            for old in json.loads(load(path)):
                new = lookup.pop((old["label"], old["seed"]))
                diff = {k: m for k, m in compare(new, old).items() if not m["match"]}
                checks.append(dict(file=path.name, label=old["label"], seed=old["seed"], differences=diff))
            if lookup:
                raise ValueError(f"Extra runs for {path.name}")
    save(dst / "differences.json", checks)
    return all(not r["differences"] for r in checks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("quick", "calibrate", "full"))
    parser.add_argument("--tune", action="store_true", help="Also regenerate development grids during full")
    args = parser.parse_args()
    if args.tune and args.stage != "full":
        parser.error("--tune requires full")
    try:
        versions = {name: packages.version(name) for name in REQUIRED}
    except packages.PackageNotFoundError as exc:
        parser.error(f"Install the simulator dependencies first. {exc}")
    if set(versions.values()) != {"1.29.0"}:
        parser.error(f"Expected SUMO 1.29.0. Found {versions}")
    if args.stage == "full":
        versions["scipy"] = packages.version("scipy")
    path = ROOT / "runs" / "legacy"
    path.mkdir(parents=True, exist_ok=True)
    dst = Path(tempfile.mkdtemp(prefix=args.stage + "-", dir=path))
    print(f"Working in {dst}", flush=True)
    for name in ("src", "vijay"):
        (dst / name / "results").mkdir(parents=True)
        for source in (SOURCE / name).glob("*.py"):
            shutil.copyfile(source, dst / name / source.name)
    shutil.copyfile(SOURCE / "vijay" / "satflow_best.json", dst / "vijay" / "satflow_best.json")
    if args.stage == "full" and not args.tune:
        for name in ("tune_fixed_vijay.json", "tune_fs_vijay.json"):
            shutil.copyfile(SOURCE / "vijay" / "results" / name, dst / "vijay" / name)
    info = dict(stage=args.stage, tuning=args.tune, versions=versions, python=platform.python_version(),
                platform=platform.platform(), status="error")
    start = time.perf_counter()
    try:
        if args.stage == "quick":
            import libsumo
            info["simulator"] = list(libsumo.getVersion())
            ok = quick(dst)
        elif args.stage == "calibrate":
            ok = calibrate(dst)
        else:
            ok = full(dst, args.tune)
        info["status"] = "matched" if ok else "different"
    finally:
        info["seconds"] = round(time.perf_counter() - start, 3)
        save(dst / "environment.json", info)
    print(info["status"], dst)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
