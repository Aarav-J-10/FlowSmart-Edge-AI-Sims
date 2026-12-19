import unittest
import copy
from flowsmart import model, simulate, study, analysis


class TrafficTests(unittest.TestCase):
    def test_matched_tape_and_accounting(self):
        tape = model.demand("grid", "blocked", 81234)
        old = copy.deepcopy(tape)
        for method in ["pressure", "v8", "actuated"]:
            result = simulate.run("grid", "blocked", "outage", 81234, method, {}, tape, True)
            self.assertEqual(tape, old)
            self.assertEqual(result["status"], "ok")
            self.assertEqual(result["trips"], len(tape[0]))
            self.assertEqual(result["residual"], 0)
            self.assertGreater(result["fallbacks"], 0)
            self.assertGreaterEqual(result["stopped_s"], result["entry_s"])
            self.assertEqual(result["frames"][-1]["trips"], len(tape[0]))
            self.assertAlmostEqual(result["frames"][-1]["co2"], result["co2_kg"], places=4)
            for node in result["decisions"]:
                for this, nxt in zip(node, node[1:]):
                    self.assertIn(this["seconds"], range(8, 37))
                    self.assertEqual(nxt["t"] - this["t"], this["seconds"] + 4)
                    self.assertEqual(nxt["phase"], 1 - this["phase"])

    def test_milligrams_and_external_wait(self):
        tape = ([(0, 4, True, [(0, 1)], "through")], [])
        result = simulate.run("junction", "steady", "ideal", 123, "fixed", {"greens": [8, 8]}, tape)
        idle, travel = model.RATES[4]
        self.assertEqual(result["stopped_s"], 12)
        self.assertEqual(result["ambulance_s"], 24)
        for i, (key, divisor) in enumerate([("co2_kg", 1e6), ("nox_g", 1e3), ("pmx_g", 1e3), ("fuel_kg", 1e6)]):
            self.assertAlmostEqual(result[key], (idle[i] + travel[i]) * 12 / divisor)
        self.assertAlmostEqual(result["person_s"], 12 * model.OCC[4])

    def test_drain_cap_is_failure(self):
        tape = ([(0, 4, i == 0, [(0, 0)], "through") for i in range(1350)], [])
        r = simulate.run("junction", "steady", "ideal", 81, "fixed", {}, tape)
        self.assertEqual(r["status"], "invalid")
        self.assertGreater(r["residual"], 0)
        self.assertGreater(r["entry_s"], 0)

    def test_repeatability(self):
        b = dict(network="four_way", regime="wave", sensor="noisy", seed=87561)
        choice = dict(fixed=0, actuated=2, pressure=1, split=1, mpc=1, v8=0.5)
        args = (b, {"source": "test", "choice": choice}, ["mpc", "v8"])
        first, second = study.one(*args), study.one(*args)
        for x, y in zip(first, second):
            self.assertEqual(x["status"], "ok")
            for k in x.keys() - analysis.TIMING:
                self.assertEqual(x[k], y[k])

    def test_study_integrity(self):
        _, groups = analysis.load("standard")
        self.assertEqual(len(groups), 300)
        self.assertEqual(len({g["fixed"]["seed"] for g in groups}), 300)
        self.assertFalse(any(g["v8"]["seed"] == 800001 for g in groups))
        for g in groups:
            self.assertEqual(len({r["demand"] for r in g.values()}), 1)

    def test_stratification_and_zero_reference(self):
        group = lambda a, b: {k: dict(id=k, co2_kg=v, status="ok", network="grid",
                                      regime="steady", sensor="ideal") for k,v in [("a",a),("b",b)]}
        r = analysis.contrast([group(90, 100), group(110, 100), group(2, 0)], "a", "b")
        self.assertEqual((r["wins"], r["n"], r["absolute_n"]), (1, 2, 3))
        self.assertEqual(r["mean_pct"], 0)
        self.assertEqual(r["worst_pct"], 10)
