"""Small exploratory SUMO check of four policies on two explicit demand tapes."""

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.metadata as packages
import json
import math
import platform
import random
import statistics as st
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from collections import Counter, deque
from pathlib import Path

import libsumo as sim
import sumo


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from flowsmart.policies import Controller, MIN_GREEN, MAX_GREEN, CLEAR


VIJAY = ROOT / "archive" / "flowsmart-sim" / "vijay"
NET = VIJAY / "net" / "vijay.net.xml"
CAPACITY = VIJAY / "satflow_best.json"
POLICY = ROOT / "flowsmart" / "policies.py"
SCENARIOS = ROOT / "configs" / "scenarios.json"
FACTORS = ROOT / "configs" / "factors.json"
ARM = "UDGC"
SEEDS = (807101, 807102)
METHODS = ("fixed", "pressure", "mpc", "v8")
GREEN = (26, 23, 36, 26)
WINDOW, LIMIT = 300, 1800
AMBER = 3
X = 0.70
FLEET = json.loads(SCENARIOS.read_bytes())
OCCUPANCY = dict(zip(FLEET["fleet"], FLEET["occupancy"], strict=True))
FACTORS_DATA = json.loads(FACTORS.read_bytes())
IDLE = {k: v[0][0] / 1000 for k, v in FACTORS_DATA["rates"].items()}
SAT = [json.loads(CAPACITY.read_bytes())["best"]["sim"][a] / 0.885 / 3600 for a in ARM]
RATES = [X * sat * green / 155 for sat, green in zip(SAT, (34, 30, 48, 35))]
# Archived build_vijay.vtypes(1, 1), using default lane-based trajectories.
# vClass, length, width, minGap, maxSpeed, accel, lateral alignment
CLASSES = {
    "2w": ("motorcycle", 2, 0.8, 1, 16.7, 3, "arbitrary"),
    "car": ("passenger", 4.3, 1.7, 2, 16.7, 2.6, "center"),
    "auto": ("passenger", 2.9, 1.4, 1.2, 12.5, 1.8, "arbitrary"),
    "bus": ("bus", 12, 2.5, 2.5, 13.9, 1.2, "center"),
    "lcv": ("delivery", 6, 2, 2.5, 13.9, 1.5, "center"),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")


def table(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=dict.fromkeys(k for r in rows for k in r), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def draw(seed, path):
    """Generate once. The simulator never samples a vehicle class or a route."""
    rng = random.Random(seed)
    root = ET.Element("routes")
    for k, (category, length, width, gap, speed, accel, align) in CLASSES.items():
        ET.SubElement(root, "vType", id=k, vClass=category, length=str(length), width=str(width),
                      minGap=str(gap), maxSpeed=str(speed), accel=str(accel), decel="4.5", sigma="0.5",
                      tau="1", latAlignment=align, minGapLat="0.3", lcSublane="2",
                      emissionClass="HBEFA4/" + FACTORS_DATA["classes"][k])
    tape = []
    for i, rate in enumerate(RATES):
        t = rng.expovariate(rate)
        while t < WINDOW:
            turn = rng.choices((2, 1, 3), (70, 15, 15))[0]
            category = rng.choices(FLEET["fleet"], FLEET["weights"])[0]
            tape.append((int(t), ARM[i], ARM[(i + turn) % 4], category))
            t += rng.expovariate(rate)
    rng.shuffle(tape)  # prevent a systematic approach order for simultaneous arrivals
    trips = {}
    for j, (t, origin, dest, category) in enumerate(sorted(tape, key=lambda row: row[0])):
        vid = f"v{j:05d}"
        trips[vid] = (t, origin, dest, category)
        v = ET.SubElement(root, "vehicle", id=vid, type=category, depart=str(t),
                          departLane="best", departSpeed="max")
        ET.SubElement(v, "route", edges=f"{origin}_in {dest}_out")
    ET.indent(root)
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)
    return trips


def topology():
    root = ET.parse(NET)
    moves = {int(c.get("linkIndex")): c.get("from")[0] for c in root.findall("connection[@tl='X']")}
    origins = "".join(moves[j] for j in range(len(moves)))
    if set(origins) != set(ARM):
        raise ValueError("Unknown approach in archived network")
    # Nominal spaces per exit, weighted by assumed turns during observation.
    slots = {a: sum(int(float(lane.get("length")) / 6)
                    for lane in root.findall(f"edge[@id='{a}_out']/lane")) for a in ARM}
    return origins, slots


def observe(t, phase, entries, slots, trips):
    obs = dict(t=t, phase=phase, sat=SAT, confidence=[1] * 4, ped=[0] * 4, emergency=[0] * 4,
               q=[], wait=[], people=[], idle=[], rate=[], capacity=[], storage=[])
    used = {a: sim.edge.getLastStepVehicleNumber(a + "_out") for a in ARM}
    for i, arm in enumerate(ARM):
        ids = sim.edge.getLastStepVehicleIDs(arm + "_in")
        queue = [v for v in ids if sim.vehicle.getSpeed(v) < 1.0]
        types = [trips[v][3] for v in queue or ids]
        obs["q"].append(len(queue))
        obs["wait"].append(max((sim.vehicle.getWaitingTime(v) for v in queue), default=0))
        obs["people"].append(st.mean(OCCUPANCY[k] for k in types) if types else 1)
        obs["idle"].append(st.mean(IDLE[k] for k in types) if types else 1)
        obs["rate"].append(sum(e[arm] for e in entries) / max(1, len(entries)))
        exits = [(ARM[(i + step) % 4], w) for step, w in ((2, 0.70), (1, 0.15), (3, 0.15))]
        obs["capacity"].append(sum(w * slots[a] for a, w in exits))
        obs["storage"].append(sum(w * max(0, slots[a] - used[a]) for a, w in exits))
    return obs


def simulate(seed, method, route, trips, dst, trace):
    origins, slots = topology()
    control = Controller(method, 4, settings={"greens": GREEN})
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
            if stage == "green" and elapsed == green:
                stage, elapsed = "amber", 0
            elif stage == "amber" and elapsed == AMBER:
                stage, elapsed = "red", 0
            elif stage == "red" and elapsed == CLEAR - AMBER:
                stage, elapsed, i = "green", 0, (i + 1) % 4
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
        table(trace_path := route.parent / f"{seed}-{method}-trips.csv", rows)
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
    parser.add_argument("--output", type=Path, help="New directory, defaults to runs/vijay/<unique>")
    args = parser.parse_args()
    if packages.version("libsumo") != "1.29.0":
        parser.error("Install libsumo 1.29.0")
    if args.output:
        out = args.output.resolve()
        out.mkdir(parents=True, exist_ok=False)
    else:
        parent = ROOT / "runs" / "vijay"
        parent.mkdir(parents=True, exist_ok=True)
        out = Path(tempfile.mkdtemp(dir=parent))
    print(out, flush=True)
    report = dict(
        seeds=SEEDS, methods=METHODS, template=GREEN, order=ARM, min_green_s=MIN_GREEN,
        max_green_s=MAX_GREEN, amber_s=AMBER, red_s=CLEAR - AMBER, window_s=WINDOW,
        cap_s=LIMIT, X=X, saturation_veh_s=SAT, arrival_veh_s=RATES, occupancy=OCCUPANCY,
        python=platform.python_version(), platform=platform.platform(), simulation=sim.getVersion(),
        hashes={p.relative_to(ROOT).as_posix(): sha(p) for p in
                (Path(__file__).resolve(), POLICY, NET, CAPACITY, SCENARIOS, FACTORS)},
    )
    save(out / "config.json", report)
    results, trace = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for seed in SEEDS:
            route = out / f"{seed}.rou.xml"
            trips = draw(seed, route)
            for method in METHODS:
                try:
                    result = simulate(seed, method, route, trips, Path(tmp), trace)
                except Exception as exc:
                    result = dict(seed=seed, method=method, status="error", error=repr(exc))
                results.append(result)
                print(seed, method, result["status"], result.get("co2_kg"), result.get("error", ""), flush=True)
                table(out / "results.csv", results)
                save(out / "decisions.json", trace)
    return int(any(r["status"] != "ok" for r in results))


if __name__ == "__main__":
    sys.exit(main())
