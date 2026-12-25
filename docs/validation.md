# What it would take to leave simulation

**Current status** · Offline simulation and file replay. No permission, partner, equipment performance or road approval is presumed. The repository does not drive a signal.

## 1 · Replace assumptions with local observations

Arrange permission with the site owner and responsible authority. Agree on a safe observation point and privacy plan. Start with manual, anonymous tallies where feasible. Record the study ID, authorised period, weather, unusual events and data custodian. Keep permission records and personal information outside this public repository.

Use the original [junction survey](../archive/flowsmart-sim/calibration/junction_survey_template.csv) and [classified-count sheet](../archive/flowsmart-sim/calibration/count_sheet_template.csv) alongside [the new interval log](../configs/observation-template.csv). Record both weekday and weekend peaks and off-peak periods on different days. Count by class, approach and turn in 15-minute windows. Separately record queue length every 30 s, discharge headways during saturated greens, the phase sequence, observed setbacks, stop-line blocking, pedestrian clearance, cycle crossings and bus occupancy ranges. Two observers should independently count the same windows to estimate disagreement.

Before fitting anything, assign entire days to calibration or validation. Preserve an unseen period for each regime. Check missing timestamps, impossible totals and disagreements. Keep unknown values empty, never convert them to zero. Measure physical lanes separately from effective simulation lanes. Compare turning shares, discharge and queue lengths by approach. Report volume-weighted and unweighted error, travel times and residual queues, and identify the worst approach. The historic converter targets a different network. Write an approach mapping and validate class totals before importing new observations into Vijay.

Keep raw video and audio out of version control. If recording is authorised and necessary, limit the field of view and duration. Avoid faces, number plates, conversation and persistent IDs. Document consent, access, redaction and deletion dates. Publish aggregate counts after a privacy review.

## 2 · Test an isolated prototype

Use a disconnected bench emulator. Replay synthetic or authorised inputs. Test active sirens, silence, music, horns, partial views, rain, glare, blocked exits, packet loss, clock drift, resets and missing power. Define positive events, lead time and false positives per hour before scoring. For each class, keep true positives, false positives and false negatives, with confidence intervals by recording session. A single percentage without denominators is inadequate.

In [the bench log](../configs/bench-template.csv), measure capture-to-emulator latency at p50, p95, p99 and maximum, missed deadlines, power, peak memory, recovery and trace differences. Compare every transition against the simulator. A mismatch, conflicting movement, missed clearance or failed fallback stops the bench test. Correct the defect and collect new evaluation sessions. This gate is untested.

## 3 · Independent review and further permissions

A qualified transport engineer needs to verify movement conflicts, pedestrian clearance, fallback and controller cabinet compatibility independently. A human reviewer should use [the replication checklist](../CONTRIBUTING.md). After suitable permissions, an observational shadow study could log proposals without writing to any field equipment. Equipment integration or public control would require a separate, independently reviewed safety case, explicit approval and an authorised operator. No step here authorises road operation.

A credible air-quality study needs its own protocol for weather, background concentrations, traffic changes, control locations and missing observations. Separate measured exposure from modelled tailpipe grams. No health, deployment or citywide benefit should be inferred from these simulations.
