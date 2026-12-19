"""Tune v2 (discharge gap-out + watchdog) on 20 development seeds 101-120. Objective: mean idling vs optimised fixed, with worst case reported."""
import json, itertools, statistics as st
import run_sim as R
DEV = range(101, 121)
base = {sd: R.run('A', 'fixed', sd, (42, 23))['idle_veh_s'] for sd in DEV}
v1 = {sd: R.run('A', 'flowsmart', sd)['idle_veh_s'] for sd in DEV}
d1 = [(v1[s] - base[s]) / base[s] * 100 for s in DEV]
print('v1 mean', st.mean(d1), 'worst', max(d1), flush=True)
res = []
for stall, wq, wr in itertools.product((3, 4, 6), (20, 40), (2, 3)):
    R.V2.update(stall=stall, wd_q=wq, wd_rises=wr, fb_dur=300)
    out = [R.run('A', 'flowsmart2', sd) for sd in DEV]
    d = [(o['idle_veh_s'] - base[o['seed']]) / base[o['seed']] * 100 for o in out]
    res.append(dict(stall=stall, wd_q=wq, wd_rises=wr, mean=st.mean(d), worst=max(d), fallbacks=sum(o['fallbacks'] for o in out)))
    print(res[-1], flush=True)
json.dump(dict(v1_mean=st.mean(d1), v1_worst=max(d1), grid=res), open('results/tune_v2.json', 'w'), indent=1)
