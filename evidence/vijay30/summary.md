# Microscopic comparison

All 120 runs completed. Each method served the same 15,710 scheduled trips across 30 tapes. Totals below are means per tape, including the drain period. See the [run ledger](results.csv), [paired differences](paired.csv) and [method](../../docs/vijay-check.md).

| Policy | CO₂ (kg) | Person delay (s) | Idle (veh·s) | Fuel (kg) | NOₓ (g) | PMx (g) |
|---|---:|---:|---:|---:|---:|---:|
| fixed | 72.71 | 62,392.89 | 21,394.80 | 23.47 | 142.80 | 13.86 |
| pressure | 76.84 | 72,862.21 | 25,438.20 | 24.80 | 151.34 | 14.75 |
| mpc | 65.97 | 45,877.37 | 14,274.83 | 21.29 | 129.05 | 12.39 |
| v8 | 65.27 | 44,225.42 | 13,479.07 | 21.07 | 128.35 | 12.26 |

## V8 compared with each alternative

Negative changes favour V8. The worst change is the largest signed percentage. The first two rows are the planned CO₂ and person-delay contrasts for the follow-up. The pilot informed that choice. Other rows are exploratory.

Intervals are paired 95% t intervals across seeds, without multiplicity adjustment.

| Reference | Metric | Mean change | Median | Worst (seed) | V8 lower |
|---|---|---:|---:|---:|---:|
| mpc | co2_kg | -1.03% [-1.59, -0.47] | -0.82% | +1.36% (807223) | 23/30 |
| mpc | person_delay_s | -3.34% [-5.60, -1.09] | -3.08% | +10.65% (807215) | 21/30 |
| mpc | idle_veh_s | -5.45% [-7.67, -3.23] | -4.45% | +6.16% (807225) | 24/30 |
| mpc | idle_co2_kg | -5.00% [-7.35, -2.66] | -3.95% | +4.95% (807225) | 21/30 |
| mpc | fuel_kg | -1.03% [-1.59, -0.47] | -0.81% | +1.34% (807223) | 23/30 |
| mpc | nox_g | -0.40% [-1.72, +0.92] | -0.54% | +6.98% (807223) | 18/30 |
| mpc | pmx_g | -0.99% [-1.89, -0.10] | -0.80% | +4.23% (807215) | 21/30 |
| mpc | departure_delay_s | -1.15% [-7.58, +5.28] | -2.00% | +26.98% (807213) | 16/30 |
| mpc | time_loss_s | -4.09% [-5.91, -2.26] | -3.37% | +5.86% (807225) | 24/30 |
| fixed | co2_kg | -10.24% [-10.95, -9.53] | -10.33% | -5.91% (807209) | 30/30 |
| fixed | person_delay_s | -28.98% [-31.25, -26.71] | -28.82% | -12.69% (807209) | 30/30 |
| fixed | idle_veh_s | -37.08% [-38.92, -35.24] | -37.58% | -24.52% (807224) | 30/30 |
| fixed | idle_co2_kg | -36.71% [-38.71, -34.72] | -37.79% | -24.74% (807224) | 30/30 |
| fixed | fuel_kg | -10.25% [-10.96, -9.54] | -10.34% | -5.93% (807209) | 30/30 |
| fixed | nox_g | -9.96% [-11.66, -8.25] | -9.44% | +2.49% (807209) | 29/30 |
| fixed | pmx_g | -11.50% [-12.62, -10.38] | -11.30% | -5.12% (807209) | 30/30 |
| fixed | departure_delay_s | -0.07% [-10.96, +10.81] | -1.04% | +73.33% (807208) | 15/30 |
| fixed | time_loss_s | -30.27% [-31.88, -28.66] | -30.20% | -19.51% (807224) | 30/30 |
| pressure | co2_kg | -15.07% [-15.92, -14.22] | -15.20% | -7.12% (807212) | 30/30 |
| pressure | person_delay_s | -39.10% [-41.27, -36.93] | -38.15% | -20.86% (807212) | 30/30 |
| pressure | idle_veh_s | -47.02% [-48.83, -45.21] | -47.21% | -34.86% (807212) | 30/30 |
| pressure | idle_co2_kg | -46.82% [-48.87, -44.78] | -47.73% | -30.34% (807212) | 30/30 |
| pressure | fuel_kg | -15.08% [-15.93, -14.24] | -15.22% | -7.13% (807212) | 30/30 |
| pressure | nox_g | -14.90% [-16.84, -12.96] | -14.20% | -3.01% (807212) | 30/30 |
| pressure | pmx_g | -16.77% [-18.01, -15.54] | -16.64% | -8.70% (807212) | 30/30 |
| pressure | departure_delay_s | +13.52% [+0.24, +26.81] | +0.94% | +136.36% (807221) | 14/30 |
| pressure | time_loss_s | -39.61% [-41.25, -37.97] | -39.46% | -28.10% (807212) | 30/30 |
