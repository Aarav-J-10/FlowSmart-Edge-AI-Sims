# Signal replay

Extract the repository, then open [index.html](index.html) in a recent browser. Keep the HTML, CSS and JavaScript files together. The viewer works offline. No installation or connection to a signal is involved.

![Example of the recorded side-by-side replay](preview.png)

## Try one comparison

1. Choose the five-signal corridor, a demand surge and noisy sensing. Start with V8 in A and cyclic pressure in B.
2. Press play or step between recorded samples. The replay opens partway through the input period so queues are visible. Drag the timeline fully left for the start.
3. Select a junction on either map. Compare the simulated queue with the detector estimate. A dash with zero confidence marks a missing reading.
4. Change the chart from estimated CO₂ to mean trip time. The endpoint shown below it uses A minus B. The percentage divides that difference by B. A negative CO₂ difference means A emitted less in this model on this particular tape.
5. Expand **Run IDs and demand fingerprints** to inspect the full input hashes or download both time series as a CSV.

The menus list only recorded combinations. The [replay builder](../flowsmart/study.py) takes the first manifest seed for each included network, demand pattern and detector condition. It uses the same tape across the five displayed methods. The benchmark covers more seeds and methods. A single replay cannot establish the average effect.

## What the display counts

| Display | Interpretation |
| --- | --- |
| Clock | Minutes and seconds. The [queue simulator](../flowsmart/simulate.py) samples every four seconds and once at the end. A finished run holds its last sample. |
| Arrows | The green movement group. Amber covers the clearance interval, an initial offset or the terminal frame. |
| Blue marks | On-link vehicles waiting for service. A phase shows up to 12 marks. Junction labels and the table show uncapped counts. Vehicles waiting outside the modelled link are excluded from this display. |
| White dots | Schematic departures between adjacent samples, derived from changes in cumulative phase counts. Individual trajectories, turns and exact departure times are unavailable. |
| Completed | Trips that have cleared their last link. One vehicle can contribute several junction departures to the **Passed** column. |
| Mean trip | Mean elapsed seconds for completed vehicle trips, including waiting to enter. While demand is clearing, the two controllers may have completed different trips. |
| Estimated CO₂ | Kilograms of simulated tailpipe CO₂ booked when a vehicle leaves a queue, including the preceding wait and its next moving leg. The queue model uses [SUMO HBEFA4 rates](../configs/factors.json) sampled at idle and 10 m/s, with zero acceleration and grade. Compare finished totals. The archive's microscopic runs are a separate experiment. |

## Check the evidence

Run these from the repository root for the standard study. Use `full` instead if the traces came from the full study.

```sh
python dashboard/check.py standard
python dashboard/check.py standard --rerun
```

The first command parses the data assignment as JSON, matches run IDs, settings and demand hashes against the recorded study, and checks time, capacities, cumulative counts and endpoints. The second also regenerates all displayed samples from the frozen settings and compares them in memory. Neither command rewrites evidence. Runtime measurements are excluded from this equality check.
