# Is a forecast worth the extra work at a traffic light?

**FlowSmart · FS8.0**  
Aarav Jalan and Darsh Zaveri · Ahmedabad, India  
Research draft for team review · [Brief](executive-brief.pdf) · [Appendix](../docs/appendix.md) · [Run tables](../evidence/standard/results.md)

## Abstract

We tested a traffic signal that chooses how long to stay green using expected arrivals, downstream capacity, estimated idling emissions and the cost of a bad forecast. Thirteen policies faced 300 matched synthetic traffic samples. All 3,900 runs cleared. V8 lowered estimated trip CO₂ by 8.47% relative to tuned fixed timing and 3.52% relative to cyclic pressure. The latter missed a prespecified 5% minimum. A simple vehicle-actuated rule had the lowest mean emissions and person-delay. In a separate 30-pair microscopic comparison under assumed Vijay Cross Road demand, V8 reduced estimated CO₂ by 1.03% relative to deterministic prediction. The evidence supports testing the cheaper rule alongside predictive control. It does not establish field performance.

## 1 · The decision

Imagine a light has already given the main road eight seconds. Three vehicles are still waiting, but the road beyond the junction is almost full. Another green second might move a bus, or it might serve nobody. If a pedestrian and an ambulance are waiting on the side street, the choice has different costs for different people.

Actuation, queue pressure, decentralised scheduling, emission-aware optimisation and siren detection all predate this work. The [literature and patent review](../docs/reading.md) traces those ideas. Our contribution is an inspectable comparison of a small risk-sensitive search with less complicated alternatives. We can replay exactly which inputs it saw and count losses on the same traffic. The system needs no network service to run these experiments.

## 2 · What the historical evidence establishes

The archived V3 study used published saturation flows and a four-phase timing plan at Vijay Cross Road. It estimated 9.0% lower CO₂ than the historical plan but 3.8% lower than its tuned fixed alternative. At a different five-signal corridor, the earlier coordinated controller reduced simulated ambulance time by 13.0% while raising CO₂ by 0.4%. These are useful examples of why baseline choice and outcome choice matter. Neither number is a V8 result.

The survey was made in 2014. The calibration used effective lanes to approximate heterogeneous discharge. Validation here means new simulation seeds against the same published targets. The 12.60% mean absolute percentage error hides 25.87% underprediction on Gurukul and 22.70% on Commerce College. A bias in capacity can change which controller wins. The model cannot be called conservative for every method.

![Capacity errors by approach](../evidence/standard/figures/capacity.svg)

The [archival review](../docs/archive.md) includes the failed sublane calibration, mismatched clearance settings, and corrected counters. Thirteen archived junction records reported teleport starts. We retained their results and identified the affected pairs.

## 3 · Model and experiments

Each second the queue simulator admits vehicles to finite links. At a stop line, service cannot exceed the available queue, saturation allowance or downstream space. Waiting outside a full entry link counts toward delay and idling. A trip has a fixed moving component and accumulates waiting across its route. The [network definitions](../docs/networks.md) include a two-phase junction, unequal four-phase junction, five-signal corridor and directed grid.

![Four test layouts](../assets/networks.svg)

The controller asks how much queue remains after a candidate green, then evaluates later greens over 80 or 160 seconds. It considers a central arrival estimate and two opposing deviations. With probabilities ½, ¼ and ¼ the worst quarter of modelled cost equals the largest scenario cost. V8 minimises the mean plus a weight on that upper tail. The forecast cost uses an idle-rate proxy alongside person waiting, spillback and priority terms. Those weights express design preferences. They are not a price on human time or carbon. The [equations and example](../docs/control.md) show a decision that changes with risk aversion.

The common signal clock limits service to 8–36 s and provides four seconds of clearance before the next phase. Actuation can respond each second after its minimum. V8 chooses once at phase start. That timing advantage is part of the benchmark. Pedestrian and cycle requests are abstract crossing calls. Emergency flags influence some decisions without forcing a pre-emption. Vehicle waits need not be bounded in a blocked network.

### Design and data split

We fixed the [analysis plan](../docs/preregistration.md) before the evaluation. For each tunable family we examined three choices on 24 development samples, using one common score of 60% relative CO₂ and 40% relative person-delay. The fixed search used three joint schedules, including offset candidates on the corridor. This small search could miss better schedules. Selection proceeded sequentially, with the chosen fixed template and predictive gain shared downstream. A 24-sample validation pass preceded the frozen evaluation. [All choices](../evidence/development/scores.csv) are public.

The timed pilot favoured the standard design within the 30-minute local budget. It spans four layouts, five traffic patterns, three sensor conditions and five independently seeded tapes per combination. The grid and blocked regime were excluded from tuning. In all, each policy faced 100,548 scheduled vehicle trips. The regime frequencies are intentional stress weights. Each of the 60 combinations has equal influence. For baseline B we averaged 100 × (V8 − B) / B within each cell and then across cells. The primary intervals use 2,000 within-cell bootstrap replicates. They cover random variation under this design only. The five observations in a cell are insufficient for precise conditional tail probabilities.

## 4 · Results

| Primary baseline | Mean CO₂ difference per run | Mean paired change, 95% interval | Person-delay change |
|---|---:|---:|---:|
| Tuned fixed | −3.21 kg | −8.47% [−9.23, −7.74] | −12.21% |
| Cyclic pressure | −0.79 kg | −3.52% [−4.17, −2.88] | −6.49% |

The rule required the upper CO₂ limit below −5% for both baselines, mean person-delay no more than 5% worse and complete runs. The pressure contrast failed the effect-size requirement. The intervals cannot be used to claim practical equivalence.

![Mean CO₂ change by baseline](../evidence/standard/figures/results.svg)

### A stronger alternative

Actuated control used 20.15 kg per run on average against V8's 21.75 kg. The mean within-tape V8 increase was 7.99%. Actuation also had the lowest mean person-delay, 25,614 person-seconds versus 28,981. A detector that can stop extending a green when its queue disappears has a plausible advantage under short bursts. Our experiment cannot separate that explanation from the simplifying assumption that a trip saves fuel only when it waits less. The tuned fixed plan gave the lowest mean ambulance time, 61.8 s versus V8's 84.2 s. The benchmark provides no general emergency-response advantage for V8.

![CO₂ and person-delay](../evidence/standard/figures/pareto.svg)

### Stress and failure cases

The mean difference against pressure moved from −5.35% with ideal detection to −3.19% with noisy detection and −2.01% with outages. It was +0.70% on the withheld grid and +0.88% under blockage. The largest CO₂ loss was **+20.44%** on the noisy blocked four-phase tape 452556. V8 logged 145 vehicle waits above 180 s across the 300 samples. A chance to serve every phase does not ensure a short wait for every vehicle.

Risk weighting did not consistently reduce tail loss. Against pressure, the worst loss fell from +25.79% for deterministic coordination to +20.44% for V8, but the 95th percentile rose from +9.48% to +10.61%. The exploratory robustness criterion required both to improve.

![Worst-tail comparison](../evidence/standard/figures/tail.svg)
![Effects across scenarios](../evidence/standard/figures/regimes.svg)

### Which components helped?

Across the same tapes, V8's mean paired CO₂ changes were −1.60% against deterministic local prediction, −1.28% against the local environmental variant, −0.11% against deterministic coordination and −0.70% against risk control without the environmental weight. These small changes do not isolate independent main effects. Messages and risk can change the next observation by changing the signal.

For the [two networked layouts](../evidence/standard/coordination.csv), adding upstream rates to local risk control changed paired CO₂ by −2.51%, person-delay by −4.99%, mean bus wait by −5.56% and the worst phase's average wait by −5.02%. Paired relative ambulance time rose 1.42% even though the absolute difference averaged −4.77 s. Percentage changes place greater weight on short baseline trips. Cycle waiting rose 1.41% and pedestrian waiting fell 0.12% in the paired relative analysis. The crossing model omits physical crossing times. No safety claim follows.

On the [separate sensitivity samples](../evidence/standard/sensitivity.csv), V8 versus pressure ranged from −0.92% CO₂ with a larger bus share to −3.12% with a 20% electric share. Weighting the expected scenarios alone gave −4.05% against −2.95% at the frozen risk weight. This is a reason to investigate simpler objectives on new data. No weights were changed after the evaluation.

The confidence-based selector's worst gap to the best of fixed, pressure and V8 in hindsight was 47.11%, versus 28.29% for V8 alone. Its active policies share a predictive gain and lack fixed progression offsets. It pays a dwell-time restriction but has no explicit switching energy charge. The hindsight comparison never informs a live decision.

## 5 · A second test with SUMO

In the [two-seed pilot](../evidence/vijay/summary.md) the simpler deterministic predictor beat V8 both times. We kept those results and ran the unchanged settings on 30 new tapes. Each contained five minutes of arrivals at 70% of the historical model's capacity-scaled demand. All four policies served the same 15,710 scheduled trips. No collisions or teleports were recorded. Pressure triggered one emergency braking warning. Actuation was added in a separate post hoc comparison.

| V8 vs deterministic prediction | Mean paired change | 95% paired t interval |
|---|---:|---:|
| Trip CO₂ | −1.03% | −1.59% to −0.47% |
| Person-delay | −3.34% | −5.60% to −1.09% |
| NOₓ | −0.40% | −1.72% to +0.92% |
| Tailpipe PMx | −0.99% | −1.89% to −0.10% |

V8 had lower CO₂ in 23 of 30 pairs. The highest increase was 1.36% on seed 807223. These [exploratory results](../evidence/vijay30/summary.md) use one historical layout, clean observations and different parameters from the queue study. We do not pool the two experiments. The [methods](../docs/vijay-check.md) specify the common clock and route files.

We also replayed decisions against the next SUMO queue snapshot. The [one-step check](../evidence/vijay30/queue-check.csv) found mean absolute errors of 1.16 vehicles for V8 and 1.23 for deterministic prediction. Each predicts the next recorded phase start, including the clearance, using its central arrival estimate and current saturation. The samples and decision horizons differ by controller. These errors do not validate a full horizon, a camera or field conditions. A [separate arrival forecast study](../docs/forecast.md) shows why pooled coverage obscures failures in oscillating traffic.

### A different answer for actuation

After seeing the queue results, we added [gap-based actuation](../evidence/vijay-actuated/summary.md) to the same 30 SUMO tapes with the two-second gap chosen in the synthetic search. V8 averaged **1.46% less CO₂** (95% paired t interval −2.37% to −0.55%), with a lower value on 24 tapes and a worst increase of 5.09%. Person-delay averaged 5.53% lower. The order reverses relative to the queue study. Layout, sensing, tuning, physical discharge and speed-dependent emissions all differ. No single change can explain the reversal from these results. Reusing these tapes to investigate a new question makes the comparison exploratory.

## 6 · Implications and next test

The evidence favours keeping actuation as a serious candidate. Compare it on new SUMO tapes beside a larger fixed search and both predictors. Match the frequency at which they may revise decisions. Collect classified counts before re-estimating fleet composition or demand. Include storms, mixed two-wheeler filtering, pedestrians and physical blocking that the queue study simplifies.

No current site counts, operational approvals, certified failover, measured hardware accuracy, installation cost or ambient pollution effects are established here. The [field and bench plan](../docs/validation.md) separates those gates. The proposed USD 10,000 [budget](../docs/claims.md) prioritises equipment and independent evaluation. The [impact note](../docs/impact.md) keeps conditional annual arithmetic apart from measurements.

**Reproduction.** The [technical appendix](../docs/appendix.md) defines metrics and input files. The [execution guide](../docs/reproduce.md) provides Windows and Unix commands. The generated [results chapter](../evidence/standard/results.md) includes runtime, decision latency, non-dominated policies, all baselines and tails. [References and prior art](../docs/reading.md) link to the survey, original research, patents and simulator documentation.
