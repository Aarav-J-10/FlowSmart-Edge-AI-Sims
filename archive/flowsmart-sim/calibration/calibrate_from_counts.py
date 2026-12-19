"""Turn real 15-minute classified counts from an Ahmedabad junction into SUMO demand.
Usage: python calibrate_from_counts.py counts.csv out.rou.xml
The counts CSV follows count_sheet_template.csv (one row per 15-min bin x approach x movement).
After running, compare simulated queues and idle time against the survey's validation targets
(GEH < 5 on hourly flows; mean queue within +/-15%) before reporting calibrated results."""
import csv, sys, collections
sys.path.insert(0, '..')
import build_nets as B

LEFT = B.LEFT; OPP = B.OPP; RIGHT = B.RIGHT
CLASSES = ['two_wheeler', 'car', 'auto', 'bus', 'lcv']
VT = {'two_wheeler': '2w', 'car': 'car', 'auto': 'auto', 'bus': 'bus', 'lcv': 'lcv'}


def to_seconds(hhmm, t0):
    h, m = map(int, hhmm.split(':')); return (h * 60 + m) * 60 - t0


def main(src, dst):
    rows = list(csv.DictReader(open(src)))
    t0 = min(int(r['time_start'][:2]) * 3600 + int(r['time_start'][3:]) * 60 for r in rows)
    flows = []
    for i, r in enumerate(rows):
        b = to_seconds(r['time_start'], t0); e = b + 900
        a = r['approach']; dest = {'straight': OPP[a], 'left': LEFT[a], 'right': RIGHT[a]}[r['movement']]
        for c in CLASSES:
            n = int(r[c] or 0)
            if n > 0:
                flows.append((b, f'  <flow id="c{i}_{c}" type="{VT[c]}" begin="{b}" end="{e}" from="{a}_in" to="{dest}_out" number="{n}" departLane="best" departSpeed="max"/>'))
    flows.sort(key=lambda x: x[0])   # SUMO needs flows sorted by begin time
    with open(dst, 'w') as f:
        f.write('<routes>\n' + B.VTYPES + '\n' + '\n'.join(x[1] for x in flows) + '\n</routes>\n')
    tot = collections.Counter()
    for r in rows:
        for c in CLASSES: tot[c] += int(r[c] or 0)
    n = sum(tot.values()) or 1
    print(f'{n} vehicles; observed mix:', {c: f'{tot[c]/n:.0%}' for c in CLASSES})


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
