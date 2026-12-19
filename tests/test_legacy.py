"""Independent checks for the archived results and the microscopic pilot."""

import csv
import hashlib
import json
import math
import statistics as st
import unittest
import xml.etree.ElementTree as ET

from flowsmart import legacy
from scripts import vijay_stats


def rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class ArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups, cls.audit = legacy.index_runs()

    def test_run_integrity_flags_survive(self):
        self.assertEqual(len(self.audit), 1080)
        self.assertEqual(sum(r["teleports"] for r in self.audit), 36)
        self.assertEqual(sum(bool(r["teleports"]) for r in self.audit), 13)
        self.assertFalse(any(r["hit_time_limit"] for r in self.audit))
        self.assertFalse(any(r["arrivals_match"] is False for r in self.audit))

    def test_seed_mismatch_rejected(self):
        first = next(legacy.design())
        groups = dict(self.groups)
        groups[first.candidate] = dict(groups[first.candidate])
        groups[first.candidate].pop(1)
        with self.assertRaisesRegex(ValueError, "seed"):
            list(legacy.pair_rows(groups, first, "co2_kg"))

    def test_every_effect_recomputes_from_matched_runs(self):
        saved = {(r["comparison"], r["metric"]): r for r in rows(legacy.OUTPUT / "effects.csv")}
        for spec in (*legacy.design(), *legacy.supplementary()):
            for metric in spec.metrics:
                pairs = list(legacy.pair_rows(self.groups, spec, metric))
                row = saved.pop((spec.key, metric))
                self.assertEqual(len(pairs), int(row["n"]))
                self.assertTrue(all(p["trips_match"] for p in pairs))
                self.assertAlmostEqual(st.mean(p["pct"] for p in pairs), float(row["mean_pct"]))
                self.assertAlmostEqual(max(p["pct"] for p in pairs), float(row["worst_pct"]))
        self.assertEqual(saved, {})

    def test_capacity_averages_do_not_hide_approach_error(self):
        errors = [abs(r["error_pct"]) for r in legacy.calibration() if r["split"] == "validation"]
        self.assertAlmostEqual(st.mean(errors), 12.60101634, places=6)
        self.assertGreater(max(errors), 25)

    def test_lane_replay_and_interrupted_prefix(self):
        data = legacy.read_json(legacy.OUTPUT / "capacity-replay.json")
        self.assertEqual(data[:-1], legacy.read_json(legacy.OUTPUT / "interrupted-capacity.json"))
        self.assertEqual(len(data), 5)
        for candidate in data:
            self.assertTrue(candidate["clean"] and candidate["match"])
            self.assertEqual(len(candidate["runs"]), 2)
            for arm in "UDGC":
                value = st.mean(r["pcu_h"][arm] for r in candidate["runs"])
                self.assertAlmostEqual(value, candidate["target"][arm])

    def test_optional_scipy_audit_covers_every_published_pair(self):
        signed_rank = rows(legacy.OUTPUT / "signed-rank.csv")
        expected = {(spec.key, metric) for spec in legacy.design() for metric in spec.metrics}
        self.assertEqual({(r["comparison"], r["metric"]) for r in signed_rank}, expected)
        self.assertTrue(all(r["p_match"] == r["interval_match"] == "True" for r in signed_rank))

    def test_quick_replay_matches_recorded_aggregates(self):
        data = legacy.read_json(legacy.OUTPUT / "comparison.json")
        self.assertEqual(len(data), 6)
        for row in data:
            self.assertEqual(row["source_sha256"], fingerprint(legacy.ARCHIVE / row["source"]))
            self.assertTrue(all(item["match"] for item in row["metrics"].values()))
        for left, right in zip(data[::2], data[1::2]):
            self.assertEqual(left["completed_id_type_sha256"], right["completed_id_type_sha256"])


class MicroscopicTests(unittest.TestCase):
    def check_suite(self, name, seeds):
        folder = legacy.ROOT / "evidence" / name
        config = legacy.read_json(folder / "config.json")
        self.assertEqual(config["seeds"], list(seeds))
        for filename, expected in config["hashes"].items():
            self.assertEqual(fingerprint(legacy.ROOT / filename), expected, filename)
        results = rows(folder / "results.csv")
        self.assertEqual(len(results), len(seeds) * 4)
        for seed in seeds:
            tape = folder / f"{seed}.rou.xml"
            demand = {v.get("id"): v.get("type") for v in ET.parse(tape).findall("vehicle")}
            subset = [r for r in results if int(r["seed"]) == seed]
            self.assertEqual([r["method"] for r in subset], ["fixed", "pressure", "mpc", "v8"])
            for row in subset:
                self.assertEqual(row["tape_sha256"], fingerprint(tape))
                if row["status"] != "ok":
                    self.assertIn(row["status"], ("invalid", "error"))
                    continue
                self.assertEqual(row["identity_match"], "True")
                for k in ("teleports", "colliding_vehicles", "remaining", "pending", "on_network"):
                    self.assertEqual(int(row[k]), 0)
                for k in ("scheduled", "entered", "completed"):
                    self.assertEqual(int(row[k]), len(demand))
                path = folder / f"{seed}-{row['method']}-trips.csv"
                self.assertEqual(fingerprint(path), row["trips_sha256"])
                trips = rows(path)
                self.assertEqual({r["id"]: r["vehicle"] for r in trips}, demand)
                self.assertEqual(len(trips), len(demand))
                for source, target, scale in (("CO2_mg", "co2_kg", 1e6), ("NOx_mg", "nox_g", 1e3),
                                               ("PMx_mg", "pmx_g", 1e3), ("fuel_mg", "fuel_kg", 1e6),
                                               ("person_delay_s", "person_delay_s", 1)):
                    value = math.fsum(float(r[source]) for r in trips) / scale
                    self.assertAlmostEqual(value, float(row[target]))
        data = vijay_stats.load(folder)
        pairs = list(vijay_stats.paired(data))
        self.assertEqual((folder / "summary.md").read_text(encoding="utf-8"), vijay_stats.render(data, pairs))

        decisions = legacy.read_json(folder / "decisions.json")
        for record in results:
            calls = [d for d in decisions if d["seed"] == int(record["seed"]) and d["method"] == record["method"]]
            self.assertEqual(len(calls), int(record["decisions"]))
            expected = 0
            for index, call in enumerate(calls):
                self.assertEqual(call["approach"], "UDGC"[index % 4])
                self.assertEqual(call["observation"]["t"], expected)
                self.assertTrue(8 <= call["green_s"] <= 36)
                expected += call["green_s"] + 4

    def test_pilot(self):
        self.check_suite("vijay", (807101, 807102))

    def test_matched_followup(self):
        self.check_suite("vijay30", range(807201, 807231))
        interrupted = rows(legacy.OUTPUT / "interrupted-vijay30.csv")
        rerun = rows(legacy.ROOT / "evidence" / "vijay30" / "results.csv")
        self.assertEqual(interrupted[-1]["status"], "error")
        for old, new in zip(interrupted[:-1], rerun):
            self.assertEqual(old["tape_sha256"], new["tape_sha256"])
            self.assertEqual(old["trips_sha256"], new["trips_sha256"])
