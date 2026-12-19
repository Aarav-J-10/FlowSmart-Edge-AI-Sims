"""Keep the release headline numbers tied to their denominators and raw data."""
import csv
import json
from statistics import fmean
import unittest

from flowsmart.analysis import contrast, load
from flowsmart.model import ROOT
from scripts.scenarios import annual


class ReleaseTest(unittest.TestCase):
    def test_readme_queue_claims(self):
        folder, groups = load("standard")
        readme = (ROOT / "README.md").read_text(encoding="utf8")
        outcome = json.loads((folder / "outcome.json").read_bytes())
        self.assertEqual(outcome["count"], 3900)
        self.assertEqual(outcome["invalid"], [])
        self.assertFalse(outcome["passed"])
        self.assertEqual(sum(g["v8"]["vehicles"] for g in groups), 100548)
        for ref in ["fixed", "pressure", "actuated"]:
            effect = contrast(groups, "v8", ref)
            change = f"{effect['mean_pct']:+.2f}%".replace("-", "−")
            self.assertIn(change, readme)
            self.assertIn(f"{effect['wins']} / {effect['n']}", readme)

    def test_microscopic_claims(self):
        readme = (ROOT / "README.md").read_text(encoding="utf8")
        for directory, ref in [("vijay30", "mpc"), ("vijay-actuated", "actuated")]:
            file = ROOT / "evidence" / directory / "paired.csv"
            with file.open(encoding="utf8") as stream:
                pairs = [r for r in csv.DictReader(stream)
                         if r["metric"] == "co2_kg" and r.get("reference", "actuated") == ref]
            self.assertEqual(len(pairs), 30)
            mean = fmean(100 * (float(r["v8"]) / float(r.get("comparator", r.get("actuated"))) - 1)
                         for r in pairs)
            self.assertLess(mean, 0)
            self.assertIn(f"{abs(mean):.2f}%", readme)

    def test_zero_adoption(self):
        self.assertEqual(annual(110, 4, 300, 0, 1, 1, 0), 0)
        self.assertEqual(annual(110, 4, 300, 1, 1, 1, 0), 132)
        with self.assertRaises(ValueError):
            annual(110, 4, 300, 1, 1, 1, -0.1)
