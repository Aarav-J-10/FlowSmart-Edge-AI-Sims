"""Analysis v2: adds the optimised fixed-time baselines, pattern-shift tests, median + bootstrap CI.
± = standard deviation across seeds. CIs: Student-t on mean paired % change, plus bootstrap (10,000 resamples) on the median."""
import json, math, random, statistics as st
from scipy import stats
L = lambda n: json.load(open(f'results/raw_{n}.json'))
def g(rs, l, seeds=None):
    x = sorted([r for r in rs if r['label'] == l], key=lambda r: r['seed'])
    return [r for r in x if seeds is None or r['seed'] in seeds]
def cmp(a, b, k):
    assert [x['seed'] for x in a] == [y['seed'] for y in b]
    d = [(x[k] - y[k]) / y[k] * 100 for x, y in zip(a, b)]; n = len(d); m = st.mean(d); se = st.stdev(d) / math.sqrt(n)
    t = stats.t.ppf(.975, n - 1); rng = random.Random(1)
    meds = sorted(st.median(rng.choices(d, k=n)) for _ in range(10000))
    return dict(n=n, mean=m, sd=st.stdev(d), ci=(m - t * se, m + t * se), median=st.median(d), median_ci=(meds[250], meds[9749]),
                better=sum(v < 0 for v in d), p_t=stats.ttest_rel([x[k] for x in a], [y[k] for y in b]).pvalue,
                p_w=stats.wilcoxon([x[k] for x in a], [y[k] for y in b]).pvalue)
S = {}
A, O = L('A_main'), L('A_optfixed')
fs = g(A, 'flowsmart')
S['A_desc'] = {l: {k: (st.mean(r[k] for r in rs), st.stdev(r[k] for r in rs)) for k in ['idle_veh_s', 'co2_kg', 'trips_done', 'teleports', 'depart_delay_s', 'mean_timeloss', 'resid_net', 'resid_halt', 'resid_pending']}
               for l, rs in [('fixed_equal', g(A, 'fixed_equal')), ('fixed_tuned', g(A, 'fixed_tuned')), ('fixed_optimised', g(O, 'fixed_optimised')), ('flowsmart', fs)]}
S['A_vs'] = {b: {k: cmp(fs, rs, k) for k in ['idle_veh_s', 'co2_kg', 'mean_timeloss']}
             for b, rs in [('fixed_optimised', g(O, 'fixed_optimised')), ('fixed_tuned', g(A, 'fixed_tuned')), ('fixed_equal', g(A, 'fixed_equal'))]}
P = L('A_pattern'); S['pattern'] = {p: {k: cmp(g(P, f'flowsmart_{p}'), g(P, f'fixed_optimised_{p}'), k) for k in ['idle_veh_s', 'co2_kg']} for p in ('cross_surge', 'reverse_peak')}
D, DO = L('A_demand'), L('A_demand_opt')
rob = {f'Demand {"-25%" if s=="0.75" else "+25% (oversaturated)"}': {k: cmp(g(D, f'flowsmart_x{s}'), g(DO, f'fixed_optimised_x{s}'), k) for k in ['idle_veh_s', 'co2_kg']} for s in ('0.75', '1.25')}
MI = L('A_miss'); fo10 = g(O, 'fixed_optimised', range(1, 11))
for m in ('10', '20'): rob[f'Camera misses {m}%'] = {k: cmp(g(MI, f'flowsmart_miss{m}'), fo10, k) for k in ['idle_veh_s', 'co2_kg']}
E, EO = L('A_emis'), L('A_emis_opt'); rob['Autos as two-wheeler emission class'] = {k: cmp(g(E, 'flowsmart_autoMC'), g(EO, 'fixed_optimised_autoMC'), k) for k in ['idle_veh_s', 'co2_kg']}
M = L('A_mix'); rob['Fleet 60% two-wheelers'] = {k: cmp(g(M, 'flowsmart_2w60'), g(M, 'fixed_optimised_2w60'), k) for k in ['idle_veh_s', 'co2_kg']}
S['robust_vs_optimised'] = rob
try:
    Bm = L('B_main'); BO = L('B_optfixed'); fp = g(Bm, 'flowsmart_priority')
    S['B_desc'] = {l: {k: (st.mean(r[k] for r in rs), st.stdev(r[k] for r in rs)) for k in ['amb_min', 'idle_veh_s', 'co2_kg', 'trips_done', 'teleports']}
                   for l, rs in [('fixed_equal', g(Bm, 'fixed_equal')), ('fixed_tuned', g(Bm, 'fixed_tuned')), ('fixed_optimised_greenwave', g(BO, 'fixed_optimised')),
                                 ('flowsmart_no_siren', g(Bm, 'flowsmart_no_siren')), ('flowsmart_priority', fp)]}
    S['B_vs'] = {b: {k: cmp(fp, rs, k) for k in ['amb_min', 'idle_veh_s', 'co2_kg']}
                 for b, rs in [('fixed_optimised_greenwave', g(BO, 'fixed_optimised')), ('fixed_tuned', g(Bm, 'fixed_tuned')), ('flowsmart_no_siren', g(Bm, 'flowsmart_no_siren'))]}
except FileNotFoundError:
    pass
json.dump(S, open('results/summary_v2.json', 'w'), indent=1, default=list)
for sec, d in S.items():
    print('==', sec)
    for a, b in d.items():
        print(' ', a, {k: (f"{v['mean']:.1f}% [{v['ci'][0]:.1f},{v['ci'][1]:.1f}] med {v['median']:.1f} [{v['median_ci'][0]:.1f},{v['median_ci'][1]:.1f}] {v['better']}/{v['n']} pW={v['p_w']:.1e}" if isinstance(v, dict) else
                            (round(v[0], 2), round(v[1], 2))) for k, v in b.items()})
