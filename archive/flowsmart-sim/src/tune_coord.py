"""Tune coordinated FlowSmart on corridor dev seeds 101-110. Objective: idling (same as all other controllers); CO2 and ambulance reported."""
import json, itertools, statistics as st
import run_sim as R
res = []
for minB, qext, ext in itertools.product((5, 8), (5, 8, 12), (0, 10, 20)):
    R.CO.update(minB=minB, qext=qext, ext=ext)
    out = [R.run('B', 'flowsmart_coord', sd) for sd in range(101, 111)]
    res.append(dict(minB=minB, qext=qext, ext=ext, idle=st.mean(o['idle_veh_s'] for o in out), co2=st.mean(o['co2_kg'] for o in out), amb=st.mean(o['amb_min'] for o in out)))
    print(res[-1], flush=True)
res.sort(key=lambda r: r['idle'])
json.dump(res, open('results/tune_coord.json', 'w'), indent=1)
print('BEST', res[0])
