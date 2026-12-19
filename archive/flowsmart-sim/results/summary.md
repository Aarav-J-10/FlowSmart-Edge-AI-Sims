## A. Single junction, 1-hour peak (30 test seeds; mean ± SD)

| Metric | Existing fixed | Tuned fixed | FlowSmart |
|---|---|---|---|
| Idling (vehicle-s) | 108,118.7 ± 19,095.7 | 70,061.9 ± 13,628.1 | 49,028.2 ± 19,452.6 |
| Idling CO2 (kg) | 107.3 ± 21.1 | 69.5 ± 14.5 | 48.9 ± 19.2 |
| Total CO2 (kg) | 322.1 ± 33.4 | 271.5 ± 24.5 | 247.4 ± 30.2 |
| Trips completed | 1,915.3 ± 41.6 | 1,915.3 ± 41.6 | 1,915.3 ± 41.6 |
| Vehicles removed (teleports) | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 |
| Entry delay (vehicle-s) | 1,109.7 ± 464.9 | 1,026.1 ± 30.3 | 1,026.0 ± 30.4 |
| Mean delay per trip (s) | 78.7 ± 12.9 | 53.3 ± 9.1 | 40.9 ± 13.6 |
| Vehicles in network at 60 min | 63.1 ± 14.7 | 39.6 ± 9.6 | 32.0 ± 7.4 |
| Stopped vehicles at 60 min | 46.6 ± 12.7 | 22.3 ± 8.9 | 6.0 ± 3.8 |
| Vehicles waiting to enter at 60 min | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 |

### FlowSmart vs baselines (paired % change, 95% CI)

| Baseline | Metric | Mean | SD | 95% CI | Better runs | p (t-test) | p (Wilcoxon) |
|---|---|---|---|---|---|---|---|
| fixed_equal | idle_veh_s | -54.6% | 16.3 | [-60.7, -48.5] | 29/30 | 7.3e-16 | 3.7e-09 |
| fixed_equal | idle_co2_kg | -54.3% | 16.6 | [-60.5, -48.1] | 29/30 | 2.4e-15 | 3.7e-09 |
| fixed_equal | co2_kg | -22.9% | 8.3 | [-26.0, -19.8] | 29/30 | 4.6e-14 | 5.6e-09 |
| fixed_equal | fuel_kg | -22.9% | 8.3 | [-26.0, -19.8] | 29/30 | 4.6e-14 | 5.6e-09 |
| fixed_equal | mean_timeloss | -47.7% | 16.3 | [-53.8, -41.6] | 29/30 | 1.8e-14 | 5.6e-09 |
| fixed_tuned | idle_veh_s | -29.1% | 31.0 | [-40.7, -17.5] | 29/30 | 2.0e-06 | 3.8e-06 |
| fixed_tuned | idle_co2_kg | -28.6% | 31.3 | [-40.3, -16.9] | 29/30 | 2.0e-06 | 3.8e-06 |
| fixed_tuned | co2_kg | -8.7% | 9.9 | [-12.4, -5.0] | 28/30 | 2.7e-05 | 4.4e-06 |
| fixed_tuned | fuel_kg | -8.7% | 9.9 | [-12.4, -5.0] | 28/30 | 2.7e-05 | 4.4e-06 |
| fixed_tuned | mean_timeloss | -22.2% | 28.7 | [-32.9, -11.4] | 28/30 | 3.3e-05 | 4.4e-06 |

## B. Ambulance corridor (30 test seeds)

| Controller | Ambulance time (min) | Trips completed | Teleports |
|---|---|---|---|
| fixed_equal | 5.92 ± 0.46 | 2,229 | 0 |
| fixed_tuned | 5.05 ± 0.44 | 2,229 | 0 |
| flowsmart_no_siren | 3.95 ± 0.29 | 2,229 | 0 |
| flowsmart_priority | 3.27 ± 0.18 | 2,229 | 0 |

| FlowSmart + siren vs | Metric | Mean | 95% CI | Better runs | p (Wilcoxon) |
|---|---|---|---|---|---|
| fixed_equal | amb_min | -44.5% | [-46.3, -42.7] | 30/30 | 1.7e-06 |
| fixed_equal | idle_veh_s | -76.8% | [-77.4, -76.1] | 30/30 | 1.9e-09 |
| fixed_equal | co2_kg | -17.4% | [-17.7, -17.0] | 30/30 | 1.9e-09 |
| fixed_tuned | amb_min | -34.7% | [-37.2, -32.2] | 30/30 | 1.7e-06 |
| fixed_tuned | idle_veh_s | -69.0% | [-70.0, -68.1] | 30/30 | 1.9e-09 |
| fixed_tuned | co2_kg | -11.1% | [-11.4, -10.8] | 30/30 | 1.9e-09 |
| flowsmart_no_siren | amb_min | -16.9% | [-19.1, -14.8] | 30/30 | 1.7e-06 |
| flowsmart_no_siren | idle_veh_s | 2.4% | [-0.1, 4.8] | 11/30 | 1.0e-01 |
| flowsmart_no_siren | co2_kg | -0.2% | [-0.4, 0.0] | 21/30 | 4.3e-02 |

## C. Robustness vs tuned fixed timer (10 seeds each)

| Test | Idling change [95% CI] | Total CO2 change [95% CI] | Better runs (idling) |
|---|---|---|---|
| demand x0.75 | -48.9% [-52.7, -45.2] | -7.9% [-9.0, -6.9] | 10/10 |
| demand x1.25 | -4.1% [-8.6, 0.4] | -0.3% [-3.0, 2.5] | 8/10 |
| camera misses 10% | -28.2% [-40.5, -15.9] | -7.4% [-11.5, -3.4] | 9/10 |
| camera misses 20% | -27.6% [-38.2, -17.1] | -6.6% [-10.1, -3.1] | 9/10 |
| autos as 2W emission class | -33.0% [-43.0, -23.0] | -8.3% [-12.1, -4.4] | 10/10 |
