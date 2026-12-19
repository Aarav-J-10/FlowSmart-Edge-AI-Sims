"""One paired experiment. No I/O during the simulation loop."""
from __future__ import annotations

from collections import defaultdict
from statistics import fmean
from time import perf_counter

from .model import (CFG, NET, END, LEG, OCC, RATES, WINDOW, Lane, Vehicle,
                    Signal, inside, percentile, sense)


def run(name, regime, sensor, seed, method, settings, tape, trace=False):
    start = perf_counter()
    net = NET[name]
    count, n = len(net["xy"]), len(net["sat"])
    vehicles, walkers = tape
    state = [[Lane(size) for size in net["slots"]] for _ in range(count)]
    signals = [Signal(method, n, j * settings.get("offset", 0), settings)
               for j in range(count)]
    trips = defaultdict(list)
    peds = defaultdict(list)
    for entry in vehicles:
        trips[entry[0]].append(Vehicle(*entry))
    for t, j, p, kind in walkers:
        peds[t].append((j, p, kind))
    arrivals, finished = defaultdict(list), defaultdict(list)
    times, waits, transit, crossing = [], [], [], [[], []]
    log = []
    totals = [0.0] * 4
    idle_mg = person_delay = 0.0
    emergency = entry_delay = spill = peak_queue = 0
    blocked = regime == "blocked"
    recovery = None
    residual = 0
    detector_errors = []

    def observe(p):
        obs = sense(state, j, p, t, net, sensor, seed)
        detector_errors.extend(abs(a - len(b.queue)) for a, b in zip(obs["q"], lanes))
        return obs

    for t in range(END + 1):
        for car in finished.pop(t, ()):
            duration = t - car.start
            assert duration == car.delay + len(car.path) * LEG
            times.append(duration)
            waits.append(car.delay)
            if car.kind == 3:
                transit.append(car.delay)
            if car.emergency:
                emergency = duration
        for car in arrivals.pop(t, ()):
            j, p = car.path[car.leg]
            car.arrived = t
            state[j][p].arrive(car, t)
        for car in trips.pop(t, ()):
            j, p = car.path[0]
            car.arrived = t
            state[j][p].entry.append(car)
        for j, p, kind in peds.pop(t, ()):
            state[j][p].crossings.append((t, kind))
        remaining = len(vehicles) - len(times)
        if t == WINDOW:
            residual = remaining
        done = t >= WINDOW and remaining == 0 and sum(map(len, crossing)) == len(walkers)
        total_queue = 0
        for lanes in state:
            for lane in lanes:
                while lane.entry and lane.occupied < lane.cap:
                    car = lane.entry.popleft()
                    lane.occupied += 1
                    entry_delay += t - car.start
                    lane.arrive(car, t)
                lane.snapshot(t)
                total_queue += len(lane.queue) + len(lane.entry)
        peak_queue = max(total_queue, peak_queue)
        if blocked and t >= CFG["block_s"][1] and recovery is None and total_queue <= 3 * count:
            recovery = t - CFG["block_s"][1]

        # Snapshot every junction before sending messages or releasing any vehicle.
        nodes = []
        for j, (lanes, signal) in enumerate(zip(state, signals)):
            green = -1 if done or t == END else signal.tick(t, observe, trace)
            if trace and (done or t == END or t % 4 == 0):
                obs = sense(state, j, 0, t, net, sensor, seed)
                x, y = net["xy"][j]
                nodes.append(dict(x=x, y=y, green=green, q=[len(l.queue) for l in lanes],
                                  estimate=obs["q"], confidence=obs["confidence"],
                                  passed=[l.passed for l in lanes]))
        if nodes:
            log.append(dict(t=t, nodes=nodes, trips=len(times), co2=round(totals[0] / 1e6, 5),
                            travel=round(fmean(times), 2) if times else None))
        if done or t == END:
            break

        for j, (lanes, signal) in enumerate(zip(state, signals)):
            p = signal.active
            if p < 0:
                continue
            lane = lanes[p]
            for since, kind in lane.crossings:
                crossing[kind].append(t - since)
                person_delay += t - since
            lane.crossings.clear()
            if blocked and j == count - 1 and p == 0 and inside(t, CFG["block_s"]):
                spill += int(bool(lane.queue))
                continue
            lane.credit += net["sat"][p]
            available = int(lane.credit + 1e-9)
            lane.credit -= available
            for _ in range(available):
                if not lane.queue:
                    break
                car = lane.queue[0]
                if car.leg + 1 < len(car.path):
                    dest, group = car.path[car.leg + 1]
                    receiver = state[dest][group]
                    if receiver.occupied == receiver.cap:
                        spill += 1
                        break
                    receiver.occupied += 1
                    car.leg += 1
                    arrivals[t + LEG].append(car)
                    if group == p:
                        lane.sent += 1
                else:
                    finished[t + LEG].append(car)
                lane.queue.popleft()
                lane.occupied -= 1
                lane.passed += 1
                k = car.kind
                lane.people -= OCC[k]
                lane.idle -= RATES[k][0][0] / 1000
                lane.light -= k == 0
                lane.siren -= car.emergency
                delay = t - car.arrived
                car.delay += delay
                lane.abs_wait += delay
                person_delay += OCC[k] * delay
                idle, travel = RATES[k]
                idle_mg += idle[0] * delay
                for z in range(4):
                    totals[z] += idle[z] * delay + travel[z] * LEG

    calls = [latency for sig in signals for latency in sig.calls]
    phases = [l for lanes in state for l in lanes]
    passed = sum(l.passed for l in phases)
    if done:
        assert passed == sum(len(v[3]) for v in vehicles)
        assert all(not l.occupied and not l.queue and not l.entry for l in phases)
        assert len(times) == len(vehicles) and emergency > 0
    max_red = max(s.max_red for s in signals)
    violations = int(max_red > max(s.policy.offset for s in signals) + 40 * (n - 1) + 4)
    result = dict(
        method=method, status="ok" if done and not violations else "invalid",
        vehicles=len(vehicles), trips=len(times), residual=remaining, in_flight_300s=residual,
        missed_crossings=len(walkers) - sum(map(len, crossing)),
        end_s=t, co2_kg=totals[0] / 1e6, idle_co2_kg=idle_mg / 1e6,
        nox_g=totals[1] / 1000, pmx_g=totals[2] / 1000, fuel_kg=totals[3] / 1e6,
        time_lost_s=sum(waits), stopped_s=sum(waits), person_s=person_delay,
        entry_s=entry_delay, wait95_s=percentile(waits), wait_over_180=sum(x > 180 for x in waits),
        worst_phase_s=max(l.abs_wait / max(l.passed, 1) for l in phases),
        mean_travel_s=fmean(times) if times else None, ambulance_s=emergency,
        bus_wait_s=fmean(transit) if transit else None, ped_wait_s=fmean(crossing[0]) if crossing[0] else None,
        cycle_wait_s=fmean(crossing[1]) if crossing[1] else None,
        max_crossing_s=max(crossing[0] + crossing[1], default=0),
        peak_queue=peak_queue, denied_s=spill, recovery_s=recovery, max_red_s=max_red,
        safety_violations=violations, sensor_mae=fmean(detector_errors) if detector_errors else 0,
        switches=sum(s.policy.switches for s in signals), fallbacks=sum(s.policy.fallbacks for s in signals),
        calls=len(calls), p95_ms=percentile(calls), max_ms=max(calls, default=0),
        duration_ms=1000 * (perf_counter() - start))
    if trace:
        result["frames"] = log
        result["decisions"] = [s.log for s in signals]
    return result
