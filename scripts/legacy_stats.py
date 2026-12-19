"""Optional SciPy cross-check of the two latest archived statistical summaries."""

import math
import statistics as st
import sys
from pathlib import Path

import scipy
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from flowsmart import legacy


def main():
    groups, _ = legacy.index_runs()
    expected = legacy.read_json(legacy.ARCHIVE / "results" / "summary_v3.json")
    expected.update(legacy.read_json(legacy.ARCHIVE / "vijay" / "results" / "summary_vijay.json"))
    checks = []
    for spec in legacy.design():
        for metric in spec.metrics:
            pairs = list(legacy.pair_rows(groups, spec, metric))
            old = expected[f"{spec.key} {metric}"]
            stored_p = old.get("p_w", old.get("p"))
            # The original signed-rank analysis tests differences in the raw
            # metric. Its t interval, in contrast, uses percentage changes.
            result = stats.wilcoxon([r["candidate"] for r in pairs], [r["reference"] for r in pairs],
                                    alternative="two-sided", method="auto")
            d = [r["pct"] for r in pairs]
            ci = stats.t.interval(0.95, df=spec.n - 1, loc=st.mean(d), scale=stats.sem(d))
            checks.append(dict(
                network=spec.network, comparison=spec.key, metric=metric, n=spec.n, scipy=scipy.__version__,
                signed_rank_statistic=float(result.statistic), p_two_sided=float(result.pvalue),
                archived_p=stored_p, low_pct=float(ci[0]), high_pct=float(ci[1]),
                p_match=math.isclose(result.pvalue, stored_p, abs_tol=1e-12, rel_tol=1e-8),
                interval_match=all(math.isclose(x, y, abs_tol=1e-7, rel_tol=0)
                                   for x, y in zip(ci, old["ci"], strict=True)),
            ))
    legacy.OUTPUT.mkdir(parents=True, exist_ok=True)
    legacy.write_csv(legacy.OUTPUT / "signed-rank.csv", checks)
    matched = sum(r["p_match"] and r["interval_match"] for r in checks)
    print(f"SciPy {scipy.__version__} matched {matched}/{len(checks)} signed-rank tests and t intervals.")
    return int(matched != len(checks))


if __name__ == "__main__":
    sys.exit(main())
