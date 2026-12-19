"""Vijay Cross Road: tune (dev seeds 101-105) then test (held-out seeds 1-20)."""
import json, sys, statistics as st, itertools
import run_vijay as R, build_vijay as V
ORDER = R.ORDER; DEV = range(101, 106); TEST = range(1, 21); SENS = range(1, 11)
def greens_for(C, rule):
    tot = C - 4 * (3 + 2)
    w = V.EXIST_G if rule == 'existing_prop' else {a: 1 for a in ORDER}
    s = sum(w.values()); g = {a: max(8, round(tot * w[a] / s)) for a in ORDER}; return g
part = sys.argv[1]
if part == 'tune_fixed':
    res = []
    grid = [(C, 'existing_prop') for C in (80, 100, 120, 140, 155, 180)]
    if len(sys.argv) > 2: grid = grid[int(sys.argv[2])::2]
    for C, rule in grid:
        g = greens_for(C, rule); out = [R.run('fixed', sd, g) for sd in DEV]
        res.append(dict(C=C, rule=rule, greens=g, idle=st.mean(o['idle_veh_s'] for o in out), co2=st.mean(o['co2_kg'] for o in out), tele=sum(o['teleports'] for o in out)))
        print(res[-1], flush=True)
    res.sort(key=lambda r: r['idle']); json.dump(res, open(f'tune_fixed_vijay{sys.argv[2] if len(sys.argv) > 2 else ""}.json', 'w'), indent=1); print('BEST', res[0])
if part == 'tune_fs':
    best = json.load(open('tune_fixed_vijay.json'))[0]; R.FB_GREENS = best['greens']
    res = []
    grid = list(itertools.product((8, 12), (40, 60, 90), (40, 80)))
    if len(sys.argv) > 2: grid = grid[int(sys.argv[2])::2]
    for mi, mx, wq in grid:
        R.FS.update(ming=mi, maxg=mx, wd_q=wq); out = [R.run('flowsmart2', sd) for sd in DEV]
        res.append(dict(ming=mi, maxg=mx, wd_q=wq, idle=st.mean(o['idle_veh_s'] for o in out), co2=st.mean(o['co2_kg'] for o in out), fallbacks=sum(o['fallbacks'] for o in out)))
        print(res[-1], flush=True)
    res.sort(key=lambda r: r['idle']); json.dump(res, open(f'tune_fs_vijay{sys.argv[2] if len(sys.argv) > 2 else ""}.json', 'w'), indent=1); print('BEST', res[0])
def setup():
    fx = json.load(open('tune_fixed_vijay.json'))[0]; fs = json.load(open('tune_fs_vijay.json'))[0]
    R.FB_GREENS = fx['greens']; R.FS.update(ming=fs['ming'], maxg=fs['maxg'], wd_q=fs['wd_q']); return fx['greens']
if part in ('test1', 'test2'):
    g = setup(); out = []
    jobs = [('existing', {}), ('fixed', dict(greens=g))] if part == 'test1' else [('flowsmart2', {})]
    for mode, kw in jobs:
        for sd in TEST:
            r = R.run(mode, sd, **kw); r['label'] = mode; out.append(r)
        print(part, mode, 'done', flush=True)
    json.dump(out, open(f'raw_vijay_{part}.json', 'w'), indent=1)
if part in ('sens1', 'sens2'):
    g = setup(); out = []
    cases = [dict(X=0.7), dict(X=0.95)] if part == 'sens1' else [dict(pattern='surge_C'), dict(scale=1.15)]
    for c in cases:
        tag = '_'.join(f'{k}{v}' for k, v in c.items())
        for mode, kw in [('existing', {}), ('fixed', dict(greens=g)), ('flowsmart2', {})]:
            for sd in SENS:
                r = R.run(mode, sd, **kw, **c); r['label'] = f'{mode}_{tag}'; out.append(r)
        print(part, tag, 'done', flush=True)
    json.dump(out, open(f'raw_vijay_{part}.json', 'w'), indent=1)

if part in ('match1', 'match2'):   # identical clearance for every controller: published 2 s amber, no all-red
    setup(); gm = {a: round((155 - 8) * V.EXIST_G[a] / sum(V.EXIST_G.values())) for a in ORDER}   # = existing greens
    R.FB_GREENS = gm; out = []
    jobs = [('fixed', dict(greens=gm))] if part == 'match1' else [('flowsmart2', {})]
    for mode, kw in jobs:
        for sd in TEST:
            r = R.run(mode, sd, clear=(2, 0), **kw); r['label'] = mode + '_2s'; out.append(r)
        print(part, mode, 'done', flush=True)
    json.dump(out, open(f'raw_vijay_{part}.json', 'w'), indent=1)
    if part == 'match2':
        out = []
        for c in (dict(X=0.95), dict(pattern='surge_C'), dict(scale=1.15)):
            tag = '_'.join(f'{k}{v}' for k, v in c.items())
            for sd in SENS:
                r = R.run('flowsmart2', sd, clear=(2, 0), **c); r['label'] = f'flowsmart2_2s_{tag}'; out.append(r)
        json.dump(out, open('raw_vijay_match2_sens.json', 'w'), indent=1)

if part in ('tune_split0', 'tune_split1'):
    out = []
    grid = [(C, al) for C in (120, 155, 180) for al in (0.2, 0.5)][int(part[-1])::2]
    for C, al in grid:
        R.SP.update(C=C, alpha=al)
        rr = [R.run('flowsmart_split', sd, clear=(2, 0)) for sd in DEV]
        out.append(dict(C=C, alpha=al, idle=st.mean(r['idle_veh_s'] for r in rr), co2=st.mean(r['co2_kg'] for r in rr))); print(out[-1], flush=True)
    json.dump(out, open(f'tune_split_vijay{part[-1]}.json', 'w'), indent=1)
    base = [R.run('existing', sd) for sd in DEV] if part == 'tune_split0' else []
    if base: print('existing dev idle', st.mean(r['idle_veh_s'] for r in base), 'co2', st.mean(r['co2_kg'] for r in base))
if part in ('tune_fair0', 'tune_fair1'):
    out = []
    if part == 'tune_fair0':
        for C in (90, 100, 120, 140):        # fixed plan with the SAME 2 s clearance, existing proportions
            gm = {a: round((C - 8) * V.EXIST_G[a] / sum(V.EXIST_G.values())) for a in ORDER}
            rr = [R.run('fixed', sd, greens=gm, clear=(2, 0)) for sd in DEV]
            out.append(dict(mode='fixed_2s', C=C, greens=gm, idle=st.mean(r['idle_veh_s'] for r in rr), co2=st.mean(r['co2_kg'] for r in rr))); print(out[-1], flush=True)
    else:
        for C in (90, 100):
            R.SP.update(C=C, alpha=0.5)
            rr = [R.run('flowsmart_split', sd, clear=(2, 0)) for sd in DEV]
            out.append(dict(mode='split', C=C, alpha=0.5, idle=st.mean(r['idle_veh_s'] for r in rr), co2=st.mean(r['co2_kg'] for r in rr))); print(out[-1], flush=True)
    json.dump(out, open(f'tune_fair_vijay{part[-1]}.json', 'w'), indent=1)
SPLIT_C = 68; FIX2_C = 100
def g_fix2(): return {a: round((FIX2_C - 8) * V.EXIST_G[a] / sum(V.EXIST_G.values())) for a in ORDER}
if part in ('final1', 'final2'):
    R.SP.update(C=SPLIT_C, alpha=0.5); out = []
    mode, kw = ('flowsmart_split', {}) if part == 'final1' else ('fixed', dict(greens=g_fix2()))
    lab = 'split' if part == 'final1' else 'fixed2s_opt'
    for sd in TEST:
        r = R.run(mode, sd, clear=(2, 0), **kw); r['label'] = lab; out.append(r)
    for c in (dict(X=0.7), dict(X=0.95), dict(pattern='surge_C'), dict(scale=1.15)):
        tag = '_'.join(f'{k}{v}' for k, v in c.items())
        for sd in SENS:
            r = R.run(mode, sd, clear=(2, 0), **kw, **c); r['label'] = f'{lab}_{tag}'; out.append(r)
    json.dump(out, open(f'raw_vijay_{part}.json', 'w'), indent=1); print(part, 'done')

DEVCASES = [dict(), dict(X=0.95), dict(pattern='surge_C')]
if part in ('tune_ad0', 'tune_ad1'):
    grid = [(mg, al) for mg in (0.0, 0.15, 0.3) for al in (0.3, 0.5)][int(part[-1])::2]
    out = []
    base = {}
    for i, c in enumerate(DEVCASES):   # reference: fair optimised fixed (2 s clearance) on the same dev cases
        base[i] = st.mean(R.run('fixed', sd, greens=g_fix2(), clear=(2, 0), **c)['idle_veh_s'] for sd in DEV)
    for mg, al in grid:
        R.SP.update(adapt=True, Cmin=SPLIT_C, Cmax=180, margin=mg, alpha=al)
        rel = []
        for i, c in enumerate(DEVCASES):
            v = st.mean(R.run('flowsmart_split', sd, clear=(2, 0), **c)['idle_veh_s'] for sd in DEV); rel.append((v - base[i]) / base[i] * 100)
        out.append(dict(margin=mg, alpha=al, rel_vs_fixed=rel, mean=st.mean(rel), worst=max(rel))); print(out[-1], flush=True)
    json.dump(out, open(f'tune_ad_vijay{part[-1]}.json', 'w'), indent=1)
if part in ('final_ad0', 'final_ad1'):
    R.SP.update(adapt=True, Cmin=SPLIT_C, Cmax=180, margin=0.0, alpha=0.5); out = []
    jobs = [((), TEST)] if part == 'final_ad0' else []
    cases = [dict()] if part == 'final_ad0' else [dict(X=0.7), dict(X=0.95), dict(pattern='surge_C'), dict(scale=1.15)]
    for c in cases:
        tag = '_'.join(f'{k}{v}' for k, v in c.items()); seeds = TEST if not c else SENS
        for sd in seeds:
            r = R.run('flowsmart_split', sd, clear=(2, 0), **c); r['label'] = 'split_ad' + (f'_{tag}' if tag else ''); out.append(r)
    json.dump(out, open(f'raw_vijay_{part}.json', 'w'), indent=1); print(part, 'done')
