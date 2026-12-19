"""Discrete vehicles, directed finite links and an explicit external waiting line.

Times are integer seconds. Vehicles reserve the receiving link before moving.
A completed leg costs 12 seconds in motion plus time spent waiting for service.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter_ns

from .policies import Controller

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf8"))


CFG = read("configs/scenarios.json")
NET = read("configs/networks.json")
FACTORS = read("configs/factors.json")["rates"]
RATES = [FACTORS[k] for k in CFG["fleet"]] + [[[0.0] * 4] * 2]
LEG = CFG["link_s"]
OCC = CFG["occupancy"] + [1.6]
WINDOW = CFG["arrivals_s"]
END = WINDOW + CFG["drain_s"]


def digest(obj):
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def percentile(seq, p=0.95):
    if not seq:
        return 0
    values = sorted(seq)
    return values[max(0, math.ceil(len(values) * p) - 1)]


def inside(t, interval):
    return interval[0] <= t < interval[1]


def demand(name, regime, seed, fleet="base"):
    """Draw all traffic and crossing requests before any controller runs."""
    net = NET[name]
    rng = random.Random(seed)
    mix = random.Random(seed + 70000001)
    choices = {"base": CFG["weights"] + [0], "ev": [35, 18, 17, 4, 6, 20],
               "transit": [38, 25, 17, 14, 6, 0]}
    weights = choices[fleet]
    entries = [(i, p) for i, row in enumerate(net["next"]) for p in range(len(row))
               if not any(r[p] == i for r in net["next"])]
    vehicles, walkers = [], []
    for t in range(WINDOW):
        for i, p in entries:
            base = net["rate"][p]
            if regime == "reverse" and t >= WINDOW // 2:
                base = net["rate"][::-1][p] * (1.45 if p else 0.65)
            if regime == "surge" and p == len(net["sat"]) - 1 and inside(t, CFG["surge_s"]):
                base *= 2.3
            if regime == "wave":
                base *= 1 + 0.8 * math.sin(t * math.pi / 45 + p * math.pi)
            if regime == "blocked":
                base *= 1.32
            if rng.random() >= base:
                continue
            k = mix.choices(range(6), weights)[0]
            turn = rng.choices(["through", "left", "right"], [70, 15, 15])[0]
            route = [(i, p)]
            while True:
                j, a = route[-1]
                b = 1 - a if name == "grid" and len(route) == 1 and turn != "through" else a
                dest = net["next"][j][b]
                if dest is None:
                    break
                route.append((dest, b))
            vehicles.append((t, k, False, route, turn))
        for j in range(len(net["xy"])):
            if rng.random() < CFG["pedestrian_rate"] + CFG["cycle_rate"]:
                walkers.append((t, j, rng.randrange(len(net["sat"])),
                                int(rng.random() < CFG["cycle_rate"] /
                                    (CFG["cycle_rate"] + CFG["pedestrian_rate"]))))
    path = [(0, 0)]
    while (j := net["next"][path[-1][0]][0]) is not None:
        path.append((j, 0))
    vehicles.append((rng.randrange(100, 180), 4, True, path, "through"))
    vehicles.sort(key=lambda item: item[0])
    return vehicles, walkers


@dataclass(slots=True)
class Vehicle:
    start: int
    kind: int
    emergency: bool
    path: list
    turn: str
    leg: int = 0
    arrived: int = 0
    delay: int = 0


class Lane:
    def __init__(self, capacity):
        self.queue, self.entry, self.crossings = deque(), deque(), []
        self.cap, self.occupied = capacity, 0
        self.passed = self.abs_wait = self.arrivals = self.sent = 0
        self.idle = self.people = self.light = self.siren = 0
        self.history = deque(maxlen=22)
        self.credit = 0.0

    def arrive(self, car, t):
        self.queue.append(car)
        self.arrivals += 1
        self.people += OCC[car.kind]
        self.siren += car.emergency
        self.idle += RATES[car.kind][0][0] / 1000
        self.light += car.kind == 0

    def snapshot(self, t):
        n = len(self.queue)
        self.history.append((n, self.arrivals, self.sent, self.cap - self.occupied,
                             t - self.queue[0].arrived if n else 0,
                             self.people / n if n else 1.6, self.siren,
                             max(0, self.idle / n) if n else 1.0,
                             len(self.crossings), self.light))


def noise(seed, j, t):
    # Shared deterministic time blocks ensure that differing decision clocks
    # cannot consume different numbers of draws from the same generator.
    return random.Random(seed * 100000 + 1000 * j + t // 7)


def sense(state, j, phase, t, net, sensor, seed):
    cfg = CFG["sensor"]
    rng = noise(seed, j, t)
    noisy = sensor != "ideal"
    outage = sensor == "outage" and inside(t, cfg["outage_s"])
    missing = outage or (noisy and rng.random() < cfg["dropout"])
    lag = cfg["lag_s"] if noisy else 0
    obs = {k: [] for k in ("q", "rate", "capacity", "storage", "wait", "people",
                           "emergency", "ped", "peer", "idle", "confidence")}
    obs.update(phase=phase, t=t, sat=net["sat"])
    for p, lane in enumerate(state[j]):
        idx = min(len(lane.history), lag + 1)
        n, arrived, _, room, age, occ, amb, idle, ped, light = lane.history[-idx]
        span = min(15, len(lane.history) - idx)
        rate = (arrived - lane.history[-idx - span][1]) / max(1, span)
        factor = 1
        if noisy:
            factor = max(0, 1 - cfg["bias"] - 0.18 * light / max(n, 1) + rng.uniform(-0.2, 0.2))
        target = net["next"][j][p]
        capacity = net["slots"][p] if target is not None else 200
        free = state[target][p].history[-idx][3] if target is not None else capacity
        peer = None
        if not missing and (not noisy or rng.random() > cfg["peer_loss"]):
            for k, row in enumerate(net["next"]):
                if row[p] == j:
                    upstream = state[k][p].history
                    peer = (upstream[-idx][2] - upstream[-idx - span][2]) / max(1, span)
        observed = dict(q=round(n * factor), rate=rate * factor, wait=age, people=occ,
                        emergency=amb, ped=ped, idle=idle, storage=free)
        for key, value in observed.items():
            obs[key].append(value if not missing else 0)
        obs["confidence"].append(0 if missing else (0.62 if noisy else 1))
        obs["capacity"].append(capacity)
        obs["peer"].append(peer)
    return obs


class Signal:
    """A single phase token and a four-tick interlock. No skipped service."""
    def __init__(self, method, n, offset, settings):
        self.policy = Controller(method, n, offset, settings)
        self.n, self.phase = n, 0
        self.begin = self.stop = offset
        self.active = -1
        self.calls = []
        self.max_red = 0
        self.last_end = [0] * n
        self.log = []

    def tick(self, t, observe, trace):
        if t < self.begin:
            return -1
        if t == self.begin:
            obs = observe(self.phase)
            start = perf_counter_ns()
            seconds = self.policy.green(obs)
            self.calls.append((perf_counter_ns() - start) / 1e6)
            if not isinstance(seconds, int) or not 8 <= seconds <= 36:
                raise ValueError("Infeasible green")
            self.active, self.stop = self.phase, t + seconds
            self.max_red = max(self.max_red, t - self.last_end[self.phase])
            if trace:
                self.log.append(dict(t=t, phase=self.phase, seconds=seconds,
                                     mode=self.policy.mode, costs=self.policy.last_costs))
        if t == self.stop:
            if self.policy.method == "actuated" and t - self.begin < 36:
                obs = observe(self.phase)
                start = perf_counter_ns()
                more = self.policy.extend(obs)
                self.calls.append((perf_counter_ns() - start) / 1e6)
                if more:
                    self.stop += 1
                    if trace:
                        self.log[-1]["seconds"] += 1
                    return self.active
            self.last_end[self.phase] = t
            self.phase = (self.phase + 1) % self.n
            self.begin, self.active = t + 4, -1
        return self.active
