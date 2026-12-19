"""Check the post hoc comparator using only released files."""

import hashlib
import json
import math
import shutil
import tempfile
import unittest
from pathlib import Path

from scripts import actuated_stats as stats


class ActuatedCheck(unittest.TestCase):
    def test_shared_demand_clock_and_summary(self):
        folder = stats.ROOT / "evidence" / "vijay-actuated"
        config = json.loads((folder / "config.json").read_bytes())
        for name, expected in config["hashes"].items():
            self.assertEqual(hashlib.sha256((stats.ROOT / name).read_bytes()).hexdigest(), expected)
        log = json.loads((folder / "decisions.json").read_bytes())
        for row in stats.read(folder, "actuated"):
            seed = int(row["seed"])
            for k in ("remaining", "teleports", "colliding_vehicles", "pending", "on_network"):
                self.assertEqual(int(row[k]), 0)
            route = folder / f"{seed}.rou.xml"
            trips = folder / f"{seed}-actuated-trips.csv"
            self.assertEqual(hashlib.sha256(route.read_bytes()).hexdigest(), row["tape_sha256"])
            self.assertEqual(hashlib.sha256(trips.read_bytes()).hexdigest(), row["trips_sha256"])
            with trips.open(encoding="utf-8", newline="") as stream:
                import csv
                mass = math.fsum(float(r["CO2_mg"]) for r in csv.DictReader(stream))
            self.assertAlmostEqual(mass / 1e6, float(row["co2_kg"]))
            clock = 0
            for i, call in enumerate(d for d in log if d["seed"] == seed):
                self.assertEqual(call["approach"], "UDGC"[i % 4])
                self.assertEqual(call["observation"]["t"], clock)
                self.assertTrue(8 <= call["green_s"] <= 36)
                for offset, poll in enumerate(call.get("polls", []), 8):
                    self.assertEqual(poll["t"], clock + offset)
                    self.assertEqual(poll["extend"], offset < call["green_s"])
                clock += call["green_s"] + 4
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copyfile(folder / "results.csv", Path(tmp) / "results.csv")
            lines = stats.analyse(Path(tmp))
            for line in lines:
                self.assertIn(line, (folder / "summary.md").read_text(encoding="utf-8"))
            self.assertEqual((Path(tmp) / "paired.csv").read_bytes(), (folder / "paired.csv").read_bytes())
