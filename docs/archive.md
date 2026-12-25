# How the original results hold up

The [original study](../archive/flowsmart-sim/README.md) asked different questions at three sites. Its strongest result is about a **simulated** four-phase junction. Its corridor result is a trade-off. An ambulance arrived sooner, while other vehicles spent longer idling and total modelled CO₂ rose.

## What reproduced

| Check | Finding | Evidence |
|---|---|---|
| Recalculate the archive | All 61 latest paired effects agree on mean, 95% interval, median, bootstrap median interval, worst change, count of improvements and sample size. Another seven comparisons cover fuel, idling CO₂ and the earlier corridor controller. | [Tables](../evidence/legacy/summary.md) · [exact values and source labels](../evidence/legacy/effects.csv) |
| Cross-check statistics | SciPy 1.15.3 reproduced the 61 two-sided signed-rank p-values and t intervals. All five sets of archived descriptive means also agree. | [Statistical checks](../evidence/legacy/signed-rank.csv) · [descriptive statistics](../evidence/legacy/descriptive.csv) |
| Examine individual runs | 1,080 records in 27 files. All ended before the cap. No recorded collisions. Thirteen junction runs logged 36 teleport starts. All paired trip counts match. | [Run audit](../evidence/legacy/audit.csv) · [each paired change](../evidence/legacy/pairs.csv) |
| Run the simulator again | Six fresh seed-1 runs matched their archived metrics. Completed vehicle IDs and classes matched within all three new pairs. | [Comparison and raw outputs](../evidence/legacy/comparison.json) · [environment](../evidence/legacy/rerun-environment.json) |
| Recheck saturation targets | The validation mean absolute percentage error is 12.60%. Gurukul is 25.87% below its target and Commerce College is 22.70% below. | [Approach errors](../evidence/legacy/calibration.csv) · [archived capacities](../archive/flowsmart-sim/vijay/satflow_best.json) |
| Replay the lane grid | Ten fresh saturation runs reproduce all four calibration settings and the validation means. No collision or teleport was recorded. | [Per-seed data](../evidence/legacy/capacity-replay.json) · [environment](../evidence/legacy/capacity-environment.json) |

These results support the arithmetic in sections 2–5 of [Supporting Document A](../archive/flowsmart-sim/docs/FlowSmart_Supporting_Document_A.pdf). They do not establish current traffic volumes, absolute emission factors, the chronology of earlier bug fixes or independent review. Use the historical signals as a dated comparator. Calling them today's timings would require a new survey.

## Reproduction options

Run from the repository root. Use the project's pinned environment for the simulator. Only the first command needs the Python standard library alone.

```sh
python -m flowsmart.legacy
python scripts/legacy_stats.py
python scripts/legacy.py quick
python scripts/legacy.py calibrate
python scripts/legacy.py full
python scripts/legacy.py full --tune
```

The [analysis module](../flowsmart/legacy.py) rebuilds tables in `evidence/legacy` directly from archived JSON. Its 95% intervals use the mean and sample standard deviation of **seed-level** percentage changes, with the 97.5th t quantile for 9, 19 or 29 degrees of freedom. For the median it repeats the archive's 10,000 resamples with Python's random seed 1. It requires every scheduled seed and uses an absolute tolerance of 0.0000001 percentage points when checking the two latest summaries. Missing or duplicate seeds fail the check. The camera experiments deliberately compare against seeds 1–10 of the 30-seed fixed baseline.

The optional [SciPy audit](../scripts/legacy_stats.py) applies the original Wilcoxon signed-rank test to differences in raw units. The signed-rank p-values and percentage-change intervals answer different questions. Treat the many related comparisons as exploratory. The audit uses relative tolerance 0.00000001 or absolute tolerance 0.000000000001 for the archived p-values.

The [simulator runner](../scripts/legacy.py) copies only Python source files and necessary frozen inputs to a new directory under `runs/legacy`. This matters because importing the original code runs netconvert and writes files relative to the working directory. The runner leaves the historical source and results untouched.

| Stage | Scope | Output inside the new directory |
|---|---|---|
| `quick` | Seed 1, fixed and adaptive at each site. Rebuilds networks and draws demand from the original generators. | `comparison.json`, raw XML, `environment.json` |
| `calibrate` | Rebuild four candidate sets of effective lanes, test each on seeds 1 and 3, then check the archived selection on seeds 7 and 9. | `capacity.json`, `environment.json` |
| `full` | All 1,080 raw experiment rows, including the original superseded timings, v2, coordination, Vijay final and sensitivity branches. Runs all three A/B analyses and the Vijay analysis. | `differences.json`, `commands.log`, fresh raw files and summaries |
| `full --tune` | Adds the development searches to the full run. Retains original hard-coded final settings where the historic driver uses them. | As above, plus regenerated tuning grids |

The release includes the short replay. The 1,080-run suite and all-grid search are optional, unexecuted extensions. Budget for a long run and several GB of temporary XML. The short replay took 83.8 seconds on one Windows installation. Multiplying by 180 suggests roughly four hours for 1,080 runs if the site mix and CPU load are comparable. The larger search would require additional time. The full runner requires SciPy and accepts the original search scripts as written, including each script's own development criterion. It does not re-create hand-combined JSON files or prove an exhaustive search.

The original [reproduction script](../archive/flowsmart-sim/reproduce.sh) stops at the older analysis and misses the newer experiments. The new full runner adds the `v2`, `coord` and Vijay stages, restores the two tuning files to the paths expected by the Vijay driver and runs the latest analyses. For the short and full replay, integer counts must match exactly. Floating values use relative and absolute tolerances of 0.000001. A mismatch produces a nonzero exit and retains the evidence. A different version, machine or iteration order can change trajectories, so inspect the logged differences before interpreting a discrepancy.

## Reading the source records

### Vijay Cross Road

The [network builder](../archive/flowsmart-sim/vijay/build_vijay.py) attributes the width, saturation flow and 155 s timing to a December 2014 survey. The four approach names, in order, are University, Darpan, Gurukul and Commerce College. The 5, 7, 5 and 6 lanes are effective capacity parameters. Dividing width by these counts gives very narrow lanes. This is a coarse representation of mixed traffic, with no direct observation of how two-wheelers filter.

The [saturation experiment](../archive/flowsmart-sim/vijay/satflow.py) supplies heavy demand, skips the first cycle and the first six seconds of each subsequent green, and counts vehicles leaving the incoming edge in passenger-car units (PCU). Its original main function searches driver parameters, whereas the saved winning grid varied lane counts. The new `calibrate` stage explicitly reconstructs that lane search. The [rejected sublane output](../archive/flowsmart-sim/vijay/results/satflow_sublane_REJECTED.json) contains fit scores but lacks incident logs to independently establish the reported reason for rejection.

The first replay ran out of disk space during validation. The [four completed calibration settings](../evidence/legacy/interrupted-capacity.json) were retained. Repeating the full ten runs took 287.43 s and reproduced those first eight runs, then the archived validation means on seeds 7 and 9. No lane count or driver parameter was changed in response to this interruption.

Demand is an assumption tied to the **simulated** discharge rate. For each approach, multiply that rate by its green fraction in the historical plan and by 0.85, then divide by 0.885 PCU per vehicle. Because this same fitted capacity drives demand, an error in capacity also changes the evaluation workload. The direction of bias in relative benefits remains uncertain. Seeds 1, 3, 7 and 9 also appear in the policy test range 1–20. Policy tuning used different seeds, but this is no independent validation of real-world demand.

In the [driver](../archive/flowsmart-sim/vijay/vijay_experiments.py), `existing` uses 34/30/48/35 s greens plus 2 s amber after each phase. The [controller](../archive/flowsmart-sim/vijay/run_vijay.py) hard-codes this historical clearance even when its caller supplies different defaults. The original `fixed` and `flowsmart2` jobs used 3 s amber and 2 s all-red and do not belong in a matched comparison with that plan. For the final matched tests use these labels.

| Raw label | Meaning | Base input |
|---|---|---|
| `existing` | Historical 155 s plan | [test1](../archive/flowsmart-sim/vijay/results/raw_vijay_test1.json) |
| `fixed2s_opt` | 100 s plan, greens 21/19/30/22 s. The [grid](../archive/flowsmart-sim/vijay/results/tune_fair_vijay0.json) fixes proportions and varies nominal cycle length. | [final2](../archive/flowsmart-sim/vijay/results/raw_vijay_final2.json) |
| `flowsmart2_2s` | Four-approach v2 with a watchdog. Its thresholds differ from two-phase v2. | [match2](../archive/flowsmart-sim/vijay/results/raw_vijay_match2.json) |
| `split` | Reallocated green with a nominal fixed cycle | [final1](../archive/flowsmart-sim/vijay/results/raw_vijay_final1.json) |
| `split_ad` | v3 with adaptive target cycle and smoothed green need | [final_ad0](../archive/flowsmart-sim/vijay/results/raw_vijay_final_ad0.json) |

All five use 2 s amber and no all-red in this historical comparison. The target cycle bounds of 68–180 s for v3 do not guarantee actual cycle duration because of minimum greens, updates within a cycle and early gap-outs. The project has no evidence that any of the modelled clearances are suitable on a public road.

### Junction and corridor

The [A/B driver](../archive/flowsmart-sim/src/experiments.py) specifies the fixed baselines. The two-phase junction uses 42/23 s greens. The five-signal corridor uses 27/33 s greens with 36 s offset increments. Both include 3 s amber and 2 s all-red per change. In [run_sim.py](../archive/flowsmart-sim/src/run_sim.py), v1 and v2 count slow vehicles below 1 m/s within 120 m. The idling endpoint instead uses 0.1 m/s. V2's fallback responds to repeated rising queues. In the main v2 comparison the fixed plan teleported on seed 26 and v2 teleported on seed 28. The worst v1 example, seed 22, also involved teleports. The raw table cannot by itself establish the claimed lane-blocking mechanism.

The coordinated corridor controller anchors its main green to the wave and adapts the side street. The ambulance measure runs from **entry** to arrival. This excludes any wait before entering. The optimised wave and coordinated method differ both in signal timing and priority, so the 13.0% shorter passage does not isolate siren detection. The separate siren-on versus siren-off test shows 1.5% more idling with priority.

Development settings were not equally extensive. A/B fixed grids generally used seeds 101–110. Two-phase v2 also used 111–120 and considered worst-case idling. Vijay used 101–105, with three regimes for v3. Experiments on seeds already used to diagnose failures have less evidential weight than fresh, locked tests.

## Accounting and generalisation

Arrival windows are 3,600 s for the junctions and 1,500 s for the corridor. Each runs from empty through drainage with a 6,000 s total cap for A/B and 7,200 s for Vijay. Counts at second 3,600 are a snapshot, not the final queue. A/B report both arrivals and completed trip records. Vijay lacks a separate arrival count in the old JSON. The simulation accumulated vehicle CO₂ rates at one-second steps and divided milligrams by one million for kilograms. Vehicles waiting outside the boundary contribute entry delay but no modelled exhaust there. A teleport can bypass time or distance while still counting as a completed trip.

The archives use seeded stochastic flows and type distributions. Equal trip counts and seed numbers do not establish full identity of route, type and requested departure time across every historical pair. The new [microscopic check](vijay-check.md) fixes those inputs explicitly. It also uses a different clearance, observation model, time window and full-trip emission sums, so its values should stay separate.

For the Delhi illustration in section 6 of Supporting Document A, the two-phase v2 idling CO₂ changes reproduce as −16.23% against optimised and −57.14% against equal fixed greens. Multiplying the dossier's assumed 14 t per junction-year by these fractions and a 0.8 rebound multiplier gives the advertised order of magnitude. That arithmetic does not establish a representative annual baseline, transfer Ahmedabad results to Delhi or convert simulated tailpipe CO₂ into verified CO₂-equivalent savings.
