# Recalculating the archived experiments

Across 1,080 simulation records, 0 reached the time cap and 13 reported at least one teleport. These include earlier experiments and repeated settings. The paired results below retain every scheduled seed, including affected runs.

A negative change means the candidate had a smaller value. Brackets give the paired 95% t interval across simulation seeds. Counts in the last column identify pairs where either run teleported a vehicle. They qualify the evidence even if both trip counts match.

See the [audit notes](../../docs/archive.md), [run checks](audit.csv), [raw group means](descriptive.csv), [file and label mapping](effects.csv) and [seed differences](pairs.csv).

## Vijay

| Comparison | Measure | Candidate | Reference | Mean change [95% CI] | Lower | Pairs with teleports |
|---|---|---:|---:|---:|---:|---:|
| split_ad vs existing | Idling (veh·s) | 305,586.15 | 437,717.85 | -30.2% [-32.1, -28.3] | 20/20 | 0 |
| split_ad vs existing | CO₂ (kg) | 1,110.25 | 1,220.69 | -9.0% [-10.0, -8.1] | 20/20 | 0 |
| split_ad vs existing | Mean time loss (s) | 53.90 | 69.68 | -22.6% [-24.5, -20.7] | 20/20 | 0 |
| split_ad vs fixed2s_opt | Idling (veh·s) | 305,586.15 | 358,326.00 | -14.3% [-17.3, -11.3] | 20/20 | 0 |
| split_ad vs fixed2s_opt | CO₂ (kg) | 1,110.25 | 1,154.72 | -3.8% [-5.1, -2.5] | 19/20 | 0 |
| split_ad vs fixed2s_opt | Mean time loss (s) | 53.90 | 60.05 | -9.9% [-12.7, -7.0] | 19/20 | 0 |
| split vs fixed2s_opt | Idling (veh·s) | 306,311.80 | 358,326.00 | -14.2% [-17.1, -11.2] | 20/20 | 0 |
| split vs fixed2s_opt | CO₂ (kg) | 1,112.51 | 1,154.72 | -3.6% [-4.9, -2.3] | 18/20 | 0 |
| split vs fixed2s_opt | Mean time loss (s) | 54.16 | 60.05 | -9.5% [-12.3, -6.6] | 19/20 | 0 |
| fixed2s_opt vs existing | Idling (veh·s) | 358,326.00 | 437,717.85 | -18.3% [-20.8, -15.7] | 20/20 | 0 |
| fixed2s_opt vs existing | CO₂ (kg) | 1,154.72 | 1,220.69 | -5.4% [-6.6, -4.3] | 20/20 | 0 |
| fixed2s_opt vs existing | Mean time loss (s) | 60.05 | 69.68 | -13.9% [-16.3, -11.5] | 20/20 | 0 |
| flowsmart2_2s vs existing | Idling (veh·s) | 512,090.05 | 437,717.85 | +17.3% [+13.8, +20.8] | 1/20 | 0 |
| flowsmart2_2s vs existing | CO₂ (kg) | 1,289.18 | 1,220.69 | +5.7% [+4.2, +7.1] | 1/20 | 0 |
| flowsmart2_2s vs existing | Mean time loss (s) | 79.22 | 69.68 | +13.9% [+10.8, +17.1] | 1/20 | 0 |
| X0.7 split_ad vs fixed2s_opt | Idling (veh·s) | 157,546.00 | 207,233.20 | -23.9% [-25.5, -22.3] | 10/10 | 0 |
| X0.7 split_ad vs fixed2s_opt | CO₂ (kg) | 783.70 | 831.08 | -5.7% [-6.4, -5.0] | 10/10 | 0 |
| X0.7 split_ad vs existing | Idling (veh·s) | 157,546.00 | 309,542.10 | -49.1% [-50.5, -47.8] | 10/10 | 0 |
| X0.7 split_ad vs existing | CO₂ (kg) | 783.70 | 934.85 | -16.2% [-16.8, -15.5] | 10/10 | 0 |
| X0.95 split_ad vs fixed2s_opt | Idling (veh·s) | 529,664.30 | 689,132.80 | -23.0% [-28.3, -17.7] | 10/10 | 0 |
| X0.95 split_ad vs fixed2s_opt | CO₂ (kg) | 1,472.30 | 1,666.96 | -11.7% [-14.4, -8.9] | 10/10 | 0 |
| X0.95 split_ad vs existing | Idling (veh·s) | 529,664.30 | 654,295.00 | -19.0% [-24.1, -14.0] | 10/10 | 0 |
| X0.95 split_ad vs existing | CO₂ (kg) | 1,472.30 | 1,576.65 | -6.6% [-9.1, -4.1] | 9/10 | 0 |
| patternsurge_C split_ad vs fixed2s_opt | Idling (veh·s) | 544,710.50 | 614,352.30 | -10.9% [-14.5, -7.3] | 10/10 | 0 |
| patternsurge_C split_ad vs fixed2s_opt | CO₂ (kg) | 1,482.88 | 1,571.08 | -5.5% [-7.5, -3.5] | 10/10 | 0 |
| patternsurge_C split_ad vs existing | Idling (veh·s) | 544,710.50 | 590,249.60 | -7.7% [-11.6, -3.7] | 9/10 | 0 |
| patternsurge_C split_ad vs existing | CO₂ (kg) | 1,482.88 | 1,496.08 | -0.9% [-2.6, +0.9] | 7/10 | 0 |
| scale1.15 split_ad vs fixed2s_opt | Idling (veh·s) | 644,640.90 | 801,657.90 | -19.3% [-24.2, -14.4] | 10/10 | 0 |
| scale1.15 split_ad vs fixed2s_opt | CO₂ (kg) | 1,637.00 | 1,834.70 | -10.6% [-13.5, -7.8] | 10/10 | 0 |
| scale1.15 split_ad vs existing | Idling (veh·s) | 644,640.90 | 732,382.60 | -12.0% [-16.6, -7.3] | 10/10 | 0 |
| scale1.15 split_ad vs existing | CO₂ (kg) | 1,637.00 | 1,690.80 | -3.2% [-5.5, -0.8] | 8/10 | 0 |

## Junction

| Comparison | Measure | Candidate | Reference | Mean change [95% CI] | Lower | Pairs with teleports |
|---|---|---:|---:|---:|---:|---:|
| A v2 vs optimised | Idling (veh·s) | 45,977.43 | 56,544.23 | -16.7% [-24.3, -9.1] | 25/30 | 2 |
| A v2 vs optimised | CO₂ (kg) | 243.58 | 253.72 | -3.7% [-6.3, -1.1] | 23/30 | 2 |
| A v2 vs optimised | Mean time loss (s) | 38.69 | 44.68 | -11.7% [-18.4, -5.0] | 24/30 | 2 |
| A v1 vs optimised | Idling (veh·s) | 49,028.17 | 56,544.23 | -11.4% [-24.9, +2.0] | 26/30 | 2 |
| A v1 vs optimised | CO₂ (kg) | 247.41 | 253.72 | -2.3% [-6.2, +1.6] | 23/30 | 2 |
| A v1 vs optimised | Mean time loss (s) | 40.92 | 44.68 | -6.8% [-18.7, +5.2] | 24/30 | 2 |
| rob cross_surge | Idling (veh·s) | 68,077.50 | 194,340.10 | -64.6% [-69.8, -59.3] | 10/10 | 1 |
| rob cross_surge | CO₂ (kg) | 295.85 | 459.69 | -35.5% [-39.8, -31.2] | 10/10 | 1 |
| rob reverse_peak | Idling (veh·s) | 47,205.30 | 55,645.40 | -12.0% [-27.3, +3.3] | 8/10 | 2 |
| rob reverse_peak | CO₂ (kg) | 244.02 | 252.39 | -2.8% [-8.1, +2.5] | 6/10 | 2 |
| rob demand x0.75 | Idling (veh·s) | 12,297.50 | 17,476.90 | -29.4% [-36.0, -22.7] | 10/10 | 0 |
| rob demand x0.75 | CO₂ (kg) | 146.10 | 150.28 | -2.8% [-4.3, -1.4] | 9/10 | 0 |
| rob demand x1.25 | Idling (veh·s) | 180,679.80 | 188,848.90 | -2.4% [-17.8, +13.1] | 7/10 | 2 |
| rob demand x1.25 | CO₂ (kg) | 488.13 | 491.60 | -0.2% [-8.1, +7.7] | 5/10 | 2 |
| rob autos as 2W class | Idling (veh·s) | 42,688.60 | 58,142.10 | -25.6% [-36.0, -15.3] | 9/10 | 0 |
| rob autos as 2W class | CO₂ (kg) | 201.61 | 214.50 | -5.9% [-9.3, -2.5] | 9/10 | 0 |
| rob fleet 60% 2W | Idling (veh·s) | 42,037.00 | 48,621.70 | -14.2% [-28.8, +0.5] | 9/10 | 1 |
| rob fleet 60% 2W | CO₂ (kg) | 190.87 | 194.81 | -2.2% [-6.7, +2.3] | 8/10 | 1 |
| rob camera miss 10% | Idling (veh·s) | 50,879.00 | 58,142.10 | -13.1% [-28.8, +2.6] | 8/10 | 1 |
| rob camera miss 10% | CO₂ (kg) | 248.54 | 253.92 | -2.2% [-7.3, +2.9] | 7/10 | 1 |
| rob camera miss 20% | Idling (veh·s) | 50,075.10 | 58,142.10 | -12.1% [-26.7, +2.4] | 8/10 | 0 |
| rob camera miss 20% | CO₂ (kg) | 247.58 | 253.92 | -2.3% [-6.7, +2.2] | 8/10 | 0 |
| A v2 vs optimised | Idling CO₂ (kg) | 45.82 | 55.89 | -16.2% [-23.9, -8.5] | 24/30 | 2 |
| A v2 vs optimised | Fuel (kg) | 78.62 | 81.89 | -3.7% [-6.3, -1.1] | 23/30 | 2 |
| A v2 vs equal | Idling CO₂ (kg) | 45.82 | 107.33 | -57.1% [-60.6, -53.7] | 30/30 | 1 |
| A v2 vs equal | Fuel (kg) | 78.62 | 103.98 | -24.1% [-26.1, -22.0] | 30/30 | 1 |

## Corridor

| Comparison | Measure | Candidate | Reference | Mean change [95% CI] | Lower | Pairs with teleports |
|---|---|---:|---:|---:|---:|---:|
| B coord vs greenwave | Ambulance (min) | 3.15 | 3.64 | -13.0% [-15.9, -10.0] | 29/30 | 0 |
| B coord vs greenwave | Idling (veh·s) | 27,134.13 | 26,260.70 | +3.3% [+2.2, +4.5] | 3/30 | 0 |
| B coord vs greenwave | CO₂ (kg) | 445.05 | 443.34 | +0.4% [+0.2, +0.6] | 6/30 | 0 |
| B siren cost | Idling (veh·s) | 27,134.13 | 26,739.90 | +1.5% [+0.7, +2.2] | 4/30 | 0 |
| B siren cost | CO₂ (kg) | 445.05 | 444.46 | +0.1% [+0.0, +0.2] | 7/30 | 0 |
| B surge coord vs greenwave | Ambulance (min) | 3.19 | 3.56 | -9.8% [-16.9, -2.6] | 9/10 | 0 |
| B surge coord vs greenwave | Idling (veh·s) | 37,994.70 | 36,254.60 | +4.8% [+2.6, +6.9] | 1/10 | 0 |
| B surge coord vs greenwave | CO₂ (kg) | 532.06 | 531.31 | +0.1% [-0.2, +0.5] | 4/10 | 0 |
| B priority vs greenwave | Ambulance (min) | 3.27 | 3.64 | -9.8% [-12.7, -6.8] | 26/30 | 0 |
| B priority vs greenwave | Idling (veh·s) | 26,874.30 | 26,260.70 | +2.4% [-0.7, +5.5] | 15/30 | 0 |
| B priority vs greenwave | CO₂ (kg) | 462.52 | 443.34 | +4.3% [+4.0, +4.7] | 0/30 | 0 |

## Historical capacity check

Each cell is the signed difference from the historical saturation flow. MAPE averages absolute errors across four approaches. [Values in PCU/h](calibration.csv).

| Split | University | Darpan | Gurukul | Commerce College | MAPE |
|---|---:|---:|---:|---:|---:|
| Calibration | -1.41% | -1.92% | -20.19% | -21.54% | 11.27% |
| Validation | +0.25% | -1.59% | -25.87% | -22.70% | 12.60% |
