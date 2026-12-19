"""Full experiment suite for the FlowSmart technical appendix. Writes results/raw_*.json."""
import json, os, sys
import run_sim as R
import build_nets as B

os.makedirs('results', exist_ok=True)
TEST = range(1, 31)     # 30 held-out test seeds (controller tuned on seeds 101-110)
ROB = range(1, 11)


def go(name, jobs):
    out = []
    for label, kw in jobs:
        for sd in kw.pop('seeds'):
            r = R.run(seed=sd, **kw); r['label'] = label; out.append(r)
            kw_back = kw
        print(name, label, 'done', flush=True)
    json.dump(out, open(f'results/raw_{name}.json', 'w'), indent=1)


which = sys.argv[1:] or ['A', 'B', 'demand', 'miss', 'emis']
if 'A' in which:
    go('A_main', [('fixed_equal', dict(scenario='A', mode='fixed', splits=(40, 40), seeds=TEST)),
                  ('fixed_tuned', dict(scenario='A', mode='fixed', splits=(46, 34), seeds=TEST)),
                  ('flowsmart', dict(scenario='A', mode='flowsmart', seeds=TEST))])
if 'B' in which:
    go('B_main', [('fixed_equal', dict(scenario='B', mode='fixed', splits=(40, 40), seeds=TEST)),
                  ('fixed_tuned', dict(scenario='B', mode='fixed', splits=(44, 36), seeds=TEST)),
                  ('flowsmart_no_siren', dict(scenario='B', mode='flowsmart', seeds=TEST)),
                  ('flowsmart_priority', dict(scenario='B', mode='flowsmart_priority', seeds=TEST))])
if 'demand' in which:
    jobs = []
    for sc in (0.75, 1.25):
        jobs += [(f'fixed_tuned_x{sc}', dict(scenario='A', mode='fixed', splits=(46, 34), scale=sc, tag=f'_x{sc}', seeds=ROB)),
                 (f'flowsmart_x{sc}', dict(scenario='A', mode='flowsmart', scale=sc, tag=f'_x{sc}', seeds=ROB))]
    go('A_demand', jobs)
if 'miss' in which:
    jobs = [('fixed_tuned', dict(scenario='A', mode='fixed', splits=(46, 34), seeds=ROB))]
    for m in (0.10, 0.20):
        jobs.append((f'flowsmart_miss{int(m*100)}', dict(scenario='A', mode='flowsmart', seeds=ROB, tag=f'_m{m}')))
    out = []
    for label, kw in jobs:
        R.MISS = 0.10 if 'miss10' in label else 0.20 if 'miss20' in label else 0.0
        for sd in kw.pop('seeds'):
            r = R.run(seed=sd, **kw); r['label'] = label; out.append(r)
        print('miss', label, flush=True)
    R.MISS = 0.0
    json.dump(out, open('results/raw_A_miss.json', 'w'), indent=1)
if 'emis' in which:
    go('A_emis', [('fixed_tuned_autoMC', dict(scenario='A', mode='fixed', splits=(46, 34), vtypes=B.VTYPES_AUTO_AS_MC, tag='_e', seeds=ROB)),
                  ('flowsmart_autoMC', dict(scenario='A', mode='flowsmart', vtypes=B.VTYPES_AUTO_AS_MC, tag='_e', seeds=ROB))])

# ---- optimised fixed-time baselines (tuned on dev seeds 101-110 by tune_fixed.py) ----
OPT_A = (42, 23)                 # 75 s cycle
if 'Aopt' in which:
    go('A_optfixed', [('fixed_optimised', dict(scenario='A', mode='fixed', splits=OPT_A, seeds=TEST))])
if 'mix' in which:
    MIX2W = B.VTYPES.replace('probabilities="0.45 0.28 0.17 0.04 0.06"', 'probabilities="0.60 0.20 0.12 0.03 0.05"')
    go('A_mix', [('fixed_optimised_2w60', dict(scenario='A', mode='fixed', splits=OPT_A, vtypes=MIX2W, tag='_mix', seeds=ROB)),
                 ('flowsmart_2w60', dict(scenario='A', mode='flowsmart', vtypes=MIX2W, tag='_mix', seeds=ROB))])
if 'rob2' in which:   # repeat robustness tests against the OPTIMISED fixed baseline
    jobs = []
    for sc_ in (0.75, 1.25):
        jobs += [(f'fixed_optimised_x{sc_}', dict(scenario='A', mode='fixed', splits=OPT_A, scale=sc_, tag=f'_x{sc_}', seeds=ROB))]
    go('A_demand_opt', jobs)
    go('A_emis_opt', [('fixed_optimised_autoMC', dict(scenario='A', mode='fixed', splits=OPT_A, vtypes=B.VTYPES_AUTO_AS_MC, tag='_e', seeds=ROB))])

if 'pattern' in which:   # fixed plan stays as optimised for the base pattern; traffic pattern changes
    jobs = []
    for p in ('cross_surge', 'reverse_peak'):
        jobs += [(f'fixed_optimised_{p}', dict(scenario='A', mode='fixed', splits=OPT_A, pattern=p, tag=f'_{p}', seeds=ROB)),
                 (f'flowsmart_{p}', dict(scenario='A', mode='flowsmart', pattern=p, tag=f'_{p}', seeds=ROB))]
    go('A_pattern', jobs)
OPT_B = (27, 33); OPT_B_OFFSET = 36   # 70 s cycle, green-wave offset 36 s per junction (tune_fixed.py + tune_fixed_B_local.py)
if 'Bopt' in which:
    go('B_optfixed', [('fixed_optimised', dict(scenario='B', mode='fixed', splits=OPT_B, offset=OPT_B_OFFSET, seeds=TEST))])

# ---- v2 (discharge gap-out + watchdog fallback) and coordinated corridor control ----
if 'v2' in which:
    go('A_v2', [('flowsmart2', dict(scenario='A', mode='flowsmart2', seeds=TEST))])
    jobs = [(f'flowsmart2_{p}', dict(scenario='A', mode='flowsmart2', pattern=p, tag=f'_{p}', seeds=ROB)) for p in ('cross_surge', 'reverse_peak')]
    jobs += [(f'flowsmart2_x{s_}', dict(scenario='A', mode='flowsmart2', scale=s_, tag=f'_x{s_}', seeds=ROB)) for s_ in (0.75, 1.25)]
    jobs += [('flowsmart2_autoMC', dict(scenario='A', mode='flowsmart2', vtypes=B.VTYPES_AUTO_AS_MC, tag='_e', seeds=ROB)),
             ('flowsmart2_2w60', dict(scenario='A', mode='flowsmart2', vtypes=B.VTYPES.replace('probabilities="0.45 0.28 0.17 0.04 0.06"', 'probabilities="0.60 0.20 0.12 0.03 0.05"'), tag='_mix', seeds=ROB))]
    go('A_v2_rob', jobs)
    out = []
    for m in (0.10, 0.20):
        R.MISS = m
        for sd in ROB:
            r = R.run('A', 'flowsmart2', sd, tag=f'_m{m}'); r['label'] = f'flowsmart2_miss{int(m*100)}'; out.append(r)
    R.MISS = 0.0
    json.dump(out, open('results/raw_A_v2_miss.json', 'w'), indent=1)
if 'coord' in which:
    go('B_coord', [('flowsmart_coord', dict(scenario='B', mode='flowsmart_coord', seeds=TEST)),
                   ('flowsmart_coord_nosiren', dict(scenario='B', mode='flowsmart_coord_nosiren', seeds=TEST))])
    go('B_surge', [('fixed_optimised_surge', dict(scenario='B', mode='fixed', splits=OPT_B, offset=OPT_B_OFFSET, pattern='cross_surge', tag='_s', seeds=ROB)),
                   ('flowsmart_coord_surge', dict(scenario='B', mode='flowsmart_coord', pattern='cross_surge', tag='_s', seeds=ROB)),
                   ('flowsmart_priority_surge', dict(scenario='B', mode='flowsmart_priority', pattern='cross_surge', tag='_s', seeds=ROB))])
