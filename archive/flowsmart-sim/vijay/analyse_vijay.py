import json, math, random, os, statistics as st
from scipy import stats
rs = []
for n in ['test1', 'test2', 'sens1', 'sens2', 'match1', 'match2', 'match2_sens', 'final1', 'final2', 'final_ad0', 'final_ad1']: rs += json.load(open(f'raw_vijay_{n}.json' if os.path.exists(f'raw_vijay_{n}.json') else f'results/raw_vijay_{n}.json'))
def g(l): return sorted([r for r in rs if r['label'] == l], key=lambda r: r['seed'])
def cmp(a, b, k):
    d = [(x[k] - y[k]) / y[k] * 100 for x, y in zip(a, b)]; n = len(d); m = st.mean(d); se = st.stdev(d) / math.sqrt(n); t = stats.t.ppf(.975, n - 1)
    rng = random.Random(1); meds = sorted(st.median(rng.choices(d, k=n)) for _ in range(10000))
    return dict(mean=m, ci=[m - t * se, m + t * se], median=st.median(d), mci=[meds[250], meds[9749]], better=sum(v < 0 for v in d), n=n, worst=max(d),
                p=stats.wilcoxon([x[k] for x in a], [y[k] for y in b]).pvalue)
f = lambda c: f"mean {c['mean']:.1f}% [{c['ci'][0]:.1f},{c['ci'][1]:.1f}] median {c['median']:.1f}% [{c['mci'][0]:.1f},{c['mci'][1]:.1f}] better {c['better']}/{c['n']} worst {c['worst']:+.1f}% p {c['p']:.1e}"
S = {}
for l in ['existing', 'fixed2s_opt', 'split', 'split_ad', 'flowsmart2_2s']:
    x = g(l); S[f'desc {l}'] = {k: st.mean(r[k] for r in x) for k in ['idle_veh_s', 'co2_kg', 'trips_done', 'teleports', 'collisions', 'mean_timeloss', 'depart_delay_s']}
    print(l, {k: round(v, 1) for k, v in S[f'desc {l}'].items()})
for k in ['idle_veh_s', 'co2_kg', 'mean_timeloss']:
    for a, b in [('split_ad', 'existing'), ('split_ad', 'fixed2s_opt'), ('split', 'fixed2s_opt'), ('fixed2s_opt', 'existing'), ('flowsmart2_2s', 'existing')]:
        S[f'{a} vs {b} {k}'] = cmp(g(a), g(b), k); print(f'{a} vs {b} {k}:', f(S[f'{a} vs {b} {k}']))
for tag in ['X0.7', 'X0.95', 'patternsurge_C', 'scale1.15']:
    for k in ['idle_veh_s', 'co2_kg']:
        S[f'{tag} split_ad vs fixed2s_opt {k}'] = cmp(g('split_ad_' + tag), g('fixed2s_opt_' + tag), k)
        S[f'{tag} split_ad vs existing {k}'] = cmp(g('split_ad_' + tag), g('existing_' + tag), k)
        print(tag, k, 'split_ad vs opt', f(S[f'{tag} split_ad vs fixed2s_opt {k}']), '| vs existing', f(S[f'{tag} split_ad vs existing {k}']))
    print(tag, 'tele', [sum(r['teleports'] for r in g(m + '_' + tag)) for m in ['existing', 'fixed2s_opt', 'split_ad']], 'trips', [round(st.mean(r['trips_done'] for r in g(m + '_' + tag))) for m in ['existing', 'fixed2s_opt', 'split_ad']])
json.dump(S, open('summary_vijay.json', 'w'), indent=1)
