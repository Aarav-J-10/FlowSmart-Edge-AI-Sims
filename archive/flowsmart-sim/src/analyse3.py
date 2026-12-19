"""Analysis v3: FlowSmart v2 (fallback) and coordinated corridor control vs the optimised fixed baselines."""
import json, math, random, statistics as st
from scipy import stats
L = lambda n: json.load(open(f'results/raw_{n}.json'))
def g(rs, l, seeds=None):
    x = sorted([r for r in rs if r['label'] == l], key=lambda r: r['seed']); return [r for r in x if seeds is None or r['seed'] in seeds]
def cmp(a, b, k):
    assert [x['seed'] for x in a] == [y['seed'] for y in b]
    d = [(x[k] - y[k]) / y[k] * 100 for x, y in zip(a, b)]; n = len(d); m = st.mean(d); se = st.stdev(d) / math.sqrt(n); t = stats.t.ppf(.975, n - 1)
    rng = random.Random(1); meds = sorted(st.median(rng.choices(d, k=n)) for _ in range(10000))
    return dict(n=n, mean=m, ci=(m - t * se, m + t * se), median=st.median(d), mci=(meds[250], meds[9749]), better=sum(v < 0 for v in d), worst=max(d),
                p_w=stats.wilcoxon([x[k] for x in a], [y[k] for y in b]).pvalue)
def show(name, c): print(f"{name}: mean {c['mean']:.1f}% [{c['ci'][0]:.1f},{c['ci'][1]:.1f}] | median {c['median']:.1f}% [{c['mci'][0]:.1f},{c['mci'][1]:.1f}] | better {c['better']}/{c['n']} | worst {c['worst']:+.1f}% | pW {c['p_w']:.1e}")
S = {}
A, O, V = L('A_main'), L('A_optfixed'), L('A_v2')
fo, v1, v2 = g(O, 'fixed_optimised'), g(A, 'flowsmart'), g(V, 'flowsmart2')
for k in ['idle_veh_s', 'co2_kg', 'mean_timeloss']:
    S[f'A v2 vs optimised {k}'] = cmp(v2, fo, k); show(f'A v2 vs optimised {k}', S[f'A v2 vs optimised {k}'])
    S[f'A v1 vs optimised {k}'] = cmp(v1, fo, k); show(f'A v1 vs optimised {k}', S[f'A v1 vs optimised {k}'])
print('v2 throughput', st.mean(r['trips_done'] for r in v2), sum(r['teleports'] for r in v2), st.mean(r['depart_delay_s'] for r in v2), st.mean(r['resid_pending'] for r in v2), 'fallbacks/run', st.mean(r['fallbacks'] for r in v2), 'runs with fallback', sum(r['fallbacks'] > 0 for r in v2))
print('v2 mean idle', st.mean(r['idle_veh_s'] for r in v2), 'co2', st.mean(r['co2_kg'] for r in v2), 'seed22', [r['idle_veh_s'] for r in v2 if r['seed'] == 22])
R2 = L('A_v2_rob'); P = L('A_pattern'); DO = L('A_demand_opt'); EO = L('A_emis_opt'); M = L('A_mix'); MI = L('A_v2_miss')
rob = {'cross_surge': (g(R2, 'flowsmart2_cross_surge'), g(P, 'fixed_optimised_cross_surge')),
       'reverse_peak': (g(R2, 'flowsmart2_reverse_peak'), g(P, 'fixed_optimised_reverse_peak')),
       'demand x0.75': (g(R2, 'flowsmart2_x0.75'), g(DO, 'fixed_optimised_x0.75')),
       'demand x1.25': (g(R2, 'flowsmart2_x1.25'), g(DO, 'fixed_optimised_x1.25')),
       'camera miss 10%': (g(MI, 'flowsmart2_miss10'), g(O, 'fixed_optimised', range(1, 11))),
       'camera miss 20%': (g(MI, 'flowsmart2_miss20'), g(O, 'fixed_optimised', range(1, 11))),
       'autos as 2W class': (g(R2, 'flowsmart2_autoMC'), g(EO, 'fixed_optimised_autoMC')),
       'fleet 60% 2W': (g(R2, 'flowsmart2_2w60'), g(M, 'fixed_optimised_2w60'))}
for n, (a, b) in rob.items():
    for k in ['idle_veh_s', 'co2_kg']:
        S[f'rob {n} {k}'] = cmp(a, b, k); show(f'rob {n} {k}', S[f'rob {n} {k}'])
Bm, BO, BC, BS = L('B_main'), L('B_optfixed'), L('B_coord'), L('B_surge')
gw, co, con, fp = g(BO, 'fixed_optimised'), g(BC, 'flowsmart_coord'), g(BC, 'flowsmart_coord_nosiren'), g(Bm, 'flowsmart_priority')
for l, rs in [('greenwave', gw), ('coord', co), ('coord_nosiren', con), ('uncoordinated v1+siren', fp)]:
    print('B', l, {k: round(st.mean(r[k] for r in rs), 2) for k in ['amb_min', 'idle_veh_s', 'co2_kg', 'trips_done', 'teleports']}, 'amb sd', round(st.stdev(r['amb_min'] for r in rs), 2))
for k in ['amb_min', 'idle_veh_s', 'co2_kg']:
    S[f'B coord vs greenwave {k}'] = cmp(co, gw, k); show(f'B coord vs greenwave {k}', S[f'B coord vs greenwave {k}'])
for k in ['idle_veh_s', 'co2_kg']:
    S[f'B siren cost {k}'] = cmp(co, con, k); show(f'B coord siren vs no siren {k}', S[f'B siren cost {k}'])
for k in ['amb_min', 'idle_veh_s', 'co2_kg']:
    S[f'B surge coord vs greenwave {k}'] = cmp(g(BS, 'flowsmart_coord_surge'), g(BS, 'fixed_optimised_surge'), k); show(f'B surge coord vs greenwave {k}', S[f'B surge coord vs greenwave {k}'])
print('B surge greenwave', {k: round(st.mean(r[k] for r in g(BS, 'fixed_optimised_surge')), 1) for k in ['amb_min', 'idle_veh_s', 'co2_kg', 'teleports', 'trips_done']})
print('B surge coord', {k: round(st.mean(r[k] for r in g(BS, 'flowsmart_coord_surge')), 1) for k in ['amb_min', 'idle_veh_s', 'co2_kg', 'teleports', 'trips_done']})
json.dump(S, open('results/summary_v3.json', 'w'), indent=1, default=list)
