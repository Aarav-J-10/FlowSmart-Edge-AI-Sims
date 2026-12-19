# Results of the frozen queue study

V8 **did not meet the joint decision rule**. 300 matched traffic tapes produced 3,900 runs. 0 runs were invalid. Each tape carries five minutes of synthetic demand, followed through clearance. The percentages below are within-tape changes. Negative means less of the named measure.

## Primary comparisons

| V8 relative to | Metric | Mean Δ | 95% interval | Lower / paired |
|---|---|---:|---:|---:|
| Tuned fixed | CO₂ | -8.47% | -9.23 to -7.74% | 212 / 300 |
| Tuned fixed | Person-delay | -12.21% | Guardrail only | 215 / 300 |
| Pressure | CO₂ | -3.52% | -4.17 to -2.88% | 195 / 300 |
| Pressure | Person-delay | -6.49% | Guardrail only | 204 / 300 |

![Paired comparisons](figures/results.svg)

## Operating cost and trade-offs

Values are run means. Decision times average the within-run p95, excluding sensing and simulator work. Bus waits use runs with at least one bus. Timings describe this computer under load.

| Policy | CO₂ kg | Delay person·s | Ambulance s | Bus wait s | Worst phase s | p95 ms | Run ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Template | 25.91 | 39,645 | 73.0 | 45.6 | 59.0 | 0.005 | 36.2 |
| Tuned fixed | 24.96 | 37,369 | 61.8 | 41.9 | 58.8 | 0.059 | 37.0 |
| Actuated | 20.15 | 25,614 | 74.3 | 30.3 | 33.4 | 0.054 | 97.3 |
| Pressure | 22.54 | 31,200 | 81.4 | 36.2 | 41.2 | 0.263 | 40.2 |
| Re-split | 23.41 | 33,278 | 75.4 | 37.3 | 45.9 | 0.872 | 45.6 |
| Persistence | 22.64 | 31,110 | 90.0 | 34.9 | 42.8 | 2.943 | 71.5 |
| Predictive | 22.29 | 30,357 | 85.6 | 34.0 | 40.5 | 2.035 | 70.3 |
| Local + CO₂ | 22.19 | 30,222 | 84.4 | 34.2 | 40.7 | 2.753 | 74.3 |
| Coordinated | 21.83 | 29,338 | 82.6 | 33.3 | 40.1 | 1.993 | 71.0 |
| Local risk | 22.17 | 30,052 | 86.6 | 33.9 | 40.8 | 8.080 | 132.3 |
| Risk w/o CO₂ | 21.89 | 29,269 | 84.2 | 32.9 | 40.1 | 7.411 | 134.0 |
| FlowSmart V8 | 21.75 | 28,981 | 84.2 | 32.7 | 39.6 | 6.837 | 132.6 |
| Selector | 22.22 | 30,409 | 77.9 | 34.7 | 42.0 | 5.472 | 107.9 |

![Trade-offs](figures/pareto.svg)

- The CO₂ and person-delay frontier contains Actuated.
- The CO₂ and ambulance time frontier contains Tuned fixed and Actuated.
- The CO₂ and worst phase wait frontier contains Actuated.

## Tail losses against pressure

| Method | Mean | Median | p95 | Worst | Worst run |
|---|---:|---:|---:|---:|---|
| Template | +15.12% | +11.73% | +48.79% | +68.27% | fs8-477129-recorded |
| Tuned fixed | +8.20% | +5.60% | +44.60% | +88.78% | fs8-477129-fixed |
| Actuated | -10.19% | -9.02% | +2.61% | +11.85% | fs8-499532-actuated |
| Pressure | +0.00% | +0.00% | +0.00% | +0.00% | fs8-410084-pressure |
| Re-split | +2.39% | +0.96% | +19.40% | +43.22% | fs8-486606-split |
| Persistence | +0.36% | +0.26% | +14.73% | +31.62% | fs8-476117-persistence |
| Predictive | -1.76% | -1.74% | +11.70% | +25.79% | fs8-459865-mpc |
| Local + CO₂ | -2.12% | -2.06% | +10.25% | +27.16% | fs8-437008-eco |
| Coordinated | -3.27% | -3.41% | +9.48% | +25.79% | fs8-459865-coordinated |
| Local risk | -2.21% | -1.83% | +10.92% | +32.91% | fs8-437008-local |
| Risk w/o CO₂ | -2.75% | -2.62% | +11.71% | +20.87% | fs8-435175-noeco |
| FlowSmart V8 | -3.52% | -3.06% | +10.61% | +20.44% | fs8-452556-v8 |
| Selector | -1.54% | -1.76% | +11.30% | +24.41% | fs8-428132-selector |

![Tail loss](figures/tail.svg)

![Subgroups](figures/regimes.svg)

## Hindsight comparison

The reference is the lowest CO₂ among fixed, pressure and V8 on each tape. Only the analysis sees these outcomes. The selector can beat that reference by switching.

- Tuned fixed averaged +16.94% above the reference. Its worst gap was +132.20%.
- Pressure averaged +7.98% above the reference. Its worst gap was +34.50%.
- FlowSmart V8 averaged +3.59% above the reference. Its worst gap was +28.29%.
- Selector averaged +5.98% above the reference. Its worst gap was +47.11%.

## Historical calibration

![Capacity errors](figures/capacity.svg)

The historical calibration applies to the Vijay SUMO model only. The four queue layouts have synthetic demand and capacity.

See [all comparisons](comparisons.csv), [subgroups](subgroups.csv), [timings and means](means.csv), [the complete run table](metrics.csv) and [individual outcomes](runs.jsonl).
