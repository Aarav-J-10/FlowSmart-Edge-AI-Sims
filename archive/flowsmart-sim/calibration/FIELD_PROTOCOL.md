# Field calibration protocol (one Ahmedabad junction)

**Goal:** replace the synthetic demand, geometry and fleet mix with measurements, then re-run the study as a *calibrated* simulation.

1. **Permission and safety.** Film from a pavement or a shop's first floor with the owner's permission. Never stand in the carriageway. Tell the local traffic police chowki what you are doing.
2. **Survey** (`junction_survey_template.csv`): lanes per approach, approach lengths, and the signal's current cycle and green times. Stopwatch 5 cycles and average them.
3. **Video:** record the evening peak (18:00-19:00) on 3 weekdays, one camera per pair of approaches, with timestamps on.
4. **Classified counts** (`count_sheet_template.csv`): from the video, count vehicles per 15 minutes by approach, movement (straight, left, right) and class (two-wheeler, car, auto, bus, LCV). Two people count the same 15 minutes independently, and you report agreement.
5. **Validation targets:** mean queue per approach (vehicles behind the stop line, sampled every 30 s) and total idle time (vehicle-seconds) for one hour.
6. **Build demand:** `python calibrate_from_counts.py counts.csv calibrated.rou.xml`, and set lanes and lengths in `build_nets.py`.
7. **Calibrate:** run the existing signal plan in SUMO and adjust only driver parameters (minGap, sigma, accel) until hourly flows match (GEH < 5) and mean queues are within ±15%. Record the final values.
8. **Re-run** fixed (as observed), fixed (optimised) and FlowSmart on the calibrated model, and report it as a calibrated simulation of [junction, dates].
