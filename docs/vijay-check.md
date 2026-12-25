# A short SUMO test at Vijay Cross Road

The microscopic check asks whether the same four Python policies can control a simulated junction with lanes, turning vehicles and speed-dependent exhaust estimates. It uses the [archived four-approach network](../archive/flowsmart-sim/vijay/net/vijay.net.xml) in SUMO 1.29.0. The [earlier one-hour experiments](archive.md) have a different boundary, demand model and clearance. Keep the three analyses separate.

## Pilot

Each controller received two five-minute arrival tapes, followed by as much time as necessary to clear the network within the 1,800 s cap. The 539 vehicles on seed 807101 and 503 on seed 807102 all reached their specified exits. No run recorded a collision or a teleport.

| Policy | CO₂ on 807101 (kg) | CO₂ on 807102 (kg) | Mean person delay per tape (s) |
|---|---:|---:|---:|
| Scaled fixed plan | 83.18 | 64.73 | 66,803 |
| Pressure | 87.14 | 69.96 | 80,564 |
| Deterministic MPC | 73.93 | 55.17 | 43,024 |
| FlowSmart V8 | 74.08 | 56.03 | 44,436 |

V8 emitted less modelled CO₂ than fixed or pressure in the [pilot](../evidence/vijay/results.csv). Deterministic MPC did better than V8 on both seeds. V8's increases of 0.20% and 1.55% motivated a larger check of that contrast. Both methods see the same observations. V8 adds both a tail-cost term and emissions weights, so a difference cannot be assigned to either component alone.

## Follow-up design

The [follow-up driver](../scripts/vijay_followup.py) checks the pilot's file hashes before changing the seed range to 807201–807230. The primary comparison is V8 versus deterministic MPC on full-trip CO₂, with total person delay as a secondary endpoint. All 30 tapes and four controllers enter the run ledger. The pilot is excluded. No setting changes or retries based on performance are permitted by this design. A failed validation prevents the [analysis](../scripts/vijay_stats.py) from reporting a complete study.

For each tape, compute 100 times the difference between V8 and MPC divided by MPC. Report the arithmetic mean of those 30 percentages and a two-sided 95% t interval using 29 degrees of freedom. This gives equal weight to each tape. It measures stochastic variability conditional on the simulator, one topology, a specified demand rate and an assumed fleet. It does not include uncertainty about the historical survey, emission factors, calibration, timing assumptions or human behaviour. All other comparisons are exploratory, with no adjustment for selecting several outcomes.

## What changed on 30 fresh tapes

**The pilot's ordering reversed.** V8 averaged 65.27 kg CO₂ per tape and deterministic MPC averaged 65.97 kg. The paired reduction was about 1%, well short of the proposed 5–10% research target. V8's larger differences against the untuned fixed plan (−10.24%) and cyclic pressure policy (−15.07%) show why the choice of comparator matters.

| V8 versus deterministic MPC | Mean paired change | 95% interval | V8 lower | Largest increase |
|---|---:|---:|---:|---:|
| Total CO₂ | −1.03% | −1.59% to −0.47% | 23/30 | +1.36% on 807223 |
| Person delay | −3.34% | −5.60% to −1.09% | 21/30 | +10.65% on 807215 |
| Vehicle idling | −5.45% | −7.67% to −3.23% | 24/30 | +6.16% on 807225 |
| NOₓ | −0.40% | −1.72% to +0.92% | 18/30 | +6.98% on 807223 |
| PMx | −0.99% | −1.89% to −0.10% | 21/30 | +4.23% on 807215 |

Across the [120 runs](../evidence/vijay30/results.csv), every policy completed the same 15,710 trips. The last vehicle left by second 565 even in the slowest case. No collision or teleport was recorded. SUMO did issue an emergency-braking warning on the pressure run at seed 807227, second 240, vehicle `v00264` on internal lane `:X_7_0`. That run remains in the results. The pilot and follow-up offer no basis for declaring these signals safe in traffic. See [all metrics](../evidence/vijay30/summary.md) and [each paired outcome](../evidence/vijay30/paired.csv).

An initial attempt ran out of disk space while writing the fixed-plan trip file for seed 807208. Its [partial ledger](../evidence/legacy/interrupted-vijay30.csv) records the XML parse failure. After space became available, the entire matrix restarted from the first seed with unchanged inputs. All 28 earlier complete trip-table digests match the successful pass. The table above uses only the complete pass. The 120 run times sum to 205.25 s, excluding inter-run file handling. The uncompressed results occupy about 11.5 MB.

## What the controller sees

After examining the synthetic benchmark, we added a [post hoc actuated comparison](../evidence/vijay-actuated/summary.md) on the same 30 tapes. This separate check uses a two-second detector gap and leaves the original four-policy study unchanged.

- The [demand generator](../scripts/vijay_check.py) draws independent exponential interarrival times per approach. The rate is 70% of the archived model's saturation flow, multiplied by its historical green share and converted with 0.885 PCU per vehicle. Time is rounded down to seconds and ties are shuffled before sorting. Each vehicle receives a fixed ID, scheduled entry second, origin, exit and class. Straight, left and right probabilities are 70%, 15% and 15%. Every controller uses the same route file and SUMO seed within each pair. Driver dynamics and actual admission times may still differ.
- The [fleet and occupancy assumptions](../configs/scenarios.json) assign 1.2, 1.6, 2.4, 22 and 1.4 people to two-wheelers, cars, autos, buses and light goods vehicles. The [factor table](../configs/factors.json) supplies idle CO₂ weights in grams per second after conversion. These weights inform decisions. The final totals come from SUMO trip-level HBEFA4 estimates.
- Observation is idealised. Every incoming edge is visible. Queues include vehicles below 1 m/s. The arrival estimate counts admitted vehicles over the last 30 s or the available history at startup. Queue composition supplies average occupancy and idle factors. If the queue is empty, the controller uses visible vehicles on that edge, or a unit default when none are present. Exit storage assumes 6 m per slot and weights available slots by the turn probabilities. These are coarse estimates, not physical spillback guarantees. No pedestrian, bicycle, emergency, transit-priority or inter-signal service was tested here.
- Every [policy](../flowsmart/policies.py) starts with University and cycles through Darpan, Gurukul and Commerce College. A green serves a single incoming arm. Each lasts 8–36 s and is followed by 3 s of amber and 1 s of all-red. A common template of 26/23/36/26 s approximately scales the historical greens to these limits. The resulting 127 s fixed plan is untuned. It differs from both the historical plan and the optimised comparator in the archive. The pressure policy changes green duration within that same cyclic order. MPC and V8 use the same candidate plans and keep their default weights.

## Trip and emissions accounting

Every run starts empty with no discarded warm-up. The simulation checks junction collisions, disables time-based teleports and records cumulative teleport starts and colliding-vehicle counts. It checks scheduled, admitted and completed vehicle identities and classes, lanes of origin and exit, and scheduled versus realised departure. The ledger records pending entries and vehicles still inside at second 300 as well as terminal counts. Any unresolved vehicle, mismatched trip, collision or teleport invalidates the run.

The trip table reports total CO₂, fuel, NOₓ and PMx masses in mg for each completed vehicle. Divide by one million for kg and one thousand for g. PMx is a simulated tailpipe output. Ambient PM₂.₅, exposure and health were outside this experiment. Idling counts active seconds below 0.1 m/s, with the corresponding CO₂ rate integrated over each one-second step. Time before admission contributes to delay, with no estimate of off-network exhaust. Total person delay is the sum of occupancy times the vehicle's entry delay plus travel time loss, with both delay terms weighted by occupancy.

The trace records the observations and requested duration at every green start. The latency column uses the nearest-rank 95th percentile of controller calls, excluding sensing and simulation. Timings include host scheduling noise. The two-seed pilot took 18.14 s in summed run time. That implied about 272 s for 120 further cases at the same load, with approximately 12 MB for uncompressed tables and decisions. Time and storage depend on the host.

## Reproduce or inspect

Use the pinned SUMO environment at the repository root. Fresh runs go into separate directories under `runs/vijay`. The console prints each directory. Compare trip IDs, route hashes and totals with the reference tables. Expect the same counts with the pinned simulator and platform. For numerical regression, use a relative or absolute tolerance of 0.000001 on emissions totals and ignore wall-clock differences. Inspect larger changes instead of averaging them away.

```sh
python scripts/vijay_check.py
python scripts/vijay_followup.py
python scripts/vijay_stats.py
python -m unittest discover -s tests -p test_legacy.py
```

The first two commands run SUMO. The third rebuilds the two published summaries from the packaged ledgers. The last verifies the packaged inputs, trip aggregates and digests without installing SUMO. The release stores the exact route files, per-trip tables, aggregate results, observations, decisions and input hashes. The tables retain all trip fields needed for the endpoint calculations. Intermediate XML logs stay outside the package.

For a fresh run, append `--input` and the printed run directory to the statistics command. For example, after running `python scripts/vijay_followup.py --output runs/my-check`, run `python scripts/vijay_stats.py --input runs/my-check`. Each simulation requires a new output directory to protect earlier results.
