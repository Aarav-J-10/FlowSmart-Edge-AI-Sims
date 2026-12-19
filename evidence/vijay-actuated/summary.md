# The actuated comparison came later

After seeing the [synthetic benchmark](../standard/results.md), we added one detector-based policy to the [microscopic check](../../docs/vijay-check.md). Its two-second gap came from the [synthetic development search](../development/freeze.json). No SUMO runs were used to choose that gap. The 30 tapes had already been evaluated, so this comparison is exploratory.

**V8 emitted 1.46% less simulated CO₂ on average than actuated control**, measured by the mean of paired percentage changes. V8 was lower on 24 of 30 tapes. Seed 807205 illustrates the risk of relying on that average. V8 produced 5.09% more CO₂ and 19.81% more person delay on that tape. The idling interval spans both improvements and increases.

| Metric | V8 mean | Actuated mean | Paired change [95% CI] | V8 lower | Worst change (seed) |
|---|---:|---:|---:|---:|---:|
| co2_kg | 65.27 | 66.28 | -1.46% [-2.37, -0.55] | 24/30 | +5.09% (807205) |
| person_delay_s | 44,225.42 | 47,136.88 | -5.53% [-9.14, -1.93] | 25/30 | +19.81% (807205) |
| idle_veh_s | 13,479.07 | 13,550.30 | -0.31% [-3.76, +3.14] | 15/30 | +21.14% (807205) |
| idle_co2_kg | 13.27 | 13.35 | -0.26% [-4.18, +3.65] | 17/30 | +29.16% (807205) |
| nox_g | 128.35 | 133.05 | -3.30% [-5.04, -1.56] | 23/30 | +7.12% (807205) |
| pmx_g | 12.26 | 12.62 | -2.72% [-3.94, -1.50] | 25/30 | +4.31% (807205) |
| fuel_kg | 21.07 | 21.39 | -1.46% [-2.37, -0.55] | 24/30 | +5.09% (807205) |
| departure_delay_s | 51.90 | 54.90 | -1.23% [-11.92, +9.47] | 17/30 | +63.27% (807213) |
| time_loss_s | 18,543.50 | 19,047.07 | -2.52% [-5.24, +0.21] | 20/30 | +13.64% (807205) |

The [actuated adapter](../../scripts/vijay_actuated.py) reads the same route files, topology, signals, detector inputs and trip metrics as the [earlier V8 runs](../vijay30/results.csv). Both start at University, cycle through the four arms and use 8–36 s greens, 3 s amber and 1 s all-red. The actuated policy polls the queue once a second starting at the end of its minimum green. It extends when a vehicle is queuing or was present at the preceding poll, subject to remaining exit storage and the duration cap. V8 commits to a duration at phase start. This difference gives actuation more frequent decision opportunities.

All 30 actuated runs completed the same 15,710 trips with no recorded collision or teleport. Means include the drain after the five-minute arrival period. Intervals use the sample standard deviation of 30 paired percentage changes and 29 degrees of freedom, without multiplicity correction. They do not measure field uncertainty.

Inspect [run totals](results.csv), [paired differences](paired.csv), [input hashes](config.json) and the [extension log](decisions.json). Reproduce from the repository root with the pinned environment and an unused destination.

```sh
python scripts/vijay_actuated.py --output runs/actuated-check
python scripts/actuated_stats.py --input runs/actuated-check
```
