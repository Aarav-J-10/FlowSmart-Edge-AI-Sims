"""Optimise the fixed-time baselines on the SAME development seeds (101-110) used to tune FlowSmart.
Objective: mean idling vehicle-seconds (identical objective to FlowSmart's tuning). Usage: python tune_fixed.py A|B"""
import json, sys, statistics as st, itertools
import run_sim as R

DEV = range(101, 111)
sc = sys.argv[1]
res = []
if sc == 'A':
    grid = [(C, s) for C in (60, 75, 90, 105, 120, 150) for s in (0.45, 0.5, 0.55, 0.6, 0.65, 0.7)]
    for C, s in grid:
        gA = round((C - 10) * s); gB = C - 10 - gA
        v = [R.run('A', 'fixed', sd, (gA, gB)) for sd in DEV]
        res.append(dict(cycle=C, split=(gA, gB), offset=0, idle=st.mean(r['idle_veh_s'] for r in v), co2=st.mean(r['co2_kg'] for r in v)))
        print(res[-1], flush=True)
else:
    grid = [(C, s, o) for C in (45, 50, 60, 70, 90) for s in (0.5, 0.55, 0.6) for o in (0, 15, 22, 29, 36)]
    for C, s, o in grid:
        gA = round((C - 10) * s); gB = C - 10 - gA
        v = [R.run('B', 'fixed', sd, (gA, gB), offset=o) for sd in DEV]
        res.append(dict(cycle=C, split=(gA, gB), offset=o, idle=st.mean(r['idle_veh_s'] for r in v), co2=st.mean(r['co2_kg'] for r in v),
                        amb=st.mean(r['amb_min'] for r in v)))
        print(res[-1], flush=True)
res.sort(key=lambda r: r['idle'])
json.dump(res, open(f'results/tune_fixed_{sc}.json', 'w'), indent=1)  # B grid widened after first search hit the 60 s edge
print('BEST', res[0])
