"""Replay every MPC and V8 decision. Compare one-step queue forecasts to SUMO."""
import json
from collections import defaultdict
from pathlib import Path
from statistics import fmean
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from flowsmart.policies import Controller, _serve
from flowsmart.study import table
from flowsmart.model import percentile


def main():
    folder = ROOT / "evidence/vijay30"
    decisions = json.loads((folder / "decisions.json").read_bytes())
    cfg = json.loads((folder / "config.json").read_bytes())
    groups = defaultdict(list)
    for d in decisions:
        if d["method"] in {"mpc", "v8"}:
            groups[d["seed"], d["method"]].append(d)
    rows, summary = [], []
    assert len(groups) == 60
    for (seed, method), trace in groups.items():
        controller = Controller(method, 4, settings={"greens": cfg["template"]})
        for k, event in enumerate(trace):
            obs = event["observation"]
            green = controller.green(obs)
            assert green == event["green_s"]
            if k == len(trace) - 1:
                break
            nxt = trace[k + 1]["observation"]
            assert nxt["t"] - obs["t"] == green + 4
            for p, q in enumerate(obs["q"]):
                rate = controller._rate[p]
                used = green if p == obs["phase"] else 0
                end = _serve(q, rate, obs["sat"][p], obs["storage"][p], used)[0]
                estimate = end + (green + 4 - used) * rate
                seen = nxt["q"][p]
                rows.append(dict(seed=seed, method=method, start=obs["t"], horizon_s=green+4,
                                 arm="UDGC"[p], served=bool(used), prediction=estimate, observed=seen,
                                 error=estimate-seen, persistence_error=q-seen))
    table(folder / "queue-errors.csv", rows)
    for m in ("mpc", "v8"):
        for a in ("all", "U", "D", "G", "C"):
            part = [r for r in rows if r["method"] == m and (a == "all" or r["arm"] == a)]
            errors = [abs(r["error"]) for r in part]
            summary.append(dict(method=m, approach=a, observations=len(part),
                    bias_veh=fmean(r["error"] for r in part), mae_veh=fmean(errors),
                    p95_abs_veh=percentile(errors),
                    unchanged_mae_veh=fmean(abs(r["persistence_error"]) for r in part)))
    table(folder / "queue-check.csv", summary)
    print(len(rows), "one-step comparisons")
    print(summary[0], summary[5])


if __name__ == "__main__":
    main()
