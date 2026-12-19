# Methods

## Simulator
Eclipse SUMO 1.29.0 (open-source microscopic traffic simulator), driven through libsumo. Time step is 1 s. Emissions use SUMO's built-in HBEFA4 model, recording instantaneous CO2 and fuel per vehicle per second.

## Networks (left-hand traffic)
- **A. Single junction:** 4 arms, each 300 m. The main road (E-W) has 2 lanes per direction and the cross street (N-S) has 1, all at 50 km/h.
- **B. Corridor:** 5 signalised junctions 400 m apart on a 2-lane main road, with 1-lane cross streets at every junction.

## Demand
- **A:** a 1-hour evening peak. Base flows per approach are E 760, W 700, N 300 and S 260 vehicles/h, run at 0.75×, 1.25× and 0.85× in three 20-minute blocks (a mid-hour surge). Turning shares are 70% straight, 15% left, 15% right. Arrivals are random (exponential headways), so every seed gives different traffic.
- **B:** 25 minutes of peak flow: main road 900 and 850 vehicles/h, each cross street 380 and 340 vehicles/h. One ambulance enters at a random time between 10 and 15 minutes. Other drivers do **not** pull aside (realistic for gridlocked Indian junctions).

## Fleet mix and emission-class mapping
The fleet mix is an assumption based on typical Indian urban classified counts. It should be replaced with counts from the pilot junction.

| Indian vehicle | Share | SUMO vClass | HBEFA4 class used | Rationale |
|---|---|---|---|---|
| Two-wheeler (100-160 cc, 4-stroke) | 45% | motorcycle | MC_4S_le250cc_Euro-4 | BS-IV two-wheeler limits sit between Euro 3 and Euro 4; most Indian two-wheelers are 4-stroke under 250 cc |
| Car (petrol) | 28% | passenger | PC_petrol_Euro-4 | BS-IV is aligned with Euro 4 |
| CNG autorickshaw | 17% | passenger (2.9 m, max 45 km/h) | PC_CNG_petrol_Euro-4_(CNG) | HBEFA has **no three-wheeler class**. A CNG car is the closest fuel match, but autos weigh about 350-400 kg against about 1,000+ kg, so absolute auto emissions are probably overstated. **Sensitivity test:** remodelling autos with the two-wheeler class leaves the results essentially unchanged (idling -33.0%, CO2 -8.3%) |
| City bus (diesel) | 4% | bus | UBus_Std_gt15-18t_Euro-IV_SCR | BS-IV diesel city bus. Electric buses would be zero at the tailpipe |
| Light goods vehicle | 6% | delivery | LCV_diesel_N1-III_Euro-4 | BS-IV diesel LCV |
| Ambulance | 1 vehicle | emergency | LCV_diesel_N1-III_Euro-4 | Van-based ambulance |

**Why relative results are robust:** every controller sees the same fleet and the same traffic, so emission-factor errors mostly cancel in paired percentage comparisons. Absolute tonnes are less certain than percentages.

## Controllers
Every change of right-of-way uses **3 s amber + 2 s all-red** (safe clearance).

- **Existing fixed timer:** 90 s cycle, equal 40/40 s greens. This is typical of untuned Indian signals.
- **Tuned fixed timer:** demand-proportional greens. Junction: 46/34 s. Corridor: 44/36 s. This is the strongest fair fixed-time baseline.
- **Optimised fixed timer:** cycle, split and (corridor) offset chosen by grid search on the **same development seeds and objective** as FlowSmart. Junction: 75 s cycle, 42/23 s (36 settings). Corridor: 70 s cycle, 27/33 s, 36 s green-wave offset (99 settings, including a focused local search after the first grids hit the edge).
- **FlowSmart queue control:** counts stopped vehicles within 120 m (camera range) on each approach. It switches when the other queue exceeds 1.5 × the current queue + 3, when the current approach is empty, or when maximum green is reached. Minimum green is 15 s and maximum green is 45 s. These parameters were chosen by grid search on **development seeds 101-110** and frozen before running the test seeds (`src/tune.py`, `results/tune.json`).
- **FlowSmart + siren priority:** when the ambulance is within 200 m of a junction, its approach is served, after clearance, until it passes.

## Metrics
- **Idling:** vehicle-seconds with speed < 0.1 m/s. **Idling CO2:** CO2 emitted while idling. **Total CO2 and fuel:** whole network.
- **Throughput:** trips completed, vehicles removed by SUMO's anti-gridlock teleport (300 s), entry (depart) delay, mean time loss per trip, and vehicles in the network, stopped, or waiting to enter at t = 60 min.
- **Ambulance:** travel time from entering to leaving the 5-signal corridor.

## Statistics
- 30 held-out test seeds per main configuration and 10 per robustness test.
- **± values are standard deviations across seeds.**
- **95% confidence intervals:** a Student-t interval on the mean paired % change, plus a bootstrap interval (10,000 resamples) on the median, because one outlier run skews the mean. Seeds are paired, so each controller sees identical traffic.
- Significance uses paired t-tests and Wilcoxon signed-rank tests.

## Limitations
1. The controller is a FlowSmart-style rule implemented in simulation, not the device firmware.
2. Lane-based car-following: two-wheeler filtering and lane indiscipline are not modelled.
3. Not yet calibrated to a real junction: synthetic demand, geometry and fleet mix (see `calibration/`).
4. HBEFA factors are European (see mapping above).
5. Under oversaturation (+25% demand) the idling benefit is small and not significant (-4.1%, 95% CI [-8.6, 0.4]).
6. Rebound (induced) traffic is not simulated and is handled as a modelling assumption in the blueprint.
7. FlowSmart junctions are not yet coordinated: an optimised green wave emitted 4.3% less corridor CO2.


## Update: calibrated Vijay Cross Road model, v2, v3 and coordination
- **Vijay Cross Road** (`vijay/`): published geometry and 155 s 4-phase plan (IJERT 5(3), 2016). Effective lanes (5, 7, 5, 6) calibrated to measured saturation flow with default driver parameters: MAPE 11.3% (calibration seeds 1, 3) and 12.6% (validation seeds 7, 9), with 0 collisions and 0 teleports. Demand = 85% of modelled capacity under the existing plan (an assumption; sensitivity 70%, 95%, +15%, surge). Every controller uses the published 2 s amber and no all-red, for comparability.
- **Fixed plan optimised** on dev seeds 101-105 at the same clearance: 100 s cycle, existing proportions.
- **FlowSmart v2:** discharge-aware gap-out (ends green after 3 s without departures while a queue exists) plus a watchdog fallback (total queue rising 3 checks in a row and >= 20 vehicles -> optimised fixed plan for 300 s). Tuned on 20 dev seeds (101-120), choosing the setting with the smallest worst case among those improving the mean.
- **FlowSmart v3 (multi-phase):** green need per approach = (vehicles served + residual queue) / saturation flow, smoothed (alpha 0.5). Greens are split by need each cycle, and the cycle length = total need + lost time (68-180 s). Tuned on dev seeds across base, heavy and surge demand.
- **Coordinated corridor:** main-road green anchored to the optimised green-wave schedule (70 s, 36 s offset); the cross street gaps out (min 5 s) or is skipped; siren override. Tuned on dev seeds 101-110.
- **Teleports** are accumulated over every step (bug fixed); collisions are counted too.
