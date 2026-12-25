# Technical appendix

## Start with a single observation

Take seed 452556 in [metrics.csv](../evidence/standard/metrics.csv). Join the V8 and pressure rows on seed, layout, demand pattern, sensor condition and demand hash. The row IDs differ by method. Compute 100 × (V8 CO₂ / pressure CO₂ − 1). That tape is the largest V8 CO₂ loss against pressure. Including it is part of the study design.

The [input generator](../flowsmart/model.py) draws each vehicle's start second, class, route, nominal turn and emergency status, plus separate crossing requests. The [simulator](../flowsmart/simulate.py) constructs fresh mutable vehicles per policy. The input digest covers the immutable schedules. A stream of sensor errors is determined by time and junction. Policies have different decision times, so their reading times can differ. The [runner](../flowsmart/study.py) processes a complete tape as one checkpoint. An interrupted block must be validated or regenerated before analysis.

## Data dictionary

| Field in the queue ledger | Interpretation |
|---|---|
| id, network, regime, sensor, seed, method | A unique run and its five design coordinates |
| demand, code, config | SHA-256 of the demand representation, calculation sources with LF line endings, and selected settings |
| status | ok, invalid after a bound or conservation failure, or error with the exception recorded |
| vehicles, trips, residual, in_flight_300s | All scheduled, completed, remaining at termination and remaining at the end of demand, including waiting entries |
| co2_kg, idle_co2_kg, fuel_kg, nox_g, pmx_g | Tailpipe/fuel mass for all served legs through drain, with a separate idling component |
| stopped_s, time_lost_s, entry_s | Sum of stopped vehicle seconds, identical here to lost time. Entry waits are a subset, already included. |
| person_s | Vehicle waiting weighted by assumed occupancy plus individual pedestrian and bicycle waiting |
| mean_travel_s, wait95_s, wait_over_180 | Mean completed trip duration, nearest-rank p95 total trip wait, number of trip waits exceeding 180 s |
| ambulance_s, bus_wait_s | One emergency trip duration and mean bus delay. Bus delay is empty if no bus was drawn. |
| ped_wait_s, cycle_wait_s, max_crossing_s | Waiting until compatible service, with no traversal or clearance geometry. Empty means no request of that class. |
| worst_phase_s, max_red_s | Largest phase mean waiting per discharged movement and longest observed gap to a green start, including startup |
| denied_s, peak_queue, recovery_s | Blocked service ticks across nodes, maximum queued including entries, and time after blockage until queues are at most three vehicles per node in aggregate |
| sensor_mae, fallbacks, switches | Mean absolute queue error at decision calls, fallback calls including extensions, and selector changes |
| calls, p95_ms, max_ms, duration_ms | Policy invocations, nearest-rank latency and maximum, run wall time under load. Excludes demand generation. No device benchmark. |
| safety_violations, missed_crossings | Service-gap bound violations and outstanding crossing requests. Single phase access is enforced by construction. |

No teleport or collision mechanism exists in the queue model. SUMO counters are reported separately. Memory in [the pilot](../evidence/development/budget.json) is a single traced Python-allocation peak, excluding the prepared tape. Per-run process RSS, power, real-time deadlines and camera/audio latency were not measured.

## Analysis details

A reference value of zero makes the percent difference undefined. The paired [comparison table](../evidence/standard/comparisons.csv) gives both absolute and relative denominators. Empty outcomes for absent classes are excluded only for that metric. Means of relative effects use equal weights over populated design cells. The main CO₂ comparisons have no missing cases. Secondary comparisons are exploratory. The [outcome file](../evidence/standard/outcome.json) contains all primary rows and the joint rule. The [analysis](../flowsmart/analysis.py) computes strict Pareto dominance, paired percentiles and an analysis-only hindsight reference.

The cost of testing a duration pair grows with the number of phases, predicted green windows and scenarios. The policy tries up to six first and three second durations per phase decision, and one or three scenarios. For a derivation, see [control](control.md). The [operator diagram](networks.md) defines legal actions and the finite-link approximation.

### One-step validation

[rollouts.py](../scripts/rollouts.py) reconstructs the deterministic predictor's and V8's stored green choices and checks exact agreement. For each approach, start at the recorded queue, add the central rate over the green and clearance, and bound discharge during the green by receiving slots, available demand and saturation service. Compare to SUMO's count below 1 m/s at the next decision. The unchanged-queue error is a naive comparison. There are 5,788 approach snapshots with a next record. Endpoints without a following observation have no target. The rows are repeated measurements within trips and tapes. [Raw errors](../evidence/vijay30/queue-errors.csv) and [approach summaries](../evidence/vijay30/queue-check.csv) are bundled.

### Scope of the ablations

Pooled V8, local, coordinated, noeco and eco contrasts change information, uncertainty treatment or environmental weighting. The local model still sees adjacent receiving space from a detector. Only designated variants receive upstream discharge summaries. Matching the random input does not keep future queues identical. The selector uses a common inherited gain of 0.5 and zero startup offset. The standalone pressure gain is 0.6 and the corridor fixed offset is 10 s per node. Thus selector results describe an implementation, not the best possible switch among standalone policies.

### Open questions

A better time-of-day fixed search, explicit turn pockets, through-versus-turn conflict maps, multiple measured sites, camera and audio validation, pedestrian clearance, hardware tests and external review remain open. Predictions of the following phase have been tested. Long-horizon predictive accuracy, calibrated control scenarios, robustness guarantees and a formal queue-feasibility certificate have not.
