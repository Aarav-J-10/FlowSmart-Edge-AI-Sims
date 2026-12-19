"""Vijay Cross Road, Ahmedabad: geometry and existing signal plan from published measurements
(Mavani, Patel & Varia, IJERT 5(3), 2016; survey 11 Dec 2014, 10:00-12:00).
Approach widths: University 9.0 m, Darpan 10.2 m, Gurukul 8.0 m, Commerce College 7.1 m.
Existing plan: 155 s cycle, 4 phases (one per approach), G+A = 34+2, 30+2, 48+2, 35+2 s."""
import os, subprocess, random, sys
sys.path.insert(0, '..'); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
import build_nets as B
NETCONVERT = os.path.join(B.SH, 'bin', 'netconvert')
APP = {'U': ('N', 9.0, 5), 'D': ('E', 10.2, 7), 'G': ('S', 8.0, 5), 'C': ('W', 7.1, 6)}   # lanes ~2.4 m wide so capacity scales with measured width   # name: (side, width m, lanes)
XY = {'N': (0, 300), 'S': (0, -300), 'E': (300, 0), 'W': (-300, 0)}
os.makedirs('net', exist_ok=True)

def build():
    nod = ['<nodes>', '  <node id="X" x="0" y="0" type="traffic_light"/>'] + [f'  <node id="{s}" x="{XY[s][0]}" y="{XY[s][1]}" type="priority"/>' for s in XY] + ['</nodes>']
    edg = ['<edges>']
    for a, (s, w, n) in APP.items():
        lw = round(w / n, 2)
        edg.append(f'  <edge id="{a}_in" from="{s}" to="X" numLanes="{n}" speed="13.9" width="{lw}"/>')
        edg.append(f'  <edge id="{a}_out" from="X" to="{s}" numLanes="{n}" speed="13.9" width="{lw}"/>')
    edg.append('</edges>')
    open('net/vijay.nod.xml', 'w').write('\n'.join(nod)); open('net/vijay.edg.xml', 'w').write('\n'.join(edg))
    subprocess.run([NETCONVERT, '-n', 'net/vijay.nod.xml', '-e', 'net/vijay.edg.xml', '-o', 'net/vijay.net.xml', '--no-turnarounds', '--lefthand',
                    '--tls.default-type', 'static', '--junctions.corner-detail', '0', '--no-warnings'], check=True)

def vtypes(k_tau=1.0, k_gap=1.0):
    """Mixed Indian fleet with sublane widths; k_tau / k_gap are the calibration factors."""
    def T(i, vc, L, W, g, mx, acc, tau, emis, lat='arbitrary'):
        return (f'  <vType id="{i}" vClass="{vc}" length="{L}" width="{W}" minGap="{g*k_gap:.2f}" maxSpeed="{mx}" accel="{acc}" decel="4.5" sigma="0.5" '
                f'tau="{tau*k_tau:.2f}" latAlignment="{lat}" minGapLat="0.3" lcSublane="2" emissionClass="{emis}"/>')
    return '\n'.join([
        T('2w', 'motorcycle', 2.0, 0.8, 1.0, 16.7, 3.0, 1.0, 'HBEFA4/MC_4S_le250cc_Euro-4'),
        T('car', 'passenger', 4.3, 1.7, 2.0, 16.7, 2.6, 1.0, 'HBEFA4/PC_petrol_Euro-4', 'center'),
        T('auto', 'passenger', 2.9, 1.4, 1.2, 12.5, 1.8, 1.0, 'HBEFA4/PC_CNG_petrol_Euro-4_(CNG)'),
        T('bus', 'bus', 12.0, 2.5, 2.5, 13.9, 1.2, 1.0, 'HBEFA4/UBus_Std_gt15-18t_Euro-IV_SCR', 'center'),
        T('lcv', 'delivery', 6.0, 2.0, 2.5, 13.9, 1.5, 1.0, 'HBEFA4/LCV_diesel_N1-III_Euro-4', 'center'),
        '  <vTypeDistribution id="mix" vTypes="2w car auto bus lcv" probabilities="0.45 0.28 0.17 0.04 0.06"/>'])

PCU = {'2w': 0.5, 'car': 1.0, 'auto': 1.0, 'bus': 3.0, 'lcv': 1.5}            # IRC SP-41 (LCV assumed 1.5)
MIXP = {'2w': 0.45, 'car': 0.28, 'auto': 0.17, 'bus': 0.04, 'lcv': 0.06}
PCU_PER_VEH = sum(PCU[k] * MIXP[k] for k in PCU)                                # 0.885
SAT_PCU = {'U': 8397, 'D': 11781, 'G': 9320, 'C': 9109}                        # measured, IRC PCU/h (Table IV)
EXIST_G = {'U': 34, 'D': 30, 'G': 48, 'C': 35}; EXIST_A = 2; EXIST_C = 155
import json as _j, os as _o
_p = _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), 'satflow_best.json')
SAT_MODEL = _j.load(open(_p))['best']['sim'] if _o.path.exists(_p) else SAT_PCU
OPP = {'U': 'G', 'G': 'U', 'D': 'C', 'C': 'D'}
LEFT = {'U': 'D', 'D': 'G', 'G': 'C', 'C': 'U'}     # left-hand traffic: left turn from N(U) goes to E? (geometry-consistent mapping)
RIGHT = {a: OPP[LEFT[a]] for a in LEFT}

def demand(seed, X=0.85, kt=1.0, kg=1.0, scale=1.0, pattern='base'):
    """Demand back-calculated from the existing plan: flow = X * saturation flow * g/C (X = degree of saturation).
    The published study gives no classified counts, so X is an explicit assumption (sensitivity-tested)."""
    random.seed(seed)
    out = ['<routes>', vtypes(kt, kg)]
    prof = [(0, 1200, 0.9), (1200, 2400, 1.1), (2400, 3600, 1.0)]
    # degree of saturation X is applied to the MODEL's calibrated capacity (satflow_best.json), so the intended congestion level holds
    q = {a: X * SAT_MODEL[a] * EXIST_G[a] / EXIST_C / PCU_PER_VEH * scale for a in APP}
    if pattern == 'surge_C':       # event surge on the smallest approach (Commerce College)
        q['C'] *= 1.6
    for b, e, k in prof:
        for a in APP:
            for dest, sh in ((OPP[a], 0.7), (LEFT[a], 0.15), (RIGHT[a], 0.15)):
                out.append(f'  <flow id="v_{a}{dest}_{b}" type="mix" begin="{b}" end="{e}" from="{a}_in" to="{dest}_out" period="exp({q[a]*k*sh/3600:.5f})" departLane="best" departSpeed="max"/>')
    out.append('</routes>')
    return '\n'.join(out)

if __name__ == '__main__':
    build(); print('PCU/veh', round(PCU_PER_VEH, 3))
