# FlowSmart simulation study

Open, reproducible evidence for the FlowSmart Earth Prize 2027 blueprint: does camera-and-siren-aware signal control cut **idling, CO2 and ambulance delay** compared with fixed-time signals in mixed, left-hand Indian traffic?

The write-up is [`docs/FlowSmart_Supporting_Document_A.pdf`](docs/FlowSmart_Supporting_Document_A.pdf). The method is in [`docs/METHODS.md`](docs/METHODS.md).

**Rules we follow:**
- Every controller **and every baseline** is tuned on development seeds with the same objective (idling), then frozen.
- Results come from held-out test seeds.
- ± = standard deviation. 95% CIs are Student-t on the mean paired % change, plus bootstrap on the median. p-values are Wilcoxon signed-rank.

## 1. Calibrated to Vijay Cross Road, Ahmedabad (`vijay/`)
The model uses published geometry, the existing 155 s 4-phase plan, and measured saturation flow (Mavani, Patel & Varia, IJERT 5(3), 2016; survey 11 Dec 2014). Capacity is calibrated with effective lanes: simulated saturation flow is within **11.3%** on calibration seeds and **12.6%** on validation seeds, with zero collisions and zero teleports. **Demand and fleet mix were not published, so they are assumed:** 85% of modelled capacity, with sensitivity tests at 70%, 95%, +15% and a surge.

20 held-out seeds, identical 2 s amber for every controller:

| Peak hour | Existing plan | Optimised fixed (100 s) | FlowSmart v2 | **FlowSmart v3** |
|---|---|---|---|---|
| Idling (veh-s) | 437,700 | 358,300 | 512,100 | **305,600** |
| CO2 (kg) | 1,220.7 | 1,154.7 | 1,289.2 | **1,110.3** |
| Trips · teleports · collisions | 7,665 · 0 · 0 | 7,665 · 0 · 0 | 7,665 · 0 · 0 | 7,665 · 0 · 0 |

| FlowSmart v3 vs | Idling [95% CI] | CO2 [95% CI] | Runs better (CO2) |
|---|---|---|---|
| Existing plan | -30.2% [-32.1, -28.3] | -9.0% [-10.0, -8.1] | 20/20 |
| Optimised fixed | -14.3% [-17.3, -11.3] | -3.8% [-5.1, -2.5] | 19/20 |
| ... light demand (70%) | -23.9% | -5.7% | 10/10 |
| ... heavy demand (95%) | -23.0% | -11.7% | 10/10 |
| ... surge on one approach | -10.9% | -5.5% | 10/10 |
| ... demand +15% | -19.3% | -10.6% | 10/10 |

FlowSmart v2 **lost** at this 4-phase junction (+17.3% idling vs the existing plan), which is why v3 exists. v3 re-splits green each cycle by measured need and adapts the cycle length (68-180 s).

## 2. Simplified 2-phase junction (`src/`, 30 held-out seeds)
**FlowSmart v2** (discharge-aware gap-out plus watchdog fallback), against an optimised fixed plan:
- idling **-16.7% [-24.3, -9.1]**;
- CO2 **-3.7% [-6.3, -1.1]**;
- worst run +44.7%, down from **+153.8%** for v1.

v1's outlier was a lane blocked by right-turners that never discharged; v2 ends such greens. When traffic leaves the plan (a cross-street surge), v2 cuts idling 64.6% and CO2 35.5% (10/10). There is no benefit at +25% (oversaturated) demand.

## 3. Five-signal corridor (30 held-out seeds)
**Coordinated FlowSmart** (green-wave backbone with actuated cross streets and siren override), against an optimised green wave (70 s cycle, 36 s offset):
- ambulance **3.15 vs 3.64 min (-13.0%, 29/30)**;
- CO2 **+0.4% [+0.2, +0.6]**: near-parity, not lower;
- idling +3.3%.

Siren priority adds a small, statistically significant idling increase (+1.5% [+0.7, +2.2]).

## Integrity log
- **Teleport counter bug.** Teleports were read only at the last step. After the fix, all runs were repeated: other metrics were identical, and teleports were rare (at most 5 vehicles in at most 1 of 30 runs per controller, for fixed and adaptive alike).
- **Sublane calibration rejected.** Collision teleports inflated discharge. See `vijay/results/satflow_sublane_REJECTED.json`.
- **Clearance confound.** The first Vijay comparison gave our controllers longer clearance than the existing plan. All comparisons now use identical clearance.

## Layout
```
src/       2-phase junction and corridor: networks, controllers (v1, v2, coordination), tuning, experiments, analysis
vijay/     calibrated Vijay Cross Road model: build_vijay.py, satflow.py (calibration), run_vijay.py (v2, v3), experiments, analysis
results/   raw runs and tuning logs for src/;   vijay/results/  the same for Vijay
calibration/  field protocol and count templates to replace the assumed demand
docs/      METHODS.md, INDEPENDENT_REVIEW.md, Supporting Document A
```
To reproduce, run `./reproduce.sh` for `src/`. For Vijay, `cd vijay`, then run `python build_vijay.py`, `python satflow.py` and `python vijay_experiments.py <part>` (see the file).

## Limitations
- Vijay demand and fleet mix are assumed, and the 2014 geometry and plan may have changed.
- Effective lanes approximate two-wheeler filtering.
- European HBEFA emission factors are mapped to BS-IV vehicles.
- There is no pedestrian model.
- The controllers are implemented in simulation, not device firmware.
- v3 has been tested on one calibrated junction.
- Independent review is **pending**.

MIT licence · Aarav Jalan and Darsh Zaveri, Ahmedabad
