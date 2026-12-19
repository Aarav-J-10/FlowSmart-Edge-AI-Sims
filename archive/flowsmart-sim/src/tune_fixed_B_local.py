"""Focused local search around the corridor optimum (first two grids hit the edge). Dev seeds 101-110."""
import json, sys, statistics as st
import run_sim as R
part = int(sys.argv[1])
grid = [(C, s, o) for C in (65, 70, 75, 80) for s in (0.45, 0.5) for o in (36, 43, 50)]
grid = grid[part::2]
res = []
for C, s, o in grid:
    gA = round((C - 10) * s); gB = C - 10 - gA
    v = [R.run('B', 'fixed', sd, (gA, gB), offset=o) for sd in range(101, 111)]
    res.append(dict(cycle=C, split=(gA, gB), offset=o, idle=st.mean(r['idle_veh_s'] for r in v), co2=st.mean(r['co2_kg'] for r in v), amb=st.mean(r['amb_min'] for r in v)))
    print(res[-1], flush=True)
json.dump(res, open(f'results/tune_fixed_B_local{part}.json', 'w'), indent=1)
