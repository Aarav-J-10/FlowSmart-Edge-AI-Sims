"""Regression and conservation checks for the synthetic controller screen."""

import math
import random
import unittest

from flowsmart.policies import Controller, METHODS, _plans, _serve


def sample(n=2, **overrides):
    obs = dict(
        t=0, phase=0, q=[1] * n, rate=[0.1] * n, sat=[1] * n,
        storage=[100] * n, capacity=[100] * n, wait=[2] * n,
        people=[1] * n, emergency=[0] * n, ped=[0] * n, peer=[None] * n,
        confidence=[0.6] * n, idle=[0.5] * n,
    )
    return {**obs, **overrides}


class QueueTest(unittest.TestCase):
    def test_fluid_integral_and_conservation(self):
        # Integrate the upper envelope by trapezoids at every possible breakpoint.
        rng = random.Random(102)
        for _ in range(500):
            q = rng.choice([0, rng.random() * 10])
            rate = rng.choice([0, rng.random() * 2])
            sat = rng.random() * 3 + 0.1
            free = rng.choice([0, rng.random() * 20])
            duration = rng.choice([8, 23, 36])
            end, slots, area, blocked = _serve(q, rate, sat, free, duration)

            def queue(t):
                return max(0, q + rate * t - min(sat * t, free))

            points = sorted({
                0, duration, min(free / sat, duration),
                min(q / (sat - rate), duration) if sat > rate else duration,
                max(0, min((free - q) / rate, duration)) if rate else duration,
            })
            integral = sum(
                (b - a) * (queue(a) + queue(b)) / 2
                for a, b in zip(points, points[1:])
            )
            self.assertAlmostEqual(area, integral)
            self.assertAlmostEqual(end, queue(duration))
            self.assertAlmostEqual(q + rate * duration - end, free - slots)
            self.assertGreaterEqual(min(end, slots, area, blocked), 0)

    def test_prediction_windows_have_common_horizon(self):
        for greens in [(8, 8), (26, 18), (36,) * 4, (26, 23, 36, 26)]:
            n = len(greens)
            for phase in range(n):
                for first, _, windows in _plans(greens, phase):
                    self.assertEqual(windows[phase][0][0], (0, first))
                    for periods, tail in windows:
                        self.assertTrue(periods)
                        self.assertEqual(sum(r + g for r, g in periods) + tail, 40 * n)


class PolicyTest(unittest.TestCase):
    def test_bounded_and_deterministic(self):
        for method in sorted(METHODS):
            for n in [2, 4]:
                a, b = Controller(method, n), Controller(method, n)
                for k in range(2 * n):
                    obs = sample(n, t=k * 24, phase=k % n, q=[k * 3] * n)
                    green = a.green(obs)
                    self.assertEqual(green, b.green(obs), method)
                    self.assertEqual(a.last_costs, b.last_costs)
                    self.assertIsInstance(green, int)
                    self.assertTrue(8 <= green <= 36)

    def test_plan_and_validation(self):
        c = Controller("fixed", 2, settings={"cycle": 48, "split": 0.6})
        self.assertEqual(c.greens, (24, 16))
        c = Controller("recorded", 4, settings={"greens": [4, 20, 32, 45]})
        self.assertEqual(c.greens, (8, 20, 32, 36))
        with self.assertRaises(ValueError):
            c.green(sample(4, phase=4))
        with self.assertRaises(ValueError):
            Controller("v8", 2, settings={"risk": -1})
        with self.assertRaises(ValueError):
            Controller("unknown", 2)

    def test_gap_out_and_blockage(self):
        c = Controller("actuated", 2, settings={"gap": 3})
        self.assertEqual(c.green(sample()), 8)
        self.assertTrue(c.extend(sample(t=8)))
        self.assertTrue(c.extend(sample(t=10, q=[0, 3])))
        self.assertFalse(c.extend(sample(t=11, q=[0, 3])))
        self.assertFalse(c.extend(sample(t=11, storage=[0, 10])))
        self.assertFalse(c.extend(sample(t=36)))

    def test_pressure_respects_downstream_queue(self):
        c = Controller("pressure", 2)
        free = c.green(sample(q=[8, 3]))
        busy = c.green(sample(q=[8, 3], storage=[92, 100]))
        self.assertLess(busy, free)
        self.assertEqual(c.green(sample(q=[8, 3], storage=[0, 100])), 8)

    def test_bad_detector_fallback(self):
        for method in sorted(METHODS - {"fixed", "recorded"}):
            c = Controller(method, 2, settings={"greens": [21, 19]})
            for fault in ({"q": [math.nan, 0]}, {"sat": [0, 1]}, {"rate": [1]},
                          {"confidence": [0, 0]}, {"storage": [101, 100]}):
                self.assertEqual(c.green(sample(**fault)), 21, method)
            self.assertEqual(c.fallbacks, 5)

    def test_selector_dwell_and_loss(self):
        c = Controller("selector", 2)
        c.green(sample())
        self.assertEqual(c.mode, "fixed")
        c.green(sample(t=24))
        self.assertEqual(c.mode, "v8")
        for t in [36, 48]:
            c.green(sample(t=t, rate=[0.5, 0.5]))
            self.assertEqual(c.mode, "v8")
        c.green(sample(t=72, rate=[0.5, 0.5]))
        self.assertEqual(c.mode, "pressure")
        c.green(sample(t=84, confidence=[0, 0]))
        self.assertEqual((c.mode, c.switches), ("fixed", 3))

    def test_peer_loss_is_local_and_no_peer_leakage(self):
        local, shared = Controller("local", 2), Controller("v8", 2)
        for step in range(4):
            a = local.green(sample(t=step * 24, peer=[1, 0.2]))
            b = shared.green(sample(t=step * 24, peer=[math.nan, None]))
            self.assertEqual(a, b)
            self.assertEqual(local.last_costs, shared.last_costs)
        self.assertGreater(
            Controller("v8", 2).green(sample(peer=[1, None])),
            Controller("v8", 2).green(sample(peer=[None, 1])),
        )

    def test_risk_and_emissions_change_actual_decisions(self):
        obs = sample(rate=[0.5, 0.1])
        neutral = Controller("v8", 2, settings={"risk": 0})
        robust = Controller("v8", 2, settings={"risk": 1})
        self.assertEqual((neutral.green(obs), robust.green(obs)), (28, 36))
        # These are the synthetic reasoning example in docs/control.md.
        self.assertAlmostEqual(neutral.last_costs["mean"], 3.0982, places=4)
        self.assertAlmostEqual(neutral.last_costs["tail"], 3.6626, places=4)
        self.assertAlmostEqual(robust.last_costs["mean"], 3.1095, places=4)
        self.assertAlmostEqual(robust.last_costs["tail"], 3.4642, places=4)
        costs = robust.last_costs
        nominal, low, high = costs["scenarios"]
        self.assertEqual(costs["tail"], max(nominal, low, high))
        self.assertAlmostEqual(costs["score"], (2 * nominal + low + high) / 4 + costs["tail"])
        self.assertGreater(
            Controller("eco", 2).green(sample(idle=[2.5, 0.1])),
            Controller("eco", 2).green(sample(idle=[0.1, 2.5])),
        )
        self.assertLess(
            Controller("v8", 2).green({**obs, "emergency": [0, 1]}),
            Controller("v8", 2).green({**obs, "emergency": [1, 0]}),
        )
