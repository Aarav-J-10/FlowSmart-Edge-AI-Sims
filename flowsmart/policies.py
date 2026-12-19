"""Offline signal policies. The simulator owns phases, clocks and interlocks."""

from __future__ import annotations

import math
from functools import lru_cache

MIN_GREEN, MAX_GREEN, CLEAR = 8, 36, 4
RISK = frozenset({"v8", "local", "noeco"})
PEERS = frozenset({"v8", "coordinated", "noeco"})
ECO = frozenset({"v8", "local", "eco", "coordinated"})
METHODS = RISK | PEERS | ECO | {
    "recorded", "fixed", "actuated", "pressure", "split", "persistence", "mpc", "selector"
}


def _clip(seconds):
    return max(MIN_GREEN, min(MAX_GREEN, round(seconds)))


def _allocate(total, shares):
    """Fill bounded integer splits while preserving the feasible green budget."""
    n = len(shares)
    total = max(n * MIN_GREEN, min(n * MAX_GREEN, round(total)))
    greens = [MIN_GREEN] * n
    for _ in range(total - sum(greens)):
        index = max(
            (i for i in range(n) if greens[i] < MAX_GREEN),
            key=lambda i: (shares[i] / (greens[i] + 0.5), -greens[i]),
        )
        greens[index] += 1
    return tuple(greens)


def _fixed(n, settings):
    if "greens" in settings:
        greens = tuple(_clip(g) for g in settings["greens"])
        if len(greens) != n:
            raise ValueError("A duration is required for every phase")
        return greens
    shares = settings.get("split", 1 / n)
    if isinstance(shares, (int, float)):
        shares = [shares] + [(1 - shares) / (n - 1)] * (n - 1)
    if len(shares) != n or any(w < 0 or not math.isfinite(w) for w in shares) or not sum(shares):
        raise ValueError("Invalid green shares")
    return _allocate(settings.get("cycle", 24 * n) - n * CLEAR, shares)


def _serve(q, rate, sat, free, seconds):
    """Constant-rate fluid green. Return queue, slots, vehicle-seconds, denied flow."""
    # q(t) = max(0, q + rate*t - min(sat*t, free)). Integrate both line segments.
    end = q + rate * seconds
    possible = sat * seconds
    potential = possible if possible < end else end
    if potential <= free:
        if possible <= end:
            area = 0.5 * (q + end - possible) * seconds
        else:
            area = 0.5 * q * q / (sat - rate)
        return end - potential, free - potential, area, 0.0
    cut = free / sat
    at_cut = q + (rate - sat) * cut
    remaining = end - free
    if at_cut >= 0 or rate == 0:
        area = 0.5 * ((q + at_cut) * cut + (at_cut + remaining) * (seconds - cut))
    else:
        area = 0.5 * (q * q / (sat - rate) + remaining * remaining / rate)
    return remaining, 0.0, area, potential - free


@lru_cache(maxsize=256)
def _plans(template, phase):
    """Each trial changes two future greens, then repeats a legal cyclic plan."""
    n = len(template)
    horizon = n * (MAX_GREEN + CLEAR)
    order = [(phase + k) % n for k in range(n)]
    plans = []
    for first in sorted({8, 14, 20, 28, 36, template[phase]}):
        for second in sorted({8, template[order[1]], 36}):
            green = list(template)
            green[phase], green[order[1]] = first, second
            cycle = sum(green) + n * CLEAR
            windows = [None] * n
            start = 0
            for i in order:
                times = []
                last = 0
                for t in range(start, horizon, cycle):
                    duration = min(green[i], horizon - t)
                    times.append((t - last, duration))
                    last = t + duration
                windows[i] = (times, horizon - last)
                start += green[i] + CLEAR
            plans.append((first, second, windows))
    return plans


def _rollout(windows, state, horizon, spill_weight):
    cost = 0.0
    for (times, tail), (q, rate, sat, free, capacity, weight, priority) in zip(windows, state):
        area = denied = 0.0
        for red, green in times:
            area += red * (q + 0.5 * rate * red)
            q += rate * red
            # During red assume the next link can release at its average split.
            if free < capacity:
                free = min(capacity, free + red * sat / len(state))
            q, free, integral, unmet = _serve(q, rate, sat, free, green)
            area += integral
            denied += unmet
        area += tail * (q + 0.5 * rate * tail)
        cost += weight * area + priority * times[0][0] + spill_weight * denied * horizon
    return cost / (len(state) * horizon)


class Controller:
    """One instance per node. Call green once at the start of each phase."""

    def __init__(self, method: str, n: int, offset: int = 0, settings: dict | None = None):
        if method not in METHODS or n not in (2, 4):
            raise ValueError(f"Unsupported policy or phase count: {method}, {n}")
        self.method, self.n, self.offset = method, n, offset
        self.settings = dict(settings or {})
        self.greens = _fixed(n, self.settings)
        self.gain = float(self.settings.get("gain", 1))
        self.gap = int(self.settings.get("gap", 3))
        self.risk = float(self.settings.get("risk", 0.5))
        self.emissions = float(self.settings.get("emissions", 1))
        if self.gap < 1 or any(x < 0 or not math.isfinite(x) for x in (self.gain, self.risk, self.emissions)):
            raise ValueError("Invalid policy weight or detector gap")
        self.mode = "fixed" if method == "selector" else method
        self.fallbacks = self.switches = 0
        self.last_costs = {}
        self._start = self._seen = 0
        self._rate = None
        self._split = self.greens
        self._need = list(self.greens)
        self._last_cycle = None
        self._pending = None
        self._last_change = -60

    def _usable(self, obs):
        try:
            for key in ("q", "rate", "sat", "storage", "confidence", "wait", "people",
                        "ped", "emergency", "idle", "capacity"):
                if key in ("idle", "capacity") and key not in obs:
                    continue
                row = obs[key]
                if len(row) != self.n or any(v < 0 or not math.isfinite(v) for v in row):
                    return False
            return (min(obs["sat"]) > 0 and 0 < max(obs["confidence"]) <= 1
                    and all(f <= c for f, c in zip(obs["storage"], obs.get("capacity", obs["storage"]))))
        except (KeyError, TypeError, ValueError):
            return False

    def green(self, obs: dict) -> int:
        """Request green seconds. A failed detector returns the static template."""
        i, t = obs["phase"], obs["t"]
        if not 0 <= i < self.n:
            raise ValueError("Phase outside template")
        self._start = self._seen = t
        self.last_costs = {}
        if self.method in ("fixed", "recorded"):
            return self.greens[i]
        if not self._usable(obs):
            self.fallbacks += 1
            self._rate = None
            self._last_cycle = None
            if self.method == "selector":
                self._switch("fixed", t)
            return self.greens[i]
        if self.method == "selector":
            self._select(obs)
        if self.mode == "fixed":
            return self.greens[i]
        if self.mode == "actuated":
            return MIN_GREEN
        if self.mode == "split":
            return self._resplit(obs)
        if self.mode == "pressure":
            return self._pressure(obs)
        return self._predict(obs)

    def extend(self, obs: dict) -> bool:
        """Actuated gap-out. Poll at one-second intervals after minimum green."""
        if self.method != "actuated":
            return False
        i, t = obs["phase"], obs["t"]
        elapsed = t - self._start
        if elapsed < MIN_GREEN:
            return True
        if elapsed >= MAX_GREEN:
            return False
        if not self._usable(obs):
            self.fallbacks += 1
            return elapsed < self.greens[i]
        if obs["storage"][i] < 1:
            return False
        if obs["q"][i] >= 0.5 or obs["emergency"][i]:
            self._seen = t
        return t - self._seen < self.gap

    def _pressure(self, obs):
        i = obs["phase"]
        capacity = obs.get("capacity", obs["storage"])
        positive = []
        for j in range(self.n):
            downstream = capacity[j] - obs["storage"][j]
            diff = max(0, obs["q"][j] - downstream)
            positive.append(obs["sat"][j] * diff if obs["storage"][j] >= 1 else 0)
        if obs["storage"][i] < 1:
            return MIN_GREEN
        # A small nominal term stabilises the split when all queues are short.
        share = (1 + self.gain * positive[i]) / (self.n + self.gain * sum(positive))
        return _clip(MIN_GREEN + (sum(self.greens) - self.n * MIN_GREEN) * share)

    def _resplit(self, obs):
        i = obs["phase"]
        if self._last_cycle is None or i == 0:
            t, queue = obs["t"], obs["q"]
            duration = sum(self.greens) + self.n * CLEAR
            previous = [0] * self.n
            if self._last_cycle is not None:
                last_t, previous = self._last_cycle
                duration = t - last_t
            for j in range(self.n):
                departed = max(0.0, previous[j] + duration * obs["rate"][j] - queue[j])
                seconds = (departed + queue[j]) / obs["sat"][j]
                self._need[j] = 0.7 * self._need[j] + 0.3 * seconds
            self._split = _allocate(self.gain * 1.15 * sum(self._need), self._need)
            self._last_cycle = t, tuple(queue)
        return self._split[i]

    def _switch(self, mode, t):
        if mode != self.mode:
            self._last_change = t
            self.switches += 1
            self.mode = mode
            self._rate = None
        self._pending = None

    def _select(self, obs):
        t = obs["t"]
        confidence = sum(obs["confidence"]) / self.n
        load = sum(r / s for r, s in zip(obs["rate"], obs["sat"]))
        if confidence < 0.45:
            desired = "fixed"
        elif load > 0.85 or min(obs["storage"]) < 3:
            desired = "pressure"
        else:
            desired = "v8"
        if desired == self._pending and t - self._last_change >= 48:
            self._switch(desired, t)
        else:
            self._pending = desired

    def _predict(self, obs):
        i, n = obs["phase"], self.n
        rate = list(obs["rate"])
        if self._rate is not None and self.mode != "persistence":
            for j, previous in enumerate(self._rate):
                alpha = 0.2 + 0.6 * obs["confidence"][j]
                rate[j] = alpha * rate[j] + (1 - alpha) * previous
        self._rate = tuple(rate)
        if self.mode in PEERS and isinstance(obs.get("peer"), (list, tuple)):
            for j, peer in enumerate(obs["peer"][:n]):
                if isinstance(peer, (float, int)) and math.isfinite(peer) and peer >= 0:
                    rate[j] = 0.5 * (rate[j] + peer)

        idle = obs.get("idle", [1] * n)
        capacity = obs.get("capacity", obs["storage"])
        horizon = n * (MAX_GREEN + CLEAR)
        eco = self.emissions if self.mode in ECO else 0.0
        scenarios = []
        for shock in ((0, -1, 1) if self.mode in RISK else (0,)):
            state = []
            for j in range(n):
                sign = shock if i == j else -shock
                error = 1 - obs["confidence"][j]
                q = max(0.0, obs["q"][j] + sign * error * (1 + 0.4 * obs["q"][j]))
                arrival = rate[j] * (1 + sign * (0.2 + 0.35 * error))
                weight = obs["people"][j] + eco * idle[j]
                priority = obs["ped"][j] + 12 * obs["emergency"][j]
                state.append((q, arrival, obs["sat"][j], obs["storage"][j],
                              capacity[j], weight, priority))
            scenarios.append(state)

        best = (math.inf, math.inf, math.inf, math.inf)
        for first, second, windows in _plans(self.greens, i):
            costs = [_rollout(windows, s, horizon, self.gain) for s in scenarios]
            if len(costs) == 1:
                expected = worst = score = costs[0]
            else:
                expected = (2 * costs[0] + costs[1] + costs[2]) / 4
                worst = max(costs)
                score = expected + self.risk * worst
            order = (score, abs(first - self.greens[i]), first, second)
            if order < best:
                best = order
                self.last_costs = {"mean": expected, "tail": worst, "score": score,
                                   "first": first, "second": second, "scenarios": costs}
        return best[2]
