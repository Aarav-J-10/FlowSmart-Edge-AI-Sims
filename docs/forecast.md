# Can we predict the next 30 seconds?

A signal can count the last few arrivals and still be wrong about what comes next. In the synthetic wave scenario, the simplest forecast missed its nominal 90% interval on **812 of 2,880** counts. The same forecast missed just 57 times in steady traffic. Pooling all regimes would have hidden the gap.

This diagnostic asks about scheduled arrivals at the **outer boundary** of the simulation. It runs separately from the [controller comparison](preregistration.md). The controllers have no access to the profiles, intervals or test tapes here.

![Single-count and entire-tape coverage by traffic regime](../evidence/forecast/coverage.svg)

## What changed with traffic

Each cell gives **mean absolute error in vehicles per 30 seconds** followed by **single-count interval coverage**. Each regime contributes 80 test tapes and 2,880 targets. The pooled row gives equal weight to each target, so a layout with more entry points contributes more targets.

| Regime | Persistence | Time profile | EWMA |
| --- | ---: | ---: | ---: |
| Steady | 2.54 / 98.0% | 2.43 / 96.2% | 2.19 / 97.5% |
| Surge | 3.15 / 93.2% | 2.86 / 91.7% | 3.11 / 89.2% |
| Direction reversal | 3.05 / 92.2% | 3.89 / 82.5% | 2.99 / 89.5% |
| Wave | 5.72 / 71.8% | 3.28 / 91.5% | 4.63 / 74.3% |
| Blocked scenario | 2.75 / 96.9% | 2.53 / 94.1% | 2.32 / 97.0% |
| **All** | **3.44 / 90.4%** | **3.00 / 91.2%** | **3.05 / 89.5%** |

A fixed time profile had the smallest pooled error, helped by the repeated timing of the synthetic wave. It also had the largest error when the predominant direction reversed. An exponentially weighted moving average (EWMA) handled steady traffic well, but lagged during waves. These comparisons are descriptive. The difference between 3.00 and 3.05 is small, and the generators share strong timing assumptions across splits.

Interval widths matter. The mean widths of the single-count intervals were 12.94 vehicles for persistence, 13.15 for the profile and 12.27 for EWMA. A separate, usually wider band aims to cover **every target in one tape**. It covered 358, 372 and 358 entire test tapes respectively out of 400. In waves, persistence covered only 44 of 80 full tapes.

[All numerators, widths and subgroup results](../evidence/forecast/summary.csv) · [Held-out forecasts](../evidence/forecast/forecasts.csv) · [Band radii](../evidence/forecast/bands.csv)

## How the forecasts were made

For each independent tape, count each vehicle once at the first node and phase of its route using the scheduled start time. Include the emergency vehicle, zero-count windows and people travelling inside vehicles as part of the same vehicle count. Omit separate pedestrian and cyclist requests. A five-minute tape contains ten adjacent 30 s bins. Bin zero provides a starting history. The nine remaining bins are forecast one step ahead at the beginning of each bin.

| Forecast | Information available before the bin begins |
| --- | --- |
| Persistence | Count in the preceding bin. |
| Time profile | Training average for this network, entry point, phase and time bin. All five regimes are mixed. No test regime label is used. |
| EWMA | Start with the first count. Give half the weight to the latest completed bin and half to the previous smoothed estimate. |

This time profile is a short, repeating synthetic schedule. A daily or weekly profile for an actual junction would need dated field counts.

### Splitting by whole traffic tapes

| Split | Seeds reserved | Per network | Use |
| --- | --- | ---: | --- |
| Training | 310000–319999 | 50 | Fit the time profile from ten tapes per regime. |
| Calibration | 320000–324999 | 100 | Draw regimes independently with equal probability and fit both band radii. |
| Test | 325000–329999 | 100 | Score twenty fresh tapes per regime. |

Each row of [the count file](../evidence/forecast/counts.csv) identifies the actual seed used for one entry stream. Multiple streams or windows from a single seed stay together. The independent unit is a complete simulated tape. The 14,400 test counts share only 400 tapes.

### Two 90% split conformal bands

Compute absolute forecast errors for each calibration tape. For a single-target band choose one arm and one future bin uniformly at random on each tape, independently of the observed counts and identically across methods. For a simultaneous band take the largest absolute error across all arms and forecast bins on that tape.

For each model and network, sort the 100 calibration scores of the relevant kind. Use the 91st smallest as radius $r$, since $\lceil 0.9(100+1)\rceil=91$. The interval around predicted count $x$ is $[\max(0,x-r),x+r]$. The test script counts a hit on the boundary.

The rank argument requires exchangeability of calibration and future tape scores. Under an unchanged random mixture, the new score has a uniformly distributed rank among 101 scores when ties are broken randomly. Including tied endpoints is conservative. For a single count, the argument concerns a uniformly sampled target in a new tape. For a whole tape it concerns the maximum error. Neither result ensures 90% coverage **within each regime**. The test set deliberately balances regimes to expose those differences.

[Calibration scores and sampled targets](../evidence/forecast/calibration.csv) · [Generator](../flowsmart/model.py) · [Forecast script](../scripts/forecast.py)

## Limits for control

External scheduled demand can differ from admitted traffic when a queue backs up. In the blocked scenario this test sees higher scheduled demand. It cannot observe how long a specific link remains blocked. Internal arrivals also depend on upstream greens, turns, journey time and available storage. No detector noise is injected in this diagnostic.

[The controller](control.md) samples local rates on a different clock, adjusts smoothing by confidence and can use discharge messages. Its three stress scenarios remain assumptions. This diagnostic cannot validate those scenarios, establish gains in closed-loop control or quantify accuracy in Ahmedabad. A stronger follow-up would instrument actual internal arrival errors at decision time and reserve new tapes for the resulting controller comparison.

## Reproduce

Run from the repository root using the standard Python environment. The first command regenerates the six files in `evidence/forecast/`. The second checks seed separation, timing, entry counting, rank selection, saved band radii and coverage totals.

```bash
python scripts/forecast.py
python -m unittest discover -s tests -p test_forecast.py -v
```

