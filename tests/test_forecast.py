"""Check forecast timing, split independence and published coverage numerators."""

import csv
import unittest
from collections import defaultdict

from scripts.forecast import METHODS, OUT, external_counts, forecast, manifest, quantile


class ForecastTest(unittest.TestCase):
    def test_disjoint_complete_tapes(self):
        rows = manifest()
        self.assertEqual(len(rows), len({seed for *_, seed in rows}))
        self.assertEqual({stage for stage, *_ in rows}, {"train", "calibration", "test"})
        self.assertTrue(all(310000 <= seed < 330000 for *_, seed in rows))

    def test_only_external_entries_count(self):
        rows = [
            (t, 0, False, [(0, 0), (1, 0)], "through")
            for t in (0, 29, 30, 299)
        ]
        counts = external_counts("corridor", rows)
        self.assertNotIn((1, 0), counts)
        self.assertEqual(counts[0, 0][:2], [2, 1])
        self.assertEqual(counts[0, 0][-1], 1)
        self.assertEqual(sum(map(sum, counts.values())), 4)

    def test_unseen_future_cannot_change_prediction(self):
        a = list(forecast([4, 8, 12, 1], [1, 2, 3, 4]))
        b = list(forecast([4, 8, 36, 9], [1, 2, 3, 4]))
        self.assertEqual(a[1][1], b[1][1])
        self.assertEqual(a[1], (60, (8, 3, 6), 12))

    def test_finite_sample_rank(self):
        self.assertEqual(quantile(list(range(100, 0, -1))), 91)
        with self.assertRaises(ValueError):
            quantile(list(range(8)))

    def test_released_calibration_and_coverage(self):
        def read_csv(filename):
            with (OUT / filename).open(encoding="utf-8") as source:
                return list(csv.DictReader(source))

        errors = defaultdict(list)
        for row in read_csv("calibration.csv"):
            key = (row["network"], row["method"])
            errors[key].append((float(row["selected_error"]), float(row["maximum_error"])))
        bands = {}
        for row in read_csv("bands.csv"):
            key = (row["network"], row["method"])
            bands[key] = float(row["point_radius"]), float(row["whole_tape_radius"])
            self.assertEqual(bands[key], tuple(map(quantile, zip(*errors[key]))))

        hits = defaultdict(int)
        missed = defaultdict(set)
        tests = read_csv("forecasts.csv")
        for row in tests:
            for method in METHODS:
                point, joint = bands[row["network"], method]
                error = abs(float(row[method]) - int(row["actual"]))
                hits[method] += error <= point + 1e-12
                if error > joint + 1e-12:
                    missed[method].add(row["seed"])
        for row in read_csv("summary.csv"):
            if row["group"] == "overall":
                method = row["method"]
                self.assertEqual(int(row["targets"]), len(tests))
                self.assertEqual(int(row["point_hits"]), hits[method])
                self.assertEqual(int(row["joint_hits"]), int(row["tapes"]) - len(missed[method]))
