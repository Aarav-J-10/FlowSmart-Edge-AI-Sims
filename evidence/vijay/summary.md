# Two-seed microscopic pilot

All 8 runs completed. Each method served the same 1,042 scheduled trips across 2 tapes. Totals below are means per tape, including the drain period. See the [run ledger](results.csv), [paired differences](paired.csv) and [method](../../docs/vijay-check.md).

| Policy | CO₂ (kg) | Person delay (s) | Idle (veh·s) | Fuel (kg) | NOₓ (g) | PMx (g) |
|---|---:|---:|---:|---:|---:|---:|
| fixed | 73.95 | 66,803.41 | 22,837.50 | 23.87 | 144.71 | 14.08 |
| pressure | 78.55 | 80,564.44 | 26,710.50 | 25.36 | 163.02 | 15.56 |
| mpc | 64.55 | 43,023.79 | 13,339.00 | 20.83 | 127.62 | 12.19 |
| v8 | 65.05 | 44,436.07 | 13,918.50 | 21.00 | 129.40 | 12.38 |

## V8 compared with each alternative

Negative changes favour V8. The worst change is the largest signed percentage. The first two rows are the planned CO₂ and person-delay contrasts for the follow-up. The pilot informed that choice. Other rows are exploratory.

With two tapes, the individual differences are more informative than an interval.

| Reference | Metric | Mean change | Median | Worst (seed) | V8 lower |
|---|---|---:|---:|---:|---:|
| mpc | co2_kg | +0.87% | +0.87% | +1.55% (807102) | 0/2 |
| mpc | person_delay_s | +4.24% | +4.24% | +8.25% (807102) | 0/2 |
| mpc | idle_veh_s | +5.00% | +5.00% | +9.54% (807102) | 0/2 |
| mpc | idle_co2_kg | +3.67% | +3.67% | +6.58% (807102) | 0/2 |
| mpc | fuel_kg | +0.87% | +0.87% | +1.55% (807102) | 0/2 |
| mpc | nox_g | +1.76% | +1.76% | +3.28% (807102) | 0/2 |
| mpc | pmx_g | +1.83% | +1.83% | +3.55% (807102) | 0/2 |
| mpc | departure_delay_s | -1.16% | -1.16% | +0.00% (807101) | 1/2 |
| mpc | time_loss_s | +3.81% | +3.81% | +7.25% (807102) | 0/2 |
| fixed | co2_kg | -12.19% | -12.19% | -10.94% (807101) | 2/2 |
| fixed | person_delay_s | -34.08% | -34.08% | -29.70% (807101) | 2/2 |
| fixed | idle_veh_s | -39.19% | -39.19% | -34.96% (807101) | 2/2 |
| fixed | idle_co2_kg | -40.98% | -40.98% | -37.71% (807101) | 2/2 |
| fixed | fuel_kg | -12.20% | -12.20% | -10.95% (807101) | 2/2 |
| fixed | nox_g | -10.67% | -10.67% | -10.26% (807101) | 2/2 |
| fixed | pmx_g | -12.26% | -12.26% | -10.40% (807101) | 2/2 |
| fixed | departure_delay_s | -2.79% | -2.79% | +12.07% (807101) | 1/2 |
| fixed | time_loss_s | -32.31% | -32.31% | -28.41% (807101) | 2/2 |
| pressure | co2_kg | -17.45% | -17.45% | -14.98% (807101) | 2/2 |
| pressure | person_delay_s | -45.40% | -45.40% | -39.08% (807101) | 2/2 |
| pressure | idle_veh_s | -47.96% | -47.96% | -43.41% (807101) | 2/2 |
| pressure | idle_co2_kg | -49.89% | -49.89% | -44.21% (807101) | 2/2 |
| pressure | fuel_kg | -17.46% | -17.46% | -15.00% (807101) | 2/2 |
| pressure | nox_g | -21.13% | -21.13% | -18.55% (807101) | 2/2 |
| pressure | pmx_g | -20.60% | -20.60% | -18.63% (807101) | 2/2 |
| pressure | departure_delay_s | +19.95% | +19.95% | +44.44% (807101) | 1/2 |
| pressure | time_loss_s | -40.85% | -40.85% | -36.91% (807101) | 2/2 |
