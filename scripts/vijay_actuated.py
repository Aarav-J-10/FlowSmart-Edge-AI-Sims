"""Post hoc actuated comparator on the archived 30-tape follow-up.

This is a separate adapter because the original four policies commit to a
duration at phase start. Keep the original runs and driver unchanged.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.metadata as packages
import json
import math
import platform
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from collections import Counter, deque
from pathlib import Path

import libsumo as sim
import sumo


from vijay_check import (
    AMBER, ARM, CLEAR, Controller, GREEN, LIMIT, MAX_GREEN, MIN_GREEN, NET,
    OCCUPANCY, ROOT, WINDOW, observe, save, sha, table, topology,
)


def simulate(seed, method, route, trips, dst, trace):
    origins, slots = topology()
    control = Controller(method, 4, settings={"greens": GREEN, "gap": 2})
    stage, i, elapsed = "green", 0, 0
    entries = deque(maxlen=30)
    decisions, idle, idle_mg = [], 0, 0.0
    teleports = collisions = peak_pending = 0
    departed, arrived = set(), set()
    snapshot = {}
    t = 0
    raw = dst / f"{seed}-{method}.tripinfo.xml"
    command = [str(Path(sumo.SUMO_HOME) / "bin" / "sumo"), "-n", str(NET), "-r", str(route),
               "--seed", str(seed), "--step-length", "1", "--time-to-teleport", "-1",
               "--collision.action", "warn", "--collision.check-junctions", "true",
               "--no-step-log", "--device.emissions.probability", "1", "--precision", "6",
               "--tripinfo-output", str(raw)]
    start = time.perf_counter()
    sim.start(command)
    try:
        while t < LIMIT and (t < WINDOW or sim.simulation.getMinExpectedNumber() > 0):
            if elapsed == 0:
                if stage == "green":
                    obs = observe(t, i, entries, slots, trips)
                    before = time.perf_counter_ns()
                    green = control.green(obs)
                    decisions.append((time.perf_counter_ns() - before) / 1e6)
                    if not MIN_GREEN <= green <= MAX_GREEN:
                        raise ValueError("Invalid green duration")
                    trace.append(dict(seed=seed, method=method, approach=ARM[i], green_s=green,
                                      observation=obs, costs=control.last_costs))
                lamp = {"green": "G", "amber": "y", "red": "r"}[stage]
                state = "".join(lamp if arm == ARM[i] else "r" for arm in origins)
                sim.trafficlight.setRedYellowGreenState("X", state)
            sim.simulationStep()
            t += 1
            elapsed += 1
            entering = sim.simulation.getDepartedIDList()
            entries.append(Counter(trips[v][1] for v in entering))
            departed.update(entering)
            arrived.update(sim.simulation.getArrivedIDList())
            teleports += sim.simulation.getStartingTeleportNumber()
            collisions += sim.simulation.getCollidingVehiclesNumber()
            pending = len(sim.simulation.getPendingVehicles())
            peak_pending = max(peak_pending, pending)
            for v in sim.vehicle.getIDList():
                if sim.vehicle.getSpeed(v) < 0.1:
                    idle += 1
                    idle_mg += sim.vehicle.getCO2Emission(v)
            if stage == "green" and elapsed == green:
                # The control clock keeps the minimum green. From then on the
                # detector has one chance per second to extend up to the cap.
                observation = observe(t, i, entries, slots, trips)
                before = time.perf_counter_ns()
                extend = control.extend(observation)
                decisions.append((time.perf_counter_ns() - before) / 1e6)
                trace[-1].setdefault("polls", []).append(dict(
                    t=t, q=observation["q"][i], storage=observation["storage"][i], extend=extend))
                if extend:
                    if green >= MAX_GREEN:
                        raise ValueError("Invalid extension")
                    green += 1
                    trace[-1]["green_s"] = green
                else:
                    stage, elapsed = "amber", 0
            elif stage == "amber" and elapsed == AMBER:
                stage, elapsed = "red", 0
            elif stage == "red" and elapsed == CLEAR - AMBER:
                stage, elapsed, i = "green", 0, (i + 1) % 4
            if t == WINDOW:
                snapshot = dict(pending_300=pending, on_network_300=sim.vehicle.getIDCount())
        on_network = sim.vehicle.getIDCount()
        remaining = sim.simulation.getMinExpectedNumber()
    finally:
        sim.close()

    rows = []
    identities = True
    for trip in ET.parse(raw).findall("tripinfo"):
        vid = trip.get("id")
        depart, arm, dest, category = trips[vid]
        delay = float(trip.get("departDelay"))
        loss = float(trip.get("timeLoss"))
        identities &= (trip.get("vType") == category and trip.get("arrivalLane").startswith(dest + "_out")
                       and trip.get("departLane").startswith(arm + "_in") and not trip.get("vaporized")
                       and float(trip.get("depart")) - delay == depart)
        emissions = trip.find("emissions")
        rows.append(dict(id=vid, vehicle=category, origin=arm, destination=dest, scheduled_s=depart,
                         departure_delay_s=delay, arrival_s=float(trip.get("arrival")), time_loss_s=loss,
                         person_delay_s=(delay + loss) * OCCUPANCY[category],
                         waiting_s=float(trip.get("waitingTime")),
                         **{k + "_mg": float(emissions.get(k + "_abs")) for k in ("CO2", "NOx", "PMx", "fuel")}))
    if rows:
        trace_path = route.parent / f"{seed}-{method}-trips.csv"
        table(trace_path, rows)
    ok = (not any((teleports, collisions, remaining, on_network, pending))
          and identities and len(rows) == len(trips) and departed == arrived == set(trips)
          and {r["id"] for r in rows} == arrived)
    totals = {k: math.fsum(r[k] for r in rows) for k in (
        "departure_delay_s", "time_loss_s", "person_delay_s", "CO2_mg", "fuel_mg", "NOx_mg", "PMx_mg")}
    return dict(
        seed=seed, method=method, status="ok" if ok else "invalid", tape_sha256=sha(route),
        trips_sha256=sha(trace_path) if rows else "", scheduled=len(trips), entered=len(departed),
        completed=len(rows), identity_match=identities, end_s=t, remaining=remaining, pending=pending,
        on_network=on_network, peak_pending=peak_pending, **snapshot, teleports=teleports,
        colliding_vehicles=collisions, idle_veh_s=idle, idle_co2_kg=idle_mg / 1e6,
        co2_kg=totals["CO2_mg"] / 1e6, fuel_kg=totals["fuel_mg"] / 1e6,
        nox_g=totals["NOx_mg"] / 1e3, pmx_g=totals["PMx_mg"] / 1e3,
        departure_delay_s=totals["departure_delay_s"], time_loss_s=totals["time_loss_s"],
        person_delay_s=totals["person_delay_s"], decisions=len(decisions), fallbacks=control.fallbacks,
        decision_p95_ms=sorted(decisions)[math.ceil(0.95 * len(decisions)) - 1],
        elapsed_s=round(time.perf_counter() - start, 4),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="New run directory")
    args = parser.parse_args()
    reference = ROOT / "evidence" / "vijay30"
    config = json.loads((reference / "config.json").read_bytes())
    for name, expected in config["hashes"].items():
        if sha(ROOT / name) != expected:
            parser.error(f"Source changed since the follow-up: {name}")
    if packages.version("libsumo") != "1.29.0":
        parser.error("Install libsumo 1.29.0")
    if args.output:
        out = args.output.resolve()
        out.mkdir(parents=True, exist_ok=False)
    else:
        parent = ROOT / "runs" / "vijay"
        parent.mkdir(parents=True, exist_ok=True)
        out = Path(tempfile.mkdtemp(prefix="actuated-", dir=parent))
    print(out, flush=True)
    with (reference / "results.csv").open(encoding="utf-8", newline="") as handle:
        v8 = {int(r["seed"]): r for r in csv.DictReader(handle) if r["method"] == "v8"}
    if list(v8) != config["seeds"] or len(v8) != 30:
        raise ValueError("Incomplete reference manifest")
    config.update(methods=["actuated"], gap_s=2, analysis="post hoc",
                  platform=platform.platform(), python=platform.python_version())
    config["hashes"]["scripts/vijay_actuated.py"] = sha(Path(__file__))
    config["hashes"]["evidence/vijay30/results.csv"] = sha(reference / "results.csv")
    save(out / "config.json", config)
    results, trace = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for seed, ref in v8.items():
            route = out / f"{seed}.rou.xml"
            trips = {}
            route.write_bytes((reference / route.name).read_bytes())
            if sha(route) != ref["tape_sha256"] or ref["status"] != "ok":
                raise ValueError(f"Invalid reference for {seed}")
            for v in ET.parse(route).findall("vehicle"):
                origin, dest = v.find("route").get("edges").split()
                trips[v.get("id")] = (int(v.get("depart")), origin[0], dest[0], v.get("type"))
            try:
                record = simulate(seed, "actuated", route, trips, Path(tmp), trace)
            except Exception as exc:
                record = dict(seed=seed, method="actuated", status="error", error=repr(exc))
            results.append(record)
            print(seed, record["status"], record.get("co2_kg"), record.get("error", ""), flush=True)
            table(out / "results.csv", results)
    save(out / "decisions.json", trace)
    return int(any(r["status"] != "ok" for r in results))


if __name__ == "__main__":
    sys.exit(main())
