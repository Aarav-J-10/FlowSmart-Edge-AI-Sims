# Evidence register

Use this page to decide what can go into a presentation. The [original dossier](../archive/docs/FlowSmart_Earth_Prize_Dossier.pdf) and [Supporting Document A](../archive/flowsmart-sim/docs/FlowSmart_Supporting_Document_A.pdf) are historical inputs. They contain claims that go beyond the records supplied.

**Verified** means an arithmetic, source or software check passed. **Simulated** identifies a model output, even when its arithmetic was verified. **Partially verified** means that a material part of the claim lacks support. **Projected** identifies a conditional estimate or a budget. **Pending** means the evidence required for the claim was unavailable. No result here is independent sign-off.

## What to cite for V8

| Claim | Status | Evidence and scope |
|---|---|---|
| All 3,900 queue runs completed, 300 traffic tapes matched across 13 policies. | Verified | [Manifest](../evidence/standard/manifest.json), [raw results](../evidence/standard/runs.jsonl), [validation code](../flowsmart/analysis.py). A second run regenerated all outcomes except variable timing measurements. |
| V8 versus fixed −8.47% and versus pressure −3.52% mean paired total CO₂. | Simulated | [Primary outcomes](../evidence/standard/outcome.json), [study plan](preregistration.md). Only the first contrast met the 5% criterion. |
| V8 versus actuated +7.99% in the queue study. | Simulated | [Paired comparisons](../evidence/standard/comparisons.csv). Actuation had the lowest mean CO₂ and person-delay. |
| Failures under pressure remain possible. | Simulated | [Worst cases](../evidence/standard/tail.csv). V8 reached +20.44% CO₂ relative to pressure in a noisy four-phase blockage. |
| V8 versus deterministic prediction −1.03% on CO₂ across 30 Vijay tapes. | Simulated | [SUMO follow-up](../evidence/vijay30/summary.md), [pilot](../evidence/vijay/summary.md), [configuration](../evidence/vijay30/config.json). The pilot gave the opposite sign. |
| V8 versus gap-based actuation −1.46% in the Vijay model. | Simulated | [Post hoc SUMO check](../evidence/vijay-actuated/summary.md). Chosen after the queue study and tested on the same 30 follow-up tapes. |
| Forecast uncertainty is calibrated under all conditions. | Partially verified | [External arrivals](forecast.md) show regime-dependent misses. [SUMO queue errors](../evidence/vijay30/queue-check.csv) cover one decision interval. Neither establishes field calibration. |
| A low-cost offline box demonstrably improves air quality. | Pending | The code runs offline. Field accuracy, device cost, power, concentration and exposure effects have no trial data here. |

## Dossier pages 1–4

| Claim group | Status | What was checked or is missing |
|---|---|---|
| Page 1 headline reductions of 30%, 9% and 13% | Simulated | Rounded V3 and corridor effects reproduced below. Different controllers and reference plans are involved. |
| Pages 1–2 two-hour retrofit, no digging, live switching and 15 ms decisions | Pending | No installation log, electrical interface review, hardware timing trace, device firmware or approval record. Python timings cannot substantiate this. |
| Page 1 Delhi 950 junctions, 9,036 L liquid fuel and 5,461 kg CNG per day, 2.1 and 8.1 million deaths, transport share of 12% and 2050 trajectory | Pending | No baseline dataset supplied. No conversion to project health effects. Check the specific source year, geography and scope before reuse. |
| Page 1 Navratri, 30 min/km, 12-minute ambulance wait, 50-second queue, interview accounts and 15 expert confirmations | Pending | No time-stamped logs, notes or permissions supplied. Do not name participants in new materials without consent. |
| Pages 1 and 3 procurement, ₹1,790 crore, 400 junctions, 100+ cities, ₹17.8–51.3 lakh comparator and ₹5.6 lakh over five years | Pending | Tender scopes, support periods, supplier quotes, power, spares and maintenance evidence needed. City contract averages cannot establish a unit-price advantage. |
| Pages 2–3 camera and siren accuracy of 92% and 98%, 9.8 to 6.1 minutes, 37.8% reduction, working prototype and online beta | Partially verified | The time ratio rounds to 37.8%. Recordings, denominators, negative cases, sampling conditions and independent reports are absent. A synthetic emergency flag never tests a microphone. |
| Page 3 top-five/top-15 rankings, entry counts, semifinal, ₹10,000 grant and institutional relationships | Pending | Verify with official notices, award letters and explicit permission to describe the relationship. |
| Page 3 patent filing, first-of-kind claims and competitive comparison | Pending | No filing receipt or claim analysis. Prior art overlaps with the approach. See [source notes](reading.md). |
| Page 4 SUMO 1.29, HBEFA4 classes, 45/28/17/4/6 mix, 70/15/15 turns and 85% capacity setting | Verified | [Historic demand source](../archive/flowsmart-sim/vijay/build_vijay.py), [rerun environment](../evidence/legacy/rerun-environment.json). The parameters are in code. Fleet, demand and turns remain assumptions. |
| Page 4 2014 widths, 155 s plan and IRC capacities of 8,397, 11,781, 9,320 and 9,109 PCU/h | Verified | Tables II and IV in the [primary survey](reading.md). Four green times of 34, 30, 48 and 35 s with 2 s amber each. No current survey. |
| Page 4 effective lanes 5, 7, 5, 6 with 11.3% calibration and 12.6% validation error | Simulated | [Calibration replay](../evidence/legacy/capacity-replay.json), [per-approach errors](../evidence/legacy/calibration.csv). These are effective lane counts and simulation-seed splits. |

## Dossier pages 5–6 and Supporting Document A

[Each raw-file mapping](../evidence/legacy/effects.csv) gives the controller labels and means. The [per-run statistics](../evidence/legacy/descriptive.csv), [paired records](../evidence/legacy/pairs.csv), [signed-rank checks](../evidence/legacy/signed-rank.csv) and [analysis source](../flowsmart/legacy.py) support the figures below.

| Claim group | Status | Result and qualification |
|---|---|---|
| Vijay existing, tuned fixed and V3 means | Simulated | Idling 437,718 / 358,326 / 305,586 veh·s. CO₂ 1,220.69 / 1,154.72 / 1,110.25 kg. Mean time loss 69.68 / 60.05 / 53.90 s. Around 7,665 trips per run on average, with matching counts by seed. |
| V3 paired percentages, 20 seeds | Simulated | Idling −30.2% and CO₂ −9.0% vs historical timing. Against tuned fixed, −14.3% and −3.8%. CO₂ lower on 20/20 and 19/20 respectively. [Intervals](../evidence/legacy/summary.md). |
| V3 stress cases, 10 seeds each | Simulated | CO₂ against tuned fixed at light, heavy, surge and +15% demand was −5.7%, −11.7%, −5.5%, −10.6%. Surge versus the original plan was −0.9%, with an interval crossing zero. |
| V2 at Vijay and V1 at the two-phase junction | Simulated | V2 increased idling 17.3% versus original at Vijay. The simplified V1 worst loss was +153.8% versus optimised timing. V2's worst loss was +44.7%. Preserve the seed-22 failure. |
| Single junction V2, 30 pairs | Simulated | −16.7% idling, −3.7% CO₂. Two affected pairs have teleport flags. A cross-street surge gave −64.6% and −35.5% on ten pairs, one affected. At +25% load both intervals crossed zero. Camera misses are simulated dropouts. |
| Coordinated corridor, 30 pairs | Simulated | 3.15 vs 3.64 min, −13.0% ambulance time in paired analysis, 29/30 lower. CO₂ +0.4%, idling +3.3%. Earlier uncoordinated CO₂ +4.3%. Siren priority added 1.5% idling within coordination. |
| Equal clearances, teleports, rejected sublane trial and prior fixes | Partially verified | Matched latest settings, recorded counters and rejected outputs are inspectable. The [run audit](../evidence/legacy/audit.csv) retains all 13 affected records. The history preceding the supplied archive is unavailable. |

## Dossier pages 7–8

| Claim group | Status | Limitation |
|---|---|---|
| Vijay annual 130 / 53 t, 4 windows per day, 300 days | Projected | [Conditional cases](../evidence/legacy/annual-scenarios.csv) give 132.52 / 53.36 t before rebound. The applicable period is unknown. |
| Delhi 14 t idling baseline, 16.2% / 57% reductions, 1.8 / 6.4 t per site, scaling to 3 and 20 sites | Projected | The two historical idle-CO₂ percentages reproduce. The external baseline and representativeness do not. With a 20% rebound the rounded single-site cases scale to 5.4 / 19.2 and 36 / 128 t. See [assumptions](impact.md). |
| Faster buses by 8–12%, improved health, new procurement eligibility up to ₹15 lakh and pilot rollout | Pending | No local causal evidence, approval, eligible entity documentation or confirmed site access. The proposed months and site counts are planning ideas. |
| USD 10,000 proposal | Projected | The line items below add to the stated request. These are proposed allowances, with no award or procurement implied. |

| Proposed research item | USD |
|---|---:|
| Three bench units, cameras, microphones, boards, housings and spares | 4,000 |
| Independent transport evaluation | 1,500 |
| Environmental sensors and calibration | 1,000 |
| Transit and pedestrian modelling | 1,000 |
| Permissions, travel, counts and installation assessment | 800 |
| Filing support if appropriate after review | 700 |
| Contingency | 1,000 |
| **Total** | **10,000** |
