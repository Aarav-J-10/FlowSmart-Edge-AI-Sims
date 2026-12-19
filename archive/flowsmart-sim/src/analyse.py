"""Statistical analysis of FlowSmart simulation results -> results/summary.json and results/summary.md.
± values are standard deviations across seeds; 95% CIs are t-intervals on the mean paired % difference."""
import json, math, statistics as st
from scipy import stats

def load(n): return json.load(open(f'results/raw_{n}.json'))
def grp(rs, l): return sorted([r for r in rs if r['label'] == l], key=lambda r: r['seed'])

def paired(a, b, k):
    d = [(x[k] - y[k]) / y[k] * 100 for x, y in zip(a, b)]
    n = len(d); m = st.mean(d); sd = st.stdev(d); se = sd / math.sqrt(n)
    tcrit = stats.t.ppf(0.975, n - 1)
    p_t = stats.ttest_rel([x[k] for x in a], [y[k] for y in b]).pvalue
    p_w = stats.wilcoxon([x[k] for x in a], [y[k] for y in b]).pvalue
    return dict(n=n, mean_pct=m, sd_pct=sd, ci95=(m - tcrit * se, m + tcrit * se), better=sum(x < 0 for x in d), p_ttest=p_t, p_wilcoxon=p_w)

def desc(rs, k):
    v = [r[k] for r in rs if r.get(k) is not None]
    return dict(mean=st.mean(v), sd=st.stdev(v) if len(v) > 1 else 0, min=min(v), max=max(v))

S, md = {}, []
A = load('A_main')
S['A'] = {l: {k: desc(grp(A, l), k) for k in ['idle_veh_s', 'idle_co2_kg', 'co2_kg', 'fuel_kg', 'trips_done', 'teleports', 'depart_delay_s', 'max_depart_delay', 'mean_timeloss', 'resid_halt', 'resid_pending', 'resid_net', 'end_t']}
          for l in ['fixed_equal', 'fixed_tuned', 'flowsmart']}
S['A_cmp'] = {b: {k: paired(grp(A, 'flowsmart'), grp(A, b), k) for k in ['idle_veh_s', 'idle_co2_kg', 'co2_kg', 'fuel_kg', 'mean_timeloss']}
              for b in ['fixed_equal', 'fixed_tuned']}
Bm = load('B_main')
S['B'] = {l: {k: desc(grp(Bm, l), k) for k in ['amb_min', 'idle_veh_s', 'co2_kg', 'trips_done', 'teleports', 'depart_delay_s']}
          for l in ['fixed_equal', 'fixed_tuned', 'flowsmart_no_siren', 'flowsmart_priority']}
S['B_cmp'] = {b: {k: paired(grp(Bm, 'flowsmart_priority'), grp(Bm, b), k) for k in ['amb_min', 'idle_veh_s', 'co2_kg']}
              for b in ['fixed_equal', 'fixed_tuned', 'flowsmart_no_siren']}
rob = {}
D = load('A_demand')
for sc in ('0.75', '1.25'):
    rob[f'demand x{sc}'] = {k: paired(grp(D, f'flowsmart_x{sc}'), grp(D, f'fixed_tuned_x{sc}'), k) for k in ['idle_veh_s', 'co2_kg']}
M = load('A_miss')
for m in ('10', '20'):
    rob[f'camera misses {m}%'] = {k: paired(grp(M, f'flowsmart_miss{m}'), grp(M, 'fixed_tuned'), k) for k in ['idle_veh_s', 'co2_kg']}
E = load('A_emis')
rob['autos as 2W emission class'] = {k: paired(grp(E, 'flowsmart_autoMC'), grp(E, 'fixed_tuned_autoMC'), k) for k in ['idle_veh_s', 'co2_kg']}
S['robustness_vs_tuned'] = rob
json.dump(S, open('results/summary.json', 'w'), indent=1)

f = lambda x: f'{x:,.1f}'
md.append('## A. Single junction, 1-hour peak (30 test seeds; mean ± SD)\n')
md.append('| Metric | Existing fixed | Tuned fixed | FlowSmart |\n|---|---|---|---|')
for k, n in [('idle_veh_s', 'Idling (vehicle-s)'), ('idle_co2_kg', 'Idling CO2 (kg)'), ('co2_kg', 'Total CO2 (kg)'), ('trips_done', 'Trips completed'),
             ('teleports', 'Vehicles removed (teleports)'), ('depart_delay_s', 'Entry delay (vehicle-s)'), ('mean_timeloss', 'Mean delay per trip (s)'),
             ('resid_net', 'Vehicles in network at 60 min'), ('resid_halt', 'Stopped vehicles at 60 min'), ('resid_pending', 'Vehicles waiting to enter at 60 min')]:
    md.append(f'| {n} | ' + ' | '.join(f"{f(S['A'][l][k]['mean'])} ± {f(S['A'][l][k]['sd'])}" for l in ['fixed_equal', 'fixed_tuned', 'flowsmart']) + ' |')
md.append('\n### FlowSmart vs baselines (paired % change, 95% CI)\n')
md.append('| Baseline | Metric | Mean | SD | 95% CI | Better runs | p (t-test) | p (Wilcoxon) |\n|---|---|---|---|---|---|---|---|')
for b, d in S['A_cmp'].items():
    for k, c in d.items():
        md.append(f"| {b} | {k} | {c['mean_pct']:.1f}% | {c['sd_pct']:.1f} | [{c['ci95'][0]:.1f}, {c['ci95'][1]:.1f}] | {c['better']}/{c['n']} | {c['p_ttest']:.1e} | {c['p_wilcoxon']:.1e} |")
md.append('\n## B. Ambulance corridor (30 test seeds)\n')
md.append('| Controller | Ambulance time (min) | Trips completed | Teleports |\n|---|---|---|---|')
for l, d in S['B'].items():
    md.append(f"| {l} | {d['amb_min']['mean']:.2f} ± {d['amb_min']['sd']:.2f} | {d['trips_done']['mean']:,.0f} | {d['teleports']['mean']:.0f} |")
md.append('\n| FlowSmart + siren vs | Metric | Mean | 95% CI | Better runs | p (Wilcoxon) |\n|---|---|---|---|---|---|')
for b, d in S['B_cmp'].items():
    for k, c in d.items():
        md.append(f"| {b} | {k} | {c['mean_pct']:.1f}% | [{c['ci95'][0]:.1f}, {c['ci95'][1]:.1f}] | {c['better']}/{c['n']} | {c['p_wilcoxon']:.1e} |")
md.append('\n## C. Robustness vs tuned fixed timer (10 seeds each)\n')
md.append('| Test | Idling change [95% CI] | Total CO2 change [95% CI] | Better runs (idling) |\n|---|---|---|---|')
for t, d in rob.items():
    i, c = d['idle_veh_s'], d['co2_kg']
    md.append(f"| {t} | {i['mean_pct']:.1f}% [{i['ci95'][0]:.1f}, {i['ci95'][1]:.1f}] | {c['mean_pct']:.1f}% [{c['ci95'][0]:.1f}, {c['ci95'][1]:.1f}] | {i['better']}/{i['n']} |")
open('results/summary.md', 'w').write('\n'.join(md) + '\n')
print('\n'.join(md))
